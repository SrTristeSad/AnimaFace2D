import hashlib
import json
import shutil
import subprocess
import wave
from dataclasses import replace
from io import BytesIO
import numpy as np
import pytest
from PIL import Image
from animaface2d.core.clips import RATE,MotionClip,VoiceClip
from animaface2d.core.errors import ProjectError
from animaface2d.core.face import FacePose
from animaface2d.core.timeline import PoseKey
from animaface2d.core.viseme import LipTrack,VisemeSegment
from animaface2d.io.clip_audio import add_voice,edit_voice,canonical_pcm,mixed_wav,wav_bytes
from animaface2d.app.exporter import ExportRenderer,ExportSettings,ExportError,ExportCancelled,export_png,export_sequence,export_mp4
from test_timeline import setup_track

def tone(freq,duration=.5):
    a=(np.sin(2*np.pi*freq*np.arange(round(duration*RATE))/RATE)*12000).astype("<i2")
    return wav_bytes(np.repeat(a[:,None],2,axis=1).tobytes())

def pcm(raw):
    with wave.open(BytesIO(raw),"rb") as f:return np.frombuffer(f.readframes(f.getnframes()),"<i2").reshape(-1,2)

def setup_clips(tmp_path):
    c,t,_=setup_track(tmp_path)
    raw=tone(440,1.)
    t=replace(t,audio_sha256=hashlib.sha256(raw).hexdigest())
    second=LipTrack(.5,(VisemeSegment(0,.5,"o","O"),))
    t,raw=add_voice(t,raw,second,tone(880),"Segunda",start=1.25)
    c.set_timeline(t,raw)
    return c,t,raw

def test_append_bank_gap_and_viseme(tmp_path):
    c,t,raw=setup_clips(tmp_path)
    assert len(t.clips)==2 and t.lip.duration==1.75
    assert t.lip.viseme_at(.25)=="AI" and t.lip.viseme_at(1.1)=="REST" and t.lip.viseme_at(1.5)=="O"
    samples=pcm(mixed_wav(t,raw))
    assert len(samples)==round(1.75*RATE) and not samples[RATE:int(1.25*RATE)].any()
    assert np.array_equal(samples[:RATE],pcm(tone(440,1)))
    assert np.array_equal(samples[int(1.25*RATE):],pcm(tone(880)))
    assert t.expressions[-1].time==1.
    p=tmp_path/"clips.af2d";c.save_as(p);c.open(p)
    assert c.project.timeline==t and c.project.audio_wav==raw

def test_move_split_trim_duplicate_remove_and_undo(tmp_path):
    c,t,raw=setup_clips(tmp_path)
    t2,bank=edit_voice(t,raw,1,"move",position=2)
    assert t2.lip.viseme_at(2.25)=="O" and t2.lip.viseme_at(1.5)=="REST"
    t3,bank=edit_voice(t2,bank,1,"split",position=2.25)
    assert len(t3.clips)==3 and t3.clips[1].end==t3.clips[2].start
    assert mixed_wav(t2,raw)==mixed_wav(t3,bank)
    t4,bank=edit_voice(t3,bank,2,"trim",trim_start=.05,trim_end=.2)
    assert t4.clips[2].frames==7200
    t5,bank=edit_voice(t4,bank,2,"duplicate",position=3)
    assert t5.clips[-1].source==t4.clips[-1].source
    assert t5.lip.viseme_at(3.05)=="O"
    t6,bank=edit_voice(t5,bank,3,"remove")
    assert len(t6.clips)==3 and bank==raw
    c.set_timeline(t6,bank);assert c.undo() and c.project.timeline==t
    assert c.redo() and c.project.timeline==t6

def test_overlap_and_invalid_source_rejected(tmp_path):
    c,t,raw=setup_clips(tmp_path)
    with pytest.raises(ProjectError,match="sobrepor"):edit_voice(t,raw,1,"move",position=.5)
    with pytest.raises(ProjectError):edit_voice(t,raw,1,"split",position=.5)
    with pytest.raises(ProjectError):c.set_timeline(replace(t,clips=(replace(t.clips[0],source=2*RATE),t.clips[1])),raw)

def test_independent_motion_clip(tmp_path):
    c,t,raw=setup_clips(tmp_path)
    new=replace(t,motion_clips=(MotionClip("Piscar",.1,.5),MotionClip("Negar com a cabeça",.1,.7)))
    assert new.pose_at(.325).blink_left>.9 and new.pose_at(.275).turn<0
    c.set_timeline(new,raw);path=tmp_path/"motion.af2d";c.save_as(path);c.open(path)
    assert c.project.timeline.motion_clips==new.motion_clips
    c.set_timeline(replace(new,motion_clips=()),raw)
    assert c.project.timeline.pose_at(.325).blink_left==t.pose_at(.325).blink_left

def test_png_alpha_and_sequence(tmp_path):
    c,t,raw=setup_clips(tmp_path)
    renderer=ExportRenderer(c,t.layer_id,ExportSettings(64,96,8,True))
    png=tmp_path/"frame.png"
    export_png(renderer,png,.2)
    with Image.open(png) as im:
        assert im.size==(64,96) and im.mode=="RGBA"
        assert im.getpixel((0,0))[3]==0 and im.getpixel((32,48))[3]>0
    directory=tmp_path/"sequence"
    assert export_sequence(renderer,directory)==14
    assert len(list(directory.glob("*.png")))==14
    with Image.open(directory/"frame_000001.png") as first:assert first.size==(64,96)
    with pytest.raises(ExportError):export_sequence(renderer,directory)
    cancelled=tmp_path/"cancelled"
    with pytest.raises(ExportCancelled):export_sequence(renderer,cancelled,lambda i,n:i<2)
    assert not cancelled.exists()

