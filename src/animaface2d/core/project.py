from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from animaface2d.core.errors import ProjectDataError
from animaface2d.core.timeline import Timeline
from animaface2d.core.image_asset import ImageAsset, ImageLayer

MAX_NAME_LENGTH = 200
DEFAULT_NAME = "Sem título"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _check_timestamp(value: Any, field_name: str) -> str:
    if not isinstance(value, str):
        raise ProjectDataError(f"'{field_name}' deve ser texto no formato ISO 8601.")
    try:
        datetime.fromisoformat(value)
    except ValueError as exc:
        raise ProjectDataError(f"'{field_name}' não está no formato ISO 8601.") from exc
    return value


@dataclass
class Project:
    """Projeto: metadados, imagens de origem, camadas e personagens.

    `characters` continua vazio até a Etapa 3. `assets` e `layers` chegaram na Etapa 2.
    """

    name: str = DEFAULT_NAME
    created_at: str = field(default_factory=_now_iso)
    modified_at: str = field(default_factory=_now_iso)
    characters: list[dict[str, Any]] = field(default_factory=list)
    assets: list[ImageAsset] = field(default_factory=list)
    layers: list[ImageLayer] = field(default_factory=list)

    timeline: Timeline | None = None
    audio_wav: bytes | None = field(default=None, repr=False)

    def asset(self, asset_id: str) -> ImageAsset:
        for asset in self.assets:
            if asset.id == asset_id:
                return asset
        raise ProjectDataError("Imagem não encontrada no projeto.")

    def add_asset(self, asset: ImageAsset) -> None:
        if any(existing.id == asset.id for existing in self.assets):
            raise ProjectDataError("Já existe uma imagem com este identificador.")
        self.assets.append(asset)

    def remove_layer(self, layer_id: str) -> ImageLayer:
        for index, layer in enumerate(self.layers):
            if layer.id == layer_id:
                return self.layers.pop(index)
        raise ProjectDataError("Camada não encontrada no projeto.")

    def remove_asset(self, asset_id: str) -> None:
        if any(layer.asset_id == asset_id for layer in self.layers):
            raise ProjectDataError("A imagem ainda é usada por uma camada.")
        self.assets = [asset for asset in self.assets if asset.id != asset_id]

    def add_layer(self, layer: ImageLayer) -> None:
        if any(existing.id == layer.id for existing in self.layers):
            raise ProjectDataError("Já existe uma camada com este identificador.")
        self.asset(layer.asset_id)  # garante que a imagem existe
        self.layers.append(layer)

    def rename(self, new_name: str) -> None:
        cleaned = new_name.strip()
        if not cleaned:
            raise ProjectDataError("O nome do projeto não pode ficar vazio.")
        if len(cleaned) > MAX_NAME_LENGTH:
            raise ProjectDataError(f"O nome do projeto tem no máximo {MAX_NAME_LENGTH} caracteres.")
        self.name = cleaned

    def touch(self) -> None:
        self.modified_at = _now_iso()

    def state_key(self):
        """Comparação do estado usando modelos imutáveis, sem serializar a timeline."""
        return (self.name, self.characters, tuple(self.assets), tuple(self.layers), self.timeline)

    def content(self) -> dict[str, Any]:
        """Conteúdo que conta como alteração. Exclui os carimbos de tempo."""
        return {
            "name": self.name,
            "characters": self.characters,
            "assets": [asset.to_dict() for asset in self.assets],
            "layers": [layer.to_dict() for layer in self.layers],
            **({"timeline": self.timeline.to_dict()} if self.timeline else {}),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "created_at": self.created_at,
            "modified_at": self.modified_at,
            "characters": self.characters,
            "assets": [asset.to_dict() for asset in self.assets],
            "layers": [layer.to_dict() for layer in self.layers],
            **({"timeline": self.timeline.to_dict()} if self.timeline else {}),
        }

    @classmethod
    def from_dict(cls, data: Any) -> Project:
        if not isinstance(data, dict):
            raise ProjectDataError("Os dados do projeto devem ser um objeto.")
        required = ("name", "created_at", "modified_at", "characters")
        missing = [key for key in required if key not in data]
        if missing:
            raise ProjectDataError(f"Campos obrigatórios ausentes: {', '.join(missing)}.")

        name = _expect_str(data["name"], "name")
        cleaned = name.strip()
        if not cleaned:
            raise ProjectDataError("O nome do projeto não pode ficar vazio.")
        if len(cleaned) > MAX_NAME_LENGTH:
            raise ProjectDataError(f"O nome do projeto tem no máximo {MAX_NAME_LENGTH} caracteres.")
        characters = data["characters"]
        if not isinstance(characters, list):
            raise ProjectDataError("'characters' deve ser uma lista.")
        assets = _load_list(data, "assets", ImageAsset.from_dict)
        layers = _load_list(data, "layers", ImageLayer.from_dict)
        _check_unique([asset.id for asset in assets], "imagem")
        _check_unique([layer.id for layer in layers], "camada")
        known_assets = {asset.id for asset in assets}
        for layer in layers:
            if layer.asset_id not in known_assets:
                raise ProjectDataError("Uma camada usa uma imagem que não existe no projeto.")
        timeline = Timeline.from_dict(data["timeline"]) if "timeline" in data else None
        if timeline and not any(l.id == timeline.layer_id and l.face_rig for l in layers):
            raise ProjectDataError("Timeline sem rosto associado.")
        return cls(
            name=cleaned,
            created_at=_check_timestamp(data["created_at"], "created_at"),
            modified_at=_check_timestamp(data["modified_at"], "modified_at"),
            characters=characters,
            assets=assets,
            layers=layers,
            timeline=timeline,
        )


def _load_list(data: dict[str, Any], key: str, loader: Any) -> list[Any]:
    """Campos novos na v2. Arquivos v1 não têm essas chaves e recebem lista vazia."""
    raw = data.get(key, [])
    if not isinstance(raw, list):
        raise ProjectDataError(f"'{key}' deve ser uma lista.")
    if len(raw) > (510 if key=="assets" else 2048):
        raise ProjectDataError(f"'{key}' excede o limite de entradas.")
    return [loader(item) for item in raw]


def _check_unique(ids: list[str], label: str) -> None:
    if len(set(ids)) != len(ids):
        raise ProjectDataError(f"Há {label} repetida no projeto.")


def _expect_str(value: Any, field_name: str) -> str:
    if not isinstance(value, str):
        raise ProjectDataError(f"'{field_name}' deve ser texto.")
    return value
