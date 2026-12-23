"""Limite de pixels da imagem final: planejamento antes do processamento, recusa e erros de memória."""

import pytest
from PIL import Image

import animaface2d.app.controller as controller_module
import animaface2d.engine.adjustments as engine_module
from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.core.image_adjustments import ImageAdjustments, InvalidAdjustmentError, planned_size
from animaface2d.engine.adjustments import apply_adjustments
from animaface2d.io.project_file import ProjectFileError
from animaface2d.ui.main_window import MainWindow
from support import FakeServices
from test_robustness import _rewrite, _valid_project


def _solid_png(tmp_path, size, name="solido.png"):
    path = tmp_path / name
    Image.new("RGBA", size, (120, 80, 40, 255)).save(path)
    return path


# --- planejamento ------------------------------------------------------------------

def test_planned_size_without_changes_is_the_source_size():
    assert planned_size(40, 20, ImageAdjustments()) == (40, 20)


def test_planned_size_applies_crop_then_scale_only_to_the_crop():
    adj = ImageAdjustments(crop=_crop(10, 5, 20, 10), scale_percent=200.0)
    assert planned_size(100, 100, adj) == (40, 20)  # escala só o recorte, não a imagem inteira (200×200)


def test_flips_do_not_change_the_planned_size():
    assert planned_size(40, 20, ImageAdjustments(flip_horizontal=True, flip_vertical=True)) == (40, 20)


@pytest.mark.parametrize("size", [(40, 20), (101, 37), (7, 900), (1, 1), (333, 211)])
@pytest.mark.parametrize("rotation", [0.0, 1.0, 15.0, 33.3, 45.0, 89.9, 90.0, 137.5, 180.0, -30.0, -90.0])
@pytest.mark.parametrize("scale", [10.0, 100.0, 150.0, 400.0])
def test_planned_size_is_never_smaller_than_the_real_output(size, rotation, scale):
    """Garante o contrato do planejamento: o valor usado para recusar nunca subestima a imagem real."""
    source = Image.new("RGBA", size, (1, 2, 3, 255))
    adj = ImageAdjustments(rotation_degrees=rotation, scale_percent=scale)
    planned = planned_size(size[0], size[1], adj)
    actual = apply_adjustments(source, adj).size
    assert planned[0] >= actual[0] and planned[1] >= actual[1], (planned, actual)
    assert planned[0] - actual[0] <= 4 * 2 and planned[1] - actual[1] <= 4 * 2, (planned, actual)


def _crop(x, y, width, height):
    from animaface2d.core.image_adjustments import Crop
    return Crop(x=x, y=y, width=width, height=height)


# --- recusa no controlador ----------------------------------------------------------

def test_adjustment_over_the_limit_is_refused_and_state_is_unchanged(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_solid_png(tmp_path, (6000, 4000)))  # 24 MP, dentro do limite de importação
    before = layer.adjustments
    with pytest.raises(ProjectError, match="milhões de pixels"):
        controller.set_adjustments(layer.id, ImageAdjustments(rotation_degrees=15.0, scale_percent=150.0))
    assert controller.project.layers[0].adjustments == before
    controller.undo()  # a única ação no histórico é a importação; a recusa não deixou nada para trás
    assert controller.project.layers == []


def test_adjustment_within_the_limit_is_accepted(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_solid_png(tmp_path, (6000, 4000)))
    controller.set_adjustments(layer.id, ImageAdjustments(rotation_degrees=15.0, scale_percent=100.0))
    assert controller.project.layers[0].adjustments.rotation_degrees == 15.0


def test_limit_uses_the_module_constant(tmp_path, monkeypatch):
    monkeypatch.setattr(controller_module, "MAX_OUTPUT_PIXELS", 1000)
    controller = ProjectController()
    layer = controller.import_image(_solid_png(tmp_path, (40, 20)))
    with pytest.raises(ProjectError):
        controller.set_adjustments(layer.id, ImageAdjustments(scale_percent=150.0))  # 60×30 = 1800 > 1000
    controller.set_adjustments(layer.id, ImageAdjustments(scale_percent=100.0))     # 40×20 = 800 ≤ 1000


# --- segunda barreira no motor -------------------------------------------------------

def test_engine_refuses_before_allocating(monkeypatch):
    monkeypatch.setattr(engine_module, "MAX_OUTPUT_PIXELS", 1000)
    with pytest.raises(InvalidAdjustmentError, match="milhões de pixels"):
        apply_adjustments(Image.new("RGBA", (40, 20)), ImageAdjustments(scale_percent=150.0))


# --- abertura de arquivo ------------------------------------------------------------

def test_open_refuses_a_saved_layer_over_the_limit(tmp_path, monkeypatch):
    source, _, _ = _valid_project(tmp_path, "limite.af2d")
    import json
    import zipfile
    from animaface2d.io.project_file import PROJECT_NAME
    data = json.loads(zipfile.ZipFile(source).read(PROJECT_NAME))
    data["layers"][0]["adjustments"] = {"scale_percent": 400.0}
    bad = _rewrite(source, tmp_path / "grande.af2d", replace={PROJECT_NAME: json.dumps(data)})
    monkeypatch.setattr(controller_module, "MAX_OUTPUT_PIXELS", 1000)  # 40×20 × 4 = 3200 pixels
    with pytest.raises(ProjectFileError, match="grande demais"):
        ProjectController().open(bad)


# --- erros de memória ---------------------------------------------------------------

def test_memory_error_during_render_becomes_a_project_error(tmp_path, monkeypatch):
    controller = ProjectController()
    layer = controller.import_image(_solid_png(tmp_path, (40, 20)))

    def out_of_memory(*args, **kwargs):
        raise MemoryError()

    monkeypatch.setattr(controller_module, "apply_adjustments", out_of_memory)
    with pytest.raises(ProjectError, match="memória"):
        controller.render_layer(layer.id)


# --- interface ----------------------------------------------------------------------

def test_window_shows_refusal_and_puts_the_slider_back(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(controller_module, "MAX_OUTPUT_PIXELS", 1000)
    services = FakeServices()
    window = MainWindow(ProjectController(), services)
    window.show()
    window._controller.import_image(_solid_png(tmp_path, (40, 20)))
    window._refresh(stage_changed=True)

    window._panel.slider("scale").setValue(150)  # 60×30 = 1800 > 1000: deve ser recusado
    qapp.processEvents()

    assert services.errors and services.errors[-1][0] == "Ajuste recusado"
    assert "milhões de pixels" in services.errors[-1][1]
    layer = window._controller.project.layers[0]
    assert layer.adjustments.scale_percent == 100.0
    assert window._panel.slider("scale").value() == 100  # o painel volta ao valor real
