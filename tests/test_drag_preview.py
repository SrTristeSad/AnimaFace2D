"""Atualização do palco durante o arraste: agendamento, valor final e erros de imagem."""

import pytest
from PIL import Image
from PySide6.QtTest import QTest

from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.ui.main_window import PREVIEW_INTERVAL_MS, MainWindow
from animaface2d.core.image_adjustments import ImageAdjustments
from support import FakeServices


def _window(qapp, tmp_path, size=(40, 20)):
    image = tmp_path / "arraste.png"
    Image.new("RGBA", size, (200, 120, 60, 255)).save(image)
    controller = ProjectController()
    controller.import_image(image)
    window = MainWindow(controller, FakeServices())
    window.show()
    window._refresh(stage_changed=True)
    qapp.processEvents()
    counter = {"count": 0}
    original = controller.render_preview

    def counting(*args, **kwargs):
        counter["count"] += 1
        return original(*args, **kwargs)

    controller.render_preview = counting
    return window, counter


def test_a_burst_of_changes_renders_nothing_until_the_interval_passes(qapp, tmp_path):
    window, counter = _window(qapp, tmp_path)
    slider = window._panel.slider("brightness")
    for value in range(10, 60):
        slider.setValue(value)
    assert counter["count"] == 0
    QTest.qWait(PREVIEW_INTERVAL_MS + 30)
    assert counter["count"] == 1  # uma renderização para a rajada inteira


def test_the_stage_shows_the_last_value_of_the_burst(qapp, tmp_path):
    window, _ = _window(qapp, tmp_path)
    slider = window._panel.slider("brightness")
    for value in (-100, -20, 40):
        slider.setValue(value)
    QTest.qWait(PREVIEW_INTERVAL_MS + 30)
    assert window._controller.project.layers[0].adjustments.brightness == 40
    assert window._stage._image.pixelColor(0, 0).red() > 200  # clareado, não o primeiro valor


def test_releasing_the_control_shows_the_final_value_at_once(qapp, tmp_path):
    window, counter = _window(qapp, tmp_path)
    window._panel.slider("brightness").setValue(-100)
    assert counter["count"] == 0
    window._panel.gesture_finished.emit()
    assert counter["count"] == 1
    assert window._stage._image.pixelColor(0, 0).red() < 5


def test_release_without_changes_renders_nothing(qapp, tmp_path):
    window, counter = _window(qapp, tmp_path)
    window._panel.gesture_finished.emit()
    assert counter["count"] == 0


def test_undo_during_a_pending_preview_does_not_render_twice(qapp, tmp_path):
    window, counter = _window(qapp, tmp_path)
    window._panel.slider("brightness").setValue(30)
    QTest.qWait(PREVIEW_INTERVAL_MS + 30)
    window._panel.gesture_finished.emit()
    before = counter["count"]
    window._panel.slider("brightness").setValue(60)
    window.undo_edit()  # desfaz antes de o intervalo passar
    QTest.qWait(PREVIEW_INTERVAL_MS + 30)
    assert counter["count"] == before + 1  # só a renderização do desfazer, sem uma extra depois


def test_pillow_decode_failure_becomes_a_project_error(tmp_path):
    image = tmp_path / "ok.png"
    Image.new("RGBA", (40, 20)).save(image)
    controller = ProjectController()
    layer = controller.import_image(image)
    data = controller._asset_data[layer.asset_id]
    controller._asset_data[layer.asset_id] = data[:40]  # PNG truncado depois da validação
    controller._decoded.clear()
    with pytest.raises(ProjectError, match="Não foi possível processar"):
        controller.render_preview(layer.id)
    assert layer.asset_id not in controller._decoded  # falha não entra no cache


def test_project_errors_pass_through_the_pillow_mapping(tmp_path):
    """Um erro de projeto dentro da renderização não é reembrulhado como erro de imagem."""
    from dataclasses import replace

    from animaface2d.core.image_adjustments import Crop, ImageAdjustments

    image = tmp_path / "ok.png"
    Image.new("RGBA", (40, 20)).save(image)
    controller = ProjectController()
    layer = controller.import_image(image)
    bad = replace(layer, adjustments=ImageAdjustments(crop=Crop(x=0, y=0, width=999, height=1)))
    controller._project.layers[0] = bad  # estado inválido, como um arquivo corrompido que passasse pela validação
    with pytest.raises(ProjectError) as info:
        controller.render_layer(bad.id)
    assert "passa da borda" in str(info.value)


# --- rascunho durante o arraste e prévia final ---------------------------------------

from animaface2d.core.image_asset import PREVIEW_MAX_SIDE  # noqa: E402
from animaface2d.ui.main_window import PREVIEW_DRAFT_MAX_SIDE, PREVIEW_SETTLE_MS  # noqa: E402


def _large_window(qapp, tmp_path):
    image = tmp_path / "grande.png"
    Image.new("RGBA", (3000, 2000), (200, 120, 60, 255)).save(image)
    controller = ProjectController()
    controller.import_image(image)
    window = MainWindow(controller, FakeServices())
    window.show()
    window._refresh(stage_changed=True)
    qapp.processEvents()
    renders = []
    original = controller.render_preview

    def recording(layer_id, max_side=PREVIEW_MAX_SIDE):
        result = original(layer_id, max_side=max_side)
        renders.append((max_side, max(result.size)))
        return result

    controller.render_preview = recording
    return window, renders


def test_draft_during_the_drag_is_smaller_than_the_final_preview(qapp, tmp_path):
    window, renders = _large_window(qapp, tmp_path)
    window._panel.slider("brightness").setValue(20)
    QTest.qWait(PREVIEW_INTERVAL_MS + 30)
    assert renders and renders[-1] == (PREVIEW_DRAFT_MAX_SIDE, PREVIEW_DRAFT_MAX_SIDE)


def test_final_preview_comes_when_the_change_settles(qapp, tmp_path):
    window, renders = _large_window(qapp, tmp_path)
    window._panel.slider("brightness").setValue(20)
    QTest.qWait(PREVIEW_SETTLE_MS + 60)
    assert renders[-1] == (PREVIEW_MAX_SIDE, PREVIEW_MAX_SIDE)


def test_a_discrete_change_without_a_slider_still_ends_in_the_final_preview(qapp, tmp_path):
    """Espelho e restaurar não passam por sliderReleased: a prévia final precisa vir pelo intervalo de acomodação."""
    window, renders = _large_window(qapp, tmp_path)
    window._on_adjustments_changed(ImageAdjustments(flip_horizontal=True))
    QTest.qWait(PREVIEW_SETTLE_MS + 60)
    assert renders[-1][0] == PREVIEW_MAX_SIDE


def test_release_shows_the_final_size_immediately(qapp, tmp_path):
    window, renders = _large_window(qapp, tmp_path)
    window._panel.slider("brightness").setValue(20)
    window._panel.gesture_finished.emit()
    assert renders[-1] == (PREVIEW_MAX_SIDE, PREVIEW_MAX_SIDE)
    assert window._stage._image.width() == PREVIEW_MAX_SIDE


def test_no_extra_render_after_the_final_preview(qapp, tmp_path):
    window, renders = _large_window(qapp, tmp_path)
    window._panel.slider("brightness").setValue(20)
    window._panel.gesture_finished.emit()
    count = len(renders)
    QTest.qWait(PREVIEW_SETTLE_MS + 60)
    assert len(renders) == count
