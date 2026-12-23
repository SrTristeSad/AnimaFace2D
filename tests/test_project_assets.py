"""Formato v2 (imagens dentro do arquivo), compatibilidade com v1 e controlador de importação."""

import io
import json
import uuid
import zipfile

import pytest
from PIL import Image

from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectDataError, ProjectError
from animaface2d.core.image_adjustments import ImageAdjustments
from animaface2d.core.image_asset import ImageAsset, ImageLayer
from animaface2d.core.project import Project
from animaface2d.io.project_file import (
    FORMAT_VERSION,
    MANIFEST_NAME,
    PROJECT_NAME,
    ProjectFileError,
    load_project,
    load_project_bundle,
    save_project,
)


def _png_bytes(size=(30, 20), colour=(10, 200, 30, 255)):
    buffer = io.BytesIO()
    Image.new("RGBA", size, colour).save(buffer, format="PNG")
    return buffer.getvalue()


def _png_file(tmp_path, name="rosto.png", size=(30, 20)):
    path = tmp_path / name
    path.write_bytes(_png_bytes(size))
    return path


def _asset(name="rosto.png", width=30, height=20, fmt="PNG"):
    return ImageAsset(id=uuid.uuid4().hex, original_name=name, format=fmt, width=width, height=height)


# --- Formato v2 -----------------------------------------------------------------

def test_supported_format_version_is_5():
    assert FORMAT_VERSION == 5


def test_round_trip_keeps_image_bytes_and_layers(tmp_path):
    asset = _asset()
    layer = ImageLayer(id=uuid.uuid4().hex, name="Rosto", asset_id=asset.id,
                       adjustments=ImageAdjustments(rotation_degrees=12.0, brightness=10))
    project = Project(name="Teste")
    project.add_asset(asset)
    project.add_layer(layer)
    data = {asset.id: _png_bytes()}
    target = tmp_path / "p.af2d"

    save_project(project, target, data)
    bundle = load_project_bundle(target)

    assert bundle.project.name == "Teste"
    assert bundle.project.assets == [asset]
    assert bundle.project.layers == [layer]
    assert bundle.asset_data == data


def test_image_is_stored_under_assets_folder(tmp_path):
    asset = _asset()
    project = Project()
    project.add_asset(asset)
    target = tmp_path / "p.af2d"
    save_project(project, target, {asset.id: _png_bytes()})
    with zipfile.ZipFile(target) as archive:
        assert asset.archive_path in archive.namelist()
        assert json.loads(archive.read(MANIFEST_NAME))["format_version"] == 2


def test_save_refuses_when_image_bytes_are_missing(tmp_path):
    project = Project()
    project.add_asset(_asset())
    target = tmp_path / "p.af2d"
    with pytest.raises(ProjectFileError, match="Nada foi salvo"):
        save_project(project, target, {})
    assert not target.exists()


def test_failed_save_leaves_no_partial_file(tmp_path):
    project = Project()
    project.add_asset(_asset())
    target = tmp_path / "p.af2d"
    with pytest.raises(ProjectFileError):
        save_project(project, target)
    assert list(tmp_path.iterdir()) == []


def test_missing_image_entry_in_archive_is_reported(tmp_path):
    asset = _asset()
    project = Project()
    project.add_asset(asset)
    target = tmp_path / "quebrado.af2d"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(MANIFEST_NAME, json.dumps({"format": "af2d", "format_version": 2}))
        archive.writestr(PROJECT_NAME, json.dumps(project.to_dict()))
    with pytest.raises(ProjectFileError, match="falta a imagem"):
        load_project_bundle(target)


def test_layer_pointing_to_unknown_image_is_rejected():
    data = Project().to_dict()
    data["layers"] = [{
        "id": uuid.uuid4().hex, "name": "x", "asset_id": uuid.uuid4().hex,
        "adjustments": ImageAdjustments().to_dict(),
    }]
    with pytest.raises(ProjectDataError, match="não existe"):
        Project.from_dict(data)


def test_duplicate_asset_ids_are_rejected():
    asset = _asset()
    data = Project().to_dict()
    data["assets"] = [asset.to_dict(), asset.to_dict()]
    with pytest.raises(ProjectDataError, match="repetida"):
        Project.from_dict(data)


