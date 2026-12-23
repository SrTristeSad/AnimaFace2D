"""Recorte interativo: palco, painel e janela."""

import io

import pytest
from PIL import Image
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from animaface2d.app.controller import ProjectController
from animaface2d.core.image_adjustments import Crop
from animaface2d.ui.main_window import MainWindow
from animaface2d.ui.stage import StageView, qimage_from_pil
from support import FakeServices


def _png(tmp_path, size=(100, 50)):
    path = tmp_path / "foto.png"
    buffer = io.BytesIO()
    Image.new("RGBA", size, (0, 128, 255, 255)).save(buffer, format="PNG")
    path.write_bytes(buffer.getvalue())
    return path


def _window(qapp, tmp_path, size=(100, 50)):
    services = FakeServices()
    services.image_path = str(_png(tmp_path, size))
    window = MainWindow(ProjectController(), services)
    window.resize(900, 600)
    window.show()
    window.import_image()
    return window


def _to_widget(stage, x, y):
    origin, zoom = stage.origin, stage.zoom
    return QPoint(round(origin.x() + x * zoom), round(origin.y() + y * zoom))


def _drag(stage, start, end):
    QTest.mousePress(stage, Qt.MouseButton.LeftButton, pos=start)
    QTest.mouseMove(stage, end)
    QTest.mouseRelease(stage, Qt.MouseButton.LeftButton, pos=end)


@pytest.fixture
def stage(qapp):
    view = StageView()
    view.resize(400, 300)
    view.show()
    return view


# --- palco -----------------------------------------------------------------------

def test_crop_rect_is_none_outside_crop_mode(stage):
    stage.set_image(qimage_from_pil(Image.new("RGBA", (100, 50))))
    assert stage.crop_rect() is None


def test_crop_rect_is_clamped_to_the_image(stage):
    source = qimage_from_pil(Image.new("RGBA", (100, 50)))
    stage.begin_crop(source, (0, 0, 500, 500))
    assert stage.crop_rect() == (0, 0, 100, 50)


def test_crop_rect_from_drag(stage):
    stage.begin_crop(qimage_from_pil(Image.new("RGBA", (100, 50))), None)
    _drag(stage, _to_widget(stage, 10, 5), _to_widget(stage, 60, 30))
    x, y, w, h = stage.crop_rect()
    assert abs(x - 10) <= 1 and abs(y - 5) <= 1
    assert abs(w - 50) <= 1 and abs(h - 25) <= 1


def test_single_click_is_not_a_crop(stage):
    stage.begin_crop(qimage_from_pil(Image.new("RGBA", (100, 50))), None)
    point = _to_widget(stage, 20, 20)
    _drag(stage, point, point)
    assert stage.crop_rect() is None


def test_end_crop_leaves_crop_mode(stage):
    stage.begin_crop(qimage_from_pil(Image.new("RGBA", (100, 50))), (0, 0, 10, 10))
    stage.end_crop()
    assert not stage.crop_mode
    assert stage.crop_rect() is None


# --- janela ----------------------------------------------------------------------

def test_apply_crop_stores_it_and_shrinks_the_image(qapp, tmp_path):
    window = _window(qapp, tmp_path)
    stage = window._stage
    window._panel.crop_button.click()
    assert stage.crop_mode
    _drag(stage, _to_widget(stage, 10, 5), _to_widget(stage, 60, 30))
    window._panel.apply_crop_button.click()

    crop = window._controller.project.layers[0].adjustments.crop
    assert isinstance(crop, Crop)
    assert abs(crop.width - 50) <= 1 and abs(crop.height - 25) <= 1
    assert not stage.crop_mode
    assert stage._image.width() == crop.width
    assert window._panel.isEnabled()


def test_cancel_crop_changes_nothing(qapp, tmp_path):
    window = _window(qapp, tmp_path)
    stage = window._stage
    window._panel.crop_button.click()
    _drag(stage, _to_widget(stage, 10, 5), _to_widget(stage, 60, 30))
    window._panel.cancel_crop_button.click()
    assert window._controller.project.layers[0].adjustments.crop is None
    assert not stage.crop_mode


def test_apply_without_area_keeps_crop_mode(qapp, tmp_path):
    window = _window(qapp, tmp_path)
    window._panel.crop_button.click()
    window._panel.apply_crop_button.click()
    assert window._stage.crop_mode
    assert window._controller.project.layers[0].adjustments.crop is None


def test_sliders_are_locked_during_crop(qapp, tmp_path):
    window = _window(qapp, tmp_path)
    window._panel.crop_button.click()
    assert not window._panel.slider("brightness").isEnabled()
    window._panel.cancel_crop_button.click()
    assert window._panel.slider("brightness").isEnabled()


def test_remove_crop_is_available_only_with_a_crop(qapp, tmp_path):
    window = _window(qapp, tmp_path)
    assert not window._panel.remove_crop_button.isEnabled()
    window._panel.crop_button.click()
    _drag(window._stage, _to_widget(window._stage, 10, 5), _to_widget(window._stage, 60, 30))
    window._panel.apply_crop_button.click()
    assert window._panel.remove_crop_button.isEnabled()
    window._panel.remove_crop_button.click()
    assert window._controller.project.layers[0].adjustments.crop is None


def test_undo_restores_the_crop(qapp, tmp_path):
    window = _window(qapp, tmp_path)
    window._panel.crop_button.click()
    _drag(window._stage, _to_widget(window._stage, 10, 5), _to_widget(window._stage, 60, 30))
    window._panel.apply_crop_button.click()
    window.undo_edit()
    assert window._controller.project.layers[0].adjustments.crop is None
    assert window._stage._image.width() == 100


def test_undo_during_crop_cancels_it_first(qapp, tmp_path):
    window = _window(qapp, tmp_path)
    window._panel.crop_button.click()
    window.undo_edit()
    assert not window._stage.crop_mode
    assert window._panel.crop_button.isVisible()


def test_undo_menu_is_enabled_only_when_there_is_history(qapp, tmp_path):
    window = MainWindow(ProjectController(), FakeServices())
    window.show()
    assert not window.act_undo.isEnabled()
    window.import_image()  # sem caminho definido no serviço: nada muda
    assert not window.act_undo.isEnabled()


def test_undo_shortcuts_are_bound(qapp):
    window = MainWindow(ProjectController(), FakeServices())
    assert window.act_undo.shortcut().toString() == "Ctrl+Z"
    assert window.act_redo.shortcut().toString() == "Ctrl+Shift+Z"
