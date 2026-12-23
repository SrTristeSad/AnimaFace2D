from dataclasses import replace
import numpy as np
import pytest
from PIL import Image
from animaface2d.core.appearance import FaceAppearance
from animaface2d.core.face import FaceRig,FacePose
from animaface2d.core.errors import ProjectDataError
from animaface2d.engine.warp import FaceMesh
from animaface2d.app.controller import ProjectController
from animaface2d.ui.appearance_editor import AppearanceDialog

def rig(**kwargs):
    return replace(FaceRig(),appearance=FaceAppearance(**kwargs))

def test_appearance_roundtrip_and_move():
    r=rig(eyes=True,mouth=True,iris_left="#aa6622")
    assert FaceRig.from_dict(r.to_dict())==r
    assert r.moved(0,(.25,.33)).appearance==r.appearance

@pytest.mark.parametrize("invalid", [{"iris_left":"red"},{"pupil_size":2},{"eyes":1},{"iris_size":float("nan")}])
def test_invalid_style(invalid):
    with pytest.raises(ProjectDataError):FaceAppearance(**invalid)

def test_independent_iris_motion_and_alpha():
    src=Image.new("RGBA",(400,400),(180,145,130,190))
    mesh=FaceMesh(rig(eyes=True,iris_left="#aa6622",iris_right="#2266aa"))
    neutral=np.array(mesh.render(src,FacePose()))
    look=np.array(mesh.render(src,FacePose(gaze_left_x=1)))
    assert np.any(neutral[:, :200]!=look[:, :200])
    assert np.array_equal(neutral[:,200:],look[:,200:])
    assert np.all(neutral[:,:,3]==190)

def test_virtual_mouth_and_teeth_change_texture():
    src=Image.new("RGBA",(400,400),"#ccaa99")
    pose=FacePose(mouth_open=.95,mouth_round=.4)
    virt=FaceMesh(rig(mouth=True)).render(src,pose)
    bare=FaceMesh(FaceRig()).render(src,pose)
    assert virt.tobytes()!=bare.tobytes()
    no_teeth=FaceMesh(rig(mouth=True,teeth=False)).render(src,pose)
    assert no_teeth.tobytes()!=virt.tobytes()
    assert virt.getpixel((10,10))==src.getpixel((10,10))

def test_style_persistence_v4(tmp_path):
    import json,zipfile
    image=tmp_path/"a.png";Image.new("RGBA",(300,300),"tan").save(image)
    c=ProjectController();layer=c.import_image(image)
    c.set_face_rig(layer.id,rig(eyes=True,mouth=True))
    p=tmp_path/"p.af2d";c.save_as(p)
    with zipfile.ZipFile(p) as z:assert json.loads(z.read("manifest.json"))["format_version"]==4
    c2=ProjectController();c2.open(p)
    assert c2.project.layers[0].face_rig.appearance==FaceAppearance(eyes=True,mouth=True)
    assert c2.render_face(layer.id,FacePose(mouth_open=.8)).size==(300,300)

def test_appearance_dialog_edits(qapp):
    dlg=AppearanceDialog(None)
    dlg._set("eyes",True)
    assert dlg.appearance.eyes
    dlg.reject()

def test_closed_lid_covers_iris():
    src=Image.new("RGBA",(400,400),"tan")
    m=FaceMesh(rig(eyes=True,iris_left="#ff0000",iris_right="#ff0000"))
    open_pixels=np.array(m.render(src,FacePose()))
    shut_pixels=np.array(m.render(src,FacePose(blink_left=1)))
    def red(a):
        l=a[:,:200,:3]
        return ((l[:,:,0]>220)&(l[:,:,1]<50)&(l[:,:,2]<50)).sum()
    assert red(open_pixels)>0 and red(shut_pixels)<red(open_pixels)
