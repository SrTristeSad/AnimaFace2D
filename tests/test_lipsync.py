import shutil
import os
import subprocess
import wave
import pytest
import numpy as np
from animaface2d.core.viseme import LipTrack,VisemeSegment,phone_viseme
from animaface2d.core.errors import ProjectDataError
from animaface2d.io.lipsync import analyze_wav,read_pcm

def test_viseme_track_mapping_and_pause():
    t=LipTrack(1.,(VisemeSegment(0,.3,"AH","AI"),VisemeSegment(.3,.6,"M","MBP"),VisemeSegment(.6,1.,"SIL","REST")))
    assert t.pose_at(.15).mouth_open>.5
    assert t.pose_at(.45).mouth_open==0
    assert t.pose_at(.8).mouth_open==0
    assert phone_viseme("OW")=="O"
    assert phone_viseme("B")=="MBP"

def test_silent_wav(tmp_path):
    p=tmp_path/"s.wav"
    with wave.open(str(p),"wb") as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(44100);w.writeframes(bytes(44100*4))
    a,d=read_pcm(p)
    assert len(a)==16000 and d==1.
    track=analyze_wav(p)
    assert len(track.segments)==1 and track.segments[0].viseme=="REST"

def test_invalid_audio(tmp_path):
    p=tmp_path/"x.wav";p.write_bytes(b"not audio")
    with pytest.raises(ProjectDataError):read_pcm(p)

def test_actual_phonetic_decoding(tmp_path):
    pytest.importorskip("pocketsphinx")
    p=os.getenv("ANIMAFACE_TEST_EN_WAV")
    if not p:
        ffmpeg=shutil.which("ffmpeg")
        if not ffmpeg:pytest.skip("FFmpeg não instalado")
        p=tmp_path/"speech.wav"
        result=subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-f","lavfi","-i","flite=text='hello my name is Alex':voice=slt","-ar","16000","-ac","1","-y",str(p)],capture_output=True)
        if result.returncode:pytest.skip("FFmpeg sem filtro flite")
    t=analyze_wav(p)
    assert len(t.segments)>=4
    assert len({s.viseme for s in t.segments if s.viseme!="REST"})>=3
    assert t.segments[0].start==0 and t.segments[-1].end==t.duration

def test_manual_viseme_correction(qapp,tmp_path):
    from PIL import Image
    from animaface2d.ui.lipsync_dialog import LipSyncDialog
    from animaface2d.app.controller import ProjectController
    from animaface2d.core.face import FaceRig
    from animaface2d.io.error_log import ErrorLog
    dlg=LipSyncDialog(ProjectController(),FaceRig(),Image.new("RGBA",(100,100),"tan"),ErrorLog(tmp_path))
    track=LipTrack(1.,(VisemeSegment(0.,1.,"AH","AI"),))
    dlg._ready(str(tmp_path/"unused.wav"),track)
    from PySide6.QtCore import Qt
    assert dlg.table.model().setData(dlg.table.model().index(0,3),"MBP",Qt.ItemDataRole.EditRole)
    assert dlg.track.segments[0].viseme=="MBP"
    dlg.reject()

def test_viseme_boundary_is_continuous():
    t=LipTrack(1.,(VisemeSegment(0,.5,"AH","AI"),VisemeSegment(.5,1.,"M","MBP")))
    assert abs(t.pose_at(.5-1e-6).mouth_open-t.pose_at(.5+1e-6).mouth_open)<.001

def test_async_analysis_populates_editor(qapp,tmp_path):
    from PIL import Image
    from PySide6.QtTest import QTest
    from animaface2d.ui.lipsync_dialog import LipSyncDialog
    from animaface2d.app.controller import ProjectController
    from animaface2d.core.face import FaceRig
    from animaface2d.io.error_log import ErrorLog
    p=tmp_path/"silent.wav"
    with wave.open(str(p),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(bytes(32000))
    dlg=LipSyncDialog(ProjectController(),FaceRig(),Image.new("RGBA",(100,100),"tan"),ErrorLog(tmp_path))
    dlg.analyze(str(p))
    assert dlg.worker.wait(5000)
    QTest.qWait(100)
    assert dlg.track is not None and dlg.table.model().rowCount()==1
    assert dlg.load.isEnabled()
    dlg.reject()
