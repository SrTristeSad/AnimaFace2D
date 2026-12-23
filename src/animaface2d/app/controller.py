from __future__ import annotations

import uuid
from copy import deepcopy
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import fields, replace
from pathlib import Path

from PIL import Image

from animaface2d.app.commands import AddImage, RemoveLayer, RenameLayer, SetAdjustments, SetFaceRig, SetMask, UndoStack, ResourceChange
from animaface2d.core.errors import ProjectError
from animaface2d.core.face import FaceRig, FacePose
from animaface2d.core.mask import LayerMask
from animaface2d.engine.mask import apply_mask
from animaface2d.core.image_adjustments import ImageAdjustments, planned_size
from animaface2d.core.image_asset import (
    MAX_OUTPUT_PIXELS,
    PREVIEW_MAX_SIDE,
    LAYER_NAME_MAX,
    MAX_ASSET_BYTES,
    ImageLayer,
    InvalidImageError,
    derive_layer_name,
)
from animaface2d.core.project import DEFAULT_NAME, Project
from animaface2d.engine.adjustments import apply_adjustments, render_preview, prepare_preview, finish_preview, too_large_message
from animaface2d.engine.image_cache import DecodeCache
from animaface2d.engine.image_source import decode_image, inspect_image
from animaface2d.io import project_file
from animaface2d.io.project_file import ProjectBundle, ProjectFileError, load_project_bundle, save_project


class NoProjectPathError(ProjectError):
    """Salvar sem caminho definido. Use salvar como."""


@contextmanager
def _render_errors() -> Iterator[None]:
    """Traduz falhas de memória e de imagem grande demais em erro de projeto, com mensagem."""
    try:
        yield
    except MemoryError as exc:
        raise ProjectError("Não há memória suficiente para renderizar esta camada.") from exc
    except Image.DecompressionBombError as exc:
        raise ProjectError("A imagem é grande demais para ser processada.") from exc
    except (OSError, ValueError) as exc:
        # Pillow levanta OSError para dados truncados ou ilegíveis, e ValueError para parâmetros inválidos.
        # ProjectError não herda dessas classes, então erros de projeto não são reembrulhados aqui.
        raise ProjectError(f"Não foi possível processar a imagem desta camada: {exc}") from exc


