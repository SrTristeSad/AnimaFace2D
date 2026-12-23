"""Máscara não destrutiva: pincel e restauração em coordenadas da origem."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from animaface2d.core.errors import ProjectDataError
from animaface2d.core.face import Point

MAX_STROKES = 256
MAX_STROKE_POINTS = 512


def _number(value, low, high):
    return isinstance(value, (float,int)) and not isinstance(value,bool) and low <= value <= high


@dataclass(frozen=True)
class MaskStroke:
    points: tuple[Point, ...]
    radius: float
    opacity: float = 1.
    restore: bool = False

    def __post_init__(self):
        if (not isinstance(self.points, tuple) or not 1 <= len(self.points) <= MAX_STROKE_POINTS or
                any(not isinstance(p,tuple) or len(p)!=2 or
                    any(not _number(v,0,1) for v in p) for p in self.points) or
                not _number(self.radius,.001,.25) or not _number(self.opacity,0,1) or
                not isinstance(self.restore,bool)):
            raise ProjectDataError("Traço de máscara inválido.")

    def to_dict(self):
        return {"points":[list(p) for p in self.points],"radius":self.radius,
                "opacity":self.opacity,"restore":self.restore}

    @classmethod
    def from_dict(cls, data: Any):
        if not isinstance(data,dict) or not isinstance(data.get("points"),list):
            raise ProjectDataError("Traço de máscara inválido.")
        raw=data["points"]
        if not 1 <= len(raw) <= MAX_STROKE_POINTS or any(not isinstance(p,list) for p in raw):
            raise ProjectDataError("Traço de máscara inválido.")
        return cls(tuple(tuple(p) for p in raw),data.get("radius"),data.get("opacity"),data.get("restore"))


@dataclass(frozen=True)
class LayerMask:
    strokes: tuple[MaskStroke,...] = ()

    def __post_init__(self):
        if (not isinstance(self.strokes,tuple) or len(self.strokes)>MAX_STROKES or
                any(not isinstance(s,MaskStroke) for s in self.strokes)):
            raise ProjectDataError("A máscara ultrapassa o limite de traços ou é inválida.")

    def appended(self, stroke):
        return LayerMask(self.strokes+(stroke,))

    def to_dict(self):
        return {"strokes":[s.to_dict() for s in self.strokes]}

    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict) or not isinstance(data.get("strokes"),list) or len(data["strokes"])>MAX_STROKES:
            raise ProjectDataError("Máscara inválida.")
        return cls(tuple(MaskStroke.from_dict(s) for s in data["strokes"]))
