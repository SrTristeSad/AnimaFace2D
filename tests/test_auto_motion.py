import json
import math
import os
import zipfile
from dataclasses import replace
import numpy as np
import pytest
from animaface2d.core.auto_motion import MotionSettings,VoiceProfile,automatic_pose
from animaface2d.core.expression_library import EXPRESSIONS,MOVEMENTS,expression_pose,movement_keys
from animaface2d.core.face import FacePose,FaceRig
from animaface2d.core.timeline import PoseKey,Timeline
from animaface2d.core.errors import ProjectDataError
from animaface2d.io.voice_profile import voice_profile
from animaface2d.io.portuguese import split_ipa,acoustic_boundaries,word_segments
from animaface2d.io.project_file import load_project_bundle,ProjectFileError
from test_timeline import setup_track

def voice():
    t=np.arange(16000)/16000
    samples=(np.sin(2*np.pi*180*t)*.3*((t>.2)&(t<.7))).astype(np.float32)
    return voice_profile(samples,1.)

def test_envelope_and_silence():
    p=voice()
    assert len(p.levels)==21 and p.at(.45)>.8 and p.at(0)==p.at(1)==0
    assert max(voice_profile(np.zeros(16000),1.).levels)==0
    assert max(voice_profile(np.ones(16000)*.2,1.).levels)==0

def test_modes_react_differently(tmp_path):
    _,t,_=setup_track(tmp_path)
    talk=replace(t,voice=voice(),motion=MotionSettings(mode="talk"))
    listen=replace(talk,motion=replace(talk.motion,mode="listen"))
    # manual expression channel does not animate the jaw in this fixture.
    pure=replace(talk,motion=replace(talk.motion,mode="lip"))
    assert talk.pose_at(.3).mouth_open>0 and listen.pose_at(.3).mouth_open==0
    assert talk.pose_at(.3)!=pure.pose_at(.3)
    assert pure.pose_at(.3).tilt==pure.pose_at(.3).brows==0
    assert listen.pose_at(.5).brows>0
    assert pure.pose_at(.3)==t.pose_at(.3)
    assert automatic_pose(voice(),MotionSettings(mode="talk",strength=0),.4)==FacePose()

def test_mbp_keeps_closed_with_expression(tmp_path):
    _,t,_=setup_track(tmp_path)
    exp=(PoseKey(0,FacePose(mouth_open=.9)),)
    t=replace(t,expressions=exp,voice=voice(),motion=MotionSettings(mode="talk"))
    assert t.pose_at(.8).mouth_open==0
    assert t.pose_at(.2).mouth_open>0
    assert t.pose_at(.8).smile==0

def test_settings_threshold_and_blink():
    profile=VoiceProfile(tuple([.45]*100))
    s=MotionSettings(mode="talk",threshold=.9,blink=False)
    assert automatic_pose(profile,s,2.4)==FacePose()
    assert automatic_pose(profile,replace(s,blink=True),2.4).blink_left==pytest.approx(1)
    assert automatic_pose(profile,replace(s,mode="lip"),2.4)==FacePose()
    assert automatic_pose(profile,MotionSettings(mode="talk",head=0,eyes=0,brows=0,blink=False),.3)==FacePose()

@pytest.mark.parametrize("name",list(EXPRESSIONS))
def test_expression_presets(name):
    p=expression_pose(name)
    assert p==EXPRESSIONS[name]
    assert expression_pose(name,0)==FacePose()
    assert expression_pose(name,.5)==FacePose().blend(p,.5)
    if name!="Neutra":assert p!=FacePose()

@pytest.mark.parametrize("name",list(MOVEMENTS))
def test_motion_presets(name):
    keys=movement_keys(name,.1,.8,1.,1.)
    assert keys[0].time==.1 and keys[-1].time==pytest.approx(.9)
    assert keys[0].pose==keys[-1].pose==FacePose()
    assert any(k.pose!=FacePose() for k in keys)
    assert all(a.time<b.time for a,b in zip(keys,keys[1:]))

def test_combined_expression():
    combined=expression_pose("Felicidade",1,"Surpresa",1)
    assert combined.smile>0 and combined.mouth_open>0 and combined.brows==1

def test_v6_roundtrip_undo_and_legacy(tmp_path):
    c,t,raw=setup_track(tmp_path)
    c.set_timeline(t,raw);old=tmp_path/"old.af2d";c.save_as(old)
    with zipfile.ZipFile(old) as z:assert json.loads(z.read("manifest.json"))["format_version"]==5
    enabled=replace(t,voice=voice(),motion=MotionSettings(mode="talk",head=.3))
    c.set_timeline(enabled,raw);path=tmp_path/"new.af2d";c.save_as(path)
    with zipfile.ZipFile(path) as z:assert json.loads(z.read("manifest.json"))["format_version"]==6
    assert c.undo() and c.project.timeline==t
    assert c.redo() and c.project.timeline==enabled
    c.open(path);assert c.project.timeline==enabled
    for sec in (.0,.21,.41,.85,1.):assert c.project.timeline.pose_at(sec)==enabled.pose_at(sec)
    c.open(old);assert c.project.timeline==t

