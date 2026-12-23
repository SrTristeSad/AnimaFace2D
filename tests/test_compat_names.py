"""Regressão: nomes de camada de projetos anteriores precisam continuar abrindo."""

import io
import json
import zipfile

import pytest
from PIL import Image

from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.core.image_asset import LAYER_NAME_MAX, derive_layer_name
from animaface2d.io.project_file import FORMAT_VERSION, MANIFEST_NAME, PROJECT_NAME, load_project_bundle


def _png_bytes(size=(40, 20)):
    buffer = io.BytesIO()
    Image.new("RGBA", size, (10, 200, 30, 255)).save(buffer, format="PNG")
    return buffer.getvalue()


def _write_project(path, layer_name, *, version=FORMAT_VERSION):
    asset_id = "a" * 32
    layer_id = "b" * 32
    data = {
        "name": "Antigo",
        "created_at": "2026-01-01T10:00:00+00:00",
        "modified_at": "2026-01-02T10:00:00+00:00",
        "characters": [],
        "assets": [{"id": asset_id, "original_name": "rosto.png", "format": "PNG", "width": 40, "height": 20}],
        "layers": [{"id": layer_id, "name": layer_name, "asset_id": asset_id, "adjustments": {}}],
    }
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(MANIFEST_NAME, json.dumps({"format": "af2d", "format_version": version}))
        archive.writestr(PROJECT_NAME, json.dumps(data))
        archive.writestr(f"assets/{asset_id}.png", _png_bytes())
    return asset_id, layer_id


def test_v2_project_with_long_layer_name_still_opens(tmp_path):
    long_name = "n" * 230
    target = tmp_path / "antigo.af2d"
    _, layer_id = _write_project(target, long_name)
    controller = ProjectController()
    controller.open(target)
    assert controller.project.layers[0].name == long_name  # sem truncamento
    assert controller.render_layer(layer_id).size == (40, 20)


def test_long_name_is_preserved_when_saving_again(tmp_path):
    long_name = "n" * 230
    source = tmp_path / "antigo.af2d"
    _write_project(source, long_name)
    controller = ProjectController()
    controller.open(source)
    controller.set_adjustments(controller.project.layers[0].id, _changed_adjustments())
    copy = tmp_path / "novo.af2d"
    controller.save_as(copy)
    assert load_project_bundle(copy).project.layers[0].name == long_name


def _changed_adjustments():
    from animaface2d.core.image_adjustments import ImageAdjustments
    return ImageAdjustments(brightness=5)


def test_long_name_can_be_kept_when_renaming_to_itself(tmp_path):
    long_name = "n" * 230
    target = tmp_path / "antigo.af2d"
    _, layer_id = _write_project(target, long_name)
    controller = ProjectController()
    controller.open(target)
    controller.rename_layer(layer_id, long_name)  # mesmo nome: não é operação nova
    assert controller.project.layers[0].name == long_name
    assert not controller.can_undo


def test_new_long_name_is_refused(tmp_path):
    target = tmp_path / "antigo.af2d"
    _, layer_id = _write_project(target, "curto")
    controller = ProjectController()
    controller.open(target)
    with pytest.raises(ProjectError, match="máximo"):
        controller.rename_layer(layer_id, "n" * (LAYER_NAME_MAX + 1))
    assert controller.project.layers[0].name == "curto"


def test_import_abbreviates_long_file_names_visibly(tmp_path):
    long_stem = "f" * 230
    path = tmp_path / f"{long_stem}.png"
    path.write_bytes(_png_bytes())
    controller = ProjectController()
    layer = controller.import_image(path)
    name, shortened = derive_layer_name(path.name)
    assert shortened is True
    assert layer.name == name
    assert len(layer.name) == LAYER_NAME_MAX
    assert controller.project.assets[0].original_name == path.name  # nome completo preservado


def test_short_file_names_are_not_abbreviated():
    assert derive_layer_name("rosto.png") == ("rosto", False)
    assert derive_layer_name(".png") == (".png", False)  # arquivo oculto: mesmo nome de antes
    assert derive_layer_name("   .png") == ("Imagem", False)  # nome só com espaços cai no padrão, como antes
    assert derive_layer_name("") == ("Imagem", False)
    assert derive_layer_name("a" * LAYER_NAME_MAX + ".png") == ("a" * LAYER_NAME_MAX, False)


def test_v1_project_with_long_project_name_is_still_refused_only_when_invalid(tmp_path):
    """A versão 1 já limitava o nome do projeto. Nomes dentro do limite continuam abrindo."""
    target = tmp_path / "v1.af2d"
    data = {
        "name": "P" * 150,
        "created_at": "2026-01-01T10:00:00+00:00",
        "modified_at": "2026-01-01T10:00:00+00:00",
        "characters": [],
    }
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(MANIFEST_NAME, json.dumps({"format": "af2d", "format_version": 1}))
        archive.writestr(PROJECT_NAME, json.dumps(data))
    assert load_project_bundle(target).project.name == "P" * 150
