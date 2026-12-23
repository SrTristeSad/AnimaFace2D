"""Direção Facial: marcações explícitas, não inferência de emoção do áudio."""
from dataclasses import dataclass, replace
from math import isfinite, sin, pi
from bisect import bisect_right
import re
import unicodedata
from difflib import SequenceMatcher
from animaface2d.core.face import FacePose
from animaface2d.core.errors import ProjectDataError
from animaface2d.core.expression_library import EXPRESSIONS
from animaface2d.core.auto_motion import mix_poses

MAX_CUES=512
# Presets próprios: expressão sustentada + gesto temporal discreto.
PRESETS={
    "neutro":("Neutra",FacePose(),0.,0.),
    "feliz":("Felicidade",FacePose(tilt=.07),.045,.05),
    "triste":("Tristeza",FacePose(tilt=.10),.025,.02),
    "raiva":("Raiva",FacePose(turn=.10),.09,.10),
    "medo":("Medo",FacePose(tilt=-.10),.08,.06),
    "surpresa":("Surpresa",FacePose(tilt=-.14),.025,.10),
    "nojo":("Nojo",FacePose(turn=.13),.035,.025),
    "risada":("Felicidade",FacePose(mouth_open=.42,blink_left=.17,blink_right=.17),.11,.12),
    "suspiro":("Neutra",FacePose(brows=.14,tilt=.12,mouth_open=.18),.025,.03),
    "sussurro":("Neutra",FacePose(brows=.10,tilt=.08,blink_left=.08,blink_right=.08),.018,.025),
    "grito":("Medo",FacePose(brows=.10,tilt=-.15,mouth_open=.25),.08,.13),
    "sarcasmo":("Felicidade",FacePose(turn=.16,tilt=.12,brows=-.22,blink_left=.24),.025,.035),
    "chorando":("Tristeza",FacePose(blink_left=.18,blink_right=.18,mouth_open=.23),.05,.08),
}
LABELS={k:k.capitalize() for k in PRESETS}
ALIASES={"neutra":"neutro","felicidade":"feliz","happy":"feliz","sad":"triste","angry":"raiva",
         "laughs":"risada","laughing":"risada","sighs":"suspiro","whispers":"sussurro",
         "shouting":"grito","crying":"chorando","surprised":"surpresa","fear":"medo","disgust":"nojo","sarcastic":"sarcasmo"}
SOURCES=("manual","aligned","estimated","timed")

def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFD",text.casefold()) if not unicodedata.combining(c))

def words(text):
    return re.findall(r"[^\W\d_]+(?:[-'][^\W\d_]+)*",normalize(text))

def canonical_tag(tag):
    name=normalize(tag.strip())
    name=ALIASES.get(name,name)
    if name not in PRESETS:raise ProjectDataError("Marcação facial desconhecida: "+tag)
    return name

@dataclass(frozen=True)
class DirectionCue:
    start:float
    end:float
    tag:str
    strength:float=1.
    fade:float=.15
    source:str="manual"
    text:str=""
    def __post_init__(self):
        if (any(type(v) not in (int,float) or not isfinite(v) for v in (self.start,self.end,self.strength,self.fade))
            or not 0<=self.start<self.end<=180 or not 0<=self.strength<=1 or not 0<=self.fade<=2
            or not isinstance(self.tag,str) or self.tag not in PRESETS or self.source not in SOURCES
            or not isinstance(self.text,str) or len(self.text)>8000):
            raise ProjectDataError("Marcação de direção facial inválida.")

def validate_cues(cues,duration):
    if not isinstance(cues,tuple) or len(cues)>MAX_CUES:raise ProjectDataError("Limite de 512 marcações faciais.")
    end=0.
    for c in cues:
        if not isinstance(c,DirectionCue) or c.start<end-1e-9 or c.end>duration+1e-9:
            raise ProjectDataError("Marcações faciais sobrepostas ou fora da duração.")
        end=c.end

def sorted_cues(cues,duration):
    out=tuple(sorted(cues,key=lambda c:c.start));validate_cues(out,duration);return out

def clip_cues(cues,a,b,offset):
    result=[]
    for c in cues:
        left=max(a,c.start);right=min(b,c.end)
        if right-left>1e-9:result.append(replace(c,start=max(0.,left-a+offset),end=min(180.,right-a+offset)))
    return tuple(result)

def direction_pose(cues,time,profile=None):
    if not cues:return FacePose()
    i=bisect_right(cues,time,key=lambda c:c.start)-1
    if i<0:return FacePose()
    c=cues[i]
    if time>=c.end or c.tag=="neutro":return FacePose()
    age=time-c.start;length=c.end-c.start
    fade=min(c.fade,length*.5)
    w=min(1.,age/fade,(c.end-time)/fade) if fade>0 else 1.
    expr,extra,tilt,turn=PRESETS[c.tag]
    level=profile.at(time) if profile and profile.levels else .4
    # Reação discreta ao áudio; tags são comandos do usuário, não classificação emocional.
    phase=2*pi*age
    rate=3.0 if c.tag in ("risada","chorando") else 1.1
    gesture=FacePose(tilt=tilt*sin(phase*rate)*(.45+.55*level),turn=turn*sin(phase*.63)*(.45+.55*level))
    pose=mix_poses(EXPRESSIONS[expr],extra,gesture)
    return FacePose().blend(pose,c.strength*max(0.,w))

