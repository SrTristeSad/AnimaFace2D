"""Cache de imagens decodificadas e prévia reduzida do palco."""

import pytest
from PIL import Image, ImageChops

from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.core.image_adjustments import Crop, ImageAdjustments
from animaface2d.engine.adjustments import apply_adjustments, render_preview
from animaface2d.engine.image_cache import DecodeCache


def _solid(size, colour=(120, 80, 40, 255)):
    return Image.new("RGBA", size, colour)


def _png(tmp_path, image, name="img.png"):
    path = tmp_path / name
    image.save(path)
    return path


# --- cache -----------------------------------------------------------------------

def test_cache_returns_the_stored_image_without_decoding_again():
    cache = DecodeCache(limit_bytes=10_000_000)
    calls = []

    def factory():
        calls.append(1)
        return _solid((10, 10))

    first = cache.get("a", factory)
    second = cache.get("a", factory)
    assert first is second
    assert len(calls) == 1


def test_cache_evicts_the_least_recently_used_first():
    cache = DecodeCache(limit_bytes=3 * 10 * 10 * 4)  # cabe exatamente três imagens 10×10
    for key in "abc":
        cache.get(key, lambda: _solid((10, 10)))
    cache.get("a", lambda: _solid((10, 10)))          # "a" passa a ser o mais recente
    cache.get("d", lambda: _solid((10, 10)))          # expulsa "b", o menos usado
    assert "a" in cache and "c" in cache and "d" in cache
    assert "b" not in cache


def test_cache_never_exceeds_its_memory_limit():
    limit = 5 * 20 * 20 * 4
    cache = DecodeCache(limit_bytes=limit)
    for index in range(50):
        cache.get(index, lambda: _solid((20, 20)))
        assert cache.bytes_used <= limit
    assert len(cache) == 5


def test_image_larger_than_the_limit_is_returned_but_not_kept():
    cache = DecodeCache(limit_bytes=100)
    image = cache.get("big", lambda: _solid((50, 50)))
    assert image.size == (50, 50)
    assert "big" not in cache and cache.bytes_used == 0


def test_discard_and_clear_release_memory():
    cache = DecodeCache(limit_bytes=10_000_000)
    cache.get("a", lambda: _solid((10, 10)))
    cache.get("b", lambda: _solid((10, 10)))
    cache.discard("a")
    assert "a" not in cache and cache.bytes_used == 10 * 10 * 4
    cache.clear()
    assert len(cache) == 0 and cache.bytes_used == 0


def test_negative_limit_is_refused():
    with pytest.raises(ValueError):
        DecodeCache(limit_bytes=-1)


# --- prévia ----------------------------------------------------------------------

def test_preview_is_the_same_as_the_full_render_when_the_image_already_fits():
    source = _solid((40, 20), (200, 10, 10, 255))
    adj = ImageAdjustments(rotation_degrees=15.0, scale_percent=150.0, brightness=10)
    full = apply_adjustments(source, adj)
    preview = render_preview(source, adj, max_side=2048)
    assert preview.size == full.size
    assert ImageChops.difference(preview, full).getbbox() is None


def test_preview_fits_the_maximum_side_and_keeps_the_aspect_ratio():
    source = _solid((4000, 3000))
    preview = render_preview(source, ImageAdjustments(), max_side=512)
    assert max(preview.size) == 512
    assert abs(preview.width / preview.height - 4000 / 3000) < 0.01


def test_preview_of_a_large_scale_is_also_bounded():
    preview = render_preview(_solid((1000, 1000)), ImageAdjustments(scale_percent=400.0), max_side=300)
    assert max(preview.size) <= 300


def test_crop_uses_original_coordinates_in_full_resolution():
    """Metade esquerda vermelha, direita azul. O recorte da direita deve vir todo azul."""
    source = Image.new("RGBA", (200, 100), (255, 0, 0, 255))
    source.paste((0, 0, 255, 255), (100, 0, 200, 100))
    preview = render_preview(source, ImageAdjustments(crop=Crop(x=100, y=0, width=100, height=100)), max_side=50)
    red, green, blue, _ = preview.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
    assert blue > 250 and red < 5 and green < 5


def test_crop_outside_the_image_is_refused_in_preview():
    with pytest.raises(Exception):
        render_preview(_solid((40, 20)), ImageAdjustments(crop=Crop(x=30, y=0, width=50, height=5)))


def test_render_preview_rejects_an_empty_maximum_side():
    with pytest.raises(ValueError):
        render_preview(_solid((40, 20)), ImageAdjustments(), max_side=0)


# --- controlador -----------------------------------------------------------------

def test_controller_preview_is_smaller_and_full_render_is_not(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_png(tmp_path, _solid((4000, 3000))))
    controller.set_adjustments(layer.id, ImageAdjustments(scale_percent=100.0, rotation_degrees=0.0, brightness=5))
    preview = controller.render_preview(layer.id)
    full = controller.render_layer(layer.id)
    assert max(preview.size) <= 2048
    assert full.size == (4000, 3000)


def test_decoded_source_is_cached_between_renders(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_png(tmp_path, _solid((400, 300))))
    controller.render_preview(layer.id)
    assert layer.asset_id in controller._decoded
    controller.render_preview(layer.id)
    assert len(controller._decoded) == 1


def test_removing_the_last_layer_releases_its_cached_image(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_png(tmp_path, _solid((400, 300))))
    controller.render_preview(layer.id)
    controller.remove_layer(layer.id)
    assert layer.asset_id not in controller._decoded
    controller.undo()  # a imagem volta e a prévia continua funcionando
    restored = controller.project.layers[0]
    assert controller.render_preview(restored.id).size == (400, 300)


def test_new_project_clears_the_cache(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_png(tmp_path, _solid((400, 300))))
    controller.render_preview(layer.id)
    controller.new()
    assert len(controller._decoded) == 0


def test_preview_error_is_reported_as_project_error(tmp_path, monkeypatch):
    import animaface2d.app.controller as controller_module
    controller = ProjectController()
    layer = controller.import_image(_png(tmp_path, _solid((40, 20))))

    def out_of_memory(*args, **kwargs):
        raise MemoryError()

    monkeypatch.setattr(controller_module, "finish_preview", out_of_memory)
    with pytest.raises(ProjectError, match="memória"):
        controller.render_preview(layer.id)


def test_controller_uses_the_cache_limit_it_is_given(tmp_path):
    controller = ProjectController(decode_cache=DecodeCache(limit_bytes=1))
    layer = controller.import_image(_png(tmp_path, _solid((40, 20))))
    controller.render_preview(layer.id)
    assert len(controller._decoded) == 0  # imagem maior que o limite não é guardada
