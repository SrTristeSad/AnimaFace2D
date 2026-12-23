"""Desfazer e refazer no controlador."""

import io

from PIL import Image

from animaface2d.app.controller import ProjectController
from animaface2d.core.image_adjustments import Crop, ImageAdjustments


def _png(tmp_path, name="a.png"):
    path = tmp_path / name
    buffer = io.BytesIO()
    Image.new("RGBA", (40, 20), (90, 90, 200, 255)).save(buffer, format="PNG")
    path.write_bytes(buffer.getvalue())
    return path


def _with_layer(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_png(tmp_path))
    return controller, layer


def test_undo_and_redo_adjustment(tmp_path):
    controller, layer = _with_layer(tmp_path)
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=30))
    assert controller.undo()
    assert controller.project.layers[0].adjustments == ImageAdjustments()
    assert controller.redo()
    assert controller.project.layers[0].adjustments.brightness == 30


def test_quick_changes_to_one_control_are_one_step(tmp_path):
    controller, layer = _with_layer(tmp_path)
    for value in range(1, 6):
        controller.set_adjustments(layer.id, ImageAdjustments(brightness=value), coalesce=True)
    assert controller.project.layers[0].adjustments.brightness == 5
    assert controller.undo()
    assert controller.project.layers[0].adjustments == ImageAdjustments()
    assert len(controller.project.layers) == 1  # a importação continua no histórico


def test_changes_without_coalescing_are_separate_steps(tmp_path):
    controller, layer = _with_layer(tmp_path)
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=10))
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=20))
    assert controller.undo()
    assert controller.project.layers[0].adjustments.brightness == 10


def test_new_change_clears_redo(tmp_path):
    controller, layer = _with_layer(tmp_path)
    controller.set_adjustments(layer.id, ImageAdjustments(contrast=10))
    controller.undo()
    assert controller.can_redo
    controller.set_adjustments(layer.id, ImageAdjustments(contrast=5))
    assert not controller.can_redo


def test_undo_crop(tmp_path):
    controller, layer = _with_layer(tmp_path)
    controller.set_adjustments(layer.id, ImageAdjustments(crop=Crop(2, 2, 10, 8)))
    assert controller.render_layer(layer.id).size == (10, 8)
    controller.undo()
    assert controller.render_layer(layer.id).size == (40, 20)


def test_undo_import_removes_layer_and_image(tmp_path):
    controller = ProjectController()
    controller.import_image(_png(tmp_path))
    assert controller.undo()
    assert controller.project.layers == []
    assert controller.project.assets == []
    assert controller.redo()
    assert len(controller.project.layers) == 1
    assert len(controller.project.assets) == 1
    assert controller.render_layer(controller.project.layers[0].id).size == (40, 20)


def test_undo_back_to_saved_state_is_not_dirty(tmp_path):
    controller, layer = _with_layer(tmp_path)
    controller.save_as(tmp_path / "p.af2d")
    assert not controller.is_dirty
    controller.set_adjustments(layer.id, ImageAdjustments(opacity_percent=50))
    assert controller.is_dirty
    controller.undo()
    assert not controller.is_dirty


def test_undo_on_empty_history_returns_false():
    assert ProjectController().undo() is False
    assert ProjectController().redo() is False


def test_opening_a_project_clears_history(tmp_path):
    controller, _ = _with_layer(tmp_path)
    controller.save_as(tmp_path / "p.af2d")
    other = ProjectController()
    other.open(tmp_path / "p.af2d")
    assert not other.can_undo


def test_saved_file_after_undo_has_consistent_images(tmp_path):
    controller, layer = _with_layer(tmp_path)
    controller.import_image(_png(tmp_path, "b.png"))
    controller.undo()
    target = tmp_path / "depois.af2d"
    controller.save_as(target)
    from animaface2d.io.project_file import load_project_bundle
    bundle = load_project_bundle(target)
    assert [asset.id for asset in bundle.project.assets] == [layer.asset_id]
    assert set(bundle.asset_data) == {layer.asset_id}