def test_invalid_settings(tmp_path):
    _,t,_=setup_track(tmp_path)
    for setting in ({"mode":"unknown"},{"strength":float("nan")},{"threshold":2},{"blink":1}):
        with pytest.raises(ProjectDataError):MotionSettings(**setting)
    with pytest.raises(ProjectDataError):VoiceProfile((float("inf"),))
    with pytest.raises(ProjectDataError):replace(t,voice=VoiceProfile((.4,)))
    with pytest.raises(ProjectDataError):replace(t,has_lips=False)
    with pytest.raises(ProjectDataError):movement_keys("Piscar",.5,1,1,1)

def test_acoustic_boundary_moves_but_is_bounded():
    a=np.zeros(16000,dtype=np.float32);a[8200:]=np.sin(2*np.pi*220*np.arange(7800)/16000)
    nominal=acoustic_boundaries(None,0,1,[1,1])
    refined=acoustic_boundaries(a,0,1,[1,1])
    assert refined[0]==0 and refined[-1]==1 and abs(refined[1]-nominal[1])<=.035
    assert refined[1]!=nominal[1]
    assert split_ipa("t͡ʃ")==["tʃ"]
    assert split_ipa("ɐ̃w̃")==["ɐ̃","w̃"]
    assert split_ipa("eʊ")==["e","ʊ"]
    track=word_segments([{"word":"[unk]","start":.1,"end":.4}],[[]],1,a)
    assert track.segments[1].phone=="UNK" and track.segments[1].viseme=="REST"

def test_listen_without_recognizer_and_ui(qapp,tmp_path):
    from PIL import Image
    from PySide6.QtTest import QTest
    from animaface2d.ui.lipsync_dialog import LipSyncDialog
    from animaface2d.io.error_log import ErrorLog
    from animaface2d.ui.main_window import MainWindow
    from animaface2d.ui.recorder import write_pcm
    c,t,raw=setup_track(tmp_path)
    path=tmp_path/"sample.wav";write_pcm(path,(np.sin(np.arange(16000)*.2)*5000).astype("<i2").tobytes(),16000,1)
    dlg=LipSyncDialog(c,FaceRig(),Image.new("RGBA",(100,100),"tan"),ErrorLog(tmp_path))
    dlg.mode.setCurrentIndex(dlg.mode.findData("listen"))
    dlg.analyze(str(path));assert dlg.worker.wait(5000);QTest.qWait(80)
    assert dlg.track and not dlg.has_lips and dlg.profile.levels and dlg.apply.isEnabled()
    dlg.mode.setCurrentIndex(dlg.mode.findData("talk"));assert not dlg.apply.isEnabled()
    dlg.reject()
    c.set_timeline(t,raw);w=MainWindow(c,error_log=ErrorLog(tmp_path));panel=w._timeline
    panel.mode.setCurrentIndex(panel.mode.findData("talk"))
    assert c.project.timeline.motion.mode=="talk" and c.project.timeline.voice.levels
    panel.insert_movement("Piscar",0,.5,.8)
    assert c.project.timeline.movements[1].pose.blink_left>0
    panel.mode.setCurrentIndex(panel.mode.findData("listen"))
    assert c.project.timeline.pose_at(.2).mouth_open==0
    panel.shutdown();w.deleteLater()

def test_pt_guided_real_sample():
    from animaface2d.io.lipsync import read_pcm,analyze_wav
    from animaface2d.io.portuguese import recognize_words
    model=os.getenv("ANIMAFACE_TEST_PT_MODEL");audio=os.getenv("ANIMAFACE_TEST_PT_WAV");transcript=os.getenv("ANIMAFACE_TEST_PT_TRANSCRIPT")
    if not all((model,audio,transcript)):pytest.skip("Modelo, áudio e roteiro opcionais.")
    samples,duration=read_pcm(audio)
    plain=recognize_words(samples,model)
    guided=recognize_words(samples,model,transcript)
    assert len([w for w in guided if w["word"]!="[unk]"])>len(plain)
    track=analyze_wav(audio,"pt-br",model,transcript)
    assert len(track.segments)>10 and track.segments[-1].end==duration

def test_expression_preview_without_audio(qapp,tmp_path):
    from animaface2d.ui.face_editor import FaceEditorDialog
    from animaface2d.io.error_log import ErrorLog
    c,t,raw=setup_track(tmp_path)
    dlg=FaceEditorDialog(c,c.project.layers[0],ErrorLog(tmp_path))
    dlg.expression_presets.setCurrentText("Surpresa");dlg._apply_expression()
    assert dlg.sliders["mouth_open"].value()==65 and dlg.sliders["brows"].value()==95
    dlg.expression_presets.setCurrentText("Neutra");dlg._apply_expression()
    assert dlg.sliders["mouth_open"].value()==0 and c.project.timeline is None
    dlg.reject()

def test_render_library_and_automatic_pose(tmp_path):
    from PIL import Image
    c,t,raw=setup_track(tmp_path)
    source=Image.new("RGBA",(128,128),"tan")
    rig=FaceRig()
    for pose in [*EXPRESSIONS.values(),automatic_pose(voice(),MotionSettings(mode="talk"),.4),automatic_pose(voice(),MotionSettings(mode="listen"),.4)]:
        rendered=c.preview_face(source,rig,pose)
        assert rendered.size==source.size and rendered.mode=="RGBA"
