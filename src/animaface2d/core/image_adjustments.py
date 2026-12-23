"""Ajustes não destrutivos da imagem de origem.

O original nunca é alterado. Estes valores descrevem como a imagem é
apresentada, e o motor os aplica sempre a partir da origem.
"""

from __future__ import annotations

import math

from dataclasses import dataclass
from typing import Any

from animaface2d.core.errors import ProjectDataError

SCALE_MIN, SCALE_MAX = 10.0, 400.0
COLOR_MIN, COLOR_MAX = -100, 100
ROTATION_LIMIT = 180.0
OPACITY_MIN, OPACITY_MAX = 0, 100


class InvalidAdjustmentError(ProjectDataError):
    """Ajuste fora do intervalo permitido."""


def _int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise InvalidAdjustmentError(f"'{name}' deve ser um número inteiro.")
    return value


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidAdjustmentError(f"'{name}' deve ser um número.")
    return float(value)


def _bool(value: Any, name: str) -> bool:
    if not isinstance(value, bool):
        raise InvalidAdjustmentError(f"'{name}' deve ser verdadeiro ou falso.")
    return value


def _in_range(value: float, low: float, high: float, name: str) -> None:
    if not low <= value <= high:
        raise InvalidAdjustmentError(f"'{name}' deve estar entre {low:g} e {high:g}.")


@dataclass(frozen=True)
class Crop:
    """Recorte em pixels da imagem de origem."""

    x: int
    y: int
    width: int
    height: int

    def __post_init__(self) -> None:
        _int(self.x, "crop.x")
        _int(self.y, "crop.y")
        _int(self.width, "crop.width")
        _int(self.height, "crop.height")
        if self.x < 0 or self.y < 0:
            raise InvalidAdjustmentError("A posição do recorte não pode ser negativa.")
        if self.width <= 0 or self.height <= 0:
            raise InvalidAdjustmentError("A largura e a altura do recorte devem ser maiores que zero.")

    def to_dict(self) -> dict[str, int]:
        return {"x": self.x, "y": self.y, "width": self.width, "height": self.height}

    @classmethod
    def from_dict(cls, data: Any) -> Crop:
        if not isinstance(data, dict):
            raise InvalidAdjustmentError("O recorte deve ser um objeto.")
        return cls(
            x=_int(data.get("x"), "crop.x"),
            y=_int(data.get("y"), "crop.y"),
            width=_int(data.get("width"), "crop.width"),
            height=_int(data.get("height"), "crop.height"),
        )


@dataclass(frozen=True)
class ImageAdjustments:
    crop: Crop | None = None
    rotation_degrees: float = 0.0
    flip_horizontal: bool = False
    flip_vertical: bool = False
    scale_percent: float = 100.0
    brightness: int = 0
    contrast: int = 0
    saturation: int = 0
    opacity_percent: int = 100

    def __post_init__(self) -> None:
        _in_range(_number(self.rotation_degrees, "rotation_degrees"), -ROTATION_LIMIT, ROTATION_LIMIT, "rotation_degrees")
        _bool(self.flip_horizontal, "flip_horizontal")
        _bool(self.flip_vertical, "flip_vertical")
        _in_range(_number(self.scale_percent, "scale_percent"), SCALE_MIN, SCALE_MAX, "scale_percent")
        for name in ("brightness", "contrast", "saturation"):
            _in_range(_int(getattr(self, name), name), COLOR_MIN, COLOR_MAX, name)
        _in_range(_int(self.opacity_percent, "opacity_percent"), OPACITY_MIN, OPACITY_MAX, "opacity_percent")
        if self.crop is not None and not isinstance(self.crop, Crop):
            raise InvalidAdjustmentError("'crop' deve ser um recorte válido ou vazio.")

    @property
    def is_identity(self) -> bool:
        return self == ImageAdjustments()

    def to_dict(self) -> dict[str, Any]:
        return {
            "crop": self.crop.to_dict() if self.crop else None,
            "rotation_degrees": self.rotation_degrees,
            "flip_horizontal": self.flip_horizontal,
            "flip_vertical": self.flip_vertical,
            "scale_percent": self.scale_percent,
            "brightness": self.brightness,
            "contrast": self.contrast,
            "saturation": self.saturation,
            "opacity_percent": self.opacity_percent,
        }

    @classmethod
    def from_dict(cls, data: Any) -> ImageAdjustments:
        if not isinstance(data, dict):
            raise InvalidAdjustmentError("Os ajustes devem ser um objeto.")
        crop_data = data.get("crop")
        return cls(
            crop=Crop.from_dict(crop_data) if crop_data is not None else None,
            rotation_degrees=_number(data.get("rotation_degrees", 0.0), "rotation_degrees"),
            flip_horizontal=_bool(data.get("flip_horizontal", False), "flip_horizontal"),
            flip_vertical=_bool(data.get("flip_vertical", False), "flip_vertical"),
            scale_percent=_number(data.get("scale_percent", 100.0), "scale_percent"),
            brightness=_int(data.get("brightness", 0), "brightness"),
            contrast=_int(data.get("contrast", 0), "contrast"),
            saturation=_int(data.get("saturation", 0), "saturation"),
            opacity_percent=_int(data.get("opacity_percent", 100), "opacity_percent"),
        )


def planned_size(width: int, height: int, adjustments: ImageAdjustments) -> tuple[int, int]:
    """Tamanho da imagem depois de recorte, rotação e escala, calculado sem tocar nos pixels.

    Segue a mesma ordem do motor: recorte → rotação com expansão → escala. O espelho não muda o tamanho.
    A expansão da rotação é um limite superior: o Pillow calcula ceil(máx) − floor(mín), que fica
    até 1 pixel acima do valor exato. Aqui usa-se ceil(exato) + 1, então o valor planejado nunca é menor
    que o real. Antes da escala a sobra é de até 1 pixel; a escala multiplica essa sobra.
    """
    if adjustments.crop is not None:
        width, height = adjustments.crop.width, adjustments.crop.height
    if adjustments.rotation_degrees:
        radians = math.radians(adjustments.rotation_degrees)
        cos, sin = abs(math.cos(radians)), abs(math.sin(radians))
        # O epsilon evita que erros de ponto flutuante (50,000000000000006) somem 1 pixel a mais.
        width, height = (math.ceil(width * cos + height * sin - 1e-6) + 1,
                         math.ceil(width * sin + height * cos - 1e-6) + 1)
    if adjustments.scale_percent != 100.0:
        factor = adjustments.scale_percent / 100.0
        width, height = max(1, round(width * factor)), max(1, round(height * factor))
    return width, height

