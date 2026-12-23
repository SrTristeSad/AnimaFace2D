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
        with Image.open(io.BytesIO(data),formats=list(SUPPORTED_FORMATS)) as image:
            fmt=image.format
            check_dimensions(*image.size)
            image.load()
            # EXIF orientation can only swap dimensions, without a full pixel copy.
            width,height=image.size
            if image.getexif().get(274) in (5,6,7,8):width,height=height,width
    except Image.DecompressionBombError as exc:
        raise InvalidImageError("A imagem é grande demais para este projeto.") from exc
    except (UnidentifiedImageError,OSError,SyntaxError,ValueError) as exc:
        raise InvalidImageError("Formato não suportado ou imagem corrompida. Use PNG, JPEG, BMP ou WebP.") from exc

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
    image = Image.open(io.BytesIO(data),formats=list(SUPPORTED_FORMATS))
    check_dimensions(*image.size)
    image.load()
    return image


def _oriented(image: Image.Image) -> Image.Image:
    # Fotos de celular costumam trazer a rotação no EXIF, não nos pixels.
    return ImageOps.exif_transpose(image) or image
