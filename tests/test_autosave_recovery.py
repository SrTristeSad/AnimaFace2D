from dataclasses import replace
import os
import subprocess
import sys
import time

import pytest

from animaface2d.app.controller import ProjectController
from animaface2d.core.direction import DirectionCue
from animaface2d.core.errors import ProjectError
from animaface2d.io.project_file import load_project_bundle
from animaface2d.ui.main_window import MainWindow
from animaface2d.ui.recovery import RecoveryDialog,INTERVAL_MS
from support import FakeServices
from test_clips_export import setup_clips


def window(ctrl=None):
    return MainWindow(ctrl or ProjectController(),FakeServices(save_choice="discard"))


def flush(w):
    w._recovery.request(force=True);w._recovery.poll(wait=True)


def test_snapshot_is_independent(tmp_path):
    c,t,raw=setup_clips(tmp_path);snap=c.snapshot()
    c.rename("Modificado")
    c.set_timeline(replace(t,direction=(DirectionCue(.1,.6,"feliz"),)),raw)
    assert snap.project.name!="Modificado" and snap.project.timeline==t
    assert snap.project.audio_wav is raw


def test_autosave_no_original_write_and_clear_on_save(qapp,tmp_path):
    c,t,raw=setup_clips(tmp_path);original=tmp_path/"original.af2d";c.save_as(original)
    prior=original.read_bytes();c.rename("Mudança")
    w=window(c);session=w._recovery
    assert session.timer.interval()==INTERVAL_MS
    flush(w)
    assert session.path.is_file() and original.read_bytes()==prior and c.is_dirty and c.path==original
    assert load_project_bundle(session.path).project.name=="Mudança"
    first=session.path.stat().st_mtime_ns;session.request()
    assert session.future is None and session.path.stat().st_mtime_ns==first
    assert w.save_project() and not session.path.exists() and not c.is_dirty
    assert load_project_bundle(original).project.name=="Mudança"
    w.close()


def test_automatic_timer_and_discard(qapp,tmp_path):
    from PySide6.QtTest import QTest
    w=window();w._controller.rename("Sem arquivo")
    w._recovery.timer.setInterval(20)
    deadline=time.monotonic()+3
    while time.monotonic()<deadline and not w._recovery.path.exists():QTest.qWait(15)
    w._recovery.poll(wait=True)
    assert w._recovery.path.exists() and w._controller.path is None
    w.new_project();assert not w._recovery.path.exists() and not w._controller.is_dirty
    w.close()


def test_active_session_not_recovered_and_cancel_close(qapp,tmp_path):
    a=window();a._controller.rename("A");flush(a)
    b=window();assert a._recovery.path not in b._recovery.candidates()
    a._services.save_choice="cancel";assert not a.close() and a._recovery.path.exists()
    a._services.save_choice="discard";assert a.close() and not a._recovery.path.exists()
    b.close()


def test_failed_save_and_failed_open_keep_checkpoint(qapp,tmp_path):
    w=window();w._controller.rename("Importante");flush(w)
    w._services.save_path=str(tmp_path/"missing"/"p.af2d")
    assert not w.save_project_as() and w._recovery.path.exists()
    w._services.open_path=str(tmp_path/"bad.af2d");w.open_project()
    assert w._recovery.path.exists() and w._controller.display_name=="Importante"
    w.close()


def test_failed_checkpoint_keeps_previous(qapp,tmp_path,monkeypatch):
    from animaface2d.io import project_file
    w=window();w._controller.rename("Primeira");flush(w)
    old=w._recovery.path.read_bytes();w._controller.rename("Segunda")
    def fail(*a):raise OSError("disco cheio")
    with monkeypatch.context() as m:
        m.setattr(project_file.os,"replace",fail);flush(w)
    assert w._recovery.path.read_bytes()==old
    assert w._controller.is_dirty and "Falha" in w.statusBar().currentMessage()
    flush(w);assert load_project_bundle(w._recovery.path).project.name=="Segunda"
    w.close()


