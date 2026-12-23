"""Palco de visualização e integração da importação na janela."""

import io

import pytest
from PIL import Image
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest

from animaface2d.app.controller import ProjectController
from animaface2d.ui.main_window import MainWindow
from animaface2d.ui.stage import ZOOM_MAX, ZOOM_MIN, StageView, qimage_from_pil

from support import FakeServices


@pytest.fixture
def stage(qapp):
    view = StageView()
    view.resize(400, 300)
    view.show()
    return view


def _qimage(size=(100, 50)):
    return qimage_from_pil(Image.new("RGBA", size, (255, 0, 0, 255)))


def _png(tmp_path, size=(100, 50)):
    path = tmp_path / "foto.png"
    buffer = io.BytesIO()
    Image.new("RGBA", size, (0, 128, 255, 255)).save(buffer, format="PNG")
    path.write_bytes(buffer.getvalue())
    return path


# --- Conversão ----------------------------------------------------------------

def test_qimage_keeps_size_and_colour():
    qimage = qimage_from_pil(Image.new("RGBA", (3, 2), (10, 20, 30, 40)))
    assert (qimage.width(), qimage.height()) == (3, 2)
    colour = qimage.pixelColor(1, 1)
    assert (colour.red(), colour.green(), colour.blue(), colour.alpha()) == (10, 20, 30, 40)


def test_qimage_converts_non_rgba_input():
    qimage = qimage_from_pil(Image.new("RGB", (2, 2), (5, 6, 7)))
    assert qimage.pixelColor(0, 0).alpha() == 255


# --- Zoom e vista ---------------------------------------------------------------

def test_empty_stage_has_no_image(stage):
    assert not stage.has_image
    stage.zoom_in()  # não pode falhar sem imagem
    stage.fit_to_view()


def test_fit_shows_whole_image_and_centres_it(stage):
    stage.set_image(_qimage((100, 50)))
    assert stage.zoom == pytest.approx(min(400 / 100, 300 / 50, 1.0))
    shown_w = 100 * stage.zoom
    assert stage.origin.x() == pytest.approx((400 - shown_w) / 2)


def test_actual_size_sets_zoom_to_one(stage):
    stage.set_image(_qimage())
    stage.actual_size()
    assert stage.zoom == 1.0


def test_zoom_keeps_the_centre_point_fixed(stage):
    stage.set_image(_qimage((100, 50)))
    centre = QPointF(200, 150)
    before = (centre - stage.origin) / stage.zoom  # ponto da imagem sob o centro
    stage.zoom_in()
    after = (centre - stage.origin) / stage.zoom
    assert after.x() == pytest.approx(before.x())
    assert after.y() == pytest.approx(before.y())


def test_zoom_is_clamped(stage):
    stage.set_image(_qimage())
    for _ in range(100):
        stage.zoom_in()
    assert stage.zoom == ZOOM_MAX
    for _ in range(200):
        stage.zoom_out()
    assert stage.zoom == ZOOM_MIN


def test_drag_moves_the_image(stage):
    stage.set_image(_qimage())
    start = stage.origin
    QTest.mousePress(stage, Qt.MouseButton.LeftButton, pos=QPoint(100, 100))
    QTest.mouseMove(stage, QPoint(130, 90))
    QTest.mouseRelease(stage, Qt.MouseButton.LeftButton, pos=QPoint(130, 90))
    moved = stage.origin - start
    assert moved.x() == pytest.approx(30)
    assert moved.y() == pytest.approx(-10)


def test_wheel_without_image_is_ignored(stage):
    event = QWheelEvent(QPointF(10, 10), QPointF(10, 10), QPoint(0, 0), QPoint(0, 120),
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                        Qt.ScrollPhase.NoScrollPhase, False)
    stage.wheelEvent(event)  # não pode falhar
    assert not stage.has_image


# --- Janela ---------------------------------------------------------------------

def _window(qapp, services=None):
    window = MainWindow(ProjectController(), services or FakeServices())
    window.show()
    return window


def test_import_shows_image_on_stage(qapp, tmp_path):
    services = FakeServices()
    services.image_path = str(_png(tmp_path))
    window = _window(qapp, services)
    window.import_image()
    assert window._stage.has_image
    assert window._controller.is_dirty


def test_import_error_is_reported_and_nothing_changes(qapp, tmp_path):
    bad = tmp_path / "nao_e_imagem.png"
    bad.write_bytes(b"texto")
    services = FakeServices()
    services.image_path = str(bad)
    window = _window(qapp, services)
    window.import_image()
    assert not window._stage.has_image
    assert not window._controller.project.layers
    assert services.errors and services.errors[0][0] == "Não foi possível importar a imagem"


def test_import_cancelled_changes_nothing(qapp):
    window = _window(qapp, FakeServices())
    window.import_image()
    assert not window._controller.is_dirty


def test_renaming_or_saving_keeps_zoom(qapp, tmp_path):
    services = FakeServices(text="Novo nome", save_path=str(tmp_path / "p.af2d"))
    services.image_path = str(_png(tmp_path))
    window = _window(qapp, services)
    window.import_image()
    window._stage.zoom_in()
    zoom = window._stage.zoom
    window.rename_project()
    window.save_project_as()
    assert window._stage.zoom == zoom


def test_new_project_clears_the_stage(qapp, tmp_path):
    services = FakeServices(save_choice="discard")
    services.image_path = str(_png(tmp_path))
    window = _window(qapp, services)
    window.import_image()
    window.new_project()
    assert not window._stage.has_image


def test_view_shortcuts_are_bound(qapp):
    window = _window(qapp)
    assert window.act_import.shortcut().toString() == "Ctrl+I"
    assert window.act_zoom_in.shortcut().toString() == "Ctrl+="
    assert window.act_zoom_out.shortcut().toString() == "Ctrl+-"
    assert window.act_fit.shortcut().toString() == "Ctrl+0"
    assert window.act_actual.shortcut().toString() == "Ctrl+1"
