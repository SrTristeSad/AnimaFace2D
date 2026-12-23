"""Desfazer e refazer. Cada ação do usuário vira um comando com aplicar e reverter.

Agrupamento: mudanças seguidas no MESMO controle viram um passo só, enquanto o
gesto continuar (até `close_group`) e dentro de MERGE_WINDOW_SECONDS. Controles
diferentes nunca se agrupam. O agrupamento termina ao fim de um gesto, ao salvar,
ao desfazer, ao refazer ou ao executar outro comando.
"""

from __future__ import annotations

import time
from typing import Any, Callable

from animaface2d.core.image_adjustments import ImageAdjustments
from animaface2d.core.image_asset import ImageAsset, ImageLayer

MERGE_WINDOW_SECONDS = 0.8
HISTORY_LIMIT = 200
HISTORY_MEMORY_LIMIT = 256 * 1024 * 1024


class Command:
    """Ação reversível. `target` é o controlador, que expõe os métodos privados usados aqui."""

    group_key: str | None = None

    def apply(self) -> None:
        raise NotImplementedError

    def revert(self) -> None:
        raise NotImplementedError

    def merge(self, other: Command) -> bool:
        """Absorve `other` se ele continuar a mesma ação. Devolve True quando absorveu."""
        return False

    def is_noop(self) -> bool:
        """Comando sem efeito. Não entra no histórico."""
        return False

    @property
    def memory_bytes(self) -> int:
        """Memória retida pelo comando, para o limite do histórico."""
        return 0


class SetAdjustments(Command):
    def __init__(self, target: Any, layer_id: str, before: ImageAdjustments, after: ImageAdjustments) -> None:
        self._target = target
        self.layer_id = layer_id
        self.before = before
        self.after = after

    def apply(self) -> None:
        self._target._set_layer_adjustments(self.layer_id, self.after)

    def revert(self) -> None:
        self._target._set_layer_adjustments(self.layer_id, self.before)

    def merge(self, other: Command) -> bool:
        if isinstance(other, SetAdjustments) and other.layer_id == self.layer_id:
            self.after = other.after
            return True
        return False

    def is_noop(self) -> bool:
        return self.before == self.after


class SetFaceRig(Command):
    def __init__(self, target, layer_id, before, after):
        self._target, self.layer_id, self.before, self.after = target, layer_id, before, after

    def apply(self):
        self._target._set_face_rig(self.layer_id, self.after)

    def revert(self):
        self._target._set_face_rig(self.layer_id, self.before)

    def is_noop(self):
        return self.before == self.after


class SetMask(Command):
    def __init__(self, target, layer_id, before, after):
        self._target, self.layer_id, self.before, self.after = target, layer_id, before, after

    def apply(self):
        self._target._set_mask(self.layer_id, self.after)

    def revert(self):
        self._target._set_mask(self.layer_id, self.before)

    def is_noop(self):
        return self.before == self.after

    @property
    def memory_bytes(self):
        # Aproximação conservadora de tuplas e números Python retidos.
        return 200 * sum(len(s.points) for mask in (self.before,self.after) if mask for s in mask.strokes)


class RenameLayer(Command):
    def __init__(self, target: Any, layer_id: str, before: str, after: str) -> None:
        self._target = target
        self.layer_id = layer_id
        self.before = before
        self.after = after

    def apply(self) -> None:
        self._target._set_layer_name(self.layer_id, self.after)

    def revert(self) -> None:
        self._target._set_layer_name(self.layer_id, self.before)

    def is_noop(self) -> bool:
        return self.before == self.after


class AddImage(Command):
    def __init__(self, target: Any, asset: ImageAsset, layer: ImageLayer, data: bytes) -> None:
        self._target = target
        self._asset = asset
        self._layer = layer
        self._data = data

    def apply(self) -> None:
        self._target._insert_layer(self._asset, self._layer, self._data)

    def revert(self) -> None:
        self._target._remove_layer(self._layer.id)

    @property
    def memory_bytes(self) -> int:
        return len(self._data)


