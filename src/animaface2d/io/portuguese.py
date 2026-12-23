"""PT-BR offline: Vosk fornece palavras temporizadas; eSpeak NG fornece IPA.
Os limites intrapalavra são estimativas proporcionais, editáveis na timeline.
"""
import json
from pathlib import Path
import re
import unicodedata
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

def word_segments(words, phonemes, duration):
    result = []; end = 0.
    for word, phones in zip(words,phonemes,strict=True):
        a = max(end, min(duration,float(word["start"])))
        b = min(duration,float(word["end"]))
        if b <= a: continue
        if a > end: result.append(VisemeSegment(end,a,"SIL","REST"))
        phones = [p for p in phones if p]
        if not phones: raise ProjectDataError("Pronúncia não encontrada: "+word["word"])
        weights = [1.6 if ipa_viseme(p) in ("AI","EE","O","U") else 1. for p in phones]
        total = sum(weights); position = a
        for i,(phone,weight) in enumerate(zip(phones,weights)):
            nxt = b if i == len(phones)-1 else position+(b-a)*weight/total
            result.append(VisemeSegment(position,nxt,phone,ipa_viseme(phone))); position = nxt
        end = b
    if end < duration: result.append(VisemeSegment(end,duration,"SIL","REST"))
    return LipTrack(duration,tuple(result))

def analyze_portuguese(samples,duration,model_path):
    if not model_path or not ((Path(model_path)/"am").is_dir() or (Path(model_path)/"final.mdl").is_file()):
        raise ProjectDataError("Selecione a pasta local do modelo Vosk português (contendo am/ ou final.mdl).")
    try:
        from vosk import Model, KaldiRecognizer
        from phonemizer.backend import EspeakBackend
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        from phonemizer.separator import Separator
        import espeakng_loader
    except ImportError as exc:
        raise ProjectDataError("Instale as dependências opcionais: pip install -e .[portuguese]") from exc
    try:
        import os
        os.environ.setdefault("ESPEAK_DATA_PATH",str(espeakng_loader.get_data_path()))
        EspeakWrapper.set_library(str(espeakng_loader.get_library_path()))
        backend = EspeakBackend("pt-br", with_stress=False, language_switch="remove-flags")
        recognizer = KaldiRecognizer(Model(str(model_path)),16000)
        recognizer.SetWords(True)
        raw = (samples*32767).astype("<i2").tobytes(); words=[]
        for i in range(0,len(raw),8000):
            if recognizer.AcceptWaveform(raw[i:i+8000]):
                words.extend(json.loads(recognizer.Result()).get("result",[]))
        words.extend(json.loads(recognizer.FinalResult()).get("result",[]))
        if not words:
            raise ProjectDataError("Nenhuma palavra reconhecida em português. Verifique áudio/modelo; não foram inventados fonemas.")
        ipa = backend.phonemize([w["word"] for w in words],separator=Separator(phone="|",word=" "),strip=True)
        phones = [[p.strip() for p in re.split(r"[| ]+",line) if p.strip()] for line in ipa]
        return word_segments(words,phones,duration)
    except (RuntimeError,ValueError,OSError,AttributeError) as exc:
        raise ProjectDataError("Falha no reconhecimento PT-BR local: "+str(exc)) from exc
