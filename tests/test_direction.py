"""Direção Facial: marcações, alinhamento, composição, persistência e exportação."""
from dataclasses import replace
import os
import numpy as np
import pytest
from animaface2d.core.direction import (PRESETS,DirectionCue,parse_script,cues_from_script,
    direction_pose,script_from_cues)
from animaface2d.core.errors import ProjectError
from animaface2d.core.auto_motion import MotionSettings
from animaface2d.core.face import FacePose
from animaface2d.core.viseme import LipTrack,VisemeSegment
from animaface2d.io.clip_audio import edit_voice,add_voice,mixed_wav
from animaface2d.app.exporter import ExportRenderer,ExportSettings
from test_timeline import setup_track
from test_clips_export import setup_clips,tone

def test_script_parse_and_timed_roundtrip():
    plain,marks=parse_script("[feliz:0.8] Olá! [laughs:0.7@0.4-0.8~0.1]")
    assert plain=="Olá!" and marks[0].index==0 and marks[1].tag=="risada"
    cues,warnings=cues_from_script("[feliz@0.1-0.4] Olá! [risada:0.7@0.4-0.8~0.1]",1)
    assert not warnings and len(cues)==2 and cues[1].fade==.1
    assert cues_from_script(script_from_cues(cues),1)[0]==cues

@pytest.mark.parametrize("s",["[alegria inventada]", "[feliz:2] Olá","[feliz@2-1]","[feliz","[feliz~3]","[feliz@0-2][triste@1-3]"])
def test_invalid_script(s):
    with pytest.raises(ProjectError):cues_from_script(s,3)

def test_alignment_and_estimation():
    rec=[dict(word="ola",start=.2,end=.5),dict(word="adeus",start=1.7,end=1.95)]
    script="[feliz] Olá [raiva] mundo [triste] adeus"
    cues,warnings=cues_from_script(script,2,rec)
    assert [(c.tag,c.start,c.end) for c in cues]==[("feliz",.2,.5),("triste",1.7,1.95)]
    assert len(warnings)==1 and "sem trecho" in warnings[0]
    cues,warnings=cues_from_script(script,2,rec,True)
    assert [c.source for c in cues]==["aligned","estimated","aligned"]
    assert cues[0].end<=cues[1].start<cues[1].end<=cues[2].start
    assert "estimado" in warnings[0]
    cues,warnings=cues_from_script("[feliz] aa [triste] bb",2)
    assert not cues and len(warnings)==2
    cues,warnings=cues_from_script("[feliz] aa [triste] bb",2,estimate=True)
    assert [(c.start,c.end) for c in cues]==[(0,1),(1,2)]
    cues,warnings=cues_from_script("[feliz] Olá mundo",2,rec)
    assert cues[0].end==.5 and "parte" in warnings[0]

@pytest.mark.parametrize("tag",list(PRESETS))
def test_presets_protect_lips(tmp_path,tag):
    _,t,_=setup_track(tmp_path)
    for mode in ("talk","listen","lip"):
        t=replace(t,motion=MotionSettings(mode=mode))
        directed=replace(t,direction=(DirectionCue(0,1,tag,1,.1),))
        for time in np.linspace(0,1,41):
            a,b=t.pose_at(time),directed.pose_at(time)
            assert (a.mouth_open,a.mouth_round,a.mouth_wide)==(b.mouth_open,b.mouth_round,b.mouth_wide)
        assert directed.lip==t.lip and directed.audio_sha256==t.audio_sha256
    if tag!="neutro":assert direction_pose(directed.direction,.35)!=FacePose()
    assert direction_pose(directed.direction,0)==FacePose()
    assert direction_pose(directed.direction,1)==FacePose()

def test_rest_reaction_and_strength(tmp_path):
    _,t,_=setup_track(tmp_path)
    t=replace(t,lip=LipTrack(1,(VisemeSegment(0,1,"SIL","REST"),)),expressions=())
    c=DirectionCue(0,1,"risada",1,0)
    directed=replace(t,direction=(c,))
    assert directed.pose_at(.5).mouth_open>0
    assert replace(t,direction=(replace(c,strength=0),)).pose_at(.5)==t.pose_at(.5)
    assert replace(t,direction=(replace(c,strength=.5),)).pose_at(.5).mouth_open<directed.pose_at(.5).mouth_open

def test_roundtrip_undo_and_export_frame(tmp_path):
    c,t,raw=setup_clips(tmp_path)
    from animaface2d.core.appearance import FaceAppearance
    from animaface2d.core.face import FaceRig
    c.set_face_rig(t.layer_id,FaceRig(appearance=FaceAppearance(eyes=True,mouth=True)))
    settings=ExportSettings(128,128,12,True)
    a=ExportRenderer(c,t.layer_id,settings).frame(.4)
    directed=replace(t,direction=(DirectionCue(0,.9,"raiva",1,0),))
    c.set_timeline(directed,raw)
    b=ExportRenderer(c,t.layer_id,settings).frame(.4)
    assert not np.array_equal(np.asarray(a),np.asarray(b))
    assert mixed_wav(directed,raw)==mixed_wav(t,raw)
    assert c.undo() and c.project.timeline==t
    assert c.redo() and c.project.timeline==directed
    p=tmp_path/"direction.af2d";c.save_as(p);c.open(p)
    assert c.project.timeline==directed and c.project.audio_wav==raw
    import json,zipfile
    with zipfile.ZipFile(p) as z:assert json.loads(z.read("manifest.json"))["format_version"]==8
    assert directed.needs_v8 and not t.needs_v8
    with pytest.raises(ProjectError):replace(t,direction=(DirectionCue(0,.6,"feliz"),DirectionCue(.5,.9,"raiva")))

