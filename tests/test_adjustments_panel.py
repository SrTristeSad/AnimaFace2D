"""Painel de ajustes e sua ligação com o palco e o controlador."""

import io

import pytest
from PIL import Image
from PySide6.QtTest import QTest

from animaface2d.app.controller import ProjectController
from animaface2d.core.image_adjustments import Crop, ImageAdjustments
from animaface2d.ui.adjustments_panel import AdjustmentsPanel
from animaface2d.ui.main_window import PREVIEW_INTERVAL_MS, MainWindow
from support import FakeServices


@pytest.fixture
def panel(qapp):
    return AdjustmentsPanel()


def _received(panel):
    values = []
    panel.changed.connect(values.append)
    return values


def _png(tmp_path, size=(40, 20)):
    path = tmp_path / "foto.png"
    buffer = io.BytesIO()
    Image.new("RGBA", size, (200, 120, 60, 255)).save(buffer, format="PNG")
    path.write_bytes(buffer.getvalue())
    return path


# --- Painel ---------------------------------------------------------------------

def test_moving_a_slider_emits_the_new_adjustments(panel):
    values = _received(panel)
    panel.slider("brightness").setValue(30)
    assert values[-1].brightness == 30


def test_flip_checkbox_emits(panel):
    values = _received(panel)
    panel.flip_horizontal_box.setChecked(True)
    assert values[-1].flip_horizontal is True


def test_set_adjustments_shows_values_without_emitting(panel):
    values = _received(panel)
    panel.set_adjustments(ImageAdjustments(brightness=-40, scale_percent=150.0, flip_vertical=True))
    assert values == []
    assert panel.slider("brightness").value() == -40
    assert panel.slider("scale").value() == 150
    assert panel.flip_vertical_box.isChecked()


def test_crop_is_kept_when_the_user_changes_a_control(panel):
    crop = Crop(2, 3, 10, 12)
    panel.set_adjustments(ImageAdjustments(crop=crop))
    panel.slider("contrast").setValue(20)
    assert panel.current().crop == crop


def test_restore_returns_to_identity_and_keeps_crop(panel):
    crop = Crop(0, 0, 5, 5)
    panel.set_adjustments(ImageAdjustments(crop=crop, brightness=50, rotation_degrees=30.0))
    panel._restore()
    result = panel.current()
    assert result.brightness == 0
    assert result.rotation_degrees == 0.0
    assert result.crop == crop


# --- Janela ---------------------------------------------------------------------

def _window(qapp, services):
    window = MainWindow(ProjectController(), services)
    window.show()
    return window


def test_panel_is_disabled_without_a_layer(qapp):
    window = _window(qapp, FakeServices())
    assert not window._panel.isEnabled()


def test_panel_is_enabled_after_import(qapp, tmp_path):
    services = FakeServices()
    services.image_path = str(_png(tmp_path))
    window = _window(qapp, services)
    window.import_image()
    assert window._panel.isEnabled()


def test_brightness_change_updates_the_stage_pixels(qapp, tmp_path):
    services = FakeServices()
    services.image_path = str(_png(tmp_path))
    window = _window(qapp, services)
    window.import_image()
    window._panel.slider("brightness").setValue(-100)
    # O palco é atualizado pelo temporizador de prévia (ver main_window.PREVIEW_INTERVAL_MS).
    # Qt entrega os eventos de temporizador de forma assíncrona; aguarde a condição
    # com prazo limitado em vez de pressupor a latência de um runner sem carga.
    for _ in range(100):
        QTest.qWait(PREVIEW_INTERVAL_MS)
        pixel = window._stage._image.pixelColor(0, 0)
        if (pixel.red(), pixel.green(), pixel.blue()) == (0, 0, 0):
            break
    assert (pixel.red(), pixel.green(), pixel.blue()) == (0, 0, 0)
    assert window._controller.is_dirty


def test_adjusting_keeps_the_zoom(qapp, tmp_path):
    services = FakeServices()
    services.image_path = str(_png(tmp_path))
    window = _window(qapp, services)
    window.import_image()
    window._stage.zoom_in()
    zoom = window._stage.zoom
    window._panel.slider("scale").setValue(200)
    assert window._stage.zoom == zoom


def test_adjustments_are_stored_in_the_layer(qapp, tmp_path):
    services = FakeServices()
    services.image_path = str(_png(tmp_path))
    window = _window(qapp, services)
    window.import_image()
    window._panel.slider("opacity").setValue(40)
    layer = window._controller.project.layers[0]
    assert layer.adjustments.opacity_percent == 40


def test_new_project_disables_the_panel(qapp, tmp_path):
    services = FakeServices(save_choice="discard")
    services.image_path = str(_png(tmp_path))
    window = _window(qapp, services)
    window.import_image()
    window.new_project()
    assert not window._panel.isEnabled()


def test_opened_project_shows_saved_adjustments(qapp, tmp_path):
    target = tmp_path / "p.af2d"
    services = FakeServices(save_path=str(target))
    services.image_path = str(_png(tmp_path))
    writer = _window(qapp, services)
    writer.import_image()
    writer._panel.slider("saturation").setValue(-60)
    writer.save_project_as()

    reader = _window(qapp, FakeServices(open_path=str(target)))
    reader.open_project()
    assert reader._panel.slider("saturation").value() == -60
