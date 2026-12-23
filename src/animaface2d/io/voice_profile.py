"""Análise de energia PCM; nenhum classificador de emoções ou serviço externo."""
from math import ceil
import numpy as np
from animaface2d.core.auto_motion import LEVEL_RATE,VoiceProfile

def voice_profile(samples,duration):
    rate=16000;hop=rate//LEVEL_RATE
    count=min(3601,ceil(duration*LEVEL_RATE)+1)
    frame=np.arange(count)*hop
    # RMS em janela de 50ms, com parcial final e DC removido.
    levels=[]
    for center in frame:
        block=samples[max(0,center-hop//2):min(len(samples),center+hop//2)]
        levels.append(float(np.sqrt(np.mean((block-block.mean())**2))) if len(block)>1 else 0.)
    a=np.asarray(levels)
    peak=float(np.percentile(a,95))
    if peak<.003:peak=max(float(a.max()),.003)
    floor=min(.015,max(.0015, float(np.percentile(a,15))*.5))
    normalized=np.clip((a-floor)/max(.003,peak-floor),0,1)
    return VoiceProfile(tuple(float(round(v,5)) for v in normalized))
