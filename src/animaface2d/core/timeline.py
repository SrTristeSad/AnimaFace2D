"""Trilha não destrutiva de voz, visemas, expressão e movimento (segundos)."""
from dataclasses import asdict, dataclass, fields
from bisect import bisect_right
from animaface2d.core.errors import ProjectDataError
from animaface2d.core.face import FacePose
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

    def __post_init__(self):
        if (not isinstance(self.layer_id, str) or not isinstance(self.lip, LipTrack)
            or not isinstance(self.audio_sha256, str) or len(self.audio_sha256) != 64
            or any(c not in "0123456789abcdef" for c in self.audio_sha256)
            or type(self.fps) is not int or not 1 <= self.fps <= 60
            or not isinstance(self.intensity, (int,float)) or not 0 <= self.intensity <= 1):
            raise ProjectDataError("Timeline inválida.")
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
        lip = FacePose().blend(self.lip.pose_at(time), self.intensity)
        exp = interpolate(self.expressions, time)
        mov = interpolate(self.movements, time)
        values = {}
        for f in fields(FacePose):
            low = 0 if f.name in ("mouth_open","mouth_round","mouth_wide","blink_left","blink_right") else -1
            values[f.name] = max(low, min(1., sum(getattr(p,f.name) for p in (lip,exp,mov))))
        return FacePose(**values)

    def to_dict(self): return asdict(self)

    @classmethod
    def from_dict(cls, data):
        try:
            lip = LipTrack(data["lip"]["duration"], tuple(VisemeSegment(**s) for s in data["lip"]["segments"]))
            tracks = {name:tuple(PoseKey(k["time"],FacePose(**k["pose"])) for k in data.get(name,[]))
                      for name in ("expressions","movements")}
            return cls(data["layer_id"],lip,data["audio_sha256"],data.get("fps",30),data.get("intensity",1.),**tracks)
        except (TypeError, ValueError, KeyError, AttributeError) as exc:
            raise ProjectDataError("Dados da timeline inválidos.") from exc
