"""Native tests require actual compiled C++; explicit reference path for A/B comparisons."""
import os
import struct
import numpy as np
import pytest
from PIL import Image, ImageDraw

from animaface2d.core.face import FaceRig,FacePose,BOUNDARY
from animaface2d.core.appearance import FaceAppearance
from animaface2d.engine.warp import FaceMesh,_face_native

if os.environ.get("ANIMAFACE_REQUIRE_NATIVE")=="1" and _face_native is None:
    raise RuntimeError("Native extension is mandatory for this validation.")
pytestmark=pytest.mark.skipif(_face_native is None, reason="Compile the C++ extension first.")


def test_default_is_native():
    assert FaceMesh(FaceRig()).backend=="native"
    assert FaceMesh(FaceRig(),backend="python").backend=="python"


@pytest.mark.parametrize("aspect",[.2,.5,1.,2.,5.])
def test_deform_matches_reference_for_combined_poses(aspect):
    rng=np.random.default_rng(932)
    for rig in (FaceRig(),FaceRig().moved(0,(.19,.32)).moved(25,(.51,.73))):
        native=FaceMesh(rig,backend="native")
        reference=FaceMesh(rig,backend="python")
        for i in range(60):
            p=FacePose(mouth_open=rng.random(),smile=rng.uniform(-1,1),brows=rng.uniform(-1,1),
                       blink_left=rng.random(),blink_right=rng.random(),turn=rng.uniform(-1,1),
                       tilt=rng.uniform(-1,1),mouth_round=rng.random(),mouth_wide=rng.random())
            intensity=(i%11)/10
            dest=native.deform(p,intensity,aspect)
            np.testing.assert_allclose(dest,reference.deform(p,intensity,aspect),rtol=0,atol=2e-14)
            assert np.array_equal(dest[-8:],BOUNDARY)
            ratios=native._signed_areas(dest)/native._areas
            assert np.all((ratios>=.16)&(ratios<=5))


def premult(image):
    a=np.asarray(image,dtype=np.float64)
    a[:,:,:3]*=a[:,:,3:4]/255
    return a


