"""Leitura e gravação defensivas: arquivos hostis, corrompidos ou acima dos limites."""

import io
import json
import uuid
import zipfile

import pytest
from PIL import Image

import animaface2d.io.project_file as project_file
from animaface2d.app.controller import ProjectController
from animaface2d.core import image_asset
from animaface2d.core.image_adjustments import ImageAdjustments
from animaface2d.core.image_asset import ImageAsset, ImageLayer
from animaface2d.core.project import Project
from animaface2d.io.project_file import (
    PROJECT_NAME,
    ProjectFileError,
    load_project_bundle,
    save_project,
)


def _png(size=(40, 20), colour=(10, 200, 30, 255)):
    buffer = io.BytesIO()
    Image.new("RGBA", size, colour).save(buffer, format="PNG")
    return buffer.getvalue()


def _valid_project(tmp_path, name="ok.af2d"):
    """Projeto válido com uma imagem e uma camada, gravado pela própria função de salvar."""
    asset = ImageAsset(id=uuid.uuid4().hex, original_name="rosto.png", format="PNG", width=40, height=20)
    layer = ImageLayer(id=uuid.uuid4().hex, name="Rosto", asset_id=asset.id)
    project = Project(name="Válido")
    project.add_asset(asset)
    project.add_layer(layer)
    target = tmp_path / name
    save_project(project, target, {asset.id: _png()})
    return target, asset, layer


def _rewrite(source, target, *, skip=(), extra=None, replace=None):
    """Copia um projeto ZIP trocando, removendo ou acrescentando entradas."""
    replace = replace or {}
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(target, "w") as dst:
        for info in src.infolist():
            if info.filename in skip:
                continue
            data = replace.get(info.filename, src.read(info.filename))
            dst.writestr(info.filename, data)
        for name, data in (extra or {}).items():
            dst.writestr(name, data)
    return target


def _current_project_state(controller):
    return (controller.project.name, [l.id for l in controller.project.layers], controller.is_dirty)


# --- nomes e entradas -------------------------------------------------------------

@pytest.mark.parametrize("bad_name", [
    "../evil.json",
    "/absoluto.json",
    "assets\\imagem.png",
    "assets/../imagem.png",
    "assets/",
    "pasta/",
    "C:/windows.ini",
    "assets//dupla.png",
    "extra.txt",
])
def test_unsafe_or_unknown_entry_names_are_rejected(tmp_path, bad_name):
    source, _, _ = _valid_project(tmp_path)
    target = _rewrite(source, tmp_path / "hostil.af2d", extra={bad_name: b"x"})
    with pytest.raises(ProjectFileError):
        load_project_bundle(target)


@pytest.mark.filterwarnings("ignore:Duplicate name")
def test_duplicate_entries_are_rejected(tmp_path):
    source, _, _ = _valid_project(tmp_path)
    target = tmp_path / "duplicado.af2d"
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(target, "w") as dst:
        for info in src.infolist():
            dst.writestr(info.filename, src.read(info.filename))
        dst.writestr(PROJECT_NAME, src.read(PROJECT_NAME))  # segunda entrada com o mesmo nome
    with pytest.raises(ProjectFileError, match="repetida"):
        load_project_bundle(target)


def test_too_many_entries_are_rejected(tmp_path, monkeypatch):
    source, _, _ = _valid_project(tmp_path)  # 3 entradas: manifesto, projeto e uma imagem
    assert len(zipfile.ZipFile(source).infolist()) == 3
    monkeypatch.setattr(project_file, "MAX_ARCHIVE_ENTRIES", 2)
    with pytest.raises(ProjectFileError, match="entradas demais"):
        load_project_bundle(source)


