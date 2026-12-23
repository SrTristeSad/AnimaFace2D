"""Regressões da auditoria: agrupamento de comandos e restauração de recursos."""

import io
import uuid

import pytest
from PIL import Image

from animaface2d.app.commands import MERGE_WINDOW_SECONDS, UndoStack
from animaface2d.app.controller import ProjectController
from animaface2d.core.image_adjustments import ImageAdjustments
from animaface2d.core.image_asset import ImageAsset, ImageLayer
from animaface2d.core.project import Project
from animaface2d.io.project_file import load_project_bundle


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _png(tmp_path, name, colour=(255, 0, 0, 255), size=(40, 20)):
    path = tmp_path / name
    buffer = io.BytesIO()
    Image.new("RGBA", size, colour).save(buffer, format="PNG")
    path.write_bytes(buffer.getvalue())
    return path


def _controller(clock=None):
    history = UndoStack(clock=clock or FakeClock())
    return ProjectController(history=history), history


# === 1. Agrupamento por controle =================================================

def test_different_controls_are_not_grouped(tmp_path):
    clock = FakeClock()
    controller, _ = _controller(clock)
    layer = controller.import_image(_png(tmp_path, "a.png"))
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=10), coalesce=True)
    clock.advance(0.1)
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=10, opacity_percent=50), coalesce=True)
    controller.undo()
    assert controller.project.layers[0].adjustments == ImageAdjustments(brightness=10)
    controller.undo()
    assert controller.project.layers[0].adjustments == ImageAdjustments()


def test_same_control_within_the_window_is_one_step(tmp_path):
    clock = FakeClock()
    controller, _ = _controller(clock)
    layer = controller.import_image(_png(tmp_path, "a.png"))
    for value in (1, 2, 3):
        controller.set_adjustments(layer.id, ImageAdjustments(brightness=value), coalesce=True)
        clock.advance(0.1)
    controller.undo()
    assert controller.project.layers[0].adjustments == ImageAdjustments()
    assert controller.project.layers  # a importação continua no histórico


def test_same_control_after_the_window_is_a_new_step(tmp_path):
    clock = FakeClock()
    controller, _ = _controller(clock)
    layer = controller.import_image(_png(tmp_path, "a.png"))
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=1), coalesce=True)
    clock.advance(MERGE_WINDOW_SECONDS + 0.1)
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=2), coalesce=True)
    controller.undo()
    assert controller.project.layers[0].adjustments.brightness == 1


def test_changing_several_controls_at_once_is_never_grouped(tmp_path):
    clock = FakeClock()
    controller, _ = _controller(clock)
    layer = controller.import_image(_png(tmp_path, "a.png"))
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=5), coalesce=True)
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=5, contrast=5), coalesce=True)
    controller.undo()
    assert controller.project.layers[0].adjustments.brightness == 5
    assert controller.project.layers[0].adjustments.contrast == 0


# === 2. Fronteiras do agrupamento ===============================================

def test_end_of_gesture_closes_the_group(tmp_path):
    clock = FakeClock()
    controller, _ = _controller(clock)
    layer = controller.import_image(_png(tmp_path, "a.png"))
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=1), coalesce=True)
    controller.end_gesture()
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=2), coalesce=True)
    controller.undo()
    assert controller.project.layers[0].adjustments.brightness == 1


def test_saving_closes_the_group(tmp_path):
    clock = FakeClock()
    controller, _ = _controller(clock)
    layer = controller.import_image(_png(tmp_path, "a.png"))
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=1), coalesce=True)
    controller.save_as(tmp_path / "p.af2d")
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=2), coalesce=True)
    controller.undo()
    assert controller.project.layers[0].adjustments.brightness == 1


def test_undo_closes_the_group(tmp_path):
    clock = FakeClock()
    controller, _ = _controller(clock)
    layer = controller.import_image(_png(tmp_path, "a.png"))
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=1), coalesce=True)
    controller.undo()  # volta ao 0, e o grupo termina
    controller.redo()  # volta ao 1
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=2), coalesce=True)
    assert controller.can_undo
    controller.undo()
    assert controller.project.layers[0].adjustments.brightness == 1


def test_redo_closes_the_group(tmp_path):
    clock = FakeClock()
    controller, _ = _controller(clock)
    layer = controller.import_image(_png(tmp_path, "a.png"))
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=1), coalesce=True)
    controller.undo()
    controller.redo()
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=3), coalesce=True)
    controller.undo()
    assert controller.project.layers[0].adjustments.brightness == 1


# === 3. Comandos vazios e estado salvo =========================================

def test_setting_the_same_value_creates_no_step(tmp_path):
    controller, _ = _controller()
    layer = controller.import_image(_png(tmp_path, "a.png"))
    controller.set_adjustments(layer.id, ImageAdjustments())
    controller.set_adjustments(layer.id, ImageAdjustments())
    controller.undo()  # só a importação existe
    assert controller.project.layers == []
    assert not controller.can_undo


def test_group_that_returns_to_the_start_leaves_no_empty_step(tmp_path):
    clock = FakeClock()
    controller, _ = _controller(clock)
    layer = controller.import_image(_png(tmp_path, "a.png"))
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=5), coalesce=True)
    clock.advance(0.1)
    controller.set_adjustments(layer.id, ImageAdjustments(), coalesce=True)
    # O grupo inteiro foi desfeito pelo próprio usuário: resta só a importação.
    controller.undo()
    assert controller.project.layers == []


def test_returning_to_the_saved_state_is_not_dirty(tmp_path):
    clock = FakeClock()
    controller, _ = _controller(clock)
    layer = controller.import_image(_png(tmp_path, "a.png"))
    controller.save_as(tmp_path / "p.af2d")
    assert not controller.is_dirty
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=5), coalesce=True)
    assert controller.is_dirty
    clock.advance(0.1)
    controller.set_adjustments(layer.id, ImageAdjustments(), coalesce=True)
    assert not controller.is_dirty


