"""Importação de imagens e ajustes não destrutivos (Etapa 2)."""

import io
import uuid

import pytest
from PIL import Image

from animaface2d.core.image_adjustments import Crop, ImageAdjustments, InvalidAdjustmentError
from animaface2d.core.image_asset import InvalidImageError, check_dimensions
from animaface2d.engine.adjustments import apply_adjustments
from animaface2d.engine.image_source import inspect_image


def _encode(image, fmt):
    buffer = io.BytesIO()
    image.save(buffer, format=fmt)
    return buffer.getvalue()


def _solid(size=(40, 20), colour=(200, 100, 50, 255)):
    return Image.new("RGBA", size, colour)


# --- Ajustes: validação -------------------------------------------------------

def test_default_adjustments_are_identity():
    assert ImageAdjustments().is_identity


@pytest.mark.parametrize(
    "kwargs",
    [
        {"scale_percent": 5.0},
        {"scale_percent": 401.0},
        {"brightness": 101},
        {"contrast": -101},
        {"saturation": 200},
        {"opacity_percent": 101},
        {"rotation_degrees": 181.0},
        {"flip_horizontal": "sim"},
        {"brightness": True},
    ],
)
def test_out_of_range_or_wrong_type_is_rejected(kwargs):
    with pytest.raises(InvalidAdjustmentError):
        ImageAdjustments(**kwargs)


def test_crop_must_be_positive_and_not_negative():
    with pytest.raises(InvalidAdjustmentError):
        Crop(x=-1, y=0, width=10, height=10)
    with pytest.raises(InvalidAdjustmentError):
        Crop(x=0, y=0, width=0, height=10)


def test_adjustments_round_trip_through_dict():
    original = ImageAdjustments(
        crop=Crop(2, 3, 10, 12),
        rotation_degrees=-45.5,
        flip_horizontal=True,
        scale_percent=150.0,
        brightness=-20,
        contrast=30,
        saturation=-10,
        opacity_percent=80,
    )
    assert ImageAdjustments.from_dict(original.to_dict()) == original


def test_from_dict_uses_identity_for_missing_keys():
    assert ImageAdjustments.from_dict({}) == ImageAdjustments()


# --- Limites da imagem --------------------------------------------------------

def test_dimension_limits_are_enforced():
    check_dimensions(8192, 4000)
    with pytest.raises(InvalidImageError):
        check_dimensions(8193, 1)
    with pytest.raises(InvalidImageError):
        check_dimensions(0, 10)


# --- Importação ----------------------------------------------------------------

@pytest.mark.parametrize(
    ("fmt", "expected"),
    [("PNG", "PNG"), ("JPEG", "JPEG"), ("BMP", "BMP"), ("WEBP", "WEBP")],
)
def test_supported_formats_are_accepted(fmt, expected):
    data = _encode(_solid().convert("RGB") if fmt in ("JPEG", "BMP") else _solid(), fmt)
    asset = inspect_image(data, original_name=f"foto.{fmt.lower()}", asset_id=uuid.uuid4().hex)
    assert asset.format == expected
    assert (asset.width, asset.height) == (40, 20)


def test_gif_is_rejected_for_now():
    data = _encode(_solid().convert("P"), "GIF")
    with pytest.raises(InvalidImageError, match="não suportado"):
        inspect_image(data, original_name="a.gif", asset_id=uuid.uuid4().hex)


def test_text_file_is_rejected():
    with pytest.raises(InvalidImageError):
        inspect_image(b"isto nao e uma imagem", original_name="a.png", asset_id=uuid.uuid4().hex)


def test_empty_file_is_rejected():
    with pytest.raises(InvalidImageError, match="vazio"):
        inspect_image(b"", original_name="a.png", asset_id=uuid.uuid4().hex)


def test_side_limit_is_checked_before_decoding():
    big = _encode(Image.new("1", (8193, 2)), "PNG")
    with pytest.raises(InvalidImageError, match="pixels por lado"):
        inspect_image(big, original_name="grande.png", asset_id=uuid.uuid4().hex)


def test_exif_orientation_is_applied_on_import():
    # Foto de 40x20 com orientação 6 (girar 90°): deve virar 20x40.
    exif = Image.Exif()
    exif[0x0112] = 6
    buffer = io.BytesIO()
    Image.new("RGB", (40, 20)).save(buffer, format="JPEG", exif=exif.tobytes())
    asset = inspect_image(buffer.getvalue(), original_name="celular.jpg", asset_id=uuid.uuid4().hex)
    assert (asset.width, asset.height) == (20, 40)


# --- Ajustes aplicados ---------------------------------------------------------

def test_identity_keeps_the_image():
    source = _solid()
    result = apply_adjustments(source, ImageAdjustments())
    assert result.size == source.size
    assert result.getpixel((0, 0)) == (200, 100, 50, 255)


def test_crop_reduces_to_region():
    result = apply_adjustments(_solid((40, 20)), ImageAdjustments(crop=Crop(5, 2, 10, 8)))
    assert result.size == (10, 8)


def test_crop_outside_image_is_rejected():
    with pytest.raises(InvalidAdjustmentError):
        apply_adjustments(_solid((40, 20)), ImageAdjustments(crop=Crop(30, 0, 20, 5)))


def test_flip_moves_pixels():
    source = Image.new("RGBA", (4, 1), (0, 0, 0, 255))
    source.putpixel((0, 0), (255, 0, 0, 255))
    result = apply_adjustments(source, ImageAdjustments(flip_horizontal=True))
    assert result.getpixel((3, 0)) == (255, 0, 0, 255)
    assert result.getpixel((0, 0)) == (0, 0, 0, 255)


def test_rotation_by_90_swaps_dimensions():
    result = apply_adjustments(_solid((40, 20)), ImageAdjustments(rotation_degrees=90.0))
    assert result.size == (20, 40)


def test_scale_doubles_dimensions():
    result = apply_adjustments(_solid((40, 20)), ImageAdjustments(scale_percent=200.0))
    assert result.size == (80, 40)


def test_brightness_minus_100_makes_black():
    result = apply_adjustments(_solid(), ImageAdjustments(brightness=-100))
    r, g, b, a = result.getpixel((0, 0))
    assert (r, g, b) == (0, 0, 0)
    assert a == 255


def test_saturation_minus_100_gives_grey():
    result = apply_adjustments(_solid(colour=(200, 100, 50, 255)), ImageAdjustments(saturation=-100))
    r, g, b, _ = result.getpixel((0, 0))
    assert max(r, g, b) - min(r, g, b) <= 2


def test_opacity_halves_alpha():
    result = apply_adjustments(_solid(), ImageAdjustments(opacity_percent=50))
    assert result.getpixel((0, 0))[3] == round(255 * 50 / 100)


def test_transparent_pixels_stay_transparent_after_colour_changes():
    source = Image.new("RGBA", (2, 1), (255, 255, 255, 0))
    result = apply_adjustments(source, ImageAdjustments(brightness=50, contrast=20, saturation=30))
    assert result.getpixel((0, 0))[3] == 0


def test_source_image_is_never_modified():
    source = _solid()
    before = source.tobytes()
    apply_adjustments(source, ImageAdjustments(crop=Crop(0, 0, 5, 5), brightness=40, opacity_percent=30))
    assert source.tobytes() == before