class ProjectController:
    """Estado da sessão: projeto, bytes das imagens, caminho, alterações não salvas e histórico."""

    def __init__(
        self,
        project: Project | None = None,
        asset_data: dict[str, bytes] | None = None,
        history: UndoStack | None = None,
        decode_cache: DecodeCache | None = None,
    ) -> None:
        self._project = project or Project()
        self._asset_data: dict[str, bytes] = dict(asset_data or {})
        self._path: Path | None = None
        self._saved_content = self._clean_key()
        self._history = history if history is not None else UndoStack()
        # `or` não serve aqui: DecodeCache vazio é falso em Python, e o cache recebido seria descartado.
        self._decoded = decode_cache if decode_cache is not None else DecodeCache()
        self._preview_cache = DecodeCache(32 * 1024 * 1024,max_items=4)

    @property
    def project(self) -> Project:
        return self._project

    @property
    def path(self) -> Path | None:
        return self._path

    @property
    def display_name(self) -> str:
        return self._project.name or DEFAULT_NAME

    def _clean_key(self):
        name,characters,assets,layers,timeline=self._project.state_key()
        return (name,deepcopy(characters),assets,layers,timeline)

    @property
    def is_dirty(self) -> bool:
        return self._project.state_key() != self._saved_content

    @property
    def can_undo(self) -> bool:
        return self._history.can_undo

    @property
    def can_redo(self) -> bool:
        return self._history.can_redo

    def new(self, name: str = DEFAULT_NAME) -> None:
        self._project = Project(name=name)
        self._asset_data = {}
        self._decoded.clear();self._preview_cache.clear()
        self._path = None
        self._saved_content = self._clean_key()
        self._history.clear()

    def open(self, path: str | Path) -> None:
        """Abre um projeto. Tudo é validado antes; se algo falhar, o projeto atual não muda."""
        bundle: ProjectBundle = load_project_bundle(path)
        _verify_bundle(bundle)
        self._project = bundle.project
        self._asset_data = bundle.asset_data
        self._decoded.clear();self._preview_cache.clear()
        self._path = Path(path)
        self._saved_content = self._clean_key()
        self._history.clear()

    def snapshot(self) -> ProjectBundle:
        """Cópia independente dos metadados; bytes e dataclasses congeladas são compartilhados."""
        project = replace(self._project, characters=deepcopy(self._project.characters),
                          assets=list(self._project.assets), layers=list(self._project.layers))
        return ProjectBundle(project, dict(self._asset_data))

    def restore_recovery(self, path: str | Path) -> None:
        """Recupera como projeto não salvo, nunca vinculando o arquivo de recuperação."""
        self.open(path)
        self._path = None
        self._saved_content = None

    def resource_rows(self):
        return [(asset, len(self._asset_data[asset.id]),
                 tuple(l.name for l in self._project.layers if l.asset_id == asset.id))
                for asset in self._project.assets]

    def resource_bytes(self, asset_id):
        self._project.asset(asset_id)
        return self._asset_data[asset_id]

    def _resources(self):
        return (tuple(self._project.assets), tuple(self._project.layers), dict(self._asset_data))

    def _set_resources(self, state):
        assets, layers, data = state
        if self._asset_data.keys()!=data.keys():self._preview_cache.clear()
        for key in self._asset_data.keys() - data.keys():
            self._decoded.discard(key)
        self._project.assets = list(assets)
        self._project.layers = list(layers)
        self._asset_data = dict(data)

    def _change_resources(self, assets, layers, data):
        if len(layers)>max(2048,len(self._project.layers)):
            raise ProjectError("O projeto atingiu o limite de 2048 camadas.")
        if len(assets)+2+bool(self._project.timeline)>project_file.MAX_ARCHIVE_ENTRIES:
            raise ProjectError("O projeto atingiu o limite de recursos.")
        if sum(map(len,data.values()))>project_file.MAX_TOTAL_ASSET_BYTES:
            raise ProjectError("O conjunto de imagens ultrapassaria o limite do projeto.")
        self._history.execute(ResourceChange(self,self._resources(),(tuple(assets),tuple(layers),data)))

    def duplicate_layer(self, layer_id):
        layer=self._project.layers[self._layer_index(layer_id)]
        copy=replace(layer,id=uuid.uuid4().hex,name=(layer.name[:190]+" (cópia)")[:LAYER_NAME_MAX])
        self._change_resources(self._project.assets,[*self._project.layers,copy],dict(self._asset_data))
        return copy

    def remove_unused_resources(self):
        used={l.asset_id for l in self._project.layers}
        assets=[a for a in self._project.assets if a.id in used]
        count=len(self._project.assets)-len(assets)
        if count:self._change_resources(assets,self._project.layers,{k:v for k,v in self._asset_data.items() if k in used})
        return count

    def replace_resource(self, asset_id, path):
        old=self._project.asset(asset_id)
        source=Path(path)
        with source.open("rb") as f:data=f.read(MAX_ASSET_BYTES+1)
        if len(data)>MAX_ASSET_BYTES:raise InvalidImageError("Imagem grande demais.")
        asset=inspect_image(data,original_name=source.name,asset_id=uuid.uuid4().hex)
        if (asset.width,asset.height)!=(old.width,old.height):
            raise ProjectError("A substituição exige as mesmas dimensões para preservar recorte, máscara e rig.")
        assets=[asset if a.id==asset_id else a for a in self._project.assets]
        layers=[replace(l,asset_id=asset.id) if l.asset_id==asset_id else l for l in self._project.layers]
        new_data={k:v for k,v in self._asset_data.items() if k!=asset_id};new_data[asset.id]=data
        self._change_resources(assets,layers,new_data)
        return asset

    def character_bundle(self, layer_id, name):
        layer=self._project.layers[self._layer_index(layer_id)]
        if not layer.face_rig:raise ProjectError("Configure o rosto antes de salvar um personagem.")
        project=Project()
        project.rename(name)
        asset=self._project.asset(layer.asset_id)
        project.assets=[asset];project.layers=[replace(layer,name=project.name)]
        return ProjectBundle(project,{asset.id:self._asset_data[asset.id]})

    def add_character(self, bundle):
        _verify_bundle(bundle)
        project=bundle.project
        if (len(project.layers)!=1 or len(project.assets)!=1 or not project.layers[0].face_rig
                or project.timeline or project.characters):
            raise ProjectError("O arquivo não contém um personagem reutilizável válido.")
        layer=project.layers[0];asset=project.assets[0];data=bundle.asset_data[asset.id]
        # Compartilha a mesma origem se já existe uma cópia idêntica no projeto.
        existing=next((a for a in self._project.assets if (a.format,a.width,a.height)==(asset.format,asset.width,asset.height)
                       and self._asset_data[a.id]==data),None)
        assets=list(self._project.assets);new_data=dict(self._asset_data)
        if existing:asset=existing
        else:
            asset=replace(asset,id=uuid.uuid4().hex);assets.append(asset);new_data[asset.id]=data
        layer=replace(layer,id=uuid.uuid4().hex,asset_id=asset.id)
        self._change_resources(assets,[*self._project.layers,layer],new_data)
        return layer

    def rename(self, new_name: str) -> None:
        self._project.rename(new_name)

    def save(self) -> None:
        if self._path is None:
            raise NoProjectPathError("O projeto ainda não tem arquivo. Use Salvar como.")
        self._write(self._path)

    def save_as(self, path: str | Path) -> None:
        self._write(Path(path))

    def import_image(self, path: str | Path) -> ImageLayer:
        """Importa uma imagem como nova camada, sem ajustes. Desfazível. Não grava no disco."""
        source = Path(path)
        if len(self._project.layers)>=2048:raise ProjectError("O projeto atingiu o limite de 2048 camadas.")
        if source.stat().st_size > MAX_ASSET_BYTES:
            raise InvalidImageError("A imagem é grande demais para este projeto.")
        if len(self._project.assets) + 3 + bool(self._project.timeline) > project_file.MAX_ARCHIVE_ENTRIES:
            raise InvalidImageError("O projeto atingiu o limite de recursos.")
        remaining = project_file.MAX_TOTAL_ASSET_BYTES - sum(map(len, self._asset_data.values()))
        if source.stat().st_size > remaining:
            raise InvalidImageError("O conjunto de imagens ultrapassaria o limite do projeto.")
        limit = min(MAX_ASSET_BYTES, remaining)
        with source.open("rb") as handle:
            data = handle.read(limit + 1)
        if len(data) > limit:
            raise InvalidImageError("A imagem ultrapassa o limite de recursos do projeto.")
        asset = inspect_image(data, original_name=source.name, asset_id=uuid.uuid4().hex)
        name, _shortened = derive_layer_name(source.name)
        layer = ImageLayer(id=uuid.uuid4().hex, name=name, asset_id=asset.id)
        self._history.execute(AddImage(self, asset, layer, data))
        return layer

    def set_adjustments(self, layer_id: str, adjustments: ImageAdjustments, *, coalesce: bool = False) -> None:
        """Troca os ajustes da camada.

        Com `coalesce`, mudanças seguidas de UM controle viram um passo só (ver app/commands.py).
        Mudanças em vários controles de uma vez nunca se agrupam.
        """
        layer = self._project.layers[self._layer_index(layer_id)]
        if layer.adjustments == adjustments:
            return
        self._check_crop(layer, adjustments)
        self._check_output(layer, adjustments)
        group = None
        if coalesce:
            changed = [f.name for f in fields(ImageAdjustments)
                       if getattr(layer.adjustments, f.name) != getattr(adjustments, f.name)]
            if len(changed) == 1:
                group = f"adjust:{layer_id}:{changed[0]}"
        self._history.execute(SetAdjustments(self, layer_id, layer.adjustments, adjustments), group_key=group)

    def set_mask(self, layer_id: str, mask: LayerMask | None) -> None:
        layer = self._project.layers[self._layer_index(layer_id)]
        if mask is not None and not isinstance(mask, LayerMask):
            raise ProjectError("Máscara inválida.")
        self._history.execute(SetMask(self, layer_id, layer.mask, mask if mask and mask.strokes else None))

    def _set_mask(self, layer_id: str, mask: LayerMask | None) -> None:
        index = self._layer_index(layer_id)
        self._project.layers[index] = replace(self._project.layers[index], mask=mask)

    def mask_editor_source(self, layer_id: str) -> Image.Image:
        with _render_errors():
            return render_preview(self.render_source(layer_id), ImageAdjustments(), 1024)

    def preview_mask(self, source: Image.Image, mask: LayerMask | None) -> Image.Image:
        with _render_errors():
            return apply_mask(source, mask)

    def _masked_source(self, layer: ImageLayer) -> Image.Image:
        source = self.render_source(layer.id)
        return apply_mask(source, layer.mask) if layer.mask else source

    def set_timeline(self, timeline, audio):
        from animaface2d.app.commands import SetTimeline
        candidate = replace(self._project, timeline=timeline, audio_wav=audio)
        if audio is not self._project.audio_wav or not timeline or not self._project.timeline or timeline.audio_sha256 != self._project.timeline.audio_sha256 or timeline.layer_id != self._project.timeline.layer_id or timeline.lip.duration != self._project.timeline.lip.duration or timeline.clips != self._project.timeline.clips:
            project_file._validate_audio(candidate)
        self._history.execute(SetTimeline(self, (self._project.timeline,self._project.audio_wav), (timeline,audio)))

    def _set_timeline(self, state):
        self._project.timeline, self._project.audio_wav = state

    def set_face_rig(self, layer_id: str, rig: FaceRig | None) -> None:
        layer = self._project.layers[self._layer_index(layer_id)]
        if rig is None and self._project.timeline and self._project.timeline.layer_id == layer_id:
            raise ProjectError("Remova a timeline antes de remover a configuração facial.")
        if rig is not None:
            self.face_mesh(rig)  # validate triangulation before committing
        self._history.execute(SetFaceRig(self, layer_id, layer.face_rig, rig))

    def _set_face_rig(self, layer_id: str, rig: FaceRig | None) -> None:
        index = self._layer_index(layer_id)
        self._project.layers[index] = replace(self._project.layers[index], face_rig=rig)

    def face_editor_source(self, layer_id: str, max_side: int = 768) -> Image.Image:
        with _render_errors():
            return render_preview(self._masked_source(self._project.layers[self._layer_index(layer_id)]), ImageAdjustments(), max_side)

    def face_mesh(self, rig: FaceRig):
        from animaface2d.engine.warp import FaceMesh
        return FaceMesh(rig)

    def preview_face(self, source: Image.Image, rig: FaceRig, pose: FacePose, intensity: float = 1.) -> Image.Image:
        with _render_errors():
            return self.face_mesh(rig).render(source, pose, intensity)

    def render_face(self, layer_id: str, pose: FacePose, intensity: float = 1.) -> Image.Image:
        """Render final a partir do original, seguido pelos ajustes existentes."""
        layer = self._project.layers[self._layer_index(layer_id)]
        if layer.face_rig is None:
            raise ProjectError("Configure os pontos faciais da camada primeiro.")
        with _render_errors():
            warped = self.face_mesh(layer.face_rig).render(self._masked_source(layer), pose, intensity)
            return apply_adjustments(warped, layer.adjustments)

    def end_gesture(self) -> None:
        """Chamado quando o usuário solta um controle. A próxima mudança começa um passo novo."""
        self._history.close_group()

    def rename_layer(self, layer_id: str, name: str) -> None:
        """Renomeia a camada. Desfazível."""
        cleaned = name.strip()
        if not cleaned:
            raise ProjectError("O nome da camada não pode ficar vazio.")
        layer = self._project.layers[self._layer_index(layer_id)]
        if layer.name == cleaned:
            return  # mesmo nome: não é uma operação nova, então o limite não se aplica
        if len(cleaned) > LAYER_NAME_MAX:
            raise ProjectError(f"O nome da camada tem no máximo {LAYER_NAME_MAX} caracteres.")
        self._history.execute(RenameLayer(self, layer_id, layer.name, cleaned))

    def remove_layer(self, layer_id: str) -> None:
        """Remove a camada e, se ninguém mais a usar, a imagem dela. Desfazível."""
        if self._project.timeline and self._project.timeline.layer_id == layer_id:
            raise ProjectError("Remova a timeline antes de remover seu personagem.")
        index = self._layer_index(layer_id)
        layer = self._project.layers[index]
        shared = any(other.asset_id == layer.asset_id for other in self._project.layers if other.id != layer.id)
        asset = None if shared else self._project.asset(layer.asset_id)
        asset_index = next(i for i, a in enumerate(self._project.assets) if a.id == layer.asset_id)
        data = None if shared else self._asset_data.get(layer.asset_id)
        self._history.execute(RemoveLayer(self, layer, index, asset, asset_index, data))

    def undo(self) -> bool:
        return self._history.undo()

    def redo(self) -> bool:
        return self._history.redo()

    def render_source(self, layer_id: str) -> Image.Image:
        """Imagem original da camada, sem ajustes, em RGBA. Usada pelo modo de recorte."""
        layer = self._project.layers[self._layer_index(layer_id)]
        with _render_errors():
            return self._decoded.get(layer.asset_id, lambda: decode_image(self._asset_data[layer.asset_id]))

    def render_layer(self, layer_id: str) -> Image.Image:
        """Imagem RGBA da camada com os ajustes aplicados. Recalculada a cada chamada."""
        layer = self._project.layers[self._layer_index(layer_id)]
        with _render_errors():
            return apply_adjustments(self._masked_source(layer), layer.adjustments)

    def render_preview(self, layer_id: str, max_side: int = PREVIEW_MAX_SIDE) -> Image.Image:
        """Prévia reduzida da camada, usada pelo palco. A exportação não usa esta função."""
        layer = self._project.layers[self._layer_index(layer_id)]
        with _render_errors():
            key=(layer.asset_id,layer.mask,layer.adjustments.crop,max_side)
            prepared=self._preview_cache.get(key,lambda:prepare_preview(self._masked_source(layer),layer.adjustments.crop,max_side))
            return finish_preview(prepared,layer.adjustments,max_side)

    # --- uso exclusivo de app/commands.py ----------------------------------

    def _check_output(self, layer: ImageLayer, adjustments: ImageAdjustments) -> None:
        """Recusa ajustes cuja imagem final ficaria grande demais, antes de qualquer pixel ser processado."""
        asset = self._project.asset(layer.asset_id)
        width, height = planned_size(asset.width, asset.height, adjustments)
        if width * height > MAX_OUTPUT_PIXELS:
            raise ProjectError(too_large_message(width * height, MAX_OUTPUT_PIXELS))

    def _check_crop(self, layer: ImageLayer, adjustments: ImageAdjustments) -> None:
        """Valida o recorte contra a imagem original antes de qualquer mudança de estado."""
        crop = adjustments.crop
        if crop is None:
            return
        asset = self._project.asset(layer.asset_id)
        if crop.x + crop.width > asset.width or crop.y + crop.height > asset.height:
            raise ProjectError("O recorte passa da borda da imagem.")

    def _set_layer_adjustments(self, layer_id: str, adjustments: ImageAdjustments) -> None:
        index = self._layer_index(layer_id)
        self._project.layers[index] = replace(self._project.layers[index], adjustments=adjustments)

    def _set_layer_name(self, layer_id: str, name: str) -> None:
        index = self._layer_index(layer_id)
        self._project.layers[index] = replace(self._project.layers[index], name=name)

    def _drop_layer(self, layer_id: str) -> None:
        self._remove_layer(layer_id)

    def _restore_layer(self, layer: ImageLayer, index: int, asset, asset_index: int, data: bytes | None) -> None:
        """Devolve a camada e, se ela era a última a usar a imagem, a imagem, cada uma na posição original."""
        if asset is not None:
            self._project.assets.insert(asset_index, asset)
            self._asset_data[asset.id] = data
        self._project.layers.insert(index, layer)

    def _insert_layer(self, asset, layer: ImageLayer, data: bytes) -> None:
        self._project.add_asset(asset)
        self._project.add_layer(layer)
        self._asset_data[asset.id] = data

    def _remove_layer(self, layer_id: str) -> None:
        layer = self._project.remove_layer(layer_id)
        if not any(other.asset_id == layer.asset_id for other in self._project.layers):
            self._project.remove_asset(layer.asset_id)
            self._asset_data.pop(layer.asset_id, None)
            self._decoded.discard(layer.asset_id)
            self._preview_cache.clear()

    # --- apoio --------------------------------------------------------------

    def _layer_index(self, layer_id: str) -> int:
        for index, layer in enumerate(self._project.layers):
            if layer.id == layer_id:
                return index
        raise ProjectError("Camada não encontrada.")

    def _write(self, path: Path) -> None:
        self._history.close_group()
        previous_modified = self._project.modified_at
        self._project.touch()
        try:
            save_project(self._project, path, self._asset_data)
        except BaseException:
            self._project.modified_at = previous_modified
            raise
        self._path = path
        self._saved_content = self._clean_key()


