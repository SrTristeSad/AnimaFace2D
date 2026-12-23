"""Leitura e validação de imagens de origem (PNG, JPEG, BMP, WebP)."""

from __future__ import annotations

import io

from PIL import Image, ImageOps, UnidentifiedImageError

from animaface2d.core.image_asset import (
    MAX_ASSET_BYTES,
    SUPPORTED_FORMATS,
    ImageAsset,
    InvalidImageError,
    check_dimensions,
)


def inspect_image(data: bytes, original_name: str, asset_id: str) -> ImageAsset:
    """Confirma que os bytes são uma imagem suportada e devolve os metadados.

    Não guarda nada. Quem chama decide onde os bytes vão ficar.
    """
    if not data:
        raise InvalidImageError("O arquivo de imagem está vazio.")
    if len(data) > MAX_ASSET_BYTES:
        raise InvalidImageError("A imagem é grande demais para este projeto.")

    try:
        probe = Image.open(io.BytesIO(data))
    except Image.DecompressionBombError as exc:
        raise InvalidImageError("A imagem é grande demais para este projeto.") from exc
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise InvalidImageError("Não foi possível ler esta imagem. O arquivo pode estar corrompido.") from exc

    fmt = probe.format
    if fmt not in SUPPORTED_FORMATS:
        raise InvalidImageError(f"Formato não suportado: {fmt or 'desconhecido'}. Use PNG, JPEG, BMP ou WebP.")

    # Confere dimensões antes de decodificar os pixels, para não aceitar imagens enormes.
    check_dimensions(*probe.size)
    try:
        oriented = _oriented(_load(data))
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
        raise InvalidImageError("Não foi possível decodificar esta imagem.") from exc

    width, height = oriented.size
    return ImageAsset(
        id=asset_id,
        original_name=original_name,
        format=fmt,
        width=width,
        height=height,
    )


def decode_image(data: bytes) -> Image.Image:
    """Abre a imagem já com a orientação EXIF aplicada, em RGBA."""
    return _oriented(_load(data)).convert("RGBA")


def _load(data: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(data))
    image.load()
    return image


def _oriented(image: Image.Image) -> Image.Image:
    # Fotos de celular costumam trazer a rotação no EXIF, não nos pixels.
    return ImageOps.exif_transpose(image) or image