def test_invalid_asset_id_is_rejected():
    data = Project().to_dict()
    data["assets"] = [{"id": "../../etc", "original_name": "x.png", "format": "PNG", "width": 1, "height": 1}]
    with pytest.raises(ProjectDataError):
        Project.from_dict(data)


def test_unsupported_format_in_project_is_rejected():
    data = Project().to_dict()
    data["assets"] = [{"id": uuid.uuid4().hex, "original_name": "x.gif", "format": "GIF", "width": 1, "height": 1}]
    with pytest.raises(ProjectDataError):
        Project.from_dict(data)


# --- Compatibilidade com v1 -----------------------------------------------------

def _write_v1(path):
    data = {
        "name": "Antigo",
        "created_at": "2026-01-01T10:00:00+00:00",
        "modified_at": "2026-01-02T10:00:00+00:00",
        "characters": [],
    }
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(MANIFEST_NAME, json.dumps({"format": "af2d", "format_version": 1}))
        archive.writestr(PROJECT_NAME, json.dumps(data))


def test_version_1_file_still_opens(tmp_path):
    target = tmp_path / "v1.af2d"
    _write_v1(target)
    bundle = load_project_bundle(target)
    assert bundle.project.name == "Antigo"
    assert bundle.project.assets == []
    assert bundle.project.layers == []
    assert bundle.asset_data == {}


def test_version_1_file_is_upgraded_on_next_save(tmp_path):
    target = tmp_path / "v1.af2d"
    _write_v1(target)
    project = load_project(target)
    save_project(project, target)
    with zipfile.ZipFile(target) as archive:
        assert json.loads(archive.read(MANIFEST_NAME))["format_version"] == 2


def test_newer_version_is_still_rejected(tmp_path):
    target = tmp_path / "novo.af2d"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(MANIFEST_NAME, json.dumps({"format": "af2d", "format_version": FORMAT_VERSION + 1}))
        archive.writestr(PROJECT_NAME, json.dumps(Project().to_dict()))
    with pytest.raises(ProjectFileError, match="mais nova"):
        load_project_bundle(target)


# --- Controlador ----------------------------------------------------------------

def test_import_creates_layer_and_marks_dirty(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_png_file(tmp_path))
    assert layer.name == "rosto"
    assert len(controller.project.layers) == 1
    assert controller.project.assets[0].original_name == "rosto.png"
    assert controller.is_dirty


def test_render_uses_adjustments_without_changing_source(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_png_file(tmp_path, size=(30, 20)))
    controller.set_adjustments(layer.id, ImageAdjustments(crop=None, scale_percent=200.0))
    rendered = controller.render_layer(layer.id)
    assert rendered.size == (60, 40)
    assert controller.project.assets[0].width == 30


def test_set_adjustments_on_unknown_layer_fails():
    controller = ProjectController()
    with pytest.raises(ProjectError):
        controller.set_adjustments(uuid.uuid4().hex, ImageAdjustments())


def test_save_and_reopen_keeps_layers_and_pixels(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_png_file(tmp_path))
    controller.set_adjustments(layer.id, ImageAdjustments(brightness=25))
    target = tmp_path / "trabalho.af2d"
    controller.save_as(target)
    assert not controller.is_dirty

    reopened = ProjectController()
    reopened.open(target)
    assert reopened.project.layers[0].adjustments.brightness == 25
    assert reopened.render_layer(layer.id).size == (30, 20)
    assert not reopened.is_dirty


def test_changing_adjustments_after_save_marks_dirty(tmp_path):
    controller = ProjectController()
    layer = controller.import_image(_png_file(tmp_path))
    controller.save_as(tmp_path / "p.af2d")
    assert not controller.is_dirty
    controller.set_adjustments(layer.id, ImageAdjustments(opacity_percent=50))
    assert controller.is_dirty


def test_new_project_clears_image_data(tmp_path):
    controller = ProjectController()
    controller.import_image(_png_file(tmp_path))
    controller.new()
    assert controller.project.assets == []
    assert controller.project.layers == []