def apply_direction(base,cues,time,lip,profile,mode,has_lips):
    if not cues:return base
    p=direction_pose(cues,time,profile)
    result=mix_poses(base,p)
    # Preserva exatamente abertura, arredondamento e largura durante articulação;
    # também protege a coarticulação imediatamente antes/depois do segmento.
    raw=lip.pose_at(time)
    if (mode=="listen" or (has_lips and (lip.viseme_at(time)!="REST" or raw.mouth_open or raw.mouth_round or raw.mouth_wide))):
        result=replace(result,mouth_open=base.mouth_open,mouth_round=base.mouth_round,mouth_wide=base.mouth_wide)
    return result

# [feliz], [feliz:0.7], [feliz:0.7@1.2-3.4], fade opcional ~0.2.
_TAG=re.compile(r"^([^:@~]+?)(?::([0-9]+(?:\.[0-9]+)?))?(?:@([0-9]+(?:\.[0-9]+)?)-([0-9]+(?:\.[0-9]+)?))?(?:~([0-9]+(?:\.[0-9]+)?))?$")
@dataclass(frozen=True)
class ScriptMark:
    tag:str
    index:int
    strength:float
    fade:float
    explicit:tuple|None
    text:str=""

def parse_script(script):
    if not isinstance(script,str) or len(script)>16000:raise ProjectDataError("Roteiro limitado a 16000 caracteres.")
    parts=re.split(r"(\[[^\[\]]*\])",script);plain=[];marks=[];index=0
    for part in parts:
        if part.startswith("[") and part.endswith("]"):
            m=_TAG.fullmatch(part[1:-1].strip())
            if not m:raise ProjectDataError("Marcação inválida: "+part)
            tag=canonical_tag(m[1]);strength=float(m[2]) if m[2] else 1.;fade=float(m[5]) if m[5] else .15
            explicit=(float(m[3]),float(m[4])) if m[3] else None
            DirectionCue(*(explicit or (0.,1.)),tag,strength,fade)
            marks.append(ScriptMark(tag,index,strength,fade,explicit))
        else:
            if "[" in part or "]" in part:raise ProjectDataError("Colchetes de marcação incompletos.")
            plain.append(part)
            index+=len(words(part))
            if marks:marks[-1]=replace(marks[-1],text=(marks[-1].text+" "+part).strip())
    if len(marks)>MAX_CUES:raise ProjectDataError("Roteiro com mais de 512 marcações.")
    return " ".join(p.strip() for p in plain if p.strip()),tuple(marks)

def cues_from_script(script,duration,recognized=(),estimate=False):
    plain,marks=parse_script(script);expected=words(plain)
    if len(expected)>2000:raise ProjectDataError("Roteiro limitado a 2000 palavras.")
    actual=[w for w in recognized if w.get("word")!="[unk]" and 0<=w.get("start",-1)<w.get("end",-1)<=duration+.05]
    matcher=SequenceMatcher(None,expected,[normalize(w["word"]) for w in actual],autojunk=False)
    mapping={a+i:b+i for a,b,n in matcher.get_matching_blocks() for i in range(n)}
    cues=[];warnings=[];pending=[]
    for i,m in enumerate(marks):
        stop=marks[i+1].index if i+1<len(marks) else len(expected)
        if m.explicit:a,b=m.explicit;source="timed"
        else:
            matches=[actual[mapping[j]] for j in range(m.index,stop) if j in mapping]
            if matches:
                a=max(0.,matches[0]["start"]);b=min(duration,matches[-1]["end"]);source="aligned"
                if len(matches)<stop-m.index:warnings.append(f"[{m.tag}]: somente parte das palavras reconhecida.")
            elif estimate and stop>m.index and expected:
                pending.append((m,stop));continue
            else:
                warnings.append(f"[{m.tag}]: sem trecho reconhecido; indique tempos ou marque na timeline.");continue
        if not 0<=a<b<=duration+1e-9:raise ProjectDataError("Marcação fora da duração: "+m.tag)
        cues.append(DirectionCue(a,min(b,duration),m.tag,m.strength,m.fade,source,m.text))
    # Estimativas nunca substituem tempos reconhecidos ou explícitos.
    sorted_cues(cues,duration)
    for m,stop in pending:
        a=duration*m.index/len(expected);b=duration*stop/len(expected)
        before=[actual[mapping[j]]["end"] for j in mapping if j<m.index]
        after=[actual[mapping[j]]["start"] for j in mapping if j>=stop]
        if before:a=max(a,max(before))
        if after:b=min(b,min(after))
        for c in sorted(cues,key=lambda c:c.start):
            if c.start<b and c.end>a:
                if c.start<=a:a=max(a,c.end)
                else:b=min(b,c.start)
        if b-a<=1e-9:
            warnings.append(f"[{m.tag}]: sem intervalo livre; indique tempos manualmente.");continue
        cues.append(DirectionCue(a,b,m.tag,m.strength,m.fade,"estimated",m.text))
        warnings.append(f"[{m.tag}]: tempo estimado por palavras.")
    return sorted_cues(cues,duration),tuple(warnings)

def script_from_cues(cues):
    return "\n".join(f"[{c.tag}:{c.strength:g}@{c.start:.12f}-{c.end:.12f}~{c.fade:g}] {c.text}".rstrip() for c in cues)
