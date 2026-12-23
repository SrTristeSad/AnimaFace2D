"""PT-BR offline: Vosk fornece palavras temporizadas; eSpeak NG fornece IPA.
Os limites intrapalavra são estimativas proporcionais, editáveis na timeline.
"""
import json
import os
import subprocess
import sys
from pathlib import Path
import re
import unicodedata
import numpy as np
from animaface2d.core.errors import ProjectDataError
from animaface2d.core.viseme import LipTrack, VisemeSegment

IPA = {
    **dict.fromkeys("aɐɑæ", "AI"), **dict.fromkeys("eɛiɪj", "EE"),
    **dict.fromkeys("oɔ", "O"), **dict.fromkeys("uʊw", "U"),
    **dict.fromkeys("mbp", "MBP"), **dict.fromkeys("fv", "FV"),
    **dict.fromkeys("lʎ", "L"), **dict.fromkeys("ʃʒ", "CH"),
    "tʃ":"CH", "dʒ":"CH",
}

def ipa_viseme(phone):
    base = "".join(c for c in unicodedata.normalize("NFD",phone) if not unicodedata.combining(c))
    return IPA.get(base, IPA.get(base[:1], "CONS"))

def split_ipa(phone):
    """Ditongos viram dois gestos; marcas nasais ficam associadas ao segmento."""
    clean=phone.replace("ˈ","").replace("ˌ","").replace("͡","").replace("͜","")
    if clean in ("tʃ","dʒ"):return [clean]
    parts=[]
    for c in unicodedata.normalize("NFD",clean):
        if unicodedata.combining(c) or c in "ːˑʲʷ":
            if parts:parts[-1]+=c
        else:parts.append(c)
    return parts

def acoustic_boundaries(samples,a,b,weights):
    """Aproxima fronteiras por fluxos espectrais reais próximos à duração esperada.
    Não é alinhamento fonético supervisionado: deslocamento limitado a 35 ms.
    """
    fractions=np.cumsum(weights)/sum(weights)
    nominal=[a+(b-a)*float(f) for f in fractions[:-1]]
    if samples is None or b-a<.045 or not nominal:return [a,*nominal,b]
    start=max(0,int(a*16000)-160);end=min(len(samples),int(b*16000)+160)
    raw=samples[start:end]
    if len(raw)<320:return [a,*nominal,b]
    frame=np.lib.stride_tricks.sliding_window_view(raw,320)[::80]
    spectra=np.log1p(np.abs(np.fft.rfft(frame*np.hanning(320),axis=1)))
    flux=np.mean(np.abs(np.diff(spectra,axis=0)),axis=1)
    times=(start+np.arange(1,len(frame))*80+160)/16000
    result=[a]
    for j,target in enumerate(nominal):
        following=nominal[j+1] if j+1<len(nominal) else b
        radius=min(.035,(target-result[-1])*.38,(following-target)*.38)
        mask=np.flatnonzero(np.abs(times-target)<=radius)
        if len(mask) and radius>0 and float(flux[mask].max())>1e-5:
            score=flux[mask]/max(float(flux[mask].max()),1e-6)-.45*np.abs(times[mask]-target)/radius
            result.append(float(times[mask[int(np.argmax(score))]]))
        else:result.append(target)
    return [*result,b]

def word_segments(words, phonemes, duration, samples=None):
    result = []; end = 0.
    for word, phones in zip(words,phonemes,strict=True):
        a = max(end, min(duration,float(word["start"])))
        b = min(duration,float(word["end"]))
        if b <= a: continue
        if a > end: result.append(VisemeSegment(end,a,"SIL","REST"))
        if word["word"]=="[unk]":
            result.append(VisemeSegment(a,b,"UNK","REST"));end=b;continue
        phones = [part for p in phones if p for part in split_ipa(p)]
        if not phones: raise ProjectDataError("Pronúncia não encontrada: "+word["word"])
        weights = [1.6 if ipa_viseme(p) in ("AI","EE","O","U") else 1. for p in phones]
        bounds=acoustic_boundaries(samples,a,b,weights)
        for phone,position,nxt in zip(phones,bounds,bounds[1:]):
            result.append(VisemeSegment(position,nxt,phone,ipa_viseme(phone)))
        end = b
    if end < duration: result.append(VisemeSegment(end,duration,"SIL","REST"))
    return LipTrack(duration,tuple(result))

def recognize_words(samples,model_path,transcript=""):
    from vosk import Model,KaldiRecognizer
    model=Model(str(model_path))
    tokens=re.findall(r"[^\W\d_]+(?:[-'][^\W\d_]+)*",unicodedata.normalize("NFC",transcript.lower()))
    if len(tokens)>1000:raise ProjectDataError("Roteiro limitado a 1000 palavras.")
    if tokens:
        root=Path(model_path)
        if not ((root/"HCLr.fst").is_file() or (root/"graph"/"HCLr.fst").is_file()):
            raise ProjectDataError("Este modelo não permite vocabulário guiado; remova o roteiro ou use modelo dinâmico.")
        vocabulary=[w for w in tokens if model.vosk_model_find_word(w)>=0]
        if not vocabulary:raise ProjectDataError("Nenhuma palavra do roteiro está no vocabulário do modelo.")
        recognizer=KaldiRecognizer(model,16000,json.dumps([" ".join(vocabulary),"[unk]"],ensure_ascii=False))
    else:recognizer=KaldiRecognizer(model,16000)
    recognizer.SetWords(True)
    # Normalização de ganho conservadora melhora gravações baixas, sem compressão temporal.
    peak=float(np.max(np.abs(samples)))
    gain=min(8.,.85/max(peak,.001)) if peak<.3 else 1.
    raw=(np.clip(samples*gain,-1,1)*32767).astype("<i2").tobytes()
    words=[]
    for i in range(0,len(raw),8000):
        if recognizer.AcceptWaveform(raw[i:i+8000]):
            words.extend(json.loads(recognizer.Result()).get("result",[]))
    words.extend(json.loads(recognizer.FinalResult()).get("result",[]))
    return words

