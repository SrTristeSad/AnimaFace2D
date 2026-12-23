"""Renomear e remover camadas, com desfazer e refazer."""

import io

import pytest
from PIL import Image

from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.io.project_file import load_project_bundle
from animaface2d.ui.main_window import MainWindow
from support import FakeServices


def _png(tmp_path, name, size=(40, 20), colour=(255, 0, 0, 255)):
    path = tmp_path / name
    buffer = io.BytesIO()
    Image.new("RGBA", size, colour).save(buffer, format="PNG")
    path.write_bytes(buffer.getvalue())
    return path


def _three_layers(tmp_path):
    controller = ProjectController()
    layers = [controller.import_image(_png(tmp_path, f"c{i}.png", colour=(i * 80, 0, 0, 255))) for i in range(3)]
    return controller, layers


# --- controlador: renomear ------------------------------------------------------

def test_rename_and_undo(tmp_path):
    controller, layers = _three_layers(tmp_path)
    controller.rename_layer(layers[0].id, "  Rosto  ")
    assert controller.project.layers[0].name == "Rosto"
    controller.undo()
    assert controller.project.layers[0].name == "c0"


@pytest.mark.parametrize("bad", ["", "   ", "x" * 201])
def test_invalid_layer_names_are_refused(tmp_path, bad):
    controller, layers = _three_layers(tmp_path)
    with pytest.raises(ProjectError):
        controller.rename_layer(layers[0].id, bad)
    assert controller.project.layers[0].name == "c0"


def test_same_name_is_not_an_undo_step(tmp_path):
    controller, layers = _three_layers(tmp_path)
    before = len(controller._history._undo)
    controller.rename_layer(layers[0].id, "c0")
    assert len(controller._history._undo) == before


# --- controlador: remover -------------------------------------------------------

def test_remove_and_undo_puts_the_layer_back_in_place(tmp_path):
    controller, layers = _three_layers(tmp_path)
    controller.remove_layer(layers[1].id)
    assert [layer.id for layer in controller.project.layers] == [layers[0].id, layers[2].id]
    controller.undo()
    assert [layer.id for layer in controller.project.layers] == [layer.id for layer in layers]
    assert controller.render_layer(layers[1].id).size == (40, 20)


def test_remove_drops_the_image_and_undo_restores_its_bytes(tmp_path):
    controller, layers = _three_layers(tmp_path)
    asset_id = layers[1].asset_id
    controller.remove_layer(layers[1].id)
    assert all(asset.id != asset_id for asset in controller.project.assets)
    controller.undo()
    assert any(asset.id == asset_id for asset in controller.project.assets)
    assert controller.render_layer(layers[1].id).size == (40, 20)


def test_redo_removes_again(tmp_path):
    controller, layers = _three_layers(tmp_path)
    controller.remove_layer(layers[1].id)
    controller.undo()
    controller.redo()
    assert layers[1].id not in [layer.id for layer in controller.project.layers]


def test_removing_keeps_adjustments_of_the_restored_layer(tmp_path):
    from animaface2d.core.image_adjustments import ImageAdjustments
    controller, layers = _three_layers(tmp_path)
    controller.set_adjustments(layers[1].id, ImageAdjustments(brightness=25))
    controller.remove_layer(layers[1].id)
    controller.undo()  # desfaz a remoção
    restored = controller.project.layers[1]
    assert restored.id == layers[1].id
    assert restored.adjustments.brightness == 25
    controller.undo()  # desfaz o ajuste
    assert controller.project.layers[1].adjustments.brightness == 0
    controller.redo()  # refaz o ajuste
    controller.redo()  # refaz a remoção
    assert layers[1].id not in [layer.id for layer in controller.project.layers]


def test_saved_file_after_removal_and_undo_is_consistent(tmp_path):
    controller, layers = _three_layers(tmp_path)
    controller.remove_layer(layers[1].id)
    controller.undo()
    target = tmp_path / "p.af2d"
    controller.save_as(target)
    bundle = load_project_bundle(target)
    assert {asset.id for asset in bundle.project.assets} == {layer.asset_id for layer in layers}
    assert set(bundle.asset_data) == {layer.asset_id for layer in layers}


# --- janela ---------------------------------------------------------------------

def _window_with_layers(qapp, tmp_path, monkeypatch, names):
    services = FakeServices()
    window = MainWindow(ProjectController(), services)
    window.resize(1000, 600)
    window.show()
    for name in names:
        monkeypatch.setattr(services, "choose_image_path", lambda parent, n=name: str(_png(tmp_path, n)))
        window.import_image()
    return window, services


def test_layer_buttons_need_a_selected_layer(qapp, tmp_path, monkeypatch):
    window, _ = _window_with_layers(qapp, tmp_path, monkeypatch, [])
    assert not window._rename_layer_button.isEnabled()
    assert not window._remove_layer_button.isEnabled()
    window, _ = _window_with_layers(qapp, tmp_path, monkeypatch, ["a.png"])
    assert window._rename_layer_button.isEnabled()
    assert window._remove_layer_button.isEnabled()


def test_rename_button_updates_the_list_and_undo_reverts_it(qapp, tmp_path, monkeypatch):
    window, services = _window_with_layers(qapp, tmp_path, monkeypatch, ["a.png"])
    services.text = "Olho"
    window._rename_layer_button.click()
    assert window._layers_list.item(0).text() == "Olho"
    window.undo_edit()
    assert window._layers_list.item(0).text() == "a"


def test_cancelled_rename_changes_nothing(qapp, tmp_path, monkeypatch):
    window, services = _window_with_layers(qapp, tmp_path, monkeypatch, ["a.png"])
    services.text = None
    window._rename_layer_button.click()
    assert window._layers_list.item(0).text() == "a"
    assert window._controller.project.layers[0].name == "a"
    assert window._controller.can_undo  # só a importação está no histórico
    window.undo_edit()
    assert window._controller.project.layers == []  # desfazer a importação, não um renomear


def test_rename_error_is_reported(qapp, tmp_path, monkeypatch):
    window, services = _window_with_layers(qapp, tmp_path, monkeypatch, ["a.png"])
    services.text = "   "
    window._rename_layer_button.click()
    assert services.errors and services.errors[0][0] == "Nome inválido"


def test_remove_button_removes_and_selects_another_layer(qapp, tmp_path, monkeypatch):
    window, _ = _window_with_layers(qapp, tmp_path, monkeypatch, ["a.png", "b.png"])
    window._remove_layer_button.click()
    assert window._layers_list.count() == 1
    assert window._layers_list.currentRow() == 0
    assert window._stage._image.width() == 40


def test_undo_after_remove_brings_the_layer_back(qapp, tmp_path, monkeypatch):
    window, _ = _window_with_layers(qapp, tmp_path, monkeypatch, ["a.png", "b.png"])
    window._remove_layer_button.click()
    window.undo_edit()
    assert window._layers_list.count() == 2


def test_removing_the_last_layer_empties_the_stage(qapp, tmp_path, monkeypatch):
    window, _ = _window_with_layers(qapp, tmp_path, monkeypatch, ["a.png"])
    window._remove_layer_button.click()
    assert not window._stage.has_image
    assert not window._remove_layer_button.isEnabled()
