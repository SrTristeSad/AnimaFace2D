"""Biblioteca de personagens reutilizáveis."""
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QListWidget,QLabel,
    QPushButton,QFileDialog,QInputDialog,QMessageBox,QLineEdit)

from animaface2d.app.character_library import CharacterLibrary,EXTENSION
from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.ui.stage import qimage_from_pil

FILTER="Personagem AnimaFace2D (*.afchar)"

class CharacterDialog(QDialog):
    def __init__(self,window,library=None):
        super().__init__(window);self.window=window;self.library=library or CharacterLibrary()
        self.setWindowTitle("Biblioteca de personagens");self.resize(760,460)
        layout=QVBoxLayout(self);row=QHBoxLayout();layout.addLayout(row,1)
        left=QVBoxLayout();row.addLayout(left,1)
        self.search=QLineEdit();self.search.setPlaceholderText("Buscar personagem…");left.addWidget(self.search)
        self.list=QListWidget();left.addWidget(self.list,1)
        self.preview=QLabel("Selecione um personagem");self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter);self.preview.setMinimumSize(245,245);row.addWidget(self.preview,1)
        self.status=QLabel("");self.status.setTextFormat(Qt.TextFormat.PlainText);self.status.setWordWrap(True);layout.addWidget(self.status)
        actions=QHBoxLayout();layout.addLayout(actions)
        self.save=self.button(actions,"Guardar personagem atual…",self.save_current)
        self.load=self.button(actions,"Adicionar ao projeto",self.add)
        self.import_btn=self.button(actions,"Importar…",self.import_file)
        self.export_btn=self.button(actions,"Exportar…",self.export_file)
        second=QHBoxLayout();layout.addLayout(second)
        self.rename_btn=self.button(second,"Renomear…",self.rename)
        self.delete_btn=self.button(second,"Excluir…",self.delete)
        self.button(second,"Fechar",self.reject)
        self.list.currentRowChanged.connect(self.select);self.search.textChanged.connect(self.filter);self.reload()

    def button(self,row,text,fn):
        b=QPushButton(text);b.clicked.connect(fn);row.addWidget(b);return b

    def reload(self):
        self.all_entries=self.library.entries();self.filter()

    def filter(self,*_):
        query=self.search.text().strip().casefold()
        self.entries=[entry for entry in self.all_entries if query in entry.name.casefold()];self.list.clear()
        for e in self.entries:self.list.addItem(e.name+(" — inválido" if e.error else ""))
        if self.entries:self.list.setCurrentRow(0)
        self.select(self.list.currentRow())

    def current(self):
        i=self.list.currentRow()
        return self.entries[i] if 0<=i<len(self.entries) else None

    def select(self,_):
        entry=self.current();valid=bool(entry and not entry.error)
        for b in (self.load,self.export_btn,self.rename_btn):b.setEnabled(valid)
        self.delete_btn.setEnabled(entry is not None)
        layer=self.window._active_layer();self.save.setEnabled(bool(layer and layer.face_rig))
        self.preview.clear();self.status.clear()
        if not entry:self.preview.setText("Biblioteca vazia");return
        if entry.error:self.preview.setText("Personagem inválido");self.status.setText(entry.error);return
        try:
            bundle=self.library.load(entry.path)
            ctrl=ProjectController(bundle.project,bundle.asset_data)
            pix=QPixmap.fromImage(qimage_from_pil(ctrl.render_preview(bundle.project.layers[0].id,240)))
            self.preview.setPixmap(pix);self.status.setText(f"{entry.name} — {entry.size/1024:.1f} KiB")
        except (ProjectError,OSError) as exc:
            self.window._errors.record("prévia de personagem",exc);self.preview.setText("Não foi possível abrir");self.status.setText(str(exc))
            for b in (self.load,self.export_btn,self.rename_btn):b.setEnabled(False)

    def run_operation(self,fn):
        try:fn();self.reload()
        except (ProjectError,OSError) as exc:self.window._report("Biblioteca","personagem",exc)

    def save_current(self):
        layer=self.window._active_layer()
        if layer is None:return
        name,ok=QInputDialog.getText(self,"Guardar personagem","Nome:",text=layer.name)
        if ok:self.run_operation(lambda:self.library.save(self.window._controller.character_bundle(layer.id,name)))

    def add(self):
        e=self.current()
        if not e:return
        try:
            layer=self.window._controller.add_character(self.library.load(e.path))
            self.window._active_layer_id=layer.id;self.window._refresh(stage_changed=True);self.accept()
        except (ProjectError,OSError) as exc:self.window._report("Biblioteca","adicionar personagem",exc)

    def import_file(self):
        path,_=QFileDialog.getOpenFileName(self,"Importar personagem","",FILTER)
        if path:self.run_operation(lambda:self.library.import_file(path))

    def export_file(self):
        e=self.current()
        if not e:return
        path,_=QFileDialog.getSaveFileName(self,"Exportar personagem",e.name+EXTENSION,FILTER)
        if path:
            target=Path(path)
            if target.suffix.lower()!=EXTENSION:target=target.with_name(target.name+EXTENSION)
            self.run_operation(lambda:self.library.export_file(e.path,target))

    def rename(self):
        e=self.current()
        if not e:return
        name,ok=QInputDialog.getText(self,"Renomear personagem","Nome:",text=e.name)
        if ok:self.run_operation(lambda:self.library.rename(e.path,name))

    def delete(self):
        e=self.current()
        if e and QMessageBox.question(self,"Excluir personagem","Excluir da biblioteca? As cópias nos projetos não serão afetadas.")==QMessageBox.StandardButton.Yes:
            self.run_operation(lambda:self.library.delete(e.path))
