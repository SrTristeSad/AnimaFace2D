"""Timeline inferior editável; áudio é o relógio da reprodução."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
import wave
import numpy as np
from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QShortcut, QKeySequence
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QLabel,QScrollArea,
    QComboBox,QSpinBox,QDoubleSpinBox,QInputDialog,QDialog,QFormLayout,QDialogButtonBox,QMessageBox)
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
from animaface2d.core.timeline import Timeline,PoseKey
from animaface2d.core.face import FacePose
from animaface2d.core.viseme import SHAPES,LipTrack
from animaface2d.core.errors import ProjectError
from animaface2d.io.lipsync import MAX_WAV_BYTES
from animaface2d.ui.lipsync_dialog import LipSyncDialog
from animaface2d.ui.stage import qimage_from_pil
from animaface2d.engine.adjustments import render_preview
from animaface2d.core.image_adjustments import Crop
from animaface2d.app.controller import _render_errors

class Tracks(QWidget):
    seek=Signal(float)
    edit=Signal(float,int)
    def __init__(self):
        super().__init__();self.timeline=None;self.position=0.;self.zoom=100;self.waveform=[];self.setMinimumHeight(115)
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
    def x(self,t):return 100+t*self.zoom
    def _time(self,event):return max(0,min(self.timeline.lip.duration,(event.position().x()-100)/self.zoom))
    def mousePressEvent(self,event):
        if self.timeline:self.seek.emit(self._time(event))
    def mouseDoubleClickEvent(self,event):
        if self.timeline:self.edit.emit(self._time(event),int(event.position().y())//23)
    def paintEvent(self,event):
        p=QPainter(self);p.fillRect(self.rect(),QColor("#222934"));p.setPen(QColor("#cbd4e1"))
        for i,label in enumerate(("Tempo","Voz","Visemas","Expressões","Movimentos")):
            p.drawText(5,i*23+16,label);p.drawLine(0,(i+1)*23,self.width(),(i+1)*23)
        t=self.timeline
        if not t:return
        step=max(1,int(70/self.zoom)+1)
        for sec in range(0,int(t.lip.duration)+1,step):
            x=int(self.x(sec));p.drawText(x,16,str(sec)+"s")
        p.setPen(QColor("#80cbb4"))
        for i,peak in enumerate(self.waveform):
            x=int(self.x(i*t.lip.duration/max(1,len(self.waveform))));h=round(10*peak);p.drawLine(x,34-h,x,34+h)
        for s in t.lip.segments:
            x=int(self.x(s.start));w=max(1,int(self.x(s.end))-x)
            p.fillRect(x,47,w-1,20,QColor("#394f70") if s.viseme!="REST" else QColor("#343941"))
            if w>24:p.drawText(x+2,62,s.viseme)
        for row,keys in ((3,t.expressions),(4,t.movements)):
            for k in keys:
                x=int(self.x(k.time));p.fillRect(x-3,row*23+5,7,13,QColor("#e4b96a"))
        p.setPen(QPen(QColor("#ff7272"),2));x=int(self.x(self.position));p.drawLine(x,0,x,115)

class TimelinePanel(QWidget):
    def __init__(self,window):
        super().__init__(window)
        self.window=window;self.controller=window._controller;self.current=None;self.raw=None
        self._temp=TemporaryDirectory(prefix="af2d-timeline-");self.clipboard=None;self.source=None;self.mesh=None;self.adjustments=None
        self.player=QMediaPlayer(self);self.output=QAudioOutput(self);self.player.setAudioOutput(self.output)
        self.player.errorOccurred.connect(self.audio_error)
        self.player.mediaStatusChanged.connect(self.media_status)
        layout=QVBoxLayout(self);row=QHBoxLayout();layout.addLayout(row)
        self.load=self.button(row,"Voz / gravar…",self.import_voice);self.clear=self.button(row,"Limpar",self.clear_track)
        self.play=self.button(row,"▶ / pausa",self.toggle);self.button(row,"|◀",lambda:self.seek(0))
        self.button(row,"−1 quadro",lambda:self.step(-1));self.button(row,"+1 quadro",lambda:self.step(1))
        self.fps=QSpinBox();self.fps.setRange(1,60);self.fps.setValue(30);self.fps.setSuffix(" fps");self.fps.valueChanged.connect(lambda v:self.change(fps=v));row.addWidget(self.fps)
        self.intensity=QDoubleSpinBox();self.intensity.setRange(0,1);self.intensity.setSingleStep(.1);self.intensity.setPrefix("Lábios ");self.intensity.valueChanged.connect(lambda v:self.change(intensity=v));row.addWidget(self.intensity)
        self.zoom=QSpinBox();self.zoom.setRange(20,400);self.zoom.setValue(100);self.zoom.setSuffix(" px/s");row.addWidget(self.zoom)
        self.status=QLabel("Configure um rosto.");row.addWidget(self.status,1)
        self.tracks=Tracks();self.tracks.seek.connect(self.seek);self.tracks.edit.connect(self.edit_at);self.zoom.valueChanged.connect(self.set_zoom)
        area=QScrollArea();area.setWidgetResizable(True);area.setWidget(self.tracks);area.setMinimumHeight(140);layout.addWidget(area)
        keys=QHBoxLayout();layout.addLayout(keys);self.kind=QComboBox();self.kind.addItems(["Expressões","Movimentos"]);keys.addWidget(self.kind)
        self.button(keys,"Adicionar / editar chave",self.edit_key);self.button(keys,"Copiar chave",self.copy_key)
        self.button(keys,"Colar chave",self.paste_key);self.button(keys,"Remover chave",self.remove_key)
        keys.addWidget(QLabel("Duplo clique nos visemas ou nas trilhas para editar."),1)
        self.timer=QTimer(self);self.timer.setInterval(30);self.timer.timeout.connect(self.tick);self.timer.start()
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
    def shutdown(self):
        self.player.stop();self.player.setSource(QUrl());self.timer.stop();self._temp.cleanup()
    def report(self,exc):
        self.window._report("Timeline","timeline",exc)
    def refresh(self):
        project=self.controller.project;t=project.timeline;raw=project.audio_wav
        active=self.window._active_layer();self.load.setEnabled(bool(active and active.face_rig));self.clear.setEnabled(t is not None)
        enabled=bool(t and active and t.layer_id==active.id and active.face_rig)
        self.play.setEnabled(enabled)
        if raw is not self.raw:
            self.player.stop();self.player.setSource(QUrl())
            self.raw=raw
            if raw:
                try:
                    path=Path(self._temp.name)/"voice.wav";path.write_bytes(raw);self.player.setSource(QUrl.fromLocalFile(str(path)))
                except OSError as exc:
                    self.report(exc)
            self.tracks.position=0.;self.tracks.configure(t,raw)
        elif t != self.current:
            self.tracks.timeline=t;self.tracks.resize_track()
        self.current=t
        if not enabled:self.player.pause()
        self.source=None;self.mesh=None;self.adjustments=None
        self.fps.blockSignals(True);self.intensity.blockSignals(True)
        self.fps.setValue(t.fps if t else 30);self.intensity.setValue(t.intensity if t else 1)
        self.fps.blockSignals(False);self.intensity.blockSignals(False)
        self.status.setText("Selecione o personagem da timeline." if t and not enabled else ("Duplo clique para editar." if t else "Importe ou grave voz."))
    def import_voice(self):
        layer=self.window._active_layer()
        if not layer or not layer.face_rig:return
        if self.current and QMessageBox.question(self,"Substituir voz","Substituir toda a timeline? A operação pode ser desfeita.") != QMessageBox.StandardButton.Yes:return
        self.player.pause()
        try:
            dlg=LipSyncDialog(self.controller,layer.face_rig,self.controller.face_editor_source(layer.id),self.window._errors,self)
            if dlg.exec()==QDialog.DialogCode.Accepted:
                with open(dlg.audio_path,"rb") as f: raw=f.read(MAX_WAV_BYTES+1)
                self.controller.set_timeline(Timeline(layer.id,dlg.track,sha256(raw).hexdigest()),raw)
                self.refresh();self.window._refresh();self.seek(0)
            dlg.deleteLater()
        except (OSError,ProjectError) as exc:self.report(exc)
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
    def toggle(self):
        if not self.current or not self.play.isEnabled():return
        if self.player.playbackState()==QMediaPlayer.PlaybackState.PlayingState:self.player.pause()
        else:self.player.play()
    def stop(self):
        self.player.pause();self.seek(0)
    def tick(self):
        if self.player.playbackState()==QMediaPlayer.PlaybackState.PlayingState:self.draw(self.player.position()/1000)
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
            self.tracks.position=time;self.tracks.update()
            with _render_errors():
                image=render_preview(self.mesh.render(self.source,t.pose_at(time)),self.adjustments,512)
            self.window._stage.replace_image(qimage_from_pil(image))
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
        names=("smile","brows","blink_left","blink_right","mouth_open") if self.kind.currentIndex()==0 else ("turn","tilt","gaze_left_x","gaze_left_y","gaze_right_x","gaze_right_y")
        for name in names:
            control=QDoubleSpinBox();control.setRange(0 if name in ("blink_left","blink_right","mouth_open") else -1,1);control.setSingleStep(.1);control.setValue(getattr(pose,name));form.addRow(name,control);controls[name]=control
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
        if row in (3,4):self.kind.setCurrentIndex(row-3);self.edit_key()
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