def test_mp4_real_ffprobe_and_audio_gap(tmp_path):
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:pytest.skip("Ferramentas locais FFmpeg/ffprobe não instaladas.")
    c,t,raw=setup_clips(tmp_path)
    renderer=ExportRenderer(c,t.layer_id,ExportSettings(64,64,12,False))
    video=tmp_path/"out.mp4";assert export_mp4(renderer,video,ffmpeg=ffmpeg)==21
    info=json.loads(subprocess.check_output([ffprobe,"-v","error","-count_frames","-show_streams","-of","json",str(video)]))
    v=next(x for x in info["streams"] if x["codec_type"]=="video")
    a=next(x for x in info["streams"] if x["codec_type"]=="audio")
    assert v["codec_name"]=="h264" and a["codec_name"]=="aac"
    assert int(v["nb_read_frames"])==21 and v["width"]==v["height"]==64
    assert abs(float(v["duration"])-float(a["duration"]))<1/12
    decoded=subprocess.check_output([ffmpeg,"-v","error","-i",str(video),"-map","0:a:0","-f","s16le","-ac","1","-ar","48000","-"])
    values=np.frombuffer(decoded,"<i2").astype(float)
    rms=lambda x,y:np.sqrt(np.mean(values[int(x*RATE):int(y*RATE)]**2))
    assert rms(.1,.9)>5000 and rms(1.06,1.19)<500 and rms(1.3,1.65)>5000
    cancelled=tmp_path/"cancel.mp4"
    with pytest.raises(ExportCancelled):export_mp4(renderer,cancelled,lambda i,n:i<2,ffmpeg)
    assert not cancelled.exists()

def test_no_audio_export_rejects_video(tmp_path):
    c,t,raw=setup_clips(tmp_path);c.set_timeline(None,None)
    renderer=ExportRenderer(c,t.layer_id,ExportSettings(64,64,12,False))
    with pytest.raises(ExportError):export_mp4(renderer,tmp_path/"bad.mp4")
    assert export_png(renderer,tmp_path/"still.png")==1

def test_fractional_video_boundary_and_atomic_cancel(tmp_path):
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:pytest.skip("FFmpeg local não disponível.")
    c,t,raw=setup_clips(tmp_path)
    t,raw=edit_voice(t,raw,1,"trim",trim_end=.47)
    c.set_timeline(t,raw)
    renderer=ExportRenderer(c,t.layer_id,ExportSettings(64,64,13,False))
    target=tmp_path/"fraction.mp4"
    n=export_mp4(renderer,target,ffmpeg=ffmpeg)
    assert n==23
    streams=json.loads(subprocess.check_output([ffprobe,"-v","error","-show_streams","-of","json",str(target)]))["streams"]
    assert abs(float(streams[0]["duration"])-n/13)<.001
    assert abs(float(streams[1]["duration"])-n/13)<.025
    old=target.read_bytes()
    with pytest.raises(ExportCancelled):export_mp4(renderer,target,lambda i,n:i<1,ffmpeg)
    assert target.read_bytes()==old
    assert not list(tmp_path.glob(".af2d-export-*"))

def test_clip_panel_and_export_configuration(qapp,tmp_path):
    from animaface2d.ui.main_window import MainWindow
    from animaface2d.ui.export_dialog import ExportDialog
    from animaface2d.io.error_log import ErrorLog
    c,t,raw=setup_clips(tmp_path)
    w=MainWindow(c,error_log=ErrorLog(tmp_path))
    assert w._timeline.current==t
    assert w._timeline.voice_clips_button.isEnabled()
    with wave.open(str(__import__("pathlib").Path(w._timeline._temp.name)/"voice.wav"),"rb") as f:
        assert f.getnframes()==int(t.lip.duration*RATE)
    dlg=ExportDialog(w);dlg.width.setValue(63);dlg.height.setValue(65);dlg.kind.setCurrentIndex(2)
    assert dlg.width.value()==64 and dlg.height.value()==66 and not dlg.transparent.isChecked()
    dlg.reject();w._timeline.shutdown();w.deleteLater()

def test_render_uses_animating_mesh_not_static_image(tmp_path):
    from PIL import ImageDraw
    from animaface2d.app.controller import ProjectController
    from animaface2d.core.face import FaceRig
    from animaface2d.core.timeline import Timeline
    art=Image.new("RGBA",(160,160),(228,180,150,255))
    d=ImageDraw.Draw(art);d.rectangle((0,0,159,159),outline="black",width=4)
    d.ellipse((35,50,65,70),fill="white",outline="black");d.ellipse((95,50,125,70),fill="white",outline="black")
    d.line((55,112,105,112),fill="black",width=5);d.line((80,75,85,95),fill="brown",width=3)
    path=tmp_path/"art.png";art.save(path)
    c=ProjectController();layer=c.import_image(path);c.set_face_rig(layer.id,FaceRig())
    raw=tone(440,1);lip=LipTrack(1.,(VisemeSegment(0,.5,"a","AI"),VisemeSegment(.5,1.,"m","MBP")))
    c.set_timeline(Timeline(layer.id,lip,hashlib.sha256(raw).hexdigest()),raw)
    r=ExportRenderer(c,layer.id,ExportSettings(160,160,10))
    assert r.frame(.25).tobytes()!=r.frame(.75).tobytes()