def test_encrypted_flag_is_rejected_before_reading(tmp_path):
    source, _, _ = _valid_project(tmp_path)
    data = bytearray(source.read_bytes())
    marker = b"PK\x01\x02"  # cabeçalho do diretório central
    offset = data.find(marker)
    while offset != -1:
        data[offset + 8] |= 0x01  # bit de criptografia
        offset = data.find(marker, offset + 4)
    target = tmp_path / "protegido.af2d"
    target.write_bytes(bytes(data))
    with pytest.raises(ProjectFileError, match="senha"):
        load_project_bundle(target)


def test_missing_required_entry_is_reported(tmp_path):
    source, _, _ = _valid_project(tmp_path)
    target = _rewrite(source, tmp_path / "sem_projeto.af2d", skip=(PROJECT_NAME,))
    with pytest.raises(ProjectFileError, match="falta"):
        load_project_bundle(target)


def test_image_entry_not_declared_by_project_is_rejected(tmp_path):
    source, _, _ = _valid_project(tmp_path)
    fake = f"assets/{'f' * 32}.png"
    target = _rewrite(source, tmp_path / "extra_imagem.af2d", extra={fake: _png()})
    with pytest.raises(ProjectFileError, match="não declara"):
        load_project_bundle(target)


# --- limites de tamanho ------------------------------------------------------------

def test_oversized_json_is_rejected(tmp_path, monkeypatch):
    source, _, _ = _valid_project(tmp_path)
    monkeypatch.setattr(project_file, "MAX_JSON_BYTES", 64)
    with pytest.raises(ProjectFileError, match="limite"):
        load_project_bundle(source)


def test_total_asset_limit_is_enforced_on_load(tmp_path, monkeypatch):
    source, _, _ = _valid_project(tmp_path)
    monkeypatch.setattr(project_file, "MAX_TOTAL_ASSET_BYTES", 100)
    with pytest.raises(ProjectFileError, match="limite"):
        load_project_bundle(source)


def test_total_asset_limit_is_enforced_on_save(tmp_path, monkeypatch):
    asset = ImageAsset(id=uuid.uuid4().hex, original_name="a.png", format="PNG", width=40, height=20)
    project = Project()
    project.add_asset(asset)
    monkeypatch.setattr(project_file, "MAX_TOTAL_ASSET_BYTES", 10)
    target = tmp_path / "grande.af2d"
    with pytest.raises(ProjectFileError):
        save_project(project, target, {asset.id: _png()})
    assert not target.exists()


def test_oversized_asset_is_refused_on_save(tmp_path, monkeypatch):
    asset = ImageAsset(id=uuid.uuid4().hex, original_name="a.png", format="PNG", width=40, height=20)
    project = Project()
    project.add_asset(asset)
    monkeypatch.setattr(image_asset, "MAX_ASSET_BYTES", 10)
    target = tmp_path / "grande.af2d"
    with pytest.raises(ProjectFileError, match="grande demais"):
        save_project(project, target, {asset.id: _png()})
    assert list(tmp_path.iterdir()) == []


# --- corrupção ----------------------------------------------------------------------

def test_corrupt_compressed_data_is_reported(tmp_path):
    source, _, _ = _valid_project(tmp_path)
    data = bytearray(source.read_bytes())
    with zipfile.ZipFile(source) as archive:
        info = archive.getinfo(PROJECT_NAME)
    header = info.header_offset
    name_len = int.from_bytes(data[header + 26:header + 28], "little")
    extra_len = int.from_bytes(data[header + 28:header + 30], "little")
    start = header + 30 + name_len + extra_len
    for i in range(start, start + 24):
        data[i] = 0xFF
    target = tmp_path / "corrompido.af2d"
    target.write_bytes(bytes(data))
    with pytest.raises(ProjectFileError):
        load_project_bundle(target)


def test_image_bytes_that_are_not_an_image_are_refused_on_open(tmp_path):
    source, asset, _ = _valid_project(tmp_path)
    target = _rewrite(source, tmp_path / "lixo.af2d", replace={asset.archive_path: b"isto nao e imagem"})
    controller = ProjectController()
    with pytest.raises(ProjectFileError, match="inválida"):
        controller.open(target)


