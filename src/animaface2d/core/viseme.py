"""Visemas articulatórios do AnimaFace2D, com tempo em segundos."""
from dataclasses import dataclass
from bisect import bisect_right
from math import isfinite
from animaface2d.core.face import FacePose
from animaface2d.core.errors import ProjectDataError

# Formas originais, não templates copiados. Abertura, arredondamento, largura.
SHAPES={
    "REST":FacePose(), "MBP":FacePose(),
    "FV":FacePose(mouth_open=.16,mouth_wide=.20),
    "AI":FacePose(mouth_open=.78,mouth_wide=.25),
    "EE":FacePose(mouth_open=.30,mouth_wide=.85),
    "O":FacePose(mouth_open=.58,mouth_round=.70),
    "U":FacePose(mouth_open=.28,mouth_round=1.),
    "L":FacePose(mouth_open=.37,mouth_wide=.20),
    "TH":FacePose(mouth_open=.25,mouth_wide=.30),
    "CH":FacePose(mouth_open=.32,mouth_round=.35),
    "CONS":FacePose(mouth_open=.20,mouth_wide=.18),
}
PHONE_MAP={p:v for v,phones in {
    "REST":"SIL SP SPN NSN +NSN+ <S> </S>",
    "MBP":"M B P", "FV":"F V","AI":"AA AE AH AW AY ER",
    "EE":"EH EY IH IY Y","O":"AO OW OY","U":"UH UW W",
    "L":"L","TH":"TH DH","CH":"CH JH SH ZH",
    "CONS":"D G K N NG R S T Z HH"
}.items() for p in phones.split()}

def phone_viseme(phone):
    return PHONE_MAP.get(phone.upper().rstrip("012"),"CONS")

@dataclass(frozen=True)
class VisemeSegment:
    start:float
    end:float
    phone:str
    viseme:str
    def __post_init__(self):
        if (not isinstance(self.start,(float,int)) or not isinstance(self.end,(float,int)) or
            not isfinite(self.start) or not isfinite(self.end) or not 0<=self.start<self.end<=180 or
            not isinstance(self.phone,str) or len(self.phone)>32 or self.viseme not in SHAPES):
            raise ProjectDataError("Segmento de visema inválido.")

@dataclass(frozen=True)
class LipTrack:
    duration:float
    segments:tuple[VisemeSegment,...]
    def __post_init__(self):
        if not 0<self.duration<=180 or not isinstance(self.segments,tuple) or len(self.segments)>18000:
            raise ProjectDataError("Trilha de visemas inválida.")
        last=0.
        for s in self.segments:
            if not isinstance(s,VisemeSegment) or s.start<last-1e-9 or s.end>self.duration+1e-9:
                raise ProjectDataError("Segmentos sobrepostos ou fora do áudio.")
            last=s.end
    def viseme_at(self,time):
        if not 0<=time<self.duration or not self.segments:return "REST"
        i=bisect_right(self.segments,time,key=lambda s:s.start)-1
        if i<0 or time>=self.segments[i].end:return "REST"
        return self.segments[i].viseme
    def pose_at(self,time):
        if not 0<=time<self.duration or not self.segments:return FacePose()
        i=bisect_right(self.segments,time,key=lambda s:s.start)-1
        if i<0:return FacePose()
        s=self.segments[i]
        if time>=s.end:return FacePose()
        target=SHAPES[s.viseme]
        prev=self.segments[i-1] if i else None
        nxt=self.segments[i+1] if i+1<len(self.segments) else None
        # Mesma janela dos dois lados da fronteira: continuidade em transições.
        if prev and abs(prev.end-s.start)<1e-6:
            edge=min(.045,(s.end-s.start)*.35,(prev.end-prev.start)*.35)
            if time-s.start<edge:
                return SHAPES[prev.viseme].blend(target,.5+.5*(time-s.start)/edge)
        if nxt and abs(nxt.start-s.end)<1e-6:
            edge=min(.045,(s.end-s.start)*.35,(nxt.end-nxt.start)*.35)
            if s.end-time<edge:
                return target.blend(SHAPES[nxt.viseme],.5*(1-(s.end-time)/edge))
        return target
