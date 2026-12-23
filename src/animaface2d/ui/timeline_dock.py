"""Timeline inferior editável; áudio é o relógio da reprodução."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
from bisect import bisect_left,bisect_right
import wave
import numpy as np
from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QShortcut, QKeySequence
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QLabel,QScrollArea,
    QComboBox,QSpinBox,QDoubleSpinBox,QInputDialog,QDialog,QFormLayout,QDialogButtonBox,QMessageBox,QCheckBox)
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
from shiboken6 import delete as delete_qobject
from animaface2d.core.timeline import Timeline,PoseKey
from animaface2d.core.face import FacePose
from animaface2d.core.auto_motion import MODES,MotionSettings,mix_poses
from animaface2d.core.expression_library import EXPRESSIONS,MOVEMENTS,expression_pose,movement_keys
from animaface2d.io.voice_profile import voice_profile
from animaface2d.io.clip_audio import add_voice,edit_voice,mixed_wav
from animaface2d.core.clips import RATE,VoiceClip,MotionClip
from animaface2d.core.direction import LABELS
from animaface2d.ui.direction_dialog import DirectionDialog,DirectionScriptDialog
from animaface2d.core.viseme import SHAPES,LipTrack
from animaface2d.core.errors import ProjectError
from animaface2d.io.lipsync import MAX_WAV_BYTES,read_pcm
from animaface2d.ui.lipsync_dialog import LipSyncDialog
from animaface2d.ui.stage import qimage_from_pil
from animaface2d.engine.adjustments import render_preview
from animaface2d.core.image_adjustments import Crop
from animaface2d.app.controller import _render_errors

class Tracks(QWidget):
    seek=Signal(float)
    edit=Signal(float,int)
    direction_range=Signal(float,float)
    def __init__(self):
        super().__init__();self.timeline=None;self.position=0.;self.zoom=100;self.waveform=[];self.setMinimumHeight(184);self._direction_start=None
    def configure(self,timeline,audio):
        self.timeline=timeline;self.waveform=[]
        if audio:
            with wave.open(BytesIO(audio),"rb") as f:
                n=f.getnframes();w=f.getsampwidth();c=f.getnchannels()
                # Peak envelope, bounded to 2000 bins (sample conversion on each bin).
                size=max(1,n//2000)
                for _ in range(0,n,size):
                    raw=f.readframes(size)
                    if w==1: peak=np.max(np.abs(np.frombuffer(raw,np.uint8).astype(float)-128))/128
                    elif w==2: peak=np.max(np.abs(np.frombuffer(raw,"<i2").astype(float)))/32768
                    elif w==4: peak=np.max(np.abs(np.frombuffer(raw,"<i4").astype(float)))/2147483648
                    else:
                        a=np.frombuffer(raw,np.uint8).reshape(-1,3).astype(np.int32);x=a[:,0]|a[:,1]<<8|a[:,2]<<16
                        peak=np.max(np.abs((x^8388608)-8388608))/8388608
                    self.waveform.append(float(peak))
        self.resize_track()
    def resize_track(self):
        self.setMinimumWidth(max(500,100+round((self.timeline.lip.duration if self.timeline else 1)*self.zoom)))
        self.update()
    def set_position(self,time):
        previous=int(self.x(self.position));self.position=time;current=int(self.x(time))
        self.update(previous-2,0,5,self.height());self.update(current-2,0,5,self.height())
    def x(self,t):return 100+t*self.zoom
    def _time(self,event):return max(0,min(self.timeline.lip.duration,(event.position().x()-100)/self.zoom))
    def mousePressEvent(self,event):
        if self.timeline:
            self._direction_start=self._time(event) if int(event.position().y())//23==7 else None
            self.seek.emit(self._time(event))
    def mouseReleaseEvent(self,event):
        if self.timeline and self._direction_start is not None:
            a,b=sorted((self._direction_start,self._time(event)));self._direction_start=None
            if b-a>=.03:self.direction_range.emit(a,b)
    def mouseDoubleClickEvent(self,event):
        if self.timeline:self.edit.emit(self._time(event),int(event.position().y())//23)
    def paintEvent(self,event):
        p=QPainter(self);p.fillRect(event.rect(),QColor("#222934"));p.setPen(QColor("#cbd4e1"))
        left=max(0.,(event.rect().left()-100)/self.zoom);right=max(0.,(event.rect().right()-100)/self.zoom)
        margin=30/self.zoom;left=max(0.,left-margin);right+=margin
        for i,label in enumerate(("Tempo","Voz","Visemas","Expressões","Movimentos","Automático","Clipes mov.","Direção facial")):
            p.setPen(QColor("#cbd4e1"));p.drawText(5,i*23+16,label)
            p.setPen(QColor("#3c4653"));p.drawLine(0,(i+1)*23,self.width(),(i+1)*23)
        p.setPen(QColor("#cbd4e1"))
        t=self.timeline
        if not t:return
        step=max(1,int(70/self.zoom)+1)
        for sec in range(max(0,int(left)//step*step),min(int(t.lip.duration),int(right))+1,step):
            x=int(self.x(sec));p.drawText(x,16,str(sec)+"s")
        for c in t.clips:
            if c.end/RATE<left or c.start/RATE>right:continue
            x=int(self.x(c.start/RATE));w=max(1,int(self.x(c.end/RATE))-x)
            p.fillRect(x,24,w-1,21,QColor("#344c50"));p.setPen(QColor("#94d0c1"));p.drawRect(x,24,w-1,21)
            if w>42:p.drawText(x+3,34,c.name[:max(1,w//7)])
        p.setPen(QColor("#80cbb4"))
        count=len(self.waveform)
        a=max(0,int(left/t.lip.duration*count));b=min(count,int(right/t.lip.duration*count)+1)
        for i in range(a,b):
            peak=self.waveform[i]
            x=int(self.x(i*t.lip.duration/max(1,len(self.waveform))));h=round(10*peak);p.drawLine(x,34-h,x,34+h)
        segments=t.lip.segments
        a=max(0,bisect_left(segments,left,key=lambda s:s.end));b=bisect_right(segments,right,key=lambda s:s.start)
        for s in segments[a:b]:
            x=int(self.x(s.start));w=max(1,int(self.x(s.end))-x)
            p.fillRect(x,47,w-1,20,QColor("#394f70") if s.viseme!="REST" else QColor("#343941"))
            if w>24:p.drawText(x+2,62,s.viseme)
        for row,keys in ((3,t.expressions),(4,t.movements)):
            a=bisect_left(keys,left,key=lambda k:k.time);b=bisect_right(keys,right,key=lambda k:k.time)
            for k in keys[a:b]:
                x=int(self.x(k.time));p.fillRect(x-3,row*23+5,7,13,QColor("#e4b96a"))
        if t.motion.mode!="lip" and t.voice.levels:
            p.setPen(QColor("#77b5df"))
            for i in range(max(0,int(left*20)),min(len(t.voice.levels),int(right*20)+1)):
                level=t.voice.levels[i]
                x=int(self.x(i/20));h=round(20*max(0.,level-t.motion.threshold)*t.motion.strength)
                if x<=self.x(t.lip.duration):p.drawLine(x,136-h,x,136)
        for c in t.motion_clips:
            if c.end<left or c.start>right:continue
            x=int(self.x(c.start));w=max(1,int(self.x(c.end))-x)
            p.fillRect(x,139,w-1,20,QColor("#70523e"));p.setPen(QColor("#f3d0a8"))
            if w>30:p.drawText(x+3,154,c.name[:max(1,w//7)])
        for c in t.direction:
            if c.end<left or c.start>right:continue
            x=int(self.x(c.start));w=max(1,int(self.x(c.end))-x)
            p.fillRect(x,162,w-1,20,QColor("#654b86") if c.source!="estimated" else QColor("#846b38"))
            p.setPen(QColor("#f0e5ff"))
            if w>25:p.drawText(x+3,177,LABELS[c.tag][:max(1,w//7)])
        p.setPen(QPen(QColor("#ff7272"),2));x=int(self.x(self.position));p.drawLine(x,0,x,184)

class TimelinePanel(QWidget):
    def __init__(self,window):
        super().__init__(window)
        self.window=window;self.controller=window._controller;self.current=None;self.raw=None
        self._temp=TemporaryDirectory(prefix="af2d-timeline-");self.clipboard=None;self.source=None;self.mesh=None;self.adjustments=None;self._last_pose=None
        self.player=QMediaPlayer(self);self.output=QAudioOutput(self);self.player.setAudioOutput(self.output)
        self.player.errorOccurred.connect(self.audio_error)
        self.player.mediaStatusChanged.connect(self.media_status)
        layout=QVBoxLayout(self);layout.setContentsMargins(6,4,6,4);layout.setSpacing(4);row=QHBoxLayout();layout.addLayout(row)
        self.load=self.button(row,"Voz / gravar…",self.import_voice);self.clear=self.button(row,"Limpar",self.clear_track)
        self.play=self.button(row,"Reproduzir",self.toggle);self.play.setProperty("primary",True);self.button(row,"|◀",lambda:self.seek(0))
        self.button(row,"−1 q.",lambda:self.step(-1));self.button(row,"+1 q.",lambda:self.step(1))
        self.fps=QSpinBox();self.fps.setRange(1,60);self.fps.setValue(30);self.fps.setSuffix(" fps");self.fps.valueChanged.connect(lambda v:self.change(fps=v));row.addWidget(self.fps)
        self.intensity=QDoubleSpinBox();self.intensity.setRange(0,1);self.intensity.setSingleStep(.1);self.intensity.setPrefix("Lábios ");self.intensity.valueChanged.connect(lambda v:self.change(intensity=v));row.addWidget(self.intensity)
        self.zoom=QSpinBox();self.zoom.setRange(20,400);self.zoom.setValue(100);self.zoom.setSuffix(" px/s");row.addWidget(self.zoom)
        self.status=QLabel("Configure um rosto.");self.status.setTextFormat(Qt.TextFormat.PlainText);row.addWidget(self.status,1)
        motionrow=QHBoxLayout();layout.addLayout(motionrow)
        self.mode=QComboBox()
        for name,label in MODES.items():self.mode.addItem(label,name)
        self.mode.currentIndexChanged.connect(self.set_mode);motionrow.addWidget(self.mode)
        self.auto_settings=self.button(motionrow,"Auto movimento…",self.edit_motion_settings)
        self.expression_button=self.button(motionrow,"Expressões…",self.expression_library)
        self.movement_button=self.button(motionrow,"Movimentos…",self.movement_library)
        self.reanalyze_button=self.button(motionrow,"Reanalisar voz…",self.reanalyze_voice)
        self.voice_clips_button=self.button(motionrow,"Clipes de voz…",self.voice_clips_dialog)
        self.motion_clips_button=self.button(motionrow,"Clipes mov.…",self.motion_clips_dialog)
        motionrow.addStretch(1)
        self.tracks=Tracks();self.tracks.seek.connect(self.seek);self.tracks.edit.connect(self.edit_at);self.tracks.direction_range.connect(self.edit_direction_range);self.zoom.valueChanged.connect(self.set_zoom)
        area=QScrollArea();area.setWidgetResizable(True);area.setWidget(self.tracks);area.setMinimumHeight(190);layout.addWidget(area)
        keys=QHBoxLayout();layout.addLayout(keys);self.kind=QComboBox();self.kind.addItems(["Expressões","Movimentos"]);keys.addWidget(self.kind)
        self.key_buttons=[self.button(keys,"Editar chave",self.edit_key),self.button(keys,"Copiar chave",self.copy_key),
                          self.button(keys,"Colar chave",self.paste_key),self.button(keys,"Remover chave",self.remove_key)]
        self.direction_button=self.button(keys,"Direção Facial…",self.edit_direction)
        self.script_button=self.button(keys,"Roteiro…",self.edit_direction_script)
        keys.addStretch(1);self.direction_button.setToolTip("Arraste na trilha Direção facial para marcar um intervalo.")
        self.timer=QTimer(self);self.timer.setInterval(30);self.timer.timeout.connect(self.tick);self.player.playbackStateChanged.connect(self._playback_changed)
        for sequence, handler in (("Space",self.toggle),(",",lambda:self.stop()),("Left",lambda:self.step(-1)),("Right",lambda:self.step(1))):
            shortcut=QShortcut(QKeySequence(sequence),self.tracks)
            shortcut.setContext(Qt.ShortcutContext.WidgetShortcut);shortcut.activated.connect(handler)
        self.tracks.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
    def button(self,row,text,fn):
        b=QPushButton(text);b.clicked.connect(fn);row.addWidget(b);return b
    def audio_error(self,_,message):
        self.window._errors.record("timeline áudio",ProjectError(message))
        self.status.setText("Áudio: "+message)
    def media_status(self,status):
        if status==QMediaPlayer.MediaStatus.EndOfMedia and self.current:self.draw(self.current.lip.duration)
    def _release_player(self,recreate=False):
        # Qt Multimedia can retain a Windows file handle after setSource(empty).
        # Destroy the backend synchronously before replacing/deleting the WAV.
        self.timer.stop()
        if self.player is not None:
            self.player.stop()
            delete_qobject(self.player)
            self.player=None
        if recreate:
            self.player=QMediaPlayer(self);self.player.setAudioOutput(self.output)
            self.player.errorOccurred.connect(self.audio_error)
            self.player.mediaStatusChanged.connect(self.media_status)
            self.player.playbackStateChanged.connect(self._playback_changed)
    def shutdown(self):
        self._release_player()
        self._temp.cleanup()
    def report(self,exc):
        self.window._report("Timeline","timeline",exc)
    def refresh(self):
        project=self.controller.project;t=project.timeline;raw=project.audio_wav
        active=self.window._active_layer();self.load.setEnabled(bool(active and active.face_rig));self.clear.setEnabled(t is not None)
        enabled=bool(t and active and t.layer_id==active.id and active.face_rig)
        self.play.setEnabled(enabled)
        if raw is not self.raw or (t and self.current and t.clips!=self.current.clips):
            self._release_player(recreate=True)
            self.raw=raw
            play_raw=None
            if raw:
                try:
                    path=Path(self._temp.name)/"voice.wav";play_raw=mixed_wav(t,raw);path.write_bytes(play_raw);self.player.setSource(QUrl.fromLocalFile(str(path)))
                except OSError as exc:
                    self.report(exc)
            self.tracks.position=0.;self.tracks.configure(t,play_raw if raw else None)
        elif t != self.current:
            self.tracks.timeline=t;self.tracks.resize_track()
        self.current=t
        self.mode.blockSignals(True);self.mode.setCurrentIndex(self.mode.findData(t.motion.mode if t else "lip"));self.mode.blockSignals(False)
        for widget in (self.mode,self.auto_settings,self.expression_button,self.movement_button,self.reanalyze_button,self.voice_clips_button,self.motion_clips_button,self.direction_button,self.script_button,self.kind,self.fps,self.intensity,*self.key_buttons):
            widget.setEnabled(enabled)
        if not enabled:self.player.pause()
        self.invalidate_render()
        self.fps.blockSignals(True);self.intensity.blockSignals(True)
        self.fps.setValue(t.fps if t else 30);self.intensity.setValue(t.intensity if t else 1)
        self.fps.blockSignals(False);self.intensity.blockSignals(False)
        self.status.setText("Selecione o personagem da timeline." if t and not enabled else ("Duplo clique para editar." if t else "Importe ou grave voz."))
    def import_voice(self):
        layer=self.window._active_layer()
        if not layer or not layer.face_rig:return
        if self.current and self.current.layer_id!=layer.id:
            self.status.setText("Selecione o personagem da timeline ou limpe a timeline.");return
        self.player.pause()
        try:
            dlg=LipSyncDialog(self.controller,layer.face_rig,self.controller.face_editor_source(layer.id),self.window._errors,self)
            if self.current:dlg.setWindowTitle("Adicionar clipe de voz — modo da timeline preservado")
            if dlg.exec()==QDialog.DialogCode.Accepted:
                with open(dlg.audio_path,"rb") as f: raw=f.read(MAX_WAV_BYTES+1)
                if self.current:
                    t,bank=add_voice(self.current,self.raw,dlg.track,raw,dlg.audio_label,new_has_lips=dlg.has_lips,new_direction=dlg.direction)
                    self.controller.set_timeline(t,bank)
                else:self.controller.set_timeline(Timeline(layer.id,dlg.track,sha256(raw).hexdigest(),motion=MotionSettings(mode=dlg.mode.currentData()),voice=dlg.profile,has_lips=dlg.has_lips,direction=dlg.direction),raw)
                self.refresh();self.window._refresh();self.seek(0)
            dlg.deleteLater()
        except (OSError,ProjectError) as exc:self.report(exc)
    def set_mode(self):
        if not self.current:return
        mode=self.mode.currentData()
        if not self.current.has_lips and mode!="listen":
            self.status.setText("Reanalise a voz antes de ativar a fala.")
            self.mode.blockSignals(True);self.mode.setCurrentIndex(self.mode.findData("listen"));self.mode.blockSignals(False);return
        profile=self.current.voice
        if not profile.levels and mode!="lip":
            try:
                samples,duration=read_pcm(mixed_wav(self.current,self.raw));profile=voice_profile(samples,duration)
            except ProjectError as exc:self.report(exc);return
        self.change(motion=replace(self.current.motion,mode=mode),voice=profile)
    def reanalyze_voice(self):
        if not self.current or not self.raw:return
        if QMessageBox.question(self,"Reanalisar voz","As correções de visemas serão substituídas; chaves manuais serão preservadas. Marcações válidas de um novo roteiro substituem a direção facial existente. Desfazer está disponível.") != QMessageBox.StandardButton.Yes:return
        layer=self.window._active_layer()
        if not layer or layer.id!=self.current.layer_id:return
        self.player.pause()
        try:
            dlg=LipSyncDialog(self.controller,layer.face_rig,self.controller.face_editor_source(layer.id),self.window._errors,self)
            dlg.mode.setCurrentIndex(dlg.mode.findData("talk"))
            path=Path(self._temp.name)/"reanalyze.wav";path.write_bytes(mixed_wav(self.current,self.raw))
            dlg.audio_path=str(path);dlg.retry.setEnabled(True);dlg.status.setText("Escolha idioma, modo, modelo e roteiro; clique Reanalisar.")
            if dlg.exec()==QDialog.DialogCode.Accepted:
                kwargs={}
                if dlg.has_script_marks and dlg.direction:
                    kwargs["direction"]=dlg.direction
                self.change(lip=dlg.track,voice=dlg.profile,has_lips=dlg.has_lips,motion=replace(self.current.motion,mode=dlg.mode.currentData()),**kwargs)
            dlg.deleteLater()
        except (OSError,ProjectError) as exc:self.report(exc)
    def edit_motion_settings(self):
        if not self.current:return
        dialog=QDialog(self);dialog.setWindowTitle("Movimento automático");form=QFormLayout(dialog);controls={}
        for name,label in (("strength","Intensidade"),("threshold","Limiar de voz"),("smoothing","Suavização"),("head","Cabeça"),("eyes","Olhos"),("brows","Sobrancelhas")):
            c=QDoubleSpinBox();c.setRange(0,1);c.setSingleStep(.05);c.setValue(getattr(self.current.motion,name));form.addRow(label,c);controls[name]=c
        blink=QCheckBox("Piscadas automáticas");blink.setChecked(self.current.motion.blink);form.addRow(blink)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);form.addRow(buttons)
        if dialog.exec():self.change(motion=replace(self.current.motion,blink=blink.isChecked(),**{n:c.value() for n,c in controls.items()}))
    def expression_library(self):
        if not self.current:return
        dialog=QDialog(self);dialog.setWindowTitle("Biblioteca de expressões");form=QFormLayout(dialog)
        primary=QComboBox();primary.addItems(list(EXPRESSIONS));form.addRow("Expressão",primary)
        strength=QDoubleSpinBox();strength.setRange(0,1);strength.setSingleStep(.1);strength.setValue(1);form.addRow("Intensidade",strength)
        secondary=QComboBox();secondary.addItems(["Nenhuma",*EXPRESSIONS]);form.addRow("Combinar com",secondary)
        blend=QDoubleSpinBox();blend.setRange(0,1);blend.setSingleStep(.1);blend.setValue(.5);form.addRow("Intensidade secundária",blend)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);form.addRow(buttons)
        if dialog.exec():
            pose=expression_pose(primary.currentText(),strength.value(),secondary.currentText() if secondary.currentIndex() else None,blend.value())
            self.kind.setCurrentIndex(0);self.put(pose)
    def movement_library(self):
        if not self.current:return
        start=self.key_time();available=self.current.lip.duration-start
        if available<.05:self.status.setText("Sem duração disponível após o cursor.");return
        dialog=QDialog(self);dialog.setWindowTitle("Biblioteca de movimentos");form=QFormLayout(dialog)
        name=QComboBox();name.addItems(list(MOVEMENTS));form.addRow("Movimento",name)
        duration=QDoubleSpinBox();duration.setRange(.05,available);duration.setValue(min(1.,available));duration.setSingleStep(.1);form.addRow("Duração (s)",duration)
        strength=QDoubleSpinBox();strength.setRange(0,1);strength.setValue(1.);strength.setSingleStep(.1);form.addRow("Intensidade",strength)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);form.addRow(buttons)
        as_clip=QCheckBox("Inserir como clipe independente");as_clip.setChecked(True);form.insertRow(3,as_clip)
        if dialog.exec():
            if as_clip.isChecked():self.change(motion_clips=self.current.motion_clips+(MotionClip(name.currentText(),start,min(available,duration.value()),strength.value()),))
            else:self.insert_movement(name.currentText(),start,min(available,duration.value()),strength.value())
    def insert_movement(self,name,start,duration,strength):
        if not self.current:return
        try:
            generated=movement_keys(name,start,duration,strength,self.current.lip.duration)
            # Mescla com a trilha existente sem apagar chaves fora do intervalo.
            from animaface2d.core.timeline import interpolate
            old=self.current.movements
            times=sorted(set(k.time for k in generated)|set(k.time for k in old))
            keys=tuple(PoseKey(t,mix_poses(interpolate(old,t),interpolate(generated,t))) if start<=t<=generated[-1].time else PoseKey(t,interpolate(old,t)) for t in times)
            self.change(movements=keys)
        except ProjectError as exc:self.report(exc)
    def voice_clips_dialog(self,index=0):
        if not self.current:return
        clips=self.current.clips or (VoiceClip("Voz original",0,0,round(self.current.lip.duration*RATE)),)
        dialog=QDialog(self);dialog.setWindowTitle("Clipes de voz");form=QFormLayout(dialog)
        choice=QComboBox()
        for c in clips:choice.addItem(f"{c.name} — {c.start/RATE:.3f}–{c.end/RATE:.3f} s")
        choice.setCurrentIndex(max(0,min(index,len(clips)-1)));form.addRow("Clipe",choice)
        operation=QComboBox();operation.addItems(["Mover","Duplicar","Dividir no cursor","Recortar","Remover"]);form.addRow("Operação",operation)
        position=QDoubleSpinBox();position.setDecimals(3);position.setRange(0,180);position.setValue(clips[choice.currentIndex()].start/RATE);form.addRow("Nova posição (s)",position)
        a=QDoubleSpinBox();b=QDoubleSpinBox()
        for ctrl in (a,b):ctrl.setDecimals(3);ctrl.setRange(0,180)
        b.setValue(clips[choice.currentIndex()].frames/RATE);form.addRow("Recorte início relativo (s)",a);form.addRow("Recorte fim relativo (s)",b)
        def selected(i):
            position.setValue(clips[i].start/RATE);a.setValue(0);b.setValue(clips[i].frames/RATE)
        choice.currentIndexChanged.connect(selected)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);form.addRow(buttons)
        if dialog.exec():
            op=("move","duplicate","split","trim","remove")[operation.currentIndex()]
            if op=="remove" and len(clips)==1:
                if QMessageBox.question(self,"Remover última voz","Limpar toda a timeline?") == QMessageBox.StandardButton.Yes:self.clear_track()
                return
            chosen=clips[choice.currentIndex()]
            try:
                t,raw=edit_voice(self.current,self.raw,choice.currentIndex(),op,position=self.tracks.position if op=="split" else position.value(),trim_start=a.value(),trim_end=min(b.value(),chosen.frames/RATE))
                self.player.pause();self.controller.set_timeline(t,raw);self.refresh();self.window._refresh();self.seek(0)
            except ProjectError as exc:self.report(exc)
    def motion_clips_dialog(self,index=0):
        if not self.current or not self.current.motion_clips:
            self.status.setText("Insira clipes pela biblioteca de movimentos.");return
        clips=self.current.motion_clips;dialog=QDialog(self);dialog.setWindowTitle("Clipes de movimento");form=QFormLayout(dialog)
        choice=QComboBox();choice.addItems([f"{c.name} — {c.start:.2f}s" for c in clips]);choice.setCurrentIndex(max(0,min(index,len(clips)-1)));form.addRow("Clipe",choice)
        operation=QComboBox();operation.addItems(["Editar / mover","Duplicar","Remover"]);form.addRow("Operação",operation)
        start=QDoubleSpinBox();start.setRange(0,self.current.lip.duration);start.setDecimals(3);form.addRow("Posição (s)",start)
        duration=QDoubleSpinBox();duration.setRange(.05,self.current.lip.duration);duration.setDecimals(3);form.addRow("Duração (s)",duration)
        strength=QDoubleSpinBox();strength.setRange(0,1);form.addRow("Intensidade",strength)
        def selected(i):
            c=clips[i];start.setValue(c.start);duration.setValue(c.duration);strength.setValue(c.strength)
        choice.currentIndexChanged.connect(selected);selected(choice.currentIndex())
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);form.addRow(buttons)
        if dialog.exec():
            try:
                result=list(clips);i=choice.currentIndex();op=operation.currentIndex()
                if op==2:result.pop(i)
                else:
                    clip=replace(clips[i],start=start.value(),duration=duration.value(),strength=strength.value())
                    if op==1:result.append(clip)
                    else:result[i]=clip
                self.change(motion_clips=tuple(result))
            except ProjectError as exc:self.report(exc)
    def edit_direction_range(self,start,end):
        if not self.current:return
        self.player.pause()
        dlg=DirectionDialog(self.current,start,end,parent=self)
        if dlg.exec():self.change(direction=dlg.cues)
    def edit_direction(self):
        if not self.current:return
        self.player.pause()
        time=self.tracks.position
        index=next((i for i,c in enumerate(self.current.direction) if c.start<=time<c.end),None)
        dlg=DirectionDialog(self.current,time,index=index,parent=self)
        if dlg.exec():self.change(direction=dlg.cues)
    def edit_direction_script(self):
        if not self.current:return
        self.player.pause()
        dlg=DirectionScriptDialog(self.current,self)
        if dlg.exec():self.change(direction=dlg.cues)
    def clear_track(self):
        if self.current:
            self.controller.set_timeline(None,None);self.refresh();self.window._refresh();self.window._stage.replace_image(self.window._current_image())
    def change(self,**kwargs):
        if not self.current:return
        try:
            self.controller.set_timeline(replace(self.current,**kwargs),self.raw)
            self.refresh();self.window._refresh();self.draw(self.tracks.position)
        except ProjectError as exc:self.report(exc)
    def set_zoom(self,v):self.tracks.zoom=v;self.tracks.resize_track()
    def invalidate_render(self):
        self.source=None;self.mesh=None;self.adjustments=None;self._last_pose=None

    def _playback_changed(self,state):
        playing=state==QMediaPlayer.PlaybackState.PlayingState
        if playing:self.timer.start()
        else:self.timer.stop()
        self.play.setText("Pausar" if playing else "Reproduzir")
    def toggle(self):
        if not self.current or not self.play.isEnabled():return
        if self.player.playbackState()==QMediaPlayer.PlaybackState.PlayingState:self.player.pause()
        else:self.player.play()
    def stop(self):
        self.player.pause();self.seek(0)
    def tick(self):
        if self.player is not None and self.player.playbackState()==QMediaPlayer.PlaybackState.PlayingState:self.draw(self.player.position()/1000)
    def seek(self,time):
        if not self.current:return
        self.player.setPosition(round(time*1000));self.draw(time)
    def step(self,direction):
        if self.current:self.player.pause();self.seek(max(0,min(self.current.lip.duration,(round(self.tracks.position*self.current.fps)+direction)/self.current.fps)))
    def draw(self,time):
        t=self.current;layer=self.window._active_layer()
        if not t or not layer or layer.id!=t.layer_id or not layer.face_rig or self.window._stage.crop_mode:return
        try:
            if self.source is None:
                self.source=self.controller.face_editor_source(layer.id,max_side=512)
                self.mesh=self.controller.face_mesh(layer.face_rig)
                self.adjustments=layer.adjustments
                if layer.adjustments.crop is not None:
                    original=self.controller.project.asset(layer.asset_id)
                    c=layer.adjustments.crop; sx=self.source.width/original.width;sy=self.source.height/original.height
                    x=min(self.source.width-1,round(c.x*sx));y=min(self.source.height-1,round(c.y*sy))
                    right=min(self.source.width,max(x+1,round((c.x+c.width)*sx)))
                    bottom=min(self.source.height,max(y+1,round((c.y+c.height)*sy)))
                    self.adjustments=replace(self.adjustments,crop=Crop(x,y,right-x,bottom-y))
            if time == self.tracks.position and self.player.playbackState()==QMediaPlayer.PlaybackState.PlayingState:return
            self.tracks.set_position(time)
            pose=t.pose_at(time)
            if pose!=self._last_pose:
                with _render_errors():
                    image=render_preview(self.mesh.render(self.source,pose),self.adjustments,512)
                self.window._stage.replace_image(qimage_from_pil(image),preserve_extent=True)
                self._last_pose=pose
            self.status.setText(f"{time:.2f} / {t.lip.duration:.2f} s • quadro {round(time*t.fps)}")
        except ProjectError as exc:self.player.pause();self.report(exc)
    def channel(self):return ("expressions","movements")[self.kind.currentIndex()]
    def key_time(self):return min(self.current.lip.duration,round(self.tracks.position*self.current.fps)/self.current.fps)
    def selected(self):
        return next((k for k in getattr(self.current,self.channel()) if abs(k.time-self.key_time())<1e-6),None) if self.current else None
    def put(self,pose):
        if not self.current:return
        time=self.key_time();channel=self.channel()
        keys=[k for k in getattr(self.current,channel) if abs(k.time-time)>1e-6]+[PoseKey(time,pose)]
        self.change(**{channel:tuple(sorted(keys,key=lambda k:k.time))})
    def edit_key(self):
        if not self.current:return
        previous=self.selected();pose=previous.pose if previous else FacePose()
        dialog=QDialog(self);dialog.setWindowTitle("Chave facial");form=QFormLayout(dialog);controls={}
        names=("smile","brows","blink_left","blink_right","mouth_open","mouth_round","mouth_wide") if self.kind.currentIndex()==0 else ("turn","tilt","gaze_left_x","gaze_left_y","gaze_right_x","gaze_right_y","blink_left","blink_right","brows")
        for name in names:
            control=QDoubleSpinBox();control.setRange(0 if name in ("blink_left","blink_right","mouth_open","mouth_round","mouth_wide") else -1,1);control.setSingleStep(.1);control.setValue(getattr(pose,name));form.addRow(name,control);controls[name]=control
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);form.addRow(buttons)
        if dialog.exec():self.put(replace(pose,**{n:c.value() for n,c in controls.items()}))
    def copy_key(self):
        key=self.selected()
        if key:self.clipboard=(self.channel(),key.pose);self.status.setText("Chave copiada.")
    def paste_key(self):
        if self.clipboard and self.current and self.clipboard[0]==self.channel():self.put(self.clipboard[1])
    def remove_key(self):
        key=self.selected()
        if key:self.change(**{self.channel():tuple(k for k in getattr(self.current,self.channel()) if k!=key)})
    def edit_at(self,time,row):
        if not self.current:return
        self.player.pause();self.seek(time)
        if row==7:self.edit_direction()
        elif row==1:
            self.voice_clips_dialog(next((i for i,c in enumerate(self.current.clips) if c.start/RATE<=time<c.end/RATE),0))
        elif row==6:
            self.motion_clips_dialog(next((i for i,c in enumerate(self.current.motion_clips) if c.start<=time<c.end),0))
        elif row in (3,4):self.kind.setCurrentIndex(row-3);self.edit_key()
        elif row==5:self.edit_motion_settings()
        elif row==2:
            segs=list(self.current.lip.segments)
            for i,s in enumerate(segs):
                if s.start<=time<s.end:
                    variants=list(SHAPES)+["Dividir aqui","Alterar fim (fronteira seguinte)"]
                    v,ok=QInputDialog.getItem(self,"Editar visema","Visema ou operação",variants,variants.index(s.viseme),False)
                    if ok:
                        if v=="Dividir aqui":
                            if not s.start+.001<time<s.end-.001:return
                            segs[i:i+1]=[replace(s,end=time),replace(s,start=time)]
                        elif v=="Alterar fim (fronteira seguinte)":
                            if i+1>=len(segs) or abs(segs[i+1].start-s.end)>1e-6:return
                            nxt=segs[i+1]
                            if nxt.end-s.start<=.004:return
                            b,accepted=QInputDialog.getDouble(self,"Duração","Fim (segundos)",s.end,s.start+.001,nxt.end-.001,3)
                            if not accepted:return
                            segs[i:i+2]=[replace(s,end=b),replace(nxt,start=b)]
                        else:segs[i]=replace(s,viseme=v)
                        self.change(lip=LipTrack(self.current.lip.duration,tuple(segs)))
                    break