def test_history_memory_limit_drops_the_oldest_steps(tmp_path):
    """Com limite de memória menor que a segunda imagem, só ela permanece no histórico."""
    first = _png(tmp_path, "a.png", colour=(10, 20, 30, 255), size=(64, 64))
    second = _png(tmp_path, "b.png", colour=(200, 90, 10, 255), size=(64, 64))
    limit = len(second.read_bytes()) + 1
    history = UndoStack(clock=FakeClock(), memory_limit=limit)
    controller = ProjectController(history=history)
    controller.import_image(first)
    controller.import_image(second)
    assert history.memory_bytes <= limit
    assert controller.undo()  # desfaz a segunda importação
    assert len(controller.project.layers) == 1
    assert not controller.can_undo  # a primeira já saiu do histórico


# === 4. Restauração de recursos =================================================

def _three(tmp_path):
    controller, _ = _controller()
    layers = [controller.import_image(_png(tmp_path, f"{i}.png", colour=(i * 60, 0, 0, 255))) for i in range(3)]
    return controller, layers


def test_removing_and_undoing_restores_layer_and_asset_order(tmp_path):
    controller, layers = _three(tmp_path)
    before_assets = [a.id for a in controller.project.assets]
    before_layers = [l.id for l in controller.project.layers]
    controller.remove_layer(layers[0].id)
    controller.undo()
    assert [a.id for a in controller.project.assets] == before_assets
    assert [l.id for l in controller.project.layers] == before_layers


def test_removing_a_middle_layer_restores_its_asset_position(tmp_path):
    controller, layers = _three(tmp_path)
    before_assets = [a.id for a in controller.project.assets]
    controller.remove_layer(layers[1].id)
    controller.undo()
    assert [a.id for a in controller.project.assets] == before_assets
    assert controller.project.assets[1].id == layers[1].asset_id


def test_restored_image_bytes_are_identical(tmp_path):
    controller, layers = _three(tmp_path)
    before = {l.asset_id: controller._asset_data[l.asset_id] for l in layers}
    controller.remove_layer(layers[1].id)
    controller.undo()
    assert {l.asset_id: controller._asset_data[l.asset_id] for l in layers} == before


def test_restored_layer_keeps_its_identifiers_and_adjustments(tmp_path):
    controller, layers = _three(tmp_path)
    controller.set_adjustments(layers[1].id, ImageAdjustments(brightness=20, rotation_degrees=30.0))
    controller.end_gesture()
    controller.remove_layer(layers[1].id)
    controller.undo()
    restored = controller.project.layers[1]
    assert restored.id == layers[1].id
    assert restored.asset_id == layers[1].asset_id
    assert restored.adjustments.brightness == 20
    assert restored.adjustments.rotation_degrees == 30.0


def test_dirty_state_is_correct_after_remove_and_undo(tmp_path):
    controller, layers = _three(tmp_path)
    controller.save_as(tmp_path / "p.af2d")
    controller.remove_layer(layers[1].id)
    assert controller.is_dirty
    controller.undo()
    assert not controller.is_dirty


def test_shared_asset_survives_removal_of_one_of_its_layers(tmp_path):
    """Dois layers usando o mesmo recurso: remover um não pode apagar o recurso."""
    shared = ImageAsset(id=uuid.uuid4().hex, original_name="x.png", format="PNG", width=40, height=20)
    other = ImageAsset(id=uuid.uuid4().hex, original_name="y.png", format="PNG", width=40, height=20)
    buffer = io.BytesIO()
    Image.new("RGBA", (40, 20), (1, 2, 3, 255)).save(buffer, format="PNG")
    data = buffer.getvalue()
    project = Project(assets=[shared, other], layers=[
        ImageLayer(id=uuid.uuid4().hex, name="um", asset_id=shared.id),
        ImageLayer(id=uuid.uuid4().hex, name="dois", asset_id=other.id),
        ImageLayer(id=uuid.uuid4().hex, name="tres", asset_id=shared.id),
    ])
    controller = ProjectController(project=project, asset_data={shared.id: data, other.id: data})
    first = project.layers[0]
    controller.remove_layer(first.id)
    assert [a.id for a in controller.project.assets] == [shared.id, other.id]
    assert shared.id in controller._asset_data
    controller.undo()
    assert [l.id for l in controller.project.layers][0] == first.id
    assert [a.id for a in controller.project.assets] == [shared.id, other.id]
    controller.save_as(tmp_path / "compartilhado.af2d")
    bundle = load_project_bundle(tmp_path / "compartilhado.af2d")
    assert set(bundle.asset_data) == {shared.id, other.id}


def test_last_layer_removal_and_undo_keeps_asset_bytes_for_saving(tmp_path):
    controller, layers = _three(tmp_path)
    controller.remove_layer(layers[2].id)
    controller.remove_layer(layers[1].id)
    controller.undo()
    controller.undo()
    controller.save_as(tmp_path / "p.af2d")
    bundle = load_project_bundle(tmp_path / "p.af2d")
    assert len(bundle.project.assets) == 3
    assert set(bundle.asset_data) == {l.asset_id for l in layers}


@pytest.mark.parametrize("steps", [1, 2])
def test_undo_redo_round_trip_keeps_order(tmp_path, steps):
    controller, layers = _three(tmp_path)
    before = [a.id for a in controller.project.assets]
    controller.remove_layer(layers[0].id)
    for _ in range(steps):
        controller.undo()
    for _ in range(steps):
        controller.redo()
    controller.undo()
    assert [a.id for a in controller.project.assets] == before
