from dataclasses import replace
from pathlib import Path
import uuid

import pytest
from PIL import Image

from animaface2d.app.character_library import CharacterLibrary,load_character
from animaface2d.app.controller import ProjectController
from animaface2d.core.appearance import FaceAppearance
from animaface2d.core.errors import ProjectError
from animaface2d.core.face import FaceRig
from animaface2d.core.mask import LayerMask,MaskStroke
from animaface2d.core.image_adjustments import Crop
from animaface2d.io.project_file import save_project
from test_timeline import setup_track


def configured(tmp_path):
    c,t,raw=setup_track(tmp_path)
    layer=c.project.layers[0]
    c.set_face_rig(layer.id,FaceRig(appearance=FaceAppearance(eyes=True,mouth=True)))
    c.set_mask(layer.id,LayerMask((MaskStroke(((.1,.1),),.05),)))
    c.set_adjustments(layer.id,replace(layer.adjustments,crop=Crop(2,2,120,120),brightness=10))
    c.set_timeline(t,raw)
    return c,t,raw


def test_character_portable_reusable_independent(tmp_path):
    c,t,raw=configured(tmp_path);layer=c.project.layers[0]
    library=CharacterLibrary(tmp_path/"library")
    path=library.save(c.character_bundle(layer.id,"Sr. B"))
    assert library.entries()[0].name=="Sr. B"
    portable=tmp_path/"portable.afchar";library.export_file(path,portable)
    # Original file and project are not needed.
    (tmp_path/"face.png").unlink()
    imported=library.import_file(portable)
    library.rename(imported,"Outro")
    assert [e.name for e in library.entries()]==["Outro","Sr. B"]
    bundle=load_character(portable)
    assert bundle.project.timeline is None and bundle.project.audio_wav is None
    new=ProjectController();first=new.add_character(bundle);second=new.add_character(bundle)
    assert first.id!=second.id and first.asset_id==second.asset_id
    assert first.face_rig==layer.face_rig and first.mask==layer.mask and first.adjustments==layer.adjustments
    assert len(new.project.assets)==1
    assert c.project.timeline==t and c.project.audio_wav==raw
    assert new.render_layer(first.id).tobytes()==c.render_layer(layer.id).tobytes()
    p=tmp_path/"new.af2d";new.save_as(p);new.open(p)
    assert new.project.layers==[first,second]
    library.delete(path);assert new.render_layer(first.id).size==(120,120)
    assert len(library.entries())==1


def test_library_undo_and_validation(tmp_path):
    c,t,raw=configured(tmp_path);layer=c.project.layers[0]
    library=CharacterLibrary(tmp_path/"library")
    bundle=c.character_bundle(layer.id,"Personagem")
    path=library.save(bundle)
    before=c.project.content()
    inserted=c.add_character(library.load(path))
    assert inserted.asset_id==layer.asset_id and c.project.timeline==t
    assert c.undo() and c.project.content()==before
    assert c.redo() and c.project.layers[-1]==inserted
    with pytest.raises(ProjectError):library.delete(tmp_path/"outside.afchar")
    original=tmp_path/"whole.afchar";c.save_as(original)
    with pytest.raises(ProjectError):library.import_file(original)
    corrupt=library.directory/"bad.afchar";corrupt.write_bytes(b"garbage")
    entries=library.entries();assert len(entries)==2 and any(e.error for e in entries)
    with pytest.raises(ProjectError):library.load(corrupt)
    library.delete(corrupt)
    assert len(library.entries())==1


def test_unconfigured_character_rejected(tmp_path):
    path=tmp_path/"image.png";Image.new("RGBA",(32,32),"red").save(path)
    c=ProjectController();layer=c.import_image(path)
    with pytest.raises(ProjectError,match="Configure"):c.character_bundle(layer.id,"Teste")


def test_resource_replace_shared_undo_preserves_timeline(tmp_path):
    c,t,raw=configured(tmp_path);original=c.project.layers[0]
    copy=c.duplicate_layer(original.id)
    assert len(c.project.assets)==1 and copy.asset_id==original.asset_id
    assert c.resource_rows()[0][2]==(original.name,copy.name)
    old=c.resource_bytes(original.asset_id);c.render_layer(original.id)
    replacement=tmp_path/"new.png";Image.new("RGBA",(128,128),"blue").save(replacement)
    changed=c.replace_resource(original.asset_id,replacement)
    assert all(l.asset_id==changed.id for l in c.project.layers)
    assert c.project.layers[0].face_rig==original.face_rig
    assert c.project.layers[0].mask==original.mask and c.project.timeline==t and c.project.audio_wav==raw
    assert c.render_layer(original.id).getpixel((40,40))[:3] != (210,180,140)
    assert c.undo() and c.project.layers==[original,copy] and c.resource_bytes(original.asset_id)==old
    assert c.redo() and c.project.assets[0]==changed
    bad=tmp_path/"bad.png";Image.new("RGB",(64,64)).save(bad)
    before=c.project.content()
    with pytest.raises(ProjectError,match="mesmas dimensões"):c.replace_resource(changed.id,bad)
    assert c.project.content()==before
    c.remove_layer(copy.id);assert len(c.project.assets)==1
    with pytest.raises(ProjectError):c.remove_layer(original.id)


def test_unused_resources_cleanup_undo(tmp_path):
    c,t,raw=configured(tmp_path);bundle=c.snapshot();asset=bundle.project.assets[0]
    extra=replace(asset,id=uuid.uuid4().hex,original_name="Órfão")
    bundle.project.assets.append(extra);bundle.asset_data[extra.id]=bundle.asset_data[asset.id]
    p=tmp_path/"unused.af2d";save_project(bundle.project,p,bundle.asset_data);c.open(p)
    assert c.resource_rows()[1][2]==()
    assert c.remove_unused_resources()==1 and len(c.project.assets)==1
    assert c.project.timeline==t and c.project.audio_wav==raw
    assert c.undo() and c.project.assets[-1]==extra
    assert c.redo() and c.remove_unused_resources()==0


def test_resource_and_library_ui(qapp,tmp_path,monkeypatch):
    from animaface2d.ui.main_window import MainWindow
    from animaface2d.ui.character_dialog import CharacterDialog
    from animaface2d.ui.resource_dialog import ResourceDialog
    from PySide6.QtWidgets import QFileDialog
    from support import FakeServices
    c,t,raw=configured(tmp_path);w=MainWindow(c,FakeServices(save_choice="discard"))
    library=CharacterLibrary(tmp_path/"library")
    library.save(c.character_bundle(c.project.layers[0].id,"Sr. B"))
    dialog=CharacterDialog(w,library);assert dialog.list.count()==1 and dialog.load.isEnabled()
    dialog.search.setText("ausente");assert dialog.list.count()==0 and not dialog.load.isEnabled()
    dialog.search.setText("sr. b");assert dialog.list.count()==1
    assert dialog.preview.pixmap() is not None and not dialog.preview.pixmap().isNull()
    dialog.add();assert dialog.result() and len(c.project.layers)==2
    resource=ResourceDialog(w);assert resource.table.rowCount()==2 # shared image, voice
    dest=tmp_path/"audio.wav";resource.table.selectRow(1)
    monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *a,**k:(str(dest),""))
    resource.export();assert dest.read_bytes()==raw
    assert not resource.replace_btn.isEnabled()
    dest=tmp_path/"origin.png";resource.table.selectRow(0)
    resource.export();assert dest.read_bytes()==c.resource_bytes(c.project.assets[0].id)
    resource.close();w.close()