def test_declared_dimensions_must_match_the_image(tmp_path):
    source, asset, _ = _valid_project(tmp_path)
    manifest_project = json.loads(zipfile.ZipFile(source).read(PROJECT_NAME))
    manifest_project["assets"][0]["width"] = 999
    target = _rewrite(source, tmp_path / "dimensoes.af2d", replace={PROJECT_NAME: json.dumps(manifest_project)})
    with pytest.raises(ProjectFileError, match="dimensões declaradas"):
        ProjectController().open(target)


def test_crop_outside_the_image_is_refused_on_open(tmp_path):
    source, asset, layer = _valid_project(tmp_path)
    data = json.loads(zipfile.ZipFile(source).read(PROJECT_NAME))
    data["layers"][0]["adjustments"] = {"crop": {"x": 30, "y": 0, "width": 50, "height": 5}}
    target = _rewrite(source, tmp_path / "recorte.af2d", replace={PROJECT_NAME: json.dumps(data)})
    with pytest.raises(ProjectFileError, match="borda"):
        ProjectController().open(target)


# --- preservação do projeto atual --------------------------------------------------

@pytest.mark.parametrize("failure", ["corrupt", "bad_image", "bad_crop", "unsafe_name"])
def test_failed_open_keeps_the_current_project(tmp_path, failure):
    current_source, _, _ = _valid_project(tmp_path, "atual.af2d")
    controller = ProjectController()
    controller.open(current_source)
    controller.rename("Trabalho em andamento")
    controller.set_adjustments(controller.project.layers[0].id, ImageAdjustments(brightness=9))
    before = _current_project_state(controller)
    before_assets = dict(controller._asset_data)

    source, asset, _ = _valid_project(tmp_path, "novo.af2d")
    if failure == "corrupt":
        bad = tmp_path / "corrompido.af2d"
        bad.write_bytes(source.read_bytes()[: len(source.read_bytes()) // 2])
    elif failure == "bad_image":
        bad = _rewrite(source, tmp_path / "bad_image.af2d", replace={asset.archive_path: b"nao"})
    elif failure == "bad_crop":
        data = json.loads(zipfile.ZipFile(source).read(PROJECT_NAME))
        data["layers"][0]["adjustments"] = {"crop": {"x": 0, "y": 0, "width": 999, "height": 1}}
        bad = _rewrite(source, tmp_path / "bad_crop.af2d", replace={PROJECT_NAME: json.dumps(data)})
    else:
        bad = _rewrite(source, tmp_path / "unsafe.af2d", extra={"../x.json": b"x"})

    with pytest.raises(ProjectFileError):
        controller.open(bad)
    assert _current_project_state(controller) == before
    assert controller._asset_data == before_assets


# --- gravação atômica ---------------------------------------------------------------

def test_save_does_not_touch_a_preexisting_temp_name(tmp_path):
    target = tmp_path / "p.af2d"
    decoy = tmp_path / "p.af2d.tmp"
    decoy.write_text("não apague", encoding="utf-8")
    save_project(Project(), target)
    assert decoy.read_text(encoding="utf-8") == "não apague"
    assert target.exists()


def test_failed_save_leaves_only_the_original_and_no_temp(tmp_path, monkeypatch):
    target = tmp_path / "p.af2d"
    save_project(Project(name="original"), target)
    before = target.read_bytes()

    def broken_replace(src, dst):
        raise OSError("disco cheio simulado")

    monkeypatch.setattr(project_file.os, "replace", broken_replace)
    with pytest.raises(ProjectFileError):
        save_project(Project(name="novo"), target)
    assert target.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["p.af2d"]


def test_successful_save_leaves_no_temp_files(tmp_path):
    save_project(Project(), tmp_path / "p.af2d")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["p.af2d"]
