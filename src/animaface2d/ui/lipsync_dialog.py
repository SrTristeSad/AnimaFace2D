"""Bancada de lip-sync: WAV, reconhecimento assíncrono, edição e prévia sincronizada."""
from dataclasses import replace
from PySide6.QtCore import Qt,QThread,Signal,Slot,QUrl,QTimer
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QFileDialog,
    QSlider,QTableWidget,QTableWidgetItem,QComboBox,QProgressBar,QHeaderView,QDialogButtonBox)
from animaface2d.core.viseme import SHAPES,LipTrack
from animaface2d.core.errors import ProjectError
from animaface2d.io.lipsync import analyze_wav
from animaface2d.ui.stage import StageView,qimage_from_pil

class AnalysisThread(QThread):
    result=Signal(object)
    failed=Signal(str)
    def __init__(self,path,parent=None):
        super().__init__(parent);self.path=path
    def run(self):
        try:self.result.emit(analyze_wav(self.path))
        except Exception as exc:self.failed.emit(str(exc))

class LipSyncDialog(QDialog):
    def __init__(self,controller,rig,source,error_log,parent=None):
        super().__init__(parent)
        self.controller,self.rig,self.source,self.error_log=controller,rig,source,error_log
        self.track=None;self.worker=None;self._last_position=-1
        self.setWindowTitle("Sincronização labial — análise local")
        self.resize(900,700)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel("WAV PCM • modelo fonético EN-US • português ainda não validado. Edição de teste, não salva na timeline."))
        row=QHBoxLayout();layout.addLayout(row)
        self.load=QPushButton("Importar e analisar WAV…");self.load.clicked.connect(self._choose);row.addWidget(self.load)
        self.play=QPushButton("Reproduzir / pausar");self.play.clicked.connect(self._play);self.play.setEnabled(False);row.addWidget(self.play)
        self.progress=QProgressBar();self.progress.setRange(0,0);self.progress.hide();row.addWidget(self.progress)
        self.stage=StageView();self.stage.set_image(qimage_from_pil(source));layout.addWidget(self.stage,2)
        self.seek=QSlider(Qt.Orientation.Horizontal);self.seek.setEnabled(False);self.seek.valueChanged.connect(self._seek);layout.addWidget(self.seek)
        self.status=QLabel("Importe um WAV.");layout.addWidget(self.status)
        self.table=QTableWidget(0,4);self.table.setHorizontalHeaderLabels(["Início (s)","Fim (s)","Fonema","Visema editável"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);layout.addWidget(self.table,1)
        self.player=QMediaPlayer(self);self.audio=QAudioOutput(self);self.player.setAudioOutput(self.audio)
        self.player.errorOccurred.connect(lambda _,msg:self.status.setText("Áudio: "+msg))
        self.timer=QTimer(self);self.timer.setInterval(33);self.timer.timeout.connect(self._tick);self.timer.start()
        close=QDialogButtonBox(QDialogButtonBox.StandardButton.Close);close.rejected.connect(self.reject);layout.addWidget(close)
    def showEvent(self,event):
        super().showEvent(event);self.stage.fit_to_view()
    def _choose(self):
        path,_=QFileDialog.getOpenFileName(self,"Abrir áudio WAV","","WAV (*.wav)")
        if path:self.analyze(path)
    def analyze(self,path):
        if self.worker and self.worker.isRunning():return
        self.player.stop();self.track=None;self.table.setRowCount(0);self.play.setEnabled(False);self.seek.setEnabled(False)
        self.load.setEnabled(False);self.progress.show();self.status.setText("Analisando fonemas localmente…")
        self._pending_path=path
        self.worker=AnalysisThread(path,self);self.worker.result.connect(self._analysis_result)
        self.worker.failed.connect(self._failed);self.worker.finished.connect(self._finished);self.worker.start()
    @Slot(object)
    def _analysis_result(self,track):
        self._ready(self._pending_path,track)
    def _finished(self):
        self.progress.hide();self.load.setEnabled(True)
    def _failed(self,message):
        error=ProjectError(message);self.error_log.record("lip sync",error);self.status.setText(message)
    def _ready(self,path,track):
        self.track=track;self.player.setSource(QUrl.fromLocalFile(path))
        self.seek.setRange(0,round(track.duration*1000));self.seek.setEnabled(True);self.play.setEnabled(True)
        self._last_position=-1;self.table.setRowCount(len(track.segments))
        for i,s in enumerate(track.segments):
            for j,value in enumerate((f"{s.start:.2f}",f"{s.end:.2f}",s.phone)):
                item=QTableWidgetItem(value);item.setFlags(item.flags()&~Qt.ItemFlag.ItemIsEditable);self.table.setItem(i,j,item)
            box=QComboBox();box.addItems(list(SHAPES));box.setCurrentText(s.viseme)
            box.currentTextChanged.connect(lambda v,i=i:self._edit(i,v));self.table.setCellWidget(i,3,box)
        self._draw(0)
    def _edit(self,i,viseme):
        if self.track:
            segments=list(self.track.segments);segments[i]=replace(segments[i],viseme=viseme)
            self.track=LipTrack(self.track.duration,tuple(segments));self._draw(self.seek.value())
    def _play(self):
        if self.player.playbackState()==QMediaPlayer.PlaybackState.PlayingState:self.player.pause()
        else:self.player.play()
    def _seek(self,value):
        self.player.setPosition(value);self._draw(value)
    def _tick(self):
        if self.track and self.player.playbackState()==QMediaPlayer.PlaybackState.PlayingState:
            value=self.player.position()
            if value!=self._last_position:
                self.seek.blockSignals(True);self.seek.setValue(value);self.seek.blockSignals(False)
                self._draw(value)
    def _draw(self,value):
        if not self.track:return
        self._last_position=value
        try:
            image=self.controller.preview_face(self.source,self.rig,self.track.pose_at(value/1000))
            self.stage.replace_image(qimage_from_pil(image))
            self.status.setText(f"{value/1000:.2f} / {self.track.duration:.2f} s — {len(self.track.segments)} segmentos")
        except ProjectError as exc:self._failed(str(exc))
    def reject(self):
        if self.worker and self.worker.isRunning():
            self.status.setText("Aguarde a conclusão da análise.");return
        self.player.stop();self.timer.stop();super().reject()
    def closeEvent(self,event):
        if self.worker and self.worker.isRunning():event.ignore();return
        self.player.stop();self.timer.stop();super().closeEvent(event)
