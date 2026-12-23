import json
import zipfile

import pytest

from animaface2d.core.project import Project
from animaface2d.io import project_file
from animaface2d.io.project_file import (
    FORMAT_VERSION,
    MANIFEST_NAME,
    PROJECT_NAME,
    ProjectFileError,
    load_project,
    save_project,
)


def _write_zip(path, entries):
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in entries.items():
            archive.writestr(name, content)


def _manifest(**overrides):
    base = {"format": "af2d", "format_version": FORMAT_VERSION, "app": "AnimaFace2D", "app_version": "0.1.0"}
    base.update(overrides)
    return json.dumps(base)


def test_save_and_load_round_trip(tmp_path):
    target = tmp_path / "projeto.af2d"
    original = Project(name="Anímação ção", characters=[])
    save_project(original, target)
    loaded = load_project(target)
    assert loaded.content() == original.content()


def test_saved_file_contains_manifest_and_project(tmp_path):
    target = tmp_path / "projeto.af2d"
    save_project(Project(name="X"), target)
    with zipfile.ZipFile(target) as archive:
        assert set(archive.namelist()) == {MANIFEST_NAME, PROJECT_NAME}
        manifest = json.loads(archive.read(MANIFEST_NAME))
    assert manifest["format"] == "af2d"
    assert manifest["format_version"] == 2  # sem configuração facial, preserva compatibilidade v2


def test_save_leaves_no_temporary_file(tmp_path):
    target = tmp_path / "projeto.af2d"
    save_project(Project(), target)
    assert [p.name for p in tmp_path.iterdir()] == ["projeto.af2d"]


def test_save_overwrites_existing_file(tmp_path):
    target = tmp_path / "projeto.af2d"
    save_project(Project(name="Primeiro"), target)
    save_project(Project(name="Segundo"), target)
    assert load_project(target).name == "Segundo"


def test_failed_save_keeps_previous_file_intact(tmp_path, monkeypatch):
    target = tmp_path / "projeto.af2d"
    save_project(Project(name="Original"), target)
    before = target.read_bytes()

    def broken_replace(src, dst):
        raise OSError("disco cheio (simulado)")

    monkeypatch.setattr(project_file.os, "replace", broken_replace)
    with pytest.raises(ProjectFileError, match="disco cheio"):
        save_project(Project(name="Novo"), target)

    assert target.read_bytes() == before
    assert load_project(target).name == "Original"
    assert not (tmp_path / "projeto.af2d.tmp").exists()


def test_missing_file_raises_clear_error(tmp_path):
    with pytest.raises(ProjectFileError, match="não encontrado"):
        load_project(tmp_path / "nao_existe.af2d")


def test_non_zip_file_is_rejected(tmp_path):
    target = tmp_path / "falso.af2d"
    target.write_text("isto não é um zip", encoding="utf-8")
    with pytest.raises(ProjectFileError, match="não é um projeto"):
        load_project(target)


def test_missing_manifest_is_rejected(tmp_path):
    target = tmp_path / "incompleto.af2d"
    _write_zip(target, {PROJECT_NAME: json.dumps(Project().to_dict())})
    with pytest.raises(ProjectFileError, match="manifest.json"):
        load_project(target)


def test_wrong_format_name_is_rejected(tmp_path):
    target = tmp_path / "outro.af2d"
    _write_zip(target, {MANIFEST_NAME: _manifest(format="outro"), PROJECT_NAME: json.dumps(Project().to_dict())})
    with pytest.raises(ProjectFileError, match="não é um projeto"):
        load_project(target)


def test_newer_format_version_is_rejected_with_message(tmp_path):
    target = tmp_path / "futuro.af2d"
    _write_zip(target, {MANIFEST_NAME: _manifest(format_version=FORMAT_VERSION + 1), PROJECT_NAME: json.dumps(Project().to_dict())})
    with pytest.raises(ProjectFileError, match="mais nova"):
        load_project(target)


def test_invalid_json_is_rejected(tmp_path):
    target = tmp_path / "quebrado.af2d"
    _write_zip(target, {MANIFEST_NAME: _manifest(), PROJECT_NAME: "{ isto não fecha"})
    with pytest.raises(ProjectFileError, match="não é um JSON válido"):
        load_project(target)


def test_invalid_project_data_is_rejected(tmp_path):
    target = tmp_path / "dados.af2d"
    _write_zip(target, {MANIFEST_NAME: _manifest(), PROJECT_NAME: json.dumps({"name": "x"})})
    with pytest.raises(ProjectFileError, match="Dados do projeto inválidos"):
        load_project(target)


def test_truncated_zip_is_reported_as_corrupt(tmp_path):
    good = tmp_path / "bom.af2d"
    save_project(Project(name="Projeto longo " * 50), good)
    broken = tmp_path / "cortado.af2d"
    broken.write_bytes(good.read_bytes()[: len(good.read_bytes()) // 2])
    with pytest.raises(ProjectFileError):
        load_project(broken)
