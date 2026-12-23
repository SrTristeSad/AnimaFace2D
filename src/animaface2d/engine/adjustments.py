"""Aplica os ajustes de uma camada sobre a imagem de origem, sempre a partir do original.

Ordem fixa: recorte → espelho → rotação → escala → brilho/contraste/saturação → transparência.
A ordem é parte do contrato: mudar a ordem muda o resultado.
"""

from __future__ import annotations

from dataclasses import replace

from PIL import Image, ImageEnhance

from animaface2d.core.image_adjustments import Crop, ImageAdjustments, InvalidAdjustmentError, planned_size
from animaface2d.core.image_asset import MAX_OUTPUT_PIXELS, PREVIEW_MAX_SIDE


def apply_adjustments(source: Image.Image, adjustments: ImageAdjustments) -> Image.Image:
    """Recebe a imagem RGBA de origem e devolve a versão ajustada, também RGBA."""
    width, height = planned_size(source.width, source.height, adjustments)
    if width * height > MAX_OUTPUT_PIXELS:
        raise InvalidAdjustmentError(too_large_message(width * height, MAX_OUTPUT_PIXELS))
    image = source.convert("RGBA")
    if adjustments.crop is not None:
        image = _crop(image, adjustments.crop)
    if adjustments.flip_horizontal:
        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if adjustments.flip_vertical:
        image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if adjustments.rotation_degrees:
        image = image.rotate(adjustments.rotation_degrees, resample=Image.Resampling.BICUBIC, expand=True)
    if adjustments.scale_percent != 100.0:
        image = _scale(image, adjustments.scale_percent)
    image = _colour(image, adjustments)
    if adjustments.opacity_percent != 100:
        image = _opacity(image, adjustments.opacity_percent)
    return image


def too_large_message(pixels: int, limit: int) -> str:
    return (f"Com estes ajustes a imagem teria {pixels / 1e6:.1f} milhões de pixels; "
            f"o limite é {limit / 1e6:.0f} milhões. Reduza a escala ou a rotação, ou recorte a imagem.")


def render_preview(source: Image.Image, adjustments: ImageAdjustments, max_side: int = PREVIEW_MAX_SIDE) -> Image.Image:
    """Versão reduzida para o palco. O recorte usa coordenadas da imagem original, em resolução total.

    A imagem recortada é reduzida antes de rotação e escala, e o resultado final também cabe em `max_side`.
    Como todos os passos são proporcionais, o resultado é o mesmo da renderização completa, em tamanho menor.
    """
    return finish_preview(prepare_preview(source, adjustments.crop, max_side), adjustments, max_side)


def prepare_preview(source, crop, max_side):
    """Redução cara, independente dos ajustes de cor/rotação; devolve buffer próprio."""
    if max_side < 1:
        raise ValueError("O tamanho máximo da prévia precisa ser de pelo menos 1 pixel.")
    image=source if source.mode=="RGBA" else source.convert("RGBA")
    if crop is not None:image=_crop(image,crop)
    prepared=_fit(image,max_side)
    return prepared.copy() if prepared is image and image is source else prepared


def finish_preview(prepared, adjustments, max_side):
    result=apply_adjustments(prepared,replace(adjustments,crop=None))
    return _fit(result,max_side)


def _fit(image: Image.Image, max_side: int) -> Image.Image:
    longest = max(image.width, image.height)
    if longest <= max_side:
        return image
    # Redução por fator inteiro com média de caixa primeiro: é uma ordem de grandeza mais rápida que
    # LANCZOS sobre a imagem inteira (medido: 0,34 s → 0,08 s para 24 MP). O fator é escolhido para que
    # a imagem continue com pelo menos `max_side`, e o LANCZOS fecha o tamanho exato.
    reduction = longest // max_side
    if reduction > 1:
        image = image.reduce(reduction)
        longest = max(image.width, image.height)
        if longest <= max_side:
            return image
    factor = max_side / longest
    size = (max(1, round(image.width * factor)), max(1, round(image.height * factor)))
    return image.resize(size, resample=Image.Resampling.LANCZOS)


def _crop(image: Image.Image, crop: Crop) -> Image.Image:
    if crop.x + crop.width > image.width or crop.y + crop.height > image.height:
        raise InvalidAdjustmentError("O recorte passa da borda da imagem.")
    return image.crop((crop.x, crop.y, crop.x + crop.width, crop.y + crop.height))


def _scale(image: Image.Image, percent: float) -> Image.Image:
    factor = percent / 100.0
    size = (max(1, round(image.width * factor)), max(1, round(image.height * factor)))
    return image.resize(size, resample=Image.Resampling.LANCZOS)


def _colour(image: Image.Image, adjustments: ImageAdjustments) -> Image.Image:
    if not (adjustments.brightness or adjustments.contrast or adjustments.saturation):
        return image
    alpha = image.getchannel("A")
    rgb = image.convert("RGB")
    if adjustments.brightness:
        rgb = ImageEnhance.Brightness(rgb).enhance(1.0 + adjustments.brightness / 100.0)
    if adjustments.contrast:
        rgb = ImageEnhance.Contrast(rgb).enhance(1.0 + adjustments.contrast / 100.0)
    if adjustments.saturation:
        rgb = ImageEnhance.Color(rgb).enhance(1.0 + adjustments.saturation / 100.0)
    rgb.putalpha(alpha)
    return rgb


def _opacity(image: Image.Image, percent: int) -> Image.Image:
    alpha = image.getchannel("A").point(lambda value: round(value * percent / 100))
    image = image.copy()
    image.putalpha(alpha)
    return image
