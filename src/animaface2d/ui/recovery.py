"""Recuperação local por sessão; snapshots imutáveis gravados fora da thread Qt."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4
from datetime import datetime

from PySide6.QtCore import QLockFile, QTimer
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QListWidget,QPushButton,QLabel,
                               QMessageBox,QHBoxLayout)

from animaface2d.core.errors import ProjectError
from animaface2d.core.image_asset import is_valid_id
from animaface2d.io.project_file import save_project
from animaface2d.io.user_storage import data_directory

INTERVAL_MS=30_000

def _write_snapshot(bundle,path):
    save_project(bundle.project,path,bundle.asset_data)


class RecoverySession:
    def __init__(self,window,directory=None):
        self.window=window
        self.directory=Path(directory) if directory is not None else data_directory()/"recovery"
        self.path=self.directory/(uuid4().hex+".af2d")
        self.lock=None
        self.pool=None
        self.future=None
        self.last_content=None
        self.pending_content=None
        self.timer=QTimer(window);self.timer.setInterval(INTERVAL_MS);self.timer.timeout.connect(self.request);self.timer.start()
        self.poller=QTimer(window);self.poller.setInterval(250);self.poller.timeout.connect(self.poll)

    def _ensure_lock(self):
        if self.lock is None:
            self.directory.mkdir(parents=True,exist_ok=True)
            lock=self._lock(self.path)
            if not lock.tryLock(0):raise ProjectError("Não foi possível reservar a sessão de recuperação.")
            self.lock=lock

    @staticmethod
    def _lock(path):
        lock=QLockFile(str(path.with_suffix(".lock")))
        lock.setStaleLockTime(0) # nunca considera uma sessão longa como abandonada só por idade
        return lock

    def _error(self,exc):
        self.window._errors.record("salvamento automático",exc)
        self.window.statusBar().showMessage("Falha no salvamento automático: "+str(exc),10000)

    def request(self,force=False):
        # QTimer chama sem argumentos; QAction envia checked=False.
        ctrl=self.window._controller
        if self.future is not None:return
        if not ctrl.is_dirty:
            if self.path.exists():self.clear()
            return
        try:
            content=ctrl.project.state_key()
            if not force and self.last_content==content and self.path.is_file():return
            self._ensure_lock()
            snapshot=ctrl.snapshot()
            self.pending_content=snapshot.project.state_key()
            if self.pool is None:self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix="af2d-recovery")
            self.future=self.pool.submit(_write_snapshot,snapshot,self.path)
            self.poller.start()
        except (OSError,ProjectError,RuntimeError,MemoryError) as exc:self._error(exc)

    def poll(self,wait=False):
        if self.future is None:return
        if not wait and not self.future.done():return
        try:
            self.future.result()
            self.last_content=self.pending_content
            self.window.statusBar().showMessage("Cópia de recuperação atualizada.",4000)
        except Exception as exc:self._error(exc)
        finally:
            self.future=None;self.pending_content=None;self.poller.stop()

    def clear(self):
        """Só após salvar de verdade, descartar ou substituir com sucesso."""
        self.poll(wait=True)
        try:self.path.unlink(missing_ok=True)
        except OSError as exc:self._error(exc)
        self.last_content=None

    def close(self):
        self.timer.stop();self.clear()
        if self.pool:self.pool.shutdown(wait=True);self.pool=None
        if self.lock:self.lock.unlock();self.lock=None

    def _cleanup_abandoned_temps(self):
        # Um processo encerrado durante o ZIP pode deixar o temporário sem commit.
        # Só removemos nomes do nosso escritor e após adquirir a trava da sessão.
        for temp in self.directory.glob(".*.af2d.*.tmp"):
            parts=temp.name.split(".")
            if len(parts)!=5 or not is_valid_id(parts[1]) or temp.is_symlink():continue
            target=self.directory/(parts[1]+".af2d")
            if target==self.path:continue
            lock=self._lock(target)
            if not lock.tryLock(0):continue
            try:temp.unlink(missing_ok=True)
            except OSError as exc:self._error(exc)
            finally:lock.unlock()

    def candidates(self):
        if not self.directory.exists():return []
        self._cleanup_abandoned_temps()
        result=[]
        for path in self.directory.glob("*.af2d"):
            if path==self.path or path.is_symlink() or not is_valid_id(path.stem) or not path.is_file():continue
            lock=self._lock(path)
            if lock.tryLock(0):
                lock.unlock()
                try:result.append((path,path.stat().st_mtime))
                except OSError:continue
        return [p for p,_ in sorted(result,key=lambda x:x[1],reverse=True)]

    def claim(self,path):
        if path.parent!=self.directory or path.is_symlink() or path.suffix!=".af2d" or not is_valid_id(path.stem) or path==self.path:
            raise ProjectError("Cópia de recuperação inválida.")
        lock=self._lock(path)
        if not lock.tryLock(0):raise ProjectError("Esta cópia está sendo usada por outra sessão.")
        return lock

    def recover(self,path):
        lock=self.claim(path)
        try:
            # Validação preserva o projeto atual em caso de arquivo corrompido.
            self.window._controller.restore_recovery(path)
            self.clear()
            # Primeiro mantém outra cópia durável, depois remove a cópia antiga.
            self.request(force=True);self.poll(wait=True)
            if self.last_content is not None:
                try:path.unlink()
                except OSError as exc:self._error(exc)
        finally:lock.unlock()

    def delete(self,path):
        lock=self.claim(path)
        try:path.unlink()
        finally:lock.unlock()


class RecoveryDialog(QDialog):
    def __init__(self,session,parent=None):
        super().__init__(parent);self.session=session;self.selected=None;self.setWindowTitle("Recuperar projetos");self.resize(560,310)
        layout=QVBoxLayout(self)
        label=QLabel("Cópias de sessões interrompidas. Recuperar abre como projeto sem arquivo; o original não é sobrescrito.");label.setWordWrap(True);layout.addWidget(label)
        self.list=QListWidget();layout.addWidget(self.list)
        row=QHBoxLayout();layout.addLayout(row)
        self.restore=QPushButton("Recuperar");self.restore.clicked.connect(self.choose);row.addWidget(self.restore)
        self.remove=QPushButton("Excluir cópia");self.remove.clicked.connect(self.delete);row.addWidget(self.remove)
        close=QPushButton("Fechar");close.clicked.connect(self.reject);row.addWidget(close)
        self.list.currentRowChanged.connect(self.update_buttons);self.reload()

    def reload(self):
        from animaface2d.io import project_file as pf
        import zipfile
        self.paths=self.session.candidates();self.list.clear()
        for path in self.paths:
            name=path.stem
            try:
                with pf.open_project_zip(path) as archive:
                    pf._check_entries(archive)
                    data=pf._json_from(archive,pf.PROJECT_NAME)
                    name=str(data.get("name",name))[:200]
                stamp=datetime.fromtimestamp(path.stat().st_mtime).strftime("%d/%m/%Y %H:%M:%S")
                self.list.addItem(f"{name} — {stamp}")
            except Exception as exc:
                self.session.window._errors.record("listar recuperação",exc)
                self.list.addItem(f"{name} — cópia ilegível")
        if self.paths:self.list.setCurrentRow(0)
        self.update_buttons(self.list.currentRow())

    def update_buttons(self,index):
        self.restore.setEnabled(index>=0);self.remove.setEnabled(index>=0)

    def choose(self):
        index=self.list.currentRow()
        if index>=0:self.selected=self.paths[index];self.accept()

    def delete(self):
        index=self.list.currentRow()
        if index<0:return
        if QMessageBox.question(self,"Excluir recuperação","Excluir permanentemente esta cópia?")!=QMessageBox.StandardButton.Yes:return
        try:self.session.delete(self.paths[index]);self.reload()
        except (ProjectError,OSError) as exc:self.session.window._report("Recuperação","excluir cópia",exc)
