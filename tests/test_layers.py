"""Lista de camadas e troca da camada ativa."""

import io

from PIL import Image

from animaface2d.app.controller import ProjectController
from animaface2d.core.image_adjustments import ImageAdjustments
from animaface2d.ui.main_window import MainWindow
from support import FakeServices


def _png(tmp_path, name, size, colour):
    path = tmp_path / name
    buffer = io.BytesIO()
    Image.new("RGBA", size, colour).save(buffer, format="PNG")
    path.write_bytes(buffer.getvalue())
    return path


def _window(qapp):
    window = MainWindow(ProjectController(), FakeServices())
    window.resize(1000, 600)
    window.show()
    return window


def _import(window, tmp_path, name, size, colour, monkeypatch):
    monkeypatch.setattr(window._services, "choose_image_path", lambda parent: str(_png(tmp_path, name, size, colour)))
    window.import_image()


def test_list_shows_every_layer_and_selects_the_newest(qapp, tmp_path, monkeypatch):
    window = _window(qapp)
    _import(window, tmp_path, "a.png", (40, 20), (255, 0, 0, 255), monkeypatch)
    _import(window, tmp_path, "b.png", (80, 40), (0, 255, 0, 255), monkeypatch)
    names = [window._layers_list.item(i).text() for i in range(window._layers_list.count())]
    assert names == ["a", "b"]
    assert window._layers_list.currentRow() == 1
    assert window._stage._image.width() == 80


def test_selecting_another_layer_shows_it(qapp, tmp_path, monkeypatch):
    window = _window(qapp)
    _import(window, tmp_path, "a.png", (40, 20), (255, 0, 0, 255), monkeypatch)
    _import(window, tmp_path, "b.png", (80, 40), (0, 255, 0, 255), monkeypatch)
    window._layers_list.setCurrentRow(0)
    assert window._stage._image.width() == 40
    assert window._active_layer_id == window._controller.project.layers[0].id


def test_panel_shows_the_selected_layer_adjustments(qapp, tmp_path, monkeypatch):
    window = _window(qapp)
    _import(window, tmp_path, "a.png", (40, 20), (255, 0, 0, 255), monkeypatch)
    window._panel.slider("brightness").setValue(40)
    _import(window, tmp_path, "b.png", (80, 40), (0, 255, 0, 255), monkeypatch)
    assert window._panel.slider("brightness").value() == 0
    window._layers_list.setCurrentRow(0)
    assert window._panel.slider("brightness").value() == 40


def test_adjusting_changes_only_the_selected_layer(qapp, tmp_path, monkeypatch):
    window = _window(qapp)
    _import(window, tmp_path, "a.png", (40, 20), (255, 0, 0, 255), monkeypatch)
    _import(window, tmp_path, "b.png", (80, 40), (0, 255, 0, 255), monkeypatch)
    window._layers_list.setCurrentRow(0)
    window._panel.slider("opacity").setValue(30)
    first, second = window._controller.project.layers
    assert first.adjustments.opacity_percent == 30
    assert second.adjustments == ImageAdjustments()


def test_switching_layers_during_crop_cancels_the_crop(qapp, tmp_path, monkeypatch):
    window = _window(qapp)
    _import(window, tmp_path, "a.png", (40, 20), (255, 0, 0, 255), monkeypatch)
    _import(window, tmp_path, "b.png", (80, 40), (0, 255, 0, 255), monkeypatch)
    window._panel.crop_button.click()
    window._layers_list.setCurrentRow(0)
    assert not window._stage.crop_mode
    assert window._panel.crop_button.isVisible()


def test_undoing_an_import_removes_it_from_the_list(qapp, tmp_path, monkeypatch):
    window = _window(qapp)
    _import(window, tmp_path, "a.png", (40, 20), (255, 0, 0, 255), monkeypatch)
    _import(window, tmp_path, "b.png", (80, 40), (0, 255, 0, 255), monkeypatch)
    window.undo_edit()
    assert window._layers_list.count() == 1
    assert window._layers_list.currentRow() == 0
    assert window._stage._image.width() == 40


def test_empty_project_lists_no_layers(qapp):
    window = _window(qapp)
    assert window._layers_list.count() == 0
    assert window._layers_list.currentRow() == -1
