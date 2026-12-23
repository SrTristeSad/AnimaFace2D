"""Captura PCM real pelo dispositivo Qt, sem serviço externo."""
import wave
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtMultimedia import QAudioSource, QAudioFormat, QMediaDevices, QtAudio
from animaface2d.core.errors import ProjectDataError

class MicrophoneRecorder(QObject):
    failed = Signal(str)
    finished = Signal(str)
    def __init__(self,parent=None):
        super().__init__(parent)
        self.source=None; self.device=None; self.data=bytearray()
        self.timer=QTimer(self); self.timer.setInterval(50); self.timer.timeout.connect(self._read)
    @property
    def active(self): return self.source is not None
    def start(self,path):
        if self.active: raise ProjectDataError("Gravação já em andamento.")
        mic=QMediaDevices.defaultAudioInput()
        if mic.isNull(): raise ProjectDataError("Nenhum microfone disponível.")
        fmt=QAudioFormat();fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        for rate,channels in ((16000,1),(48000,1),(44100,1),(48000,2),(44100,2)):
            fmt.setSampleRate(rate);fmt.setChannelCount(channels)
            if mic.isFormatSupported(fmt): break
        else: raise ProjectDataError("Microfone sem formato PCM int16 compatível.")
        self.path=str(path);self.rate=rate;self.channels=channels;self.data.clear()
        self.source=QAudioSource(mic,fmt,self);self.device=self.source.start()
        if self.device is None or self.source.error()!=QtAudio.Error.NoError:
            self.cancel();raise ProjectDataError("Não foi possível iniciar o microfone.")
        self.timer.start()
    def _read(self):
        if not self.active:return
        if self.source.error()!=QtAudio.Error.NoError:
            self.cancel();self.failed.emit("Falha durante a captura do microfone.");return
        limit=self.rate*self.channels*2*180
        self.data.extend(bytes(self.device.read(min(limit-len(self.data),self.device.bytesAvailable()))))
        if len(self.data)>=limit:self.stop()
    def stop(self):
        if not self.active:return
        self.timer.stop()
        limit=self.rate*self.channels*2*180
        self.data.extend(bytes(self.device.read(min(limit-len(self.data),self.device.bytesAvailable()))))
        self.source.stop();self.source.deleteLater();self.source=None;self.device=None
        try:
            write_pcm(self.path,self.data,self.rate,self.channels)
        except (OSError,ProjectDataError) as exc:self.failed.emit(str(exc))
        else:self.finished.emit(self.path)
        finally:self.data.clear()
    def cancel(self):
        self.timer.stop()
        if self.source:
            self.source.stop();self.source.deleteLater()
        self.source=None;self.device=None;self.data.clear()

def write_pcm(path,data,rate,channels):
    frame=channels*2; n=len(data)//frame*frame
    if not n:raise ProjectDataError("Nenhum áudio capturado.")
    with wave.open(str(path),"wb") as f:
        f.setnchannels(channels);f.setsampwidth(2);f.setframerate(rate);f.writeframes(data[:n])
