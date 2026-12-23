"""Reconhecimento fonético local via PocketSphinx (modelo EN-US instalado).
Sem fallback fictício de fonemas; erros de modelo/decodificação são explícitos.
"""
from pathlib import Path
from io import BytesIO
import wave
import numpy as np
from scipy.signal import resample_poly
from math import gcd
from animaface2d.core.errors import ProjectDataError
from animaface2d.core.viseme import LipTrack,VisemeSegment,phone_viseme

MAX_SECONDS=180
MAX_WAV_BYTES=96*1024*1024

def read_pcm(path):
    try:
        if isinstance(path,bytes):
            if len(path)>MAX_WAV_BYTES:raise ProjectDataError("WAV excede 96 MB.")
            source=BytesIO(path)
        else:
            path=Path(path)
            if path.stat().st_size>MAX_WAV_BYTES:raise ProjectDataError("WAV excede 96 MB.")
            source=str(path)
        with wave.open(source,"rb") as f:
            n,rate,channels,width=f.getnframes(),f.getframerate(),f.getnchannels(),f.getsampwidth()
            if not 8000<=rate<=96000 or not 1<=channels<=2 or width not in (1,2,3,4) or not 0<n<=rate*MAX_SECONDS:
                raise ProjectDataError("Use WAV PCM mono/estéreo, 8–96 kHz, até 180 segundos.")
            raw=f.readframes(n)
            if len(raw)!=n*channels*width:raise ProjectDataError("WAV truncado.")
    except (OSError,wave.Error,EOFError) as exc:
        raise ProjectDataError("Não foi possível ler o WAV PCM.") from exc
    if width==1: values=(np.frombuffer(raw,np.uint8).astype(np.float32)-128)/128
    elif width==2: values=np.frombuffer(raw,"<i2").astype(np.float32)/32768
    elif width==4: values=np.frombuffer(raw,"<i4").astype(np.float32)/2147483648
    else:
        b=np.frombuffer(raw,np.uint8).reshape(-1,3).astype(np.int32)
        x=b[:,0]|b[:,1]<<8|b[:,2]<<16
        values=((x^0x800000)-0x800000).astype(np.float32)/8388608
    mono=values.reshape(-1,channels).mean(axis=1)
    g=gcd(rate,16000)
    if rate!=16000:mono=resample_poly(mono,16000//g,rate//g)
    return np.clip(mono,-1,1),n/rate

def analyze_wav(path, language="en-us", model_path=None, transcript=""):
    samples,duration=read_pcm(path)
    return analyze_samples(samples,duration,language,model_path,transcript)

def analyze_samples(samples,duration,language="en-us",model_path=None,transcript="",recognized_words=None):
    if float(np.max(np.abs(samples)))<.003:
        return LipTrack(duration,(VisemeSegment(0.,duration,"SIL","REST"),))
    if language == "pt-br":
        from animaface2d.io.portuguese import analyze_portuguese
        return analyze_portuguese(samples,duration,model_path,transcript,recognized_words)
    if language != "en-us":
        raise ProjectDataError("Idioma de reconhecimento inválido.")
    try:
        from pocketsphinx import Decoder,get_model_path
    except ImportError as exc:
        raise ProjectDataError("Instale a opção de reconhecimento: pip install -e .[lipsync]") from exc
    try:
        model=Path(get_model_path())/"en-us"
        decoder=Decoder(hmm=str(model/"en-us"),allphone=str(model/"en-us-phone.lm.bin"),lm=None,samprate=16000,frate=100,loglevel="ERROR")
        decoder.start_utt()
        decoder.process_raw((samples*32767).astype("<i2").tobytes(),False,True)
        decoder.end_utt()
        segs=decoder.seg()
        if segs is None:return LipTrack(duration,(VisemeSegment(0.,duration,"SIL","REST"),))
        result=[];last=0.
        for s in segs:
            a=max(last,min(duration,s.start_frame/100));b=min(duration,(s.end_frame+1)/100)
            if b<=a:continue
            if a>last:result.append(VisemeSegment(last,a,"SIL","REST"))
            phone=s.word
            block=samples[int(a*16000):int(b*16000)]
            if len(block) and np.sqrt(np.mean(block*block))<.003:phone="SIL"
            result.append(VisemeSegment(a,b,phone,phone_viseme(phone)));last=b
        if last<duration:result.append(VisemeSegment(last,duration,"SIL","REST"))
        return LipTrack(duration,tuple(result))
    except (RuntimeError,ValueError,OSError) as exc:
        raise ProjectDataError("Falha no reconhecimento fonético local.") from exc
