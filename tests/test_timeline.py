import hashlib
import io
import os
import wave
import zipfile
from dataclasses import replace
import pytest
from PIL import Image
from animaface2d.app.controller import ProjectController
from animaface2d.core.face import FaceRig,FacePose
from animaface2d.core.timeline import Timeline,PoseKey
from animaface2d.core.viseme import LipTrack,VisemeSegment
from animaface2d.core.errors import ProjectError
from animaface2d.io.project_file import load_project_bundle,ProjectFileError
from animaface2d.io.portuguese import word_segments,ipa_viseme
from animaface2d.ui.recorder import write_pcm

def setup_track(tmp_path):
    p=tmp_path/"face.png";Image.new("RGBA",(128,128),"tan").save(p)
    ctrl=ProjectController();layer=ctrl.import_image(p);ctrl.set_face_rig(layer.id,FaceRig())
    wav=tmp_path/"voice.wav";write_pcm(wav,b"\0\0"*16000,16000,1)
    raw=wav.read_bytes()
    lip=LipTrack(1.,(VisemeSegment(0,.5,"a","AI"),VisemeSegment(.5,1.,"m","MBP")))
    t=Timeline(layer.id,lip,hashlib.sha256(raw).hexdigest(),expressions=(PoseKey(0,FacePose()),PoseKey(1,FacePose(smile=1))))
    return ctrl,t,raw

def test_timeline_roundtrip_and_undo(tmp_path):
    c,t,raw=setup_track(tmp_path)
    c.set_timeline(t,raw);assert c.is_dirty
    path=tmp_path/"p.af2d";c.save_as(path)
    assert not c.is_dirty
    c.set_timeline(replace(t,fps=24),raw);assert c.is_dirty
    assert c.undo() and c.project.timeline==t and not c.is_dirty
    assert c.redo() and c.project.timeline.fps==24
    c.open(path);assert c.project.timeline==t and c.project.audio_wav==raw
    with zipfile.ZipFile(path) as z:assert "audio/voice.wav" in z.namelist()
    assert t.pose_at(.5).smile==pytest.approx(.5)
    assert t.pose_at(.2).mouth_open>0
    with pytest.raises(ProjectError):c.remove_layer(t.layer_id)
    with pytest.raises(ProjectError):c.set_face_rig(t.layer_id,None)
    c.set_timeline(None,None);assert c.undo() and c.project.timeline==t

def test_audio_integrity(tmp_path):
    c,t,raw=setup_track(tmp_path)
    with pytest.raises(ProjectFileError):c.set_timeline(t,raw[:-1])
    c.set_timeline(t,raw);p=tmp_path/"p.af2d";c.save_as(p)
    q=tmp_path/"bad.af2d"
    with zipfile.ZipFile(p) as old,zipfile.ZipFile(q,"w") as new:
        for name in old.namelist():new.writestr(name,b"bad" if name=="audio/voice.wav" else old.read(name))
    with pytest.raises(ProjectFileError):load_project_bundle(q)

def test_ipa_and_silences():
    t=word_segments([{"start":.2,"end":.6,"word":"mão"}],[["m","ɐ̃","w̃"]],1)
    assert [s.viseme for s in t.segments]==["REST","MBP","AI","U","REST"]
    assert t.segments[-1].end==1
    assert ipa_viseme("tʃ")=="CH" and ipa_viseme("eʊ")=="EE"

def test_recorder_wav_writer(tmp_path):
    p=tmp_path/"a.wav";write_pcm(p,b"\x01\x00"*1001,16000,1)
    with wave.open(str(p),"rb") as f:assert f.getnframes()==1001 and f.getframerate()==16000
    with pytest.raises(ProjectError):write_pcm(p,b"",16000,1)

def test_dock_edit_and_preview(qapp,tmp_path):
    from animaface2d.ui.main_window import MainWindow
    from animaface2d.io.error_log import ErrorLog
    c,t,raw=setup_track(tmp_path);c.set_timeline(t,raw)
    w=MainWindow(c,error_log=ErrorLog(tmp_path));panel=w._timeline
    panel.seek(.5);panel.put(FacePose(smile=.3));assert len(c.project.timeline.expressions)==3
    panel.copy_key();panel.seek(.7);panel.paste_key();assert len(c.project.timeline.expressions)==4
    panel.remove_key();assert len(c.project.timeline.expressions)==3
    assert panel.tracks.waveform
    panel.shutdown();w.deleteLater()

def test_pt_real_model_when_available():
    from animaface2d.io.lipsync import analyze_wav
    model=os.getenv("ANIMAFACE_TEST_PT_MODEL");audio=os.getenv("ANIMAFACE_TEST_PT_WAV")
    if not model or not audio:pytest.skip("Modelo e WAV PT-BR opcionais não instalados.")
    t=analyze_wav(audio,"pt-br",model)
    assert len(t.segments)>2 and any(s.viseme!="REST" for s in t.segments)

def test_microphone_absent_is_explicit(qapp,tmp_path,monkeypatch):
    from PySide6.QtMultimedia import QAudioDevice
    from animaface2d.ui.recorder import MicrophoneRecorder,QMediaDevices
    monkeypatch.setattr(QMediaDevices,"defaultAudioInput",lambda:QAudioDevice())
    recorder=MicrophoneRecorder()
    with pytest.raises(ProjectError,match="Nenhum microfone"):
        recorder.start(tmp_path/"capture.wav")
    assert not recorder.active
