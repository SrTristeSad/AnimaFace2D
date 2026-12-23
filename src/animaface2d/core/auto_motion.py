"""Movimentos faciais 2D determinísticos a partir da energia real da voz."""
from dataclasses import dataclass, fields
from math import sin, pi, isfinite
from animaface2d.core.face import FacePose
from animaface2d.core.errors import ProjectDataError

MODES = {"talk":"Falar", "listen":"Escutar", "lip":"Apenas Lip-sync"}
LEVEL_RATE = 20
MAX_LEVELS = 3601

def unit(value):
    return max(0., min(1.,value))

def mix_poses(*poses):
    """Soma parâmetros independentes com saturação e máxima piscada."""
    result = {}
    for f in fields(FacePose):
        values = [getattr(p,f.name) for p in poses]
        low = 0 if f.name in ("mouth_open","mouth_round","mouth_wide","blink_left","blink_right") else -1
        result[f.name] = max(low,min(1.,max(values,default=0.) if f.name.startswith("blink_") else sum(values)))
    return FacePose(**result)

@dataclass(frozen=True)
class MotionSettings:
    mode: str = "lip"
    strength: float = .65
    threshold: float = .12
    smoothing: float = .65
    blink: bool = True
    head: float = 1.
    eyes: float = 1.
    brows: float = 1.

    def __post_init__(self):
        if self.mode not in MODES or type(self.blink) is not bool:
            raise ProjectDataError("Modo automático inválido.")
        for name in ("strength","threshold","smoothing","head","eyes","brows"):
            value=getattr(self,name)
            if type(value) not in (float,int) or not isfinite(value) or not 0<=value<=1:
                raise ProjectDataError("Configuração de movimento inválida: "+name)

@dataclass(frozen=True)
class VoiceProfile:
    """Envelope normalizado a 20Hz, calculado uma vez e salvo no projeto."""
    levels: tuple[float,...] = ()

    def __post_init__(self):
        if (not isinstance(self.levels,tuple) or len(self.levels)>MAX_LEVELS or
            any(type(x) not in (int,float) or not isfinite(x) or not 0<=x<=1 for x in self.levels)):
            raise ProjectDataError("Perfil de voz inválido.")

    def at(self,time):
        if not self.levels:return 0.
        x=max(0.,min(len(self.levels)-1,time*LEVEL_RATE))
        i=int(x);f=x-i
        return self.levels[i]*(1-f)+self.levels[min(i+1,len(self.levels)-1)]*f

    def smooth_at(self,time,smoothing):
        # Média triangular simétrica: independente da direção de busca e do FPS.
        radius=1+round(smoothing*4)
        weights=[radius+1-abs(i) for i in range(-radius,radius+1)]
        return sum(w*self.at(time+i/LEVEL_RATE) for i,w in zip(range(-radius,radius+1),weights))/sum(weights)

def automatic_pose(profile, settings, time):
    if settings.mode=="lip" or not profile.levels:return FacePose()
    delay=.18 if settings.mode=="listen" else 0.
    t=max(0.,time-delay)
    level=profile.smooth_at(t,settings.smoothing)
    activity=unit((level-settings.threshold)/max(.01,1-settings.threshold))
    previous=profile.smooth_at(max(0.,t-.16),settings.smoothing)
    accent=unit((level-previous)*3.5)*activity
    # Sem qualquer abertura automática de mandíbula: a trilha labial tem prioridade.
    k=settings.strength
    talk=settings.mode=="talk"
    phase=2*pi*time
    turn=(.13*sin(phase*.43)*activity+.10*accent)*k if talk else .08*sin(phase*.31)*activity*k
    tilt=(.10*sin(phase*.70)*activity-.18*accent)*k if talk else (-.22*accent+.04*sin(phase*.6)*activity)*k
    gaze=(.08*sin(phase*.26)*activity)*k
    brow=(.28*activity+.30*accent)*k if talk else (.13*activity+.22*accent)*k
    blink=0.
    if settings.blink:
        # Intervalos alternados sem estado aleatório (busca/reprodução/exportação iguais).
        cycle=time%8.1
        for center in (2.4,6.15):
            d=abs(cycle-center)
            if d<.12:blink=max(blink,(.5+.5*sin(pi*(.5-d/.12)))*unit(k/.65))
    return FacePose(turn=turn*settings.head,tilt=tilt*settings.head,brows=brow*settings.brows,
                    gaze_left_x=gaze*settings.eyes,gaze_right_x=gaze*settings.eyes,
                    gaze_left_y=-.04*activity*k*settings.eyes,gaze_right_y=-.04*activity*k*settings.eyes,
                    blink_left=blink,blink_right=blink)