def test_actual_process_crash_recovers_full_project(qapp,tmp_path):
    c,t,raw=setup_clips(tmp_path)
    t=replace(t,direction=(DirectionCue(.1,.8,"raiva"),));c.set_timeline(t,raw)
    source=tmp_path/"original.af2d";c.save_as(source);original=source.read_bytes()
    code="""
import os,sys
from PySide6.QtWidgets import QApplication
from animaface2d.app.controller import ProjectController
from animaface2d.ui.main_window import MainWindow
app=QApplication([])
ctrl=ProjectController();ctrl.open(sys.argv[1]);ctrl.rename('Após falha')
w=MainWindow(ctrl);w._recovery.request(force=True);w._recovery.poll(wait=True)
assert w._recovery.path.exists()
os._exit(77)
"""
    result=subprocess.run([sys.executable,"-c",code,str(source)],env=os.environ.copy(),capture_output=True,timeout=25)
    assert result.returncode==77,result.stderr.decode(errors="replace")
    w=window();paths=w._recovery.candidates();assert len(paths)==1
    dialog=RecoveryDialog(w._recovery,w);assert dialog.list.count()==1
    dialog.choose();assert dialog.selected==paths[0]
    w._recovery.recover(paths[0]);w._refresh(stage_changed=True)
    assert w._controller.display_name=="Após falha" and w._controller.path is None and w._controller.is_dirty
    assert w._controller.project.timeline==t and w._controller.project.audio_wav==raw
    assert source.read_bytes()==original and not paths[0].exists() and w._recovery.path.exists()
    w._services.save_path=str(tmp_path/"restored.af2d");assert w.save_project_as()
    assert load_project_bundle(tmp_path/"restored.af2d").project.timeline==t
    assert not w._recovery.path.exists();w.close()


def test_corrupt_recovery_keeps_current(qapp,tmp_path):
    import uuid
    w=window();w._controller.rename("Atual");flush(w)
    bad=w._recovery.directory/(uuid.uuid4().hex+".af2d");bad.write_bytes(b"ruim")
    with pytest.raises(ProjectError):w._recovery.recover(bad)
    assert w._controller.display_name=="Atual" and w._recovery.path.exists() and bad.exists()
    w._recovery.delete(bad);assert not bad.exists();w.close()


def test_crash_during_replace_keeps_last_committed_snapshot(qapp,tmp_path):
    code="""
import os
from PySide6.QtWidgets import QApplication
from animaface2d.ui.main_window import MainWindow
from animaface2d.io import project_file
app=QApplication([])
w=MainWindow()
w._controller.rename('Primeira versão')
w._recovery.request(force=True);w._recovery.poll(wait=True)
w._controller.rename('Ainda não gravada')
project_file.os.replace=lambda *args:os._exit(78)
w._recovery.request(force=True);w._recovery.poll(wait=True)
"""
    result=subprocess.run([sys.executable,"-c",code],env=os.environ.copy(),capture_output=True,timeout=25)
    assert result.returncode==78,result.stderr.decode(errors="replace")
    w=window();directory=w._recovery.directory
    assert list(directory.glob(".*.tmp"))
    candidates=w._recovery.candidates()
    assert len(candidates)==1 and not list(directory.glob(".*.tmp"))
    w._recovery.recover(candidates[0])
    assert w._controller.display_name=="Primeira versão"
    w.close()


def test_snapshot_pending_does_not_come_back_after_manual_save(qapp,tmp_path,monkeypatch):
    import threading
    from animaface2d.ui import recovery
    started=threading.Event();release=threading.Event()
    real=recovery._write_snapshot
    def slow(bundle,path):
        started.set()
        assert release.wait(5)
        real(bundle,path)
    monkeypatch.setattr(recovery,"_write_snapshot",slow)
    w=window();w._controller.rename("Rascunho")
    w._recovery.request();assert started.wait(3)
    original=w._recovery.future
    w._recovery.request();assert w._recovery.future is original
    w._controller.rename("Salvo")
    w._services.save_path=str(tmp_path/"saved.af2d")
    release.set();assert w.save_project_as()
    assert not w._recovery.path.exists() and w._recovery.future is None
    assert load_project_bundle(tmp_path/"saved.af2d").project.name=="Salvo"
    w.close()
