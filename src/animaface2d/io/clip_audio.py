"""Banco PCM compartilhado e montagem de voz com precisão de amostra."""
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from math import ceil,gcd,isfinite
import wave
import numpy as np
from scipy.signal import resample_poly
from animaface2d.core.direction import clip_cues,sorted_cues
from animaface2d.core.clips import VoiceClip,RATE,MAX_FRAMES,MAX_CLIPS
from animaface2d.core.errors import ProjectDataError
from animaface2d.core.viseme import LipTrack,VisemeSegment
from animaface2d.io.lipsync import read_pcm,MAX_WAV_BYTES
from animaface2d.io.voice_profile import voice_profile

def wav_bytes(pcm):
    stream=BytesIO()
    with wave.open(stream,"wb") as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(RATE);f.writeframes(pcm)
    return stream.getvalue()

def canonical_pcm(raw):
    """Mantém canais e normaliza para PCM estéreo 48 kHz / 16 bits."""
    if not isinstance(raw,bytes) or len(raw)>MAX_WAV_BYTES:raise ProjectDataError("WAV inválido.")
    try:
        with wave.open(BytesIO(raw),"rb") as f:
            rate,n,c,w=f.getframerate(),f.getnframes(),f.getnchannels(),f.getsampwidth()
            if not 8000<=rate<=96000 or not 0<n<=rate*180 or c not in (1,2) or w not in (1,2,3,4):
                raise ProjectDataError("WAV fora dos limites.")
            pcm=f.readframes(n)
            if len(pcm)!=n*c*w:raise ProjectDataError("WAV truncado.")
    except (wave.Error,EOFError,OSError) as exc:raise ProjectDataError("WAV inválido.") from exc
    if rate==RATE and c==2 and w==2:return pcm
    if w==1: a=(np.frombuffer(pcm,np.uint8).astype(np.float32)-128)/128
    elif w==2:a=np.frombuffer(pcm,"<i2").astype(np.float32)/32768
    elif w==4:a=np.frombuffer(pcm,"<i4").astype(np.float32)/2147483648
    else:
        b=np.frombuffer(pcm,np.uint8).reshape(-1,3).astype(np.int32)
        x=b[:,0]|b[:,1]<<8|b[:,2]<<16;a=((x^8388608)-8388608).astype(np.float32)/8388608
    a=a.reshape(-1,c)
    if rate!=RATE:
        g=gcd(rate,RATE);a=resample_poly(a,RATE//g,rate//g,axis=0)[:max(1,round(n*RATE/rate))]
    if c==1:a=np.repeat(a,2,axis=1)
    return np.clip(np.rint(a*32768),-32768,32767).astype("<i2").tobytes()

def mixed_wav(timeline,raw):
    if not timeline.clips:return raw
    source=canonical_pcm(raw)
    output=bytearray(round(timeline.lip.duration*RATE)*4)
    for c in timeline.clips:
        if c.source+c.frames>len(source)//4:raise ProjectDataError("Clipe aponta para áudio inexistente.")
        output[c.start*4:c.end*4]=source[c.source*4:(c.source+c.frames)*4]
    return wav_bytes(output)

def slice_lips(track,start,end,offset):
    result=[]
    for s in track.segments:
        a=max(start,s.start);b=min(end,s.end)
        if b-a>1e-9:result.append(VisemeSegment(max(0.,a-start+offset),min(end-start+offset,b-start+offset),s.phone,s.viseme))
    return result

def _legacy(timeline,raw):
    source=canonical_pcm(raw)
    if timeline.clips:return timeline.clips,source
    return (VoiceClip("Voz original",0,0,len(source)//4),),source

def _assemble(t,bank,mapping,new_direction=()):
    """Cada entrada mapeia um intervalo antigo (ou importado) para um clipe novo.
    As chaves de expressão/movimento são independentes e continuam no tempo absoluto.
    """
    mapping=sorted(mapping,key=lambda item:item[0].start)
    clips=tuple(x[0] for x in mapping)
    if not clips:raise ProjectDataError("Use Limpar para remover o último clipe de voz.")
    if len(clips)>MAX_CLIPS or len(bank)//4>MAX_FRAMES:raise ProjectDataError("Limite de banco ou de clipes excedido (180 s / 256).")
    # Preserva marcações nas lacunas, e remapeia as que pertenciam a trechos de voz.
    old_regions=t.clips or (VoiceClip("Voz original",0,0,max(1,round(t.lip.duration*RATE))),)
    cues=[];position=0.
    for old in old_regions:
        if old.start/RATE>position:cues.extend(clip_cues(t.direction,position,old.start/RATE,position))
        position=old.end/RATE
    if position<t.lip.duration:cues.extend(clip_cues(t.direction,position,t.lip.duration,position))
    for clip,track,old_start in mapping:
        local=t.direction if track is t.lip else new_direction
        cues.extend(clip_cues(local,old_start,old_start+clip.frames/RATE,clip.start/RATE))
    duration_frames=max(clips[-1].end,ceil(max([0.,*(k.time for k in t.expressions+t.movements),*(c.end for c in t.motion_clips),*(c.end for c in cues)])*RATE-1e-8))
    duration=duration_frames/RATE
    last=0;segments=[]
    for c,track,old_start in mapping:
        if c.start<last:raise ProjectDataError("Clipes de voz não podem se sobrepor.")
        if c.start>last:segments.append(VisemeSegment(last/RATE,c.start/RATE,"SIL","REST"))
        start=c.start/RATE;end=c.end/RATE
        pieces=slice_lips(track,old_start,old_start+c.frames/RATE,start)
        pos=start
        for s in pieces:
            a=max(pos,s.start);b=min(end,s.end)
            if b-a<=1e-9:continue
            if a-pos>1e-9:segments.append(VisemeSegment(pos,a,"SIL","REST"))
            segments.append(VisemeSegment(a,b,s.phone,s.viseme));pos=b
        if end-pos>1e-9:segments.append(VisemeSegment(pos,end,"SIL","REST"))
        last=c.end
    if duration_frames>last:segments.append(VisemeSegment(last/RATE,duration,"SIL","REST"))
    raw=wav_bytes(bank)
    # Evita uma nova transição artificial em uma simples divisão do mesmo clipe.
    joined=[]
    for cue in sorted(cues,key=lambda c:c.start):
        if joined and abs(joined[-1].end-cue.start)<1e-9 and replace(joined[-1],start=cue.start,end=cue.end)==cue:
            joined[-1]=replace(joined[-1],end=cue.end)
        else:joined.append(cue)
    candidate=replace(t,clips=clips,lip=LipTrack(duration,tuple(segments)),audio_sha256=sha256(raw).hexdigest(),voice=type(t.voice)(),direction=sorted_cues(joined,duration))
    samples,d=read_pcm(mixed_wav(candidate,raw))
    return replace(candidate,voice=voice_profile(samples,d)),raw

def add_voice(t,raw,new_track,new_raw,name,start=None,new_has_lips=True,new_direction=()):
    clips,bank=_legacy(t,raw);added=canonical_pcm(new_raw)
    if abs(len(added)//4/RATE-new_track.duration)>1/RATE:raise ProjectDataError("Áudio e visemas divergentes.")
    if start is not None and (type(start) not in (int,float) or not isfinite(start) or not 0<=start<=180):raise ProjectDataError("Posição inválida.")
    pos=max(c.end for c in clips) if start is None else round(start*RATE)
    clip=VoiceClip(name[:200] or "Voz",pos,len(bank)//4,len(added)//4)
    base=replace(t,has_lips=t.has_lips or new_has_lips)
    return _assemble(base,bank+added,[(c,t.lip,c.start/RATE) for c in clips]+[(clip,replace(new_track),0.)],new_direction)

def edit_voice(t,raw,index,operation,*,position=None,trim_start=0.,trim_end=None):
    clips,bank=_legacy(t,raw)
    if not 0<=index<len(clips):raise ProjectDataError("Selecione um clipe de voz.")
    c=clips[index];mapping=[(x,t.lip,x.start/RATE) for i,x in enumerate(clips) if i!=index]
    origin=c.start/RATE
    if operation in ("move","duplicate","split") and (type(position) not in (int,float) or not isfinite(position) or not 0<=position<=180):raise ProjectDataError("Posição inválida.")
    if operation=="trim" and (type(trim_start) not in (int,float) or not isfinite(trim_start) or (trim_end is not None and (type(trim_end) not in (int,float) or not isfinite(trim_end)))):raise ProjectDataError("Recorte inválido.")
    if operation=="move":mapping.append((replace(c,start=round(position*RATE)),t.lip,origin))
    elif operation=="duplicate":mapping.extend([(c,t.lip,origin),(replace(c,start=round(position*RATE)),t.lip,origin)])
    elif operation=="split":
        n=round(position*RATE)-c.start
        if not 0<n<c.frames:raise ProjectDataError("Posicione o cursor dentro do clipe.")
        mapping.extend([(replace(c,frames=n),t.lip,origin),(replace(c,start=c.start+n,source=c.source+n,frames=c.frames-n),t.lip,origin+n/RATE)])
    elif operation=="trim":
        a=round(trim_start*RATE);b=c.frames if trim_end is None else round(trim_end*RATE)
        if not 0<=a<b<=c.frames:raise ProjectDataError("Intervalo de recorte inválido.")
        mapping.append((replace(c,start=c.start+a,source=c.source+a,frames=b-a),t.lip,origin+a/RATE))
    elif operation!="remove":raise ProjectDataError("Operação de clipe inválida.")
    return _assemble(t,bank,mapping)
