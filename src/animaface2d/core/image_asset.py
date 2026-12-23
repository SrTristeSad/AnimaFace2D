"""Imagens de origem e camadas que as usam. Sem dependência de biblioteca de imagem.

A decodificação real fica na camada engine. Aqui ficam só os dados que vão
para o projeto e as regras que dá para verificar sem abrir o arquivo.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from animaface2d.core.errors import ProjectDataError
from animaface2d.core.face import FaceRig
from animaface2d.core.mask import LayerMask
from animaface2d.core.image_adjustments import ImageAdjustments, InvalidAdjustmentError

MAX_ASSET_BYTES = 64 * 1024 * 1024
MAX_SIDE_PIXELS = 8192
LAYER_NAME_MAX = 200
MAX_TOTAL_PIXELS = 40_000_000
# Proposta (ver TECH_DECISIONS.md, TD-013): pixels que uma camada pode ocupar depois de
# rotação e escala. RGBA usa 4 bytes por pixel, então 64 M pixels são cerca de 256 MB por buffer.
MAX_OUTPUT_PIXELS = 64_000_000

# Maior lado da prévia mostrada no palco. A exportação usa sempre a resolução total.
PREVIEW_MAX_SIDE = 2048

# Formatos aceitos na Etapa 2 e a extensão usada dentro do projeto.
SUPPORTED_FORMATS: dict[str, str] = {"PNG": "png", "JPEG": "jpg", "BMP": "bmp", "WEBP": "webp"}
EXTENSION_TO_FORMAT = {ext: fmt for fmt, ext in SUPPORTED_FORMATS.items()}

_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")


def derive_layer_name(filename: str) -> tuple[str, bool]:
    """Nome inicial da camada a partir do nome do arquivo. Devolve (nome, se foi abreviado).

    Projetos antigos podem ter nomes maiores que o limite atual: o limite só vale para
    operações novas. Quando um nome é abreviado, o nome completo continua guardado no
    recurso (`ImageAsset.original_name`), então nada se perde.
    """
    stem = Path(filename).stem.strip() or "Imagem"
    if len(stem) <= LAYER_NAME_MAX:
        return stem, False
    return stem[:LAYER_NAME_MAX].rstrip(), True


class InvalidImageError(ProjectDataError):
    """Imagem não suportada, corrompida ou grande demais."""


def is_valid_id(value: Any) -> bool:
    return isinstance(value, str) and _ID_PATTERN.match(value) is not None


def check_dimensions(width: int, height: int) -> None:
    if width <= 0 or height <= 0:
        raise InvalidImageError("A imagem não tem dimensões válidas.")
    if width > MAX_SIDE_PIXELS or height > MAX_SIDE_PIXELS:
        raise InvalidImageError(f"A imagem passa do limite de {MAX_SIDE_PIXELS} pixels por lado.")
    if width * height > MAX_TOTAL_PIXELS:
        raise InvalidImageError("A imagem tem pixels demais para este projeto.")


@dataclass(frozen=True)
class ImageAsset:
    """Imagem de origem guardada dentro do projeto. Os bytes ficam no arquivo ZIP, em assets/."""

    id: str
    original_name: str
    format: str
    width: int
    height: int

    def __post_init__(self) -> None:
        if not is_valid_id(self.id):
            raise InvalidImageError("Identificador de imagem inválido.")
        if self.format not in SUPPORTED_FORMATS:
            raise InvalidImageError(f"Formato de imagem não suportado: {self.format}.")
        check_dimensions(self.width, self.height)

    @property
    def extension(self) -> str:
        return SUPPORTED_FORMATS[self.format]

    @property
    def archive_path(self) -> str:
        return f"assets/{self.id}.{self.extension}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "original_name": self.original_name,
            "format": self.format,
            "width": self.width,
            "height": self.height,
        }

    @classmethod
    def from_dict(cls, data: Any) -> ImageAsset:
        if not isinstance(data, dict):
            raise InvalidImageError("Cada imagem do projeto deve ser um objeto.")
        try:
            return cls(
                id=data.get("id"),
                original_name=_text(data.get("original_name"), "original_name"),
                format=data.get("format"),
                width=_int(data.get("width"), "width"),
                height=_int(data.get("height"), "height"),
            )
        except (TypeError, ValueError) as exc:
            raise InvalidImageError(str(exc)) from exc


@dataclass(frozen=True)
class ImageLayer:
    """Uso de uma imagem de origem no projeto, com seus ajustes não destrutivos."""

    id: str
    name: str
    asset_id: str
    adjustments: ImageAdjustments = field(default_factory=ImageAdjustments)
    face_rig: FaceRig | None = None
    mask: LayerMask | None = None

    def __post_init__(self) -> None:
        if not is_valid_id(self.id):
            raise ProjectDataError("Identificador de camada inválido.")
        if not is_valid_id(self.asset_id):
            raise ProjectDataError("Camada aponta para uma imagem com identificador inválido.")
        if self.mask is not None and not isinstance(self.mask, LayerMask):
            raise ProjectDataError("Máscara inválida.")
        if self.face_rig is not None and not isinstance(self.face_rig, FaceRig):
            raise ProjectDataError("Configuração facial inválida.")
        if not self.name.strip():
            raise ProjectDataError("A camada precisa de um nome.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "asset_id": self.asset_id,
            "adjustments": self.adjustments.to_dict(),
            **({"face_rig": self.face_rig.to_dict()} if self.face_rig is not None else {}),
            **({"mask": self.mask.to_dict()} if self.mask is not None else {}),
        }

    @classmethod
    def from_dict(cls, data: Any) -> ImageLayer:
        if not isinstance(data, dict):
            raise ProjectDataError("Cada camada deve ser um objeto.")
        try:
            return cls(
                id=data.get("id"),
                name=_text(data.get("name"), "name"),
                asset_id=data.get("asset_id"),
                adjustments=ImageAdjustments.from_dict(data.get("adjustments", {})),
                face_rig=FaceRig.from_dict(data["face_rig"]) if "face_rig" in data else None,
                mask=LayerMask.from_dict(data["mask"]) if "mask" in data else None,
            )
        except InvalidAdjustmentError:
            raise
        except (TypeError, ValueError) as exc:
            raise ProjectDataError(str(exc)) from exc


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str):
        raise ProjectDataError(f"'{name}' deve ser texto.")
    return value


def _int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ProjectDataError(f"'{name}' deve ser um número inteiro.")
    return value