def analyze_portuguese(samples,duration,model_path,transcript="",recognized_words=None):
    if not model_path or not ((Path(model_path)/"am").is_dir() or (Path(model_path)/"final.mdl").is_file()):
        raise ProjectDataError("Selecione a pasta local do modelo Vosk português (contendo am/ ou final.mdl).")
    try:
        words=recognize_words(samples,model_path,transcript)
        if recognized_words is not None:recognized_words.extend(words)
        if not any(w["word"]!="[unk]" for w in words):
            raise ProjectDataError("Nenhuma palavra reconhecida em português. Verifique áudio/modelo; não foram inventados fonemas.")
        executable=espeak_executable()
        if executable:
            phones=external_phonemes(executable,[w["word"] for w in words])
        else:
            phones=library_phonemes([w["word"] for w in words])
        return word_segments(words,phones,duration,samples)
    except ImportError as exc:
        raise ProjectDataError("Instale Vosk e eSpeak NG local, ou as dependências opcionais [portuguese] para desenvolvimento.") from exc
    except (RuntimeError,ValueError,OSError,AttributeError,subprocess.SubprocessError) as exc:
        raise ProjectDataError("Falha no reconhecimento PT-BR local: "+str(exc)) from exc


def espeak_executable():
    """Só executa um caminho absoluto configurado ou a instalação padrão do Windows."""
    configured=os.environ.get("ANIMAFACE_ESPEAK")
    candidates=[Path(configured)] if configured else []
    if not configured and os.name=="nt":
        for name in ("ProgramFiles","ProgramFiles(x86)"):
            if os.environ.get(name):
                candidates.append(Path(os.environ[name])/"eSpeak NG"/"espeak-ng.exe")
    for path in candidates:
        if path.is_absolute() and path.is_file() and (os.name!="nt" or path.suffix.lower()==".exe"):
            return path.resolve()
    if configured:
        raise ProjectDataError("ANIMAFACE_ESPEAK deve apontar para o executável absoluto do eSpeak NG.")
    return None


def external_phonemes(executable,words):
    # Uma chamada por palavra distinta: preserva as fronteiras fornecidas pelo Vosk.
    # Texto em stdin (nunca argumento ou comando); sem SSML e sem shell.
    cache={"[unk]":[]}
    for word in dict.fromkeys(words):
        if word in cache:continue
        if len(word)>128 or not re.fullmatch(r"[^\W\d_]+(?:[-'][^\W\d_]+)*",word):
            raise ProjectDataError("Palavra inválida no reconhecimento PT-BR.")
        result=subprocess.run([str(executable),"-q","-v","pt-br","-b","1","--ipa=1","--stdin"],
                              input=word.encode("utf-8"),capture_output=True,timeout=5,check=True,
                              creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        ipa=result.stdout.decode("utf-8").strip()
        if len(ipa)>1024:raise ProjectDataError("Resposta fonética excede o limite.")
        # Marcas de idioma e de acento não constituem fonemas.
        ipa=re.sub(r"\([^)]*\)","",ipa).replace("ˈ","").replace("ˌ","")
        cache[word]=[p for p in re.split(r"[_|\s]+",ipa) if p]
        if not cache[word]:raise ProjectDataError("Pronúncia não encontrada: "+word)
    return [cache[w] for w in words]


def library_phonemes(words):
    # Caminho histórico de desenvolvimento; deliberadamente excluído do instalador.
    from phonemizer.backend import EspeakBackend
    from phonemizer.backend.espeak.wrapper import EspeakWrapper
    from phonemizer.separator import Separator
    import espeakng_loader
    os.environ.setdefault("ESPEAK_DATA_PATH",str(espeakng_loader.get_data_path()))
    EspeakWrapper.set_library(str(espeakng_loader.get_library_path()))
    backend=EspeakBackend("pt-br",with_stress=False,language_switch="remove-flags")
    ipa=backend.phonemize(words,separator=Separator(phone="|",word=" "),strip=True)
    return [[p.strip() for p in re.split(r"[| ]+",line) if p.strip()] for line in ipa]


def default_model_path():
    if os.environ.get("ANIMAFACE_PT_MODEL"):return os.environ["ANIMAFACE_PT_MODEL"]
    if getattr(sys,"frozen",False):
        path=Path(sys._MEIPASS)/"models"/"vosk-model-small-pt-0.3"
        if path.is_dir():return str(path)
    return ""
