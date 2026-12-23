"""Controles faciais em coordenadas normalizadas da imagem original, somente 2D."""
from __future__ import annotations

from dataclasses import dataclass, fields, replace
from math import hypot
from typing import Any

from animaface2d.core.errors import ProjectDataError
from animaface2d.core.appearance import FaceAppearance

Point = tuple[float, float]

# Esquerda e direita referem-se à imagem, não ao ator. Guia inicial editável,
# não detecção automática, nem cópia de topologia de outro software.
LANDMARKS = (
    ("têmpora E", .23, .33), ("testa", .50, .16), ("têmpora D", .77, .33),
    ("mandíbula E", .28, .71), ("queixo", .50, .86), ("mandíbula D", .72, .71),
    ("sobrancelha E externa", .30, .36), ("sobrancelha E interna", .43, .35),
    ("sobrancelha D interna", .57, .35), ("sobrancelha D externa", .70, .36),
    ("olho E externo", .29, .44), ("olho E superior", .36, .42),
    ("olho E interno", .43, .44), ("olho E inferior", .36, .46),
    ("olho D interno", .57, .44), ("olho D superior", .64, .42),
    ("olho D externo", .71, .44), ("olho D inferior", .64, .46),
    ("nariz raiz", .50, .40), ("nariz E", .44, .59),
    ("nariz ponta", .50, .57), ("nariz D", .56, .59),
    ("boca E", .40, .68), ("lábio superior", .50, .66),
    ("boca D", .60, .68), ("lábio inferior", .50, .70),
)
NAMES = tuple(name for name, _, _ in LANDMARKS)
BOUNDARY = ((0., 0.), (.5, 0.), (1., 0.), (1., .5),
            (1., 1.), (.5, 1.), (0., 1.), (0., .5))


@dataclass(frozen=True)
class FaceRig:
    points: tuple[Point, ...] = tuple((x, y) for _, x, y in LANDMARKS)

    appearance: FaceAppearance | None = None

    def __post_init__(self):
        if self.appearance is not None and not isinstance(self.appearance,FaceAppearance):
            raise ProjectDataError("Aparência facial inválida.")
        if not isinstance(self.points, tuple) or len(self.points) != len(NAMES):
            raise ProjectDataError("Quantidade de pontos faciais inválida.")
        for i, p in enumerate(self.points):
            if (not isinstance(p, tuple) or len(p) != 2 or
                    any(isinstance(v, bool) or not isinstance(v, (int, float)) or
                        not .002 <= v <= .998 for v in p)):
                raise ProjectDataError("Ponto facial fora da imagem.")
            if any(hypot(p[0] - q[0], p[1] - q[1]) < .001 for q in self.points[:i]):
                raise ProjectDataError("Separe os pontos faciais sobrepostos.")

    def moved(self, index: int, point: Point) -> FaceRig:
        if not 0 <= index < len(self.points):
            raise ProjectDataError("Ponto facial desconhecido.")
        points = list(self.points)
        points[index] = point
        return replace(self,points=tuple(points))

    def to_dict(self) -> dict[str, Any]:
        return {"points": [list(p) for p in self.points], **({"appearance":self.appearance.to_dict()} if self.appearance is not None else {})}

    @classmethod
    def from_dict(cls, data: Any) -> FaceRig:
        if not isinstance(data, dict) or not isinstance(data.get("points"), list):
            raise ProjectDataError("Configuração facial inválida.")
        raw = data["points"]
        if len(raw) != len(NAMES) or any(not isinstance(p, list) or len(p) != 2 for p in raw):
            raise ProjectDataError("Pontos faciais inválidos.")
        return cls(tuple(tuple(p) for p in raw), FaceAppearance.from_dict(data["appearance"]) if "appearance" in data else None)

@dataclass(frozen=True)
class FacePose:
    mouth_open: float = 0.
    smile: float = 0.
    brows: float = 0.
    blink_left: float = 0.
    blink_right: float = 0.
    turn: float = 0.
    tilt: float = 0.
    gaze_left_x: float = 0.
    gaze_left_y: float = 0.
    gaze_right_x: float = 0.
    gaze_right_y: float = 0.
    mouth_round: float = 0.
    mouth_wide: float = 0.

    def __post_init__(self):
        for field in fields(self):
            v = getattr(self, field.name)
            low = 0 if field.name in ("mouth_open", "blink_left", "blink_right","mouth_round","mouth_wide") else -1
            if not isinstance(v, (float, int)) or isinstance(v, bool) or not low <= v <= 1:
                raise ProjectDataError(f"Intensidade inválida: {field.name}.")

    def blend(self, target: FacePose, fraction: float) -> FacePose:
        if not isinstance(fraction, (int,float)) or isinstance(fraction,bool) or not 0 <= fraction <= 1:
            raise ProjectDataError("Interpolação fora do intervalo.")
        t = fraction * fraction * (3 - 2 * fraction)
        return FacePose(**{f.name: getattr(self, f.name) * (1-t) + getattr(target, f.name)*t
                           for f in fields(self)})
