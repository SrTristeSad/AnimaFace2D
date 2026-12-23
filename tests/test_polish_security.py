import io
import json
import struct
import zipfile
from dataclasses import replace

import pytest
from PIL import Image

from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.core.face import FaceRig
from animaface2d.core.image_adjustments import Crop,ImageAdjustments
from animaface2d.core.mask import MaskStroke,LayerMask
from animaface2d.core.viseme import LipTrack,VisemeSegment
from animaface2d.engine.adjustments import render_preview
from animaface2d.engine.image_source import inspect_image
from animaface2d.io import project_file as pf
from test_clips_export import setup_clips
from support import FakeServices


def test_cache_matches_previous_render_and_invalidation(tmp_path,monkeypatch):
    import animaface2d.app.controller as module
    path=tmp_path/"gradient.png";Image.linear_gradient("L").resize((800,600)).convert("RGBA").save(path)
    c=ProjectController();layer=c.import_image(path)
    prepare=module.prepare_preview;calls=[]
    def count(*args):calls.append(1);return prepare(*args)
    monkeypatch.setattr(module,"prepare_preview",count)
    for value in (0,40,-20,10):
        a=ImageAdjustments(brightness=value,rotation_degrees=10)
        c.set_adjustments(layer.id,a)
        assert c.render_preview(layer.id,256).tobytes()==render_preview(c.render_source(layer.id),a,256).tobytes()
    assert len(calls)==1
    c.set_adjustments(layer.id,replace(a,crop=Crop(50,50,500,400)))
    c.render_preview(layer.id,256);assert len(calls)==2
    c.set_mask(layer.id,LayerMask((MaskStroke(((.5,.5),),.1),)))
    masked=c.render_preview(layer.id,256)
    assert len(calls)==3 and masked.getextrema()[3][0]==0
    assert c.undo()
    assert c.render_preview(layer.id,256).getextrema()[3][0] > 0 or c.render_preview(layer.id,256).tobytes()!=masked.tobytes()
    # Cached prepared buffer cannot be mutated by an output consumer.
    preview=c.render_preview(layer.id,256);expected=preview.tobytes()
    preview.paste("red",(0,0,preview.width,preview.height))
    assert c.render_preview(layer.id,256).tobytes()==expected
    assert len(c._preview_cache)<=4
    new=tmp_path/"new.png";Image.new("RGBA",(800,600),"blue").save(new)
    c.replace_resource(layer.asset_id,new)
    assert c.render_preview(layer.id,256).tobytes()!=expected


def test_dirty_check_does_not_serialize_timeline(tmp_path,monkeypatch):
    c,t,raw=setup_clips(tmp_path);c.save_as(tmp_path/"p.af2d")
    def fail(*_):raise AssertionError("Serialização no caminho quente")
    monkeypatch.setattr(type(t),"to_dict",fail)
    assert not c.is_dirty
    c.set_adjustments(t.layer_id,ImageAdjustments(brightness=10))
    assert c.is_dirty and c.undo() and not c.is_dirty


def test_zip_directory_limit_precedes_zipfile(tmp_path,monkeypatch):
    target=tmp_path/"huge.af2d"
    central=b"x"*(pf.MAX_CENTRAL_BYTES+1)
    eocd=struct.pack("<4s4H2IH",b"PK\x05\x06",0,0,1,1,len(central),0,0)
    target.write_bytes(central+eocd)
    monkeypatch.setattr(pf.zipfile,"ZipFile",lambda *a,**k:pytest.fail("ZipFile não deveria ser aberto"))
    with pytest.raises(pf.ProjectFileError,match="limite"):pf.load_project_bundle(target)


def test_zip_size_and_multidisk_rejected(tmp_path,monkeypatch):
    target=tmp_path/"oversized.af2d";target.write_bytes(b"a"*100)
    monkeypatch.setattr(pf,"MAX_CONTAINER_BYTES",99)
    with pytest.raises(pf.ProjectFileError,match="limite"):pf.load_project_bundle(target)
    monkeypatch.setattr(pf,"MAX_CONTAINER_BYTES",1024)
    target.write_bytes(struct.pack("<4s4H2IH",b"PK\x05\x06",1,1,0,0,0,0,0))
    with pytest.raises(pf.ProjectFileError):pf.load_project_bundle(target)


def test_unsupported_zip_codec(tmp_path):
    target=tmp_path/"bzip.af2d"
    with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_BZIP2) as z:z.writestr("manifest.json","{}")
    with pytest.raises(pf.ProjectFileError,match="compactação"):pf.load_project_bundle(target)


