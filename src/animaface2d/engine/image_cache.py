"""Cache de imagens decodificadas em RGBA, com limite de memória e descarte do menos usado recentemente.

Uma imagem guardada no cache não deve ser modificada por quem a recebe: o motor sempre trabalha em cópias.
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Hashable

from PIL import Image

# Proposta (ver TECH_DECISIONS.md, TD-013): 256 MB de imagens decodificadas, cerca de 64 MP em RGBA.
DEFAULT_LIMIT_BYTES = 256 * 1024 * 1024
_RGBA_BYTES_PER_PIXEL = 4


def _size(image: Image.Image) -> int:
    return image.width * image.height * _RGBA_BYTES_PER_PIXEL


class DecodeCache:
    def __init__(self, limit_bytes: int = DEFAULT_LIMIT_BYTES) -> None:
        if limit_bytes < 0:
            raise ValueError("O limite do cache não pode ser negativo.")
        self._limit = limit_bytes
        self._items: OrderedDict[Hashable, Image.Image] = OrderedDict()
        self._bytes = 0

    @property
    def limit_bytes(self) -> int:
        return self._limit

    @property
    def bytes_used(self) -> int:
        return self._bytes

    def __len__(self) -> int:
        return len(self._items)

    def __contains__(self, key: Hashable) -> bool:
        return key in self._items

    def get(self, key: Hashable, factory: Callable[[], Image.Image]) -> Image.Image:
        """Devolve a imagem guardada, ou chama `factory` para criá-la. Imagens maiores que o limite não são guardadas."""
        if key in self._items:
            self._items.move_to_end(key)
            return self._items[key]
        image = factory()
        if _size(image) > self._limit:
            return image
        self._items[key] = image
        self._bytes += _size(image)
        self._evict()
        return image

    def discard(self, key: Hashable) -> None:
        image = self._items.pop(key, None)
        if image is not None:
            self._bytes -= _size(image)

    def clear(self) -> None:
        self._items.clear()
        self._bytes = 0

    def _evict(self) -> None:
        while self._bytes > self._limit and self._items:
            _, image = self._items.popitem(last=False)
            self._bytes -= _size(image)