@pytest.mark.parametrize("size",[(512,384),(160,320),(257,199)])
@pytest.mark.parametrize("kind",["gradient","transparent","cartoon","noise"])
def test_raster_fidelity_and_texture_integrity(size,kind):
    w,h=size
    source=Image.linear_gradient("L").resize(size).convert("RGBA")
    if kind=="transparent":
        alpha=Image.new("L",size)
        ImageDraw.Draw(alpha).ellipse((w//9,h//9,w*8//9,h*8//9),fill=160)
        source.putalpha(alpha)
    if kind=="cartoon":
        source=Image.new("RGBA",size,(0,0,0,0));draw=ImageDraw.Draw(source)
        draw.ellipse((w//7,h//8,w*6//7,h*7//8),fill=(238,166,102,255))
        draw.ellipse((w//3,h//3,w*2//5,h*2//5),fill=(30,20,40,255))
        draw.line((w*2//5,h*2//3,w*3//5,h*2//3),fill=(170,20,41,255),width=3)
    if kind=="noise":
        source=Image.fromarray(np.random.default_rng(5).integers(0,256,(h,w,4),dtype=np.uint8))
    original=source.tobytes()
    native=FaceMesh(FaceRig(),backend="native")
    ref=FaceMesh(FaceRig(),backend="python")
    pose=FacePose(mouth_open=.81,smile=.58,turn=.6,tilt=-.3,blink_left=.73,mouth_round=.25)
    a=native.render(source,pose);b=ref.render(source,pose)
    err=np.abs(premult(a)-premult(b))
    # The reference rounds its polygon coordinates and bilinear results differently.
    # Compare premultiplied visible channels, not unobservable RGB under alpha zero.
    assert err.mean()<2.5 and np.percentile(err,95)<4.
    assert source.tobytes()==original and a.mode=="RGBA" and a.size==size
    assert a.tobytes()==native.render(source,pose).tobytes()
    assert native.render(source,FacePose()).tobytes()==original
    assert native.render(source,pose,0).tobytes()==original
    a.putpixel((0,0),(1,2,3,4))
    assert source.tobytes()==original


def test_virtual_features_same_pipeline():
    rig=FaceRig(appearance=FaceAppearance(eyes=True,mouth=True))
    src=Image.new("RGBA",(256,320),(230,170,130,200))
    pose=FacePose(mouth_open=.9,blink_left=.8,gaze_right_x=.7,turn=.3)
    a=FaceMesh(rig,backend="native").render(src,pose)
    b=FaceMesh(rig,backend="python").render(src,pose)
    assert np.abs(premult(a)-premult(b)).mean()<1.25
    assert a.getchannel("A").getextrema()==(200,200)


def test_invalid_native_inputs_rejected_without_memory_access():
    mesh=FaceMesh(FaceRig(),backend="native")
    v,t=mesh._native_vertices,mesh._native_triangles
    p=(0.,)*9;pixels=bytes(4*16*16)
    with pytest.raises(ValueError):_face_native.deform(v[:-1],t,p,1.,1.)
    with pytest.raises(TypeError):_face_native.deform(bytearray(v),t,p,1.,1.)
    with pytest.raises(ValueError):_face_native.deform(v,struct.pack("=iii",0,1,-1),p,1.,1.)
    with pytest.raises(ValueError):_face_native.deform(v,t,(*p[:-1],float("nan")),1.,1.)
    with pytest.raises(ValueError):_face_native.deform(v,t,p,1.,float("inf"))
    with pytest.raises(ValueError):_face_native.warp_rgba(pixels[:-1],v,v,t,16,16)
    with pytest.raises(ValueError):_face_native.warp_rgba(pixels,v,v,t,2**30,2**30)
    folded=mesh.vertices.copy();folded[[0,1]]=folded[[1,0]]
    with pytest.raises(ValueError):_face_native.warp_rgba(pixels,v,folded.tobytes(),t,16,16)
    with pytest.raises(TypeError):_face_native.warp_rgba(bytearray(pixels),v,v,t,16,16)
    # An edge just outside a pixel-center scanline may be admitted by tolerance;
    # its intersection must stay within endpoints, including near-horizontal edges.
    source=mesh.vertices.copy();dest=source.copy()
    source[:3]=[(.2,.2),(.8,.2),(.5,.8)]
    y=(4.5+5e-10)/16
    dest[:3]=[(.2,y),(.8,y+2e-12/16),(.5,.8)]
    tri=struct.pack("=iii",0,1,2)
    assert len(_face_native.warp_rgba(pixels,source.tobytes(),dest.tobytes(),tri,16,16))==len(pixels)


def test_concurrent_raster_uses_independent_outputs():
    from concurrent.futures import ThreadPoolExecutor
    mesh=FaceMesh(FaceRig(),backend="native")
    source=Image.linear_gradient("L").resize((180,220)).convert("RGBA")
    poses=[FacePose(mouth_open=i/15,turn=.5,smile=.6) for i in range(16)]
    serial=[mesh.render(source,p).tobytes() for p in poses]
    with ThreadPoolExecutor(max_workers=4) as pool:
        parallel=list(pool.map(lambda p:mesh.render(source,p).tobytes(),poses))
    assert serial==parallel


def test_fallback_explicit_and_frozen_requires_native(monkeypatch):
    import sys
    import animaface2d.engine.warp as warp
    monkeypatch.setattr(warp,"_face_native",None)
    assert FaceMesh(FaceRig()).backend=="python"
    with pytest.raises(RuntimeError,match=r"C\+\+"):
        FaceMesh(FaceRig(),backend="native")
    monkeypatch.setattr(sys,"frozen",True,raising=False)
    with pytest.raises(RuntimeError,match=r"C\+\+"):
        FaceMesh(FaceRig())
