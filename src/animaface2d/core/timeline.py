"""Trilha não destrutiva de voz, visemas, expressão e movimento (segundos)."""
from dataclasses import asdict, dataclass, fields
from bisect import bisect_right
from animaface2d.core.errors import ProjectDataError
from animaface2d.core.face import FacePose
from animaface2d.core.auto_motion import MotionSettings,VoiceProfile,automatic_pose,mix_poses,LEVEL_RATE
from animaface2d.core.direction import DirectionCue,validate_cues,apply_direction
from animaface2d.core.clips import VoiceClip,MotionClip,RATE,MAX_CLIPS
from animaface2d.core.viseme import LipTrack, VisemeSegment

@dataclass(frozen=True)
class PoseKey:
    time: float
    pose: FacePose

    def __post_init__(self):
        if not isinstance(self.time, (int, float)) or not 0 <= self.time <= 180 or not isinstance(self.pose, FacePose):
            raise ProjectDataError("Chave inválida.")

def interpolate(keys, time):
    i = bisect_right(keys, time, key=lambda k: k.time)
    if not keys: return FacePose()
    if i == 0: return FacePose().blend(keys[0].pose, time / keys[0].time) if keys[0].time else keys[0].pose
    if i == len(keys): return keys[-1].pose
    a, b = keys[i-1], keys[i]
    return a.pose.blend(b.pose, (time-a.time)/(b.time-a.time))

@dataclass(frozen=True)
class Timeline:
    layer_id: str
    lip: LipTrack
    audio_sha256: str
    fps: int = 30
    intensity: float = 1.
    expressions: tuple = ()
    movements: tuple = ()
    motion: MotionSettings = MotionSettings()
    voice: VoiceProfile = VoiceProfile()
    has_lips: bool = True
    clips: tuple[VoiceClip,...] = ()
    motion_clips: tuple[MotionClip,...] = ()
    direction: tuple[DirectionCue,...] = ()

    def __post_init__(self):
        if (not isinstance(self.layer_id, str) or not isinstance(self.lip, LipTrack)
            or not isinstance(self.audio_sha256, str) or len(self.audio_sha256) != 64
            or any(c not in "0123456789abcdef" for c in self.audio_sha256)
            or type(self.fps) is not int or not 1 <= self.fps <= 60
            or not isinstance(self.intensity, (int,float)) or not 0 <= self.intensity <= 1):
            raise ProjectDataError("Timeline inválida.")
        if not isinstance(self.motion,MotionSettings) or not isinstance(self.voice,VoiceProfile) or type(self.has_lips) is not bool:
            raise ProjectDataError("Configuração de movimento inválida.")
        if self.voice.levels and abs((len(self.voice.levels)-1)/LEVEL_RATE-self.lip.duration) > .051:
            raise ProjectDataError("Perfil de voz com duração divergente.")
        if not self.has_lips and self.motion.mode!="listen":
            raise ProjectDataError("Analise os fonemas antes de ativar a fala.")
        if not isinstance(self.clips,tuple) or len(self.clips)>MAX_CLIPS or not isinstance(self.motion_clips,tuple) or len(self.motion_clips)>MAX_CLIPS:
            raise ProjectDataError("Número de clipes inválido.")
        last=0
        for clip in self.clips:
            if not isinstance(clip,VoiceClip) or clip.start<last or clip.end/RATE>self.lip.duration+1e-9:
                raise ProjectDataError("Clipes de voz sobrepostos ou fora da timeline.")
            last=clip.end
        if any(not isinstance(c,MotionClip) or c.end>self.lip.duration+1e-9 for c in self.motion_clips):
            raise ProjectDataError("Clipe de movimento fora da timeline.")
        validate_cues(self.direction,self.lip.duration)
        for keys in (self.expressions, self.movements):
            if not isinstance(keys, tuple) or len(keys) > 10801:
                raise ProjectDataError("Trilha inválida.")
            last = -1
            for key in keys:
                if not isinstance(key, PoseKey) or not last < key.time <= self.lip.duration:
                    raise ProjectDataError("Chaves fora de ordem ou duração.")
                last = key.time

    def pose_at(self, time):
        time = max(0., min(time, self.lip.duration))
        lip = FacePose().blend(self.lip.pose_at(time), self.intensity) if self.motion.mode!="listen" else FacePose()
        exp = interpolate(self.expressions, time)
        mov = interpolate(self.movements, time)
        if self.motion_clips:
            from animaface2d.core.expression_library import movement_keys
            for clip in self.motion_clips:
                if clip.start<=time<=clip.end:
                    mov=mix_poses(mov,interpolate(movement_keys(clip.name,clip.start,clip.duration,clip.strength,clip.end),time))
        values = {}
        for f in fields(FacePose):
            low = 0 if f.name in ("mouth_open","mouth_round","mouth_wide","blink_left","blink_right") else -1
            values[f.name] = max(low, min(1., sum(getattr(p,f.name) for p in (lip,exp,mov))))
        # Projetos v5 preservam o blend antigo. Nos novos, não deixe uma
        # expressão abrir a mandíbula durante um fechamento labial (MBP).
        if self.needs_v6 and self.motion.mode!="listen" and self.intensity>0 and self.lip.viseme_at(time)!="REST":
            values["mouth_open"]=min(1.,lip.mouth_open*(1+.2*exp.mouth_open+.2*mov.mouth_open))
        manual=FacePose(**values)
        base=mix_poses(manual,automatic_pose(self.voice,self.motion,time))
        return apply_direction(base,self.direction,time,self.lip,self.voice,self.motion.mode,self.has_lips)

    @property
    def needs_v6(self):
        return self.motion!=MotionSettings() or bool(self.voice.levels) or not self.has_lips

    @property
    def needs_v7(self): return bool(self.clips or self.motion_clips)

    @property
    def needs_v8(self): return bool(self.direction)

    def to_dict(self):
        data=asdict(self)
        if not self.needs_v8:data.pop("direction")
        if not self.needs_v7:
            data.pop("clips");data.pop("motion_clips")
        if not self.needs_v6:
            for key in ("motion","voice","has_lips"):data.pop(key)
        return data

    @classmethod
    def from_dict(cls, data):
        try:
            lip = LipTrack(data["lip"]["duration"], tuple(VisemeSegment(**s) for s in data["lip"]["segments"]))
            tracks = {name:tuple(PoseKey(k["time"],FacePose(**k["pose"])) for k in data.get(name,[]))
                      for name in ("expressions","movements")}
            return cls(data["layer_id"],lip,data["audio_sha256"],data.get("fps",30),data.get("intensity",1.),**tracks, motion=MotionSettings(**data.get("motion",{})), voice=VoiceProfile(tuple(data.get("voice",{}).get("levels",[]))), has_lips=data.get("has_lips",True), clips=tuple(VoiceClip(**c) for c in data.get("clips",[])), motion_clips=tuple(MotionClip(**c) for c in data.get("motion_clips",[])), direction=tuple(DirectionCue(**c) for c in data.get("direction",[])))
        except (TypeError, ValueError, KeyError, AttributeError) as exc:
            raise ProjectDataError("Dados da timeline inválidos.") from exc
