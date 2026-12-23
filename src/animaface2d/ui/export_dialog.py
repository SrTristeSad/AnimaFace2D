"""Configuração de saída e progresso de exportação local."""
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QDialog,QFormLayout,QComboBox,QSpinBox,QCheckBox,QPushButton,
    QColorDialog,QDialogButtonBox,QFileDialog,QProgressDialog,QMessageBox,QLabel)
from animaface2d.app.exporter import (ExportSettings,ExportRenderer,export_png,export_sequence,export_mp4,
    ExportCancelled,ExportError)
from animaface2d.core.errors import ProjectError

class ExportDialog(QDialog):
    def __init__(self,window):
        super().__init__(window);self.window=window
        self.setWindowTitle("Exportar personagem")
        form=QFormLayout(self)
        self.kind=QComboBox();self.kind.addItems(["PNG — quadro atual","Sequência PNG","MP4 H.264 + AAC"]);form.addRow("Formato",self.kind)
        layer=window._active_layer();asset=window._controller.project.asset(layer.asset_id)
        self.width=QSpinBox();self.width.setRange(1,4096);self.width.setValue(max(1,round(asset.width*min(1,4096/max(asset.width,asset.height)))));form.addRow("Largura",self.width)
        self.height=QSpinBox();self.height.setRange(1,4096);self.height.setValue(max(1,round(asset.height*min(1,4096/max(asset.width,asset.height)))));form.addRow("Altura",self.height)
        self.fps=QSpinBox();self.fps.setRange(1,60);self.fps.setValue(window._controller.project.timeline.fps if window._controller.project.timeline else 30);form.addRow("FPS",self.fps)
        self.transparent=QCheckBox("Fundo transparente (PNG)");self.transparent.setChecked(True);form.addRow(self.transparent)
        self.background=(32,32,32);color=QPushButton("Escolher cor…");color.clicked.connect(self.choose_color);form.addRow("Fundo sólido",color)
        form.addRow(QLabel("Exporta a camada ativa com máscara, deformação e ajustes; proporção preservada. MP4 exige FFmpeg local com H.264/AAC."))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);form.addRow(buttons)
        self.kind.currentIndexChanged.connect(self.update_kind)
        self.update_kind()
    def update_kind(self):
        video=self.kind.currentIndex()==2
        self.transparent.setEnabled(not video)
        if video:
            self.transparent.setChecked(False)
            for control in (self.width,self.height):
                if control.value()%2:control.setValue(min(4096,control.value()+1))
        self.fps.setEnabled(self.kind.currentIndex()!=0)
    def choose_color(self):
        color=QColorDialog.getColor(QColor(*self.background),self,"Fundo da exportação")
        if color.isValid():self.background=(color.red(),color.green(),color.blue())
    def run(self):
        if not self.exec():return
        window=self.window;kind=self.kind.currentIndex();layer=window._active_layer()
        if not layer:return
        if kind==1:
            filename,_=QFileDialog.getSaveFileName(window,"Nome da nova pasta de sequência","","Pasta (*)")
        else:
            ext="png" if kind==0 else "mp4"
            filename,_=QFileDialog.getSaveFileName(window,"Salvar exportação",f"animacao.{ext}",f"{ext.upper()} (*.{ext})")
            if filename and Path(filename).suffix.lower()!="."+ext:
                filename+="."+ext
                if Path(filename).exists() and QMessageBox.question(window,"Substituir arquivo",f"Substituir {filename}?")!=QMessageBox.StandardButton.Yes:return
        if not filename:return
        try:
            settings=ExportSettings(self.width.value(),self.height.value(),self.fps.value(),self.transparent.isChecked(),self.background)
            renderer=ExportRenderer(window._controller,layer.id,settings)
            window._timeline.player.pause()
            progress=QProgressDialog("Renderizando…","Cancelar",0,1 if kind==0 else renderer.frame_count,window)
            progress.setWindowModality(Qt.WindowModality.WindowModal);progress.setMinimumDuration(0)
            def callback(done,total):
                progress.setMaximum(total);progress.setValue(done);return not progress.wasCanceled()
            try:
                if kind==0:export_png(renderer,filename,window._timeline.tracks.position,callback)
                elif kind==1:export_sequence(renderer,filename,callback)
                else:export_mp4(renderer,filename,callback)
            finally:progress.close()
            window.statusBar().showMessage("Exportação concluída: "+filename,10000)
        except ExportCancelled:window.statusBar().showMessage("Exportação cancelada.",5000)
        except (ProjectError,OSError,ValueError,MemoryError) as exc:window._report("Exportação","exportar",exc)