def test_image_allowlist_passed_before_decoder(monkeypatch):
    real=Image.open;observed=[]
    def wrapped(*a,**k):observed.append(k.get("formats"));return real(*a,**k)
    monkeypatch.setattr(Image,"open",wrapped)
    b=io.BytesIO();Image.new("RGBA",(20,20)).save(b,format="PNG")
    inspect_image(b.getvalue(),"a.png","a"*32)
    assert observed==[["PNG","JPEG","BMP","WEBP"]]


def test_layer_bound_precedes_construction(monkeypatch):
    from animaface2d.core.project import Project
    doc=Project().to_dict();doc["layers"]=[{}]*2049
    with pytest.raises(ProjectError,match="limite"):Project.from_dict(doc)


def test_virtual_viseme_table_and_real_delegate(qapp,tmp_path):
    from PySide6.QtWidgets import QComboBox,QStyleOptionViewItem
    from PySide6.QtCore import Qt
    from animaface2d.io.error_log import ErrorLog
    from animaface2d.ui.lipsync_dialog import LipSyncDialog
    track=LipTrack(180,tuple(VisemeSegment(i/100,(i+1)/100,"a","AI") for i in range(18000)))
    dlg=LipSyncDialog(ProjectController(),FaceRig(),Image.new("RGBA",(64,64)),ErrorLog(tmp_path))
    dlg._ready(str(tmp_path/"missing.wav"),track);model=dlg.table.model()
    assert model.rowCount()==18000 and not dlg.table.findChildren(QComboBox)
    assert not dlg.timer.isActive()
    index=model.index(12345,3);delegate=dlg.table.itemDelegateForColumn(3)
    editor=delegate.createEditor(dlg.table,QStyleOptionViewItem(),index)
    delegate.setEditorData(editor,index);assert editor.currentText()=="AI"
    editor.setCurrentText("MBP");delegate.setModelData(editor,model,index)
    assert dlg.track.segments[12345].viseme=="MBP"
    assert model.data(index)=="MBP" and not model.setData(model.index(0,2),"MBP")
    editor.deleteLater();dlg.reject()


def test_timeline_idle_no_repeat_pose_and_extent(qapp,tmp_path,monkeypatch):
    from animaface2d.ui.main_window import MainWindow
    c,t,raw=setup_clips(tmp_path)
    w=MainWindow(c,FakeServices(save_choice="discard"));w.show();qapp.processEvents()
    panel=w._timeline;assert not panel.timer.isActive()
    calls=[]
    panel.draw(.1)
    original=panel.mesh.render
    def render(*a,**k):calls.append(1);return original(*a,**k)
    monkeypatch.setattr(panel.mesh,"render",render)
    panel.draw(.1);panel.draw(.1);assert not calls
    panel.draw(.3);assert len(calls)<=1
    assert panel.tracks.position==.3
    w._panel.slider("brightness").setValue(50)
    assert panel.source is None and panel._last_pose is None
    w._on_gesture_finished();panel.draw(.3)
    assert panel.adjustments.brightness==50
    w.close()


def test_display_extent_and_toolbar(qapp,tmp_path):
    from PySide6.QtGui import QImage
    from animaface2d.ui.main_window import MainWindow
    from animaface2d.ui.stage import StageView
    stage=StageView();stage.set_image(QImage(512,512,QImage.Format.Format_RGBA8888));zoom=stage.zoom
    stage.replace_image(QImage(128,128,QImage.Format.Format_RGBA8888),preserve_extent=True)
    assert stage.zoom==zoom and stage._display_size.width()==512
    w=MainWindow(ProjectController(),FakeServices(save_choice="discard"));w.resize(960,600);w.show();qapp.processEvents()
    assert w.act_import in w._toolbar.actions() and not w.act_export.isEnabled()
    assert w._timeline.direction_button.isVisible() and w._timeline.script_button.isVisible()
    assert w._timeline.direction_button.geometry().bottom()<=w._timeline.height()
    assert w._timeline_dock.height()>=w._timeline.minimumSizeHint().height()
    from PySide6.QtCore import QPoint
    button=w._timeline.direction_button
    assert button.mapTo(w,QPoint(0,button.height())).y()<=w.statusBar().geometry().top()
    w.close()


def test_save_rejects_unreadable_layer_count(tmp_path):
    from animaface2d.core.project import Project
    with pytest.raises(pf.ProjectFileError,match="2048"):pf.save_project(Project(layers=[None]*2049),tmp_path/"too-many.af2d")
