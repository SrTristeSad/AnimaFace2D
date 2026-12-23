"""Metadados de clipes não destrutivos. O banco de voz usa quadros PCM a 48 kHz."""
from dataclasses import dataclass
from animaface2d.core.errors import ProjectDataError

RATE=48000
MAX_FRAMES=180*RATE
MAX_CLIPS=256

@dataclass(frozen=True)
class VoiceClip:
    name: str
    start: int
    source: int
    frames: int
    def __post_init__(self):
        if (not isinstance(self.name,str) or not 1<=len(self.name)<=200 or
            any(type(v) is not int for v in (self.start,self.source,self.frames)) or
            min(self.start,self.source)<0 or self.frames<1 or max(self.end,self.source+self.frames)>MAX_FRAMES):
            raise ProjectDataError("Clipe de voz inválido.")
    @property
    def end(self):return self.start+self.frames

@dataclass(frozen=True)
class MotionClip:
    name: str
    start: float
    duration: float
    strength: float=1.
    def __post_init__(self):
        from animaface2d.core.expression_library import MOVEMENTS
        if (not isinstance(self.name,str) or self.name not in MOVEMENTS or
            any(type(x) not in (int,float) for x in (self.start,self.duration,self.strength)) or
            not 0<=self.start<180 or not .05<=self.duration<=180-self.start+1e-9 or not 0<=self.strength<=1):
            raise ProjectDataError("Clipe de movimento inválido.")
    @property
    def end(self):return self.start+self.duration