def test_clip_operations_preserve_cues(tmp_path):
    _,t,raw=setup_clips(tmp_path)
    t=replace(t,direction=(DirectionCue(1.02,1.15,"suspiro"),DirectionCue(1.3,1.7,"feliz")))
    moved,bank=edit_voice(t,raw,1,"move",position=2)
    assert moved.direction[0]==t.direction[0]
    assert moved.direction[1].start==pytest.approx(2.05)
    split,bank=edit_voice(moved,bank,1,"split",position=2.25)
    assert len(split.direction)==2
    assert split.direction[1].start==pytest.approx(moved.direction[1].start)
    assert split.direction[1].end==pytest.approx(moved.direction[1].end)
    duplicated,bank=edit_voice(split,bank,2,"duplicate",position=3)
    assert duplicated.direction[-1].start==pytest.approx(3)
    trimmed,bank=edit_voice(duplicated,bank,3,"trim",trim_start=.1)
    assert trimmed.direction[-1].start==pytest.approx(3.1)
    removed,bank=edit_voice(trimmed,bank,3,"remove")
    assert len(removed.direction)==2
    lip=LipTrack(.5,(VisemeSegment(0,.5,"o","O"),))
    added,bank=add_voice(removed,bank,lip,tone(220),"Nova",start=4,new_direction=(DirectionCue(.1,.4,"medo"),))
    assert added.direction[-1].start==pytest.approx(4.1)

def test_dialogs_and_track(qapp,tmp_path):
    from animaface2d.ui.direction_dialog import DirectionDialog,DirectionScriptDialog
    from animaface2d.ui.timeline_dock import Tracks
    _,t,_=setup_track(tmp_path)
    dlg=DirectionDialog(t,.1,.5)
    dlg.tag.setCurrentIndex(dlg.tag.findData("raiva"));dlg.save()
    assert dlg.result() and dlg.cues[0].tag=="raiva"
    t=replace(t,direction=dlg.cues)
    edit=DirectionDialog(t,.2,index=0);edit.delete()
    assert edit.result() and not edit.cues
    script=DirectionScriptDialog(t);script.editor.setPlainText("[surpresa@0.2-0.7] Oi");script.save()
    assert script.result() and script.cues[0].tag=="surpresa"
    tracks=Tracks();tracks.timeline=replace(t,direction=script.cues);tracks.resize(600,184)
    assert not tracks.grab().isNull()
    from PySide6.QtCore import QPoint,Qt
    from PySide6.QtTest import QTest
    ranges=[];tracks.direction_range.connect(lambda a,b:ranges.append((a,b)))
    QTest.mousePress(tracks,Qt.MouseButton.LeftButton,pos=QPoint(115,170))
    QTest.mouseRelease(tracks,Qt.MouseButton.LeftButton,pos=QPoint(155,170))
    assert ranges==[(.15,.55)]

def test_real_pt_direction(qapp):
    from animaface2d.ui.lipsync_dialog import AnalysisThread
    model=os.getenv("ANIMAFACE_TEST_PT_MODEL");wav=os.getenv("ANIMAFACE_TEST_PT_WAV")
    if not model or not wav:pytest.skip("Modelo e áudio PT-BR opcionais.")
    script="[feliz] Olá, bom dia. [triste] Meu nome é Alex. [surpresa] Eu gosto de animação e desenho."
    thread=AnalysisThread(wav,language="pt-br",model=model,transcript=script)
    results=[];errors=[];thread.result.connect(results.append);thread.failed.connect(errors.append);thread.run()
    assert not errors and results
    track,profile,has_lips,cues,warnings,marks=results[0]
    assert has_lips and marks and [c.tag for c in cues]==["feliz","triste","surpresa"]
    assert all(c.source=="aligned" for c in cues)
    assert cues[0].start<cues[1].start<cues[2].start
    assert any(s.viseme=="MBP" for s in track.segments)

def test_direction_mp4_audio_sync(tmp_path):
    import shutil,subprocess,json
    from animaface2d.app.exporter import export_mp4
    from animaface2d.core.appearance import FaceAppearance
    from animaface2d.core.face import FaceRig
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:pytest.skip("FFmpeg/ffprobe local não instalado.")
    c,t,raw=setup_clips(tmp_path)
    c.set_face_rig(t.layer_id,FaceRig(appearance=FaceAppearance(eyes=True,mouth=True)))
    t=replace(t,direction=(DirectionCue(.1,.8,"raiva"),DirectionCue(1.25,1.7,"surpresa")))
    c.set_timeline(t,raw);renderer=ExportRenderer(c,t.layer_id,ExportSettings(64,64,12,False))
    p=tmp_path/"directed.mp4";assert export_mp4(renderer,p,ffmpeg=ffmpeg)==21
    info=json.loads(subprocess.check_output([ffprobe,"-v","error","-count_frames","-show_streams","-of","json",str(p)]))
    v=next(x for x in info["streams"] if x["codec_type"]=="video")
    a=next(x for x in info["streams"] if x["codec_type"]=="audio")
    assert int(v["nb_read_frames"])==21 and abs(float(v["duration"])-float(a["duration"]))<1/12
    assert renderer.wav()==mixed_wav(t,raw)