def _verify_bundle(bundle: ProjectBundle) -> None:
    """Confere o conteúdo, e não só a estrutura: as imagens precisam ser válidas e bater com o declarado."""
    project = bundle.project
    for asset in project.assets:
        data = bundle.asset_data[asset.id]
        try:
            actual = inspect_image(data, original_name=asset.original_name, asset_id=asset.id)
        except InvalidImageError as exc:
            raise ProjectFileError(f"A imagem '{asset.original_name}' é inválida: {exc}") from exc
        if (actual.format, actual.width, actual.height) != (asset.format, asset.width, asset.height):
            raise ProjectFileError(f"A imagem '{asset.original_name}' não corresponde às dimensões declaradas.")
    for layer in project.layers:
        asset = project.asset(layer.asset_id)
        if layer.face_rig is not None:
            from animaface2d.engine.warp import FaceMesh
            FaceMesh(layer.face_rig)
        crop = layer.adjustments.crop
        if crop is not None and (crop.x + crop.width > asset.width or crop.y + crop.height > asset.height):
            raise ProjectFileError(f"O recorte da camada '{layer.name}' passa da borda da imagem.")
        width, height = planned_size(asset.width, asset.height, layer.adjustments)
        if width * height > MAX_OUTPUT_PIXELS:
            raise ProjectFileError(f"A camada '{layer.name}' ficaria grande demais com os ajustes salvos.")
