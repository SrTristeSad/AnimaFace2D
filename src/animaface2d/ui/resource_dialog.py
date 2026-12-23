"""Gerenciador dos recursos incorporados no projeto, sem referências externas."""
from pathlib import Path
import os
import tempfile

from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,
    QLabel,QPushButton,QFileDialog,QMessageBox,QHeaderView,QAbstractItemView)

from animaface2d.core.errors import ProjectError
from animaface2d.io.clip_audio import mixed_wav
from animaface2d.ui.services import IMAGE_FILTER


def atomic_bytes(path,data):
    target=Path(path)
    fd,name=tempfile.mkstemp(prefix=".af2d-",suffix=".tmp",dir=target.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(name,target)
    finally:
        Path(name).unlink(missing_ok=True)


class ResourceDialog(QDialog):
    def __init__(self,window):
        super().__init__(window);self.window=window;self.ctrl=window._controller
        self.setWindowTitle("Recursos do projeto");self.resize(800,390)
        layout=QVBoxLayout(self)
        self.table=QTableWidget(0,5);self.table.setHorizontalHeaderLabels(["Origem","Tipo","Dimensões","Tamanho","Usado por"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True);layout.addWidget(self.table)
        self.summary=QLabel();layout.addWidget(self.summary)
        row=QHBoxLayout();layout.addLayout(row)
        self.export_btn=self.button(row,"Exportar recurso…",self.export)
        self.replace_btn=self.button(row,"Substituir imagem…",self.replace)
        self.clean_btn=self.button(row,"Remover não utilizados…",self.clean)
        self.button(row,"Fechar",self.accept)
        self.table.itemSelectionChanged.connect(self.selection);self.reload()

    def button(self,row,text,slot):
        b=QPushButton(text);b.clicked.connect(slot);row.addWidget(b);return b

    def reload(self):
        self.rows=self.ctrl.resource_rows();audio=self.ctrl.project.audio_wav
        self.table.setRowCount(len(self.rows)+int(audio is not None))
        total=0
        for i,(asset,n,uses) in enumerate(self.rows):
            total+=n
            values=(asset.original_name,asset.format,f"{asset.width} × {asset.height}",f"{n/1024:.1f} KiB",", ".join(uses) or "Não utilizado")
            for j,v in enumerate(values):self.table.setItem(i,j,QTableWidgetItem(v))
        if audio is not None:
            total+=len(audio)
            values=("Voz / banco PCM","WAV","—",f"{len(audio)/1024:.1f} KiB","Timeline")
            for j,v in enumerate(values):self.table.setItem(len(self.rows),j,QTableWidgetItem(v))
        self.summary.setText(f"{len(self.rows)} imagens incorporadas · {total/1024/1024:.2f} MiB de recursos")
        self.clean_btn.setEnabled(any(not r[2] for r in self.rows))
        if self.table.rowCount():self.table.selectRow(0)
        self.selection()

    def selection(self):
        i=self.table.currentRow();self.export_btn.setEnabled(i>=0);self.replace_btn.setEnabled(0<=i<len(self.rows))

    def export(self):
        i=self.table.currentRow()
        if i<0:return
        try:
            if i<len(self.rows):
                asset=self.rows[i][0];name=Path(asset.original_name).name;ext=asset.extension;data=self.ctrl.resource_bytes(asset.id)
                if not name.lower().endswith("."+ext):name=Path(name).stem+"."+ext
            else:
                name="voz.wav";ext="wav";data=mixed_wav(self.ctrl.project.timeline,self.ctrl.project.audio_wav)
            path,_=QFileDialog.getSaveFileName(self,"Exportar recurso",name,f"Arquivo (*.{ext})")
            if path:
                target=Path(path)
                if target.suffix.lower()!="."+ext:target=target.with_name(target.name+"."+ext)
                atomic_bytes(target,data)
        except (OSError,ProjectError) as exc:self.window._report("Recursos","exportar recurso",exc)

    def replace(self):
        i=self.table.currentRow()
        if not 0<=i<len(self.rows):return
        asset=self.rows[i][0]
        path,_=QFileDialog.getOpenFileName(self,"Substituir origem (mesmas dimensões)","",IMAGE_FILTER)
        if not path:return
        if QMessageBox.question(self,"Substituir origem","Todas as camadas que utilizam esta imagem serão atualizadas. A ação pode ser desfeita.")!=QMessageBox.StandardButton.Yes:return
        try:self.ctrl.replace_resource(asset.id,path);self.window._after_edit();self.reload()
        except (OSError,ProjectError) as exc:self.window._report("Recursos","substituir origem",exc)

    def clean(self):
        if QMessageBox.question(self,"Remover recursos","Remover somente imagens sem camadas associadas? É possível desfazer.")!=QMessageBox.StandardButton.Yes:return
        try:self.ctrl.remove_unused_resources();self.window._after_edit();self.reload()
        except ProjectError as exc:self.window._report("Recursos","remover recursos",exc)
