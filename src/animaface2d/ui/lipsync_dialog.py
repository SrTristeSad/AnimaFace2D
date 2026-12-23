"""Bancada de lip-sync: WAV, reconhecimento assíncrono, edição e prévia sincronizada."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from animaface2d.ui.recorder import MicrophoneRecorder
from PySide6.QtCore import Qt,QThread,Signal,Slot,QUrl,QTimer,QAbstractTableModel,QModelIndex
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
from shiboken6 import delete as delete_qobject
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QFileDialog,
    QLineEdit,QCheckBox,QInputDialog,QSlider,QTableView,QStyledItemDelegate,QComboBox,QProgressBar,QHeaderView,QDialogButtonBox)
from animaface2d.core.viseme import SHAPES,LipTrack
from animaface2d.core.errors import ProjectError
from animaface2d.io.lipsync import read_pcm,analyze_samples,MAX_WAV_BYTES
from animaface2d.io.voice_profile import voice_profile
from animaface2d.core.auto_motion import MODES,MotionSettings,VoiceProfile,automatic_pose,mix_poses
from animaface2d.core.face import FacePose
from animaface2d.core.direction import parse_script,cues_from_script,apply_direction
from animaface2d.core.viseme import VisemeSegment
from animaface2d.ui.stage import StageView,qimage_from_pil

class AnalysisThread(QThread):
    result=Signal(object)
    failed=Signal(str)
    def __init__(self,path,parent=None,language="en-us",model=None,transcript="",mode="talk",estimate=False):
        super().__init__(parent);self.path=path;self.language=language;self.model=model;self.transcript=transcript;self.mode=mode;self.estimate=estimate
    def run(self):
        try:
            samples,duration=read_pcm(self.path)
            profile=voice_profile(samples,duration)
            has_lips=self.mode!="listen"
            plain,marks=parse_script(self.transcript);recognized=[]
            track=analyze_samples(samples,duration,self.language,self.model,plain,recognized) if has_lips else LipTrack(duration,(VisemeSegment(0.,duration,"SIL","REST"),))
            if not has_lips and marks and self.language=="pt-br" and self.model and any(m.explicit is None for m in marks):
                from animaface2d.io.portuguese import recognize_words
                recognized=recognize_words(samples,self.model,plain)
            cues,warnings=cues_from_script(self.transcript,duration,recognized,self.estimate)
            self.result.emit((track,profile,has_lips,cues,warnings,bool(marks)))
        except Exception as exc:self.failed.emit(str(exc))

class VisemeModel(QAbstractTableModel):
    """Modelo virtual: não instancia uma caixa de seleção para cada fonema."""
    def __init__(self,dialog):
        super().__init__(dialog);self.dialog=dialog
    def rowCount(self,parent=QModelIndex()):
        return 0 if parent.isValid() or self.dialog.track is None else len(self.dialog.track.segments)
    def columnCount(self,parent=QModelIndex()):return 0 if parent.isValid() else 4
    def headerData(self,section,orientation,role=Qt.ItemDataRole.DisplayRole):
        if orientation==Qt.Orientation.Horizontal and role==Qt.ItemDataRole.DisplayRole:
            return ("Início (s)","Fim (s)","Fonema","Visema editável")[section]
        return super().headerData(section,orientation,role)
    def data(self,index,role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role not in (Qt.ItemDataRole.DisplayRole,Qt.ItemDataRole.EditRole) or not 0<=index.row()<self.rowCount():return None
        s=self.dialog.track.segments[index.row()]
        return (f"{s.start:.2f}",f"{s.end:.2f}",s.phone,s.viseme)[index.column()]
    def flags(self,index):
        flags=super().flags(index)
        return flags|Qt.ItemFlag.ItemIsEditable if index.isValid() and index.column()==3 else flags
    def setData(self,index,value,role=Qt.ItemDataRole.EditRole):
        if role!=Qt.ItemDataRole.EditRole or not index.isValid() or index.column()!=3 or not isinstance(value,str) or value not in SHAPES or not 0<=index.row()<self.rowCount():return False
        self.dialog._edit(index.row(),value);self.dataChanged.emit(index,index,[Qt.ItemDataRole.DisplayRole,Qt.ItemDataRole.EditRole]);return True
    def reset_track(self,track):
        self.beginResetModel();self.dialog.track=track;self.endResetModel()


class VisemeDelegate(QStyledItemDelegate):
    def createEditor(self,parent,option,index):
        combo=QComboBox(parent);combo.addItems(list(SHAPES))
        combo.activated.connect(lambda _:self.commitData.emit(combo))
        return combo
    def setEditorData(self,editor,index):
        editor.setCurrentText(index.data(Qt.ItemDataRole.EditRole))
    def setModelData(self,editor,model,index):
        model.setData(index,editor.currentText(),Qt.ItemDataRole.EditRole)


class LipSyncDialog(QDialog):
    def __init__(self,controller,rig,source,error_log,parent=None):
        super().__init__(parent)
        self.controller,self.rig,self.source,self.error_log=controller,rig,source,error_log
        self.mesh=controller.face_mesh(rig);self._last_pose=None
        self._script_dirty=False;self.track=None;self.direction=();self.direction_warnings=();self.has_script_marks=False;self.profile=VoiceProfile();self.has_lips=True;self.worker=None;self.audio_path=None;self.audio_label="Voz";self._temp=TemporaryDirectory(prefix="af2d-voice-");self.recorder=MicrophoneRecorder(self);self.recorder.failed.connect(self._record_failed);self.recorder.finished.connect(self._recorded);self._last_position=-1
        self.setWindowTitle("Sincronização labial — análise local")
        self.resize(900,700)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel("Português: palavras reconhecidas localmente; tempos de fonemas estimados e editáveis."))
        langrow=QHBoxLayout();layout.addLayout(langrow)
        self.language=QComboBox();self.language.addItem("Português (Brasil)","pt-br");self.language.addItem("Inglês (EUA)","en-us");langrow.addWidget(self.language)
        from animaface2d.io.portuguese import default_model_path
        self.model=default_model_path()
        model=QPushButton("Selecionar modelo PT-BR…");model.clicked.connect(self._model);langrow.addWidget(model)
        self.model_status=QLabel(self.model or "Modelo local não selecionado");self.model_status.setTextFormat(Qt.TextFormat.PlainText);langrow.addWidget(self.model_status,1)
        modes=QHBoxLayout();layout.addLayout(modes)
        self.mode=QComboBox()
        for name,label in MODES.items():self.mode.addItem(label,name)
        self.mode.currentIndexChanged.connect(self._mode_changed);modes.addWidget(self.mode)
        self.transcript=QLineEdit();self.transcript.setPlaceholderText("Roteiro: [feliz] Olá! [triste] Adeus.");self.transcript.setMaxLength(16000);modes.addWidget(self.transcript,1)
        self.script_btn=QPushButton("Roteiro…");self.script_btn.clicked.connect(self._edit_script);modes.addWidget(self.script_btn)
        self.retry=QPushButton("Reanalisar");self.retry.setEnabled(False);self.retry.clicked.connect(self._retry);modes.addWidget(self.retry)
        self.estimate=QCheckBox("Estimar tempos das marcações sem palavras reconhecidas");layout.addWidget(self.estimate)
        self.direction_info=QLabel("");self.direction_info.setTextFormat(Qt.TextFormat.PlainText);self.direction_info.setWordWrap(True);layout.addWidget(self.direction_info)
        row=QHBoxLayout();layout.addLayout(row)
        self.load=QPushButton("Importar e analisar WAV…");self.load.clicked.connect(self._choose);row.addWidget(self.load)
        self.record=QPushButton("Gravar microfone");self.record.clicked.connect(self._record);row.addWidget(self.record)
        self.play=QPushButton("Reproduzir / pausar");self.play.clicked.connect(self._play);self.play.setEnabled(False);row.addWidget(self.play)
        self.progress=QProgressBar();self.progress.setRange(0,0);self.progress.hide();row.addWidget(self.progress)
        self.stage=StageView();self.stage.set_image(qimage_from_pil(source));layout.addWidget(self.stage,2)
        self.seek=QSlider(Qt.Orientation.Horizontal);self.seek.setEnabled(False);self.seek.valueChanged.connect(self._seek);layout.addWidget(self.seek)
        self.status=QLabel("Importe um WAV.");self.status.setTextFormat(Qt.TextFormat.PlainText);layout.addWidget(self.status)
        self.table=QTableView();self.viseme_model=VisemeModel(self);self.table.setModel(self.viseme_model)
        self.table.setItemDelegateForColumn(3,VisemeDelegate(self.table));self.table.setToolTip("Duplo clique no visema para corrigir.")
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);layout.addWidget(self.table,1)
        self.player=QMediaPlayer(self);self.audio=QAudioOutput(self);self.player.setAudioOutput(self.audio)
        self.player.errorOccurred.connect(lambda _,msg:self.status.setText("Áudio: "+msg))
        self.timer=QTimer(self);self.timer.setInterval(33);self.timer.timeout.connect(self._tick);self.player.playbackStateChanged.connect(lambda state:self.timer.start() if state==QMediaPlayer.PlaybackState.PlayingState else self.timer.stop())
        close=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);close.rejected.connect(self.reject);close.accepted.connect(self.accept)
        self.apply=close.button(QDialogButtonBox.StandardButton.Ok);self.apply.setText("Usar na timeline");self.apply.setEnabled(False);layout.addWidget(close)
        self.transcript.textChanged.connect(self._script_changed);self.estimate.toggled.connect(self._script_changed)
    def showEvent(self,event):
        super().showEvent(event);self.stage.fit_to_view()
    def _model(self):
        path=QFileDialog.getExistingDirectory(self,"Pasta do modelo Vosk português",self.model)
        if path:self.model=path;self.model_status.setText(path)
    def _edit_script(self):
        script,ok=QInputDialog.getMultiLineText(self,"Roteiro — Direção Facial","Ex.: [feliz:0.8] Olá. [risada@2.0-3.0] (tempos em segundos)",self.transcript.text())
        if ok:
            self.transcript.setText(script)
            self.direction_info.setText("Clique em Reanalisar para aplicar o roteiro.")
    def _script_changed(self,*_):
        if self.track:
            self._script_dirty=True;self.apply.setEnabled(False);self.direction_info.setText("Roteiro alterado — clique em Reanalisar.")
    def _mode_changed(self):
        if self.track:
            self.apply.setEnabled(not self._script_dirty and (self.has_lips or self.mode.currentData()=="listen"))
            self._draw(self.seek.value())
    def _retry(self):
        if self.audio_path:self.analyze(self.audio_path)
    def _record(self):
        if self.recorder.active:self.recorder.stop();return
        self.player.stop()
        try:self.recorder.start(Path(self._temp.name)/"recording.wav")
        except ProjectError as exc:self._record_failed(str(exc));return
        self.record.setText("Parar gravação");self.load.setEnabled(False);self.retry.setEnabled(False);self.play.setEnabled(False);self.apply.setEnabled(False);self.status.setText("Gravando… máximo 180 s")
    def _record_failed(self,message):
        self.record.setText("Gravar microfone");self.load.setEnabled(True);self.retry.setEnabled(bool(self.audio_path));self.apply.setEnabled(self.track is not None and not self._script_dirty);self.play.setEnabled(self.track is not None);self._failed(message)
    def _recorded(self,path):
        self.record.setText("Gravar microfone");self.analyze(path)
    def _choose(self):
        path,_=QFileDialog.getOpenFileName(self,"Abrir áudio WAV","","WAV (*.wav)")
        if path:self.analyze(path)
    def _release_player(self,recreate=False):
        self.timer.stop()
        if self.player is not None:
            self.player.stop();delete_qobject(self.player);self.player=None
        if recreate:
            self.player=QMediaPlayer(self);self.player.setAudioOutput(self.audio)
            self.player.errorOccurred.connect(lambda _,msg:self.status.setText("Áudio: "+msg))
            self.player.playbackStateChanged.connect(lambda state:self.timer.start() if state==QMediaPlayer.PlaybackState.PlayingState else self.timer.stop())
    def analyze(self,path):
        if self.worker and self.worker.isRunning():return
        self._release_player(recreate=True)
        if str(path)!=self.audio_path:self.audio_label=Path(path).stem
        try:
            with open(path,"rb") as handle: raw=handle.read(MAX_WAV_BYTES+1)
            if len(raw)>MAX_WAV_BYTES:raise ProjectError("WAV excede 96 MB.")
            local=Path(self._temp.name)/"analysis.wav";local.write_bytes(raw);path=str(local)
        except (OSError,ProjectError) as exc:self._record_failed(str(exc));return
        self.audio_path=path
        self.viseme_model.reset_track(None);self.direction=();self.direction_warnings=();self.has_script_marks=False;self.direction_info.clear();self.play.setEnabled(False);self.seek.setEnabled(False)
        self.load.setEnabled(False);self.record.setEnabled(False);self.retry.setEnabled(False);self.mode.setEnabled(False);self.apply.setEnabled(False);self.progress.show();self.status.setText("Analisando fonemas localmente…")
        self._script_dirty=False;self.transcript.setEnabled(False);self.estimate.setEnabled(False);self.script_btn.setEnabled(False)
        self._pending_path=path
        self.worker=AnalysisThread(path,self,self.language.currentData(),self.model,self.transcript.text(),self.mode.currentData(),self.estimate.isChecked());self.worker.result.connect(self._analysis_result)
        self.worker.failed.connect(self._failed);self.worker.finished.connect(self._finished);self.worker.start()
    @Slot(object)
    def _analysis_result(self,result):
        track,self.profile,self.has_lips,self.direction,self.direction_warnings,self.has_script_marks=result
        self.direction_info.setText(f"{len(self.direction)} marcações faciais" + (" — "+"; ".join(self.direction_warnings[:5]) if self.direction_warnings else ""))
        self._ready(self._pending_path,track)
    def _finished(self):
        self.transcript.setEnabled(True);self.estimate.setEnabled(True);self.script_btn.setEnabled(True);self.progress.hide();self.load.setEnabled(True);self.record.setEnabled(True);self.mode.setEnabled(True);self.retry.setEnabled(bool(self.audio_path))
    def _failed(self,message):
        error=ProjectError(message);self.error_log.record("lip sync",error);self.status.setText(message)
    def _ready(self,path,track):
        self.viseme_model.reset_track(track);self._last_pose=None;self.audio_path=path;self.apply.setEnabled(not self._script_dirty and (self.has_lips or self.mode.currentData()=="listen"));self.player.setSource(QUrl.fromLocalFile(path))
        self.seek.setRange(0,round(track.duration*1000));self.seek.setEnabled(True);self.play.setEnabled(True)
        self._last_position=-1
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
        if self.track and self.player is not None and self.player.playbackState()==QMediaPlayer.PlaybackState.PlayingState:
            value=self.player.position()
            if value!=self._last_position:
                self.seek.blockSignals(True);self.seek.setValue(value);self.seek.blockSignals(False)
                self._draw(value)
    def _draw(self,value):
        if not self.track:return
        self._last_position=value
        try:
            mode=self.mode.currentData()
            lip=self.track.pose_at(value/1000) if mode!="listen" and self.has_lips else FacePose()
            pose=mix_poses(lip,automatic_pose(self.profile,MotionSettings(mode=mode),value/1000))
            pose=apply_direction(pose,self.direction,value/1000,self.track,self.profile,mode,self.has_lips)
            if pose!=self._last_pose:
                from animaface2d.app.controller import _render_errors
                with _render_errors():image=self.mesh.render(self.source,pose)
                self.stage.replace_image(qimage_from_pil(image));self._last_pose=pose
            self.status.setText(f"{value/1000:.2f} / {self.track.duration:.2f} s — {len(self.track.segments)} segmentos" + (" • reanalise para falar" if not self.has_lips and mode!="listen" else ""))
        except ProjectError as exc:self._failed(str(exc))
    def accept(self):
        if self.track and not self._script_dirty and self.audio_path and (self.has_lips or self.mode.currentData()=="listen") and not self.recorder.active and not (self.worker and self.worker.isRunning()):
            self._release_player();super().accept()
    def reject(self):
        if self.worker and self.worker.isRunning():
            self.status.setText("Aguarde a conclusão da análise.");return
        self.recorder.cancel();self._release_player();super().reject()
    def closeEvent(self,event):
        if self.worker and self.worker.isRunning():event.ignore();return
        self.recorder.cancel();self._release_player();super().closeEvent(event)