class RemoveLayer(Command):
    """Remove a camada. Guarda o que for preciso para devolvê-la exatamente no mesmo lugar."""

    def __init__(self, target: Any, layer: ImageLayer, index: int,
                 asset: ImageAsset | None, asset_index: int, data: bytes | None) -> None:
        self._target = target
        self._layer = layer
        self._index = index
        self._asset = asset  # None quando a imagem continua em uso por outra camada
        self._asset_index = asset_index
        self._data = data

    def apply(self) -> None:
        self._target._drop_layer(self._layer.id)

    def revert(self) -> None:
        self._target._restore_layer(self._layer, self._index, self._asset, self._asset_index, self._data)

    @property
    def memory_bytes(self) -> int:
        return len(self._data) if self._data else 0


class UndoStack:
    def __init__(
        self,
        limit: int = HISTORY_LIMIT,
        memory_limit: int = HISTORY_MEMORY_LIMIT,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._undo: list[Command] = []
        self._redo: list[Command] = []
        self._limit = limit
        self._memory_limit = memory_limit
        self._clock = clock
        self._open_group: str | None = None
        self._open_at = 0.0

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    @property
    def memory_bytes(self) -> int:
        return sum(command.memory_bytes for command in self._undo)

    def execute(self, command: Command, group_key: str | None = None) -> bool:
        """Aplica e registra o comando. Devolve False quando o comando não tem efeito."""
        if command.is_noop():
            return False
        now = self._clock()
        last = self._undo[-1] if self._undo else None
        command.apply()
        continues = (
            group_key is not None
            and last is not None
            and self._open_group == group_key
            and now - self._open_at <= MERGE_WINDOW_SECONDS
        )
        if continues and last.merge(command):
            self._open_at = now
            if last.is_noop():
                # O grupo voltou ao estado inicial: não há passo a desfazer.
                self._undo.pop()
                self._open_group = None
        else:
            command.group_key = group_key
            self._undo.append(command)
            self._open_group = group_key
            self._open_at = now
            self._trim()
        self._redo.clear()
        return True

    def close_group(self) -> None:
        """Encerra o agrupamento: a próxima mudança começa um passo novo."""
        self._open_group = None

    def undo(self) -> bool:
        self.close_group()
        if not self._undo:
            return False
        command = self._undo.pop()
        command.revert()
        self._redo.append(command)
        return True

    def redo(self) -> bool:
        self.close_group()
        if not self._redo:
            return False
        command = self._redo.pop()
        command.apply()
        self._undo.append(command)
        self._trim()
        return True

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
        self._open_group = None

    def _trim(self) -> None:
        """Descarta os passos mais antigos quando passa do limite de quantidade ou de memória."""
        while len(self._undo) > self._limit:
            del self._undo[0]
        while len(self._undo) > 1 and self.memory_bytes > self._memory_limit:
            del self._undo[0]


class SetTimeline(Command):
    def __init__(self, target, before, after):
        self._target, self.before, self.after = target, before, after
    def apply(self): self._target._set_timeline(self.after)
    def revert(self): self._target._set_timeline(self.before)
    def is_noop(self): return self.before == self.after
    @property
    def memory_bytes(self):
        return sum(len(state[1] or b"") + (256 * len(state[0].lip.segments) + 512 * (len(state[0].expressions)+len(state[0].movements)) + 32 * len(state[0].voice.levels) + sum(256+len(c.text)*4 for c in state[0].direction) if state[0] else 0)
                   for state in (self.before,self.after))


class ResourceChange(Command):
    """Alteração atômica de metadados e referências; bytes imutáveis compartilhados."""
    def __init__(self, target, before, after):
        self._target, self.before, self.after = target, before, after

    def apply(self):
        self._target._set_resources(self.after)

    def revert(self):
        self._target._set_resources(self.before)

    def is_noop(self):
        return self.before == self.after

    @property
    def memory_bytes(self):
        before, after = self.before[2], self.after[2]
        # Só os bytes exclusivos de um estado são retidos pelo comando.
        return sum(len(v) for k, v in before.items() if k not in after) + sum(
            len(v) for k, v in after.items() if k not in before)
