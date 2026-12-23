import numpy as np
import pytest
from PIL import Image, ImageDraw

from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.core.face import FacePose, FaceRig, BOUNDARY
from animaface2d.engine.warp import FaceMesh
from animaface2d.io.project_file import load_project_bundle, ProjectFileError
from animaface2d.io.error_log import ErrorLog
from animaface2d.ui.face_editor import FaceEditorDialog


def pattern():
    img = Image.new("RGBA",(160,160), (0,0,0,0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((24,15,136,145), fill=(220,170,140,255))
    draw.ellipse((47,62,69,75), fill=(25,25,28,255))
    draw.ellipse((91,62,113,75), fill=(25,25,28,255))
    draw.line([(64,109),(80,111),(96,109)], fill=(130,20,40,255),width=3)
    return img


def test_rig_roundtrip_and_edit():
    original=FaceRig()
    moved=original.moved(0,(.21,.32))
    assert moved != original and original.points[0]==(.23,.33)
    assert FaceRig.from_dict(moved.to_dict())==moved


@pytest.mark.parametrize("point",[(0.,.5),(float("nan"),.5),(.5,1.),(.50,.16),(True,.3)])
def test_invalid_control_rejected(point):
    with pytest.raises(ProjectError):
        FaceRig().moved(0,point)


def test_mesh_covers_rectangle_and_keeps_boundary():
    mesh=FaceMesh(FaceRig())
    assert len(mesh.triangles)>40
    assert np.isclose(np.abs(mesh._areas).sum()/2,1.)
    dest=mesh.deform(FacePose(mouth_open=1,smile=1,tilt=-1,turn=1,blink_left=1))
    assert np.array_equal(dest[-8:], BOUNDARY)
    ratios=mesh._signed_areas(dest)/mesh._areas
    assert np.all((ratios>=.16)&(ratios<=5))


def test_region_independent_and_smooth_blending():
    mesh=FaceMesh(FaceRig())
    blink=mesh.deform(FacePose(blink_left=1))
    assert not np.array_equal(blink[11],mesh.vertices[11])
    assert np.array_equal(blink[15],mesh.vertices[15])
    mid=FacePose().blend(FacePose(mouth_open=1),.5)
    assert mid.mouth_open == .5
    assert FacePose().blend(mid,0.) == FacePose()
    assert FacePose().blend(mid,1.) == mid


def test_render_uses_texture_and_has_no_mutation():
    src=pattern()
    before=src.tobytes()
    mesh=FaceMesh(FaceRig())
    assert mesh.render(src,FacePose()).tobytes()==before
    assert mesh.render(src,FacePose(mouth_open=1),0).tobytes()==before
    result=mesh.render(src,FacePose(mouth_open=1,smile=.8,tilt=.4))
    assert result.size==src.size and result.mode=="RGBA"
    assert result.tobytes()!=before and src.tobytes()==before
    assert result.getpixel((0,0))[3]==0
    assert result.tobytes()==mesh.render(src,FacePose(mouth_open=1,smile=.8,tilt=.4)).tobytes()


def test_fitting_save_open_undo_and_render(tmp_path):
    path=tmp_path/"face.png"; pattern().save(path)
    c=ProjectController()
    layer=c.import_image(path)
    rig=FaceRig().moved(0,(.22,.32))
    c.set_face_rig(layer.id,rig)
    assert c.project.layers[0].face_rig==rig
    assert c.undo() and c.project.layers[0].face_rig is None
    assert c.redo() and c.project.layers[0].face_rig==rig
    project=tmp_path/"face.af2d"; c.save_as(project)
    assert load_project_bundle(project).project.layers[0].face_rig==rig
    reopened=ProjectController(); reopened.open(project)
    assert reopened.render_face(layer.id,FacePose(mouth_open=.8)).tobytes()!=pattern().tobytes()
    reopened.remove_layer(layer.id); reopened.undo()
    assert reopened.project.layers[0].face_rig==rig


def test_face_editor_moves_real_point_and_updates_texture(qapp,tmp_path):
    path=tmp_path/"face.png"; pattern().save(path)
    c=ProjectController(); layer=c.import_image(path)
    dialog=FaceEditorDialog(c,layer,ErrorLog(tmp_path))
    dialog._move(0,(.22,.32))
    assert dialog.rig.points[0]==(.22,.32)
    assert dialog.fitting.mesh.rig==dialog.rig
    neutral=dialog.preview._image.copy()
    dialog.sliders["mouth_open"].setValue(90)
    assert dialog.preview._image!=neutral
    assert c.project.layers[0].face_rig is None  # cancel or accept controlled by MainWindow
    dialog.reject()


def test_opaque_texture_does_not_get_holes():
    mesh=FaceMesh(FaceRig())
    for size in ((256,320),(320,180)):
        src=Image.new("RGBA",size,(30,50,200,255))
        pose=FacePose(mouth_open=1,blink_left=1,blink_right=1,turn=1,tilt=-1)
        assert mesh.render(src,pose).tobytes()==src.tobytes()


def test_format_v3_required_for_rig(tmp_path):
    import json,zipfile
    path=tmp_path/"face.png";pattern().save(path)
    c=ProjectController();layer=c.import_image(path)
    c.set_face_rig(layer.id,FaceRig())
    project=tmp_path/"face.af2d";c.save_as(project)
    with zipfile.ZipFile(project) as z:
        entries={name:z.read(name) for name in z.namelist()}
    manifest=json.loads(entries["manifest.json"])
    assert manifest["format_version"]==3
    manifest["format_version"]=2
    entries["manifest.json"]=json.dumps(manifest)
    with zipfile.ZipFile(project,"w") as z:
        for name,data in entries.items():
            z.writestr(name,data)
    with pytest.raises(ProjectFileError,match="formato 3"):
        load_project_bundle(project)


def test_fitting_mouse_drag(qapp,tmp_path):
    from PySide6.QtCore import Qt,QPoint
    from PySide6.QtTest import QTest
    path=tmp_path/"face.png";pattern().save(path)
    c=ProjectController();layer=c.import_image(path)
    dlg=FaceEditorDialog(c,layer,ErrorLog(tmp_path))
    dlg.show();qapp.processEvents()
    stage=dlg.fitting
    old=dlg.rig.points[0]
    p=stage._screen(old).toPoint()
    QTest.mousePress(stage,Qt.MouseButton.LeftButton,pos=p)
    QTest.mouseMove(stage,p+QPoint(5,5))
    QTest.mouseRelease(stage,Qt.MouseButton.LeftButton,pos=p+QPoint(5,5))
    assert dlg.rig.points[0]!=old
    dlg.reject()
