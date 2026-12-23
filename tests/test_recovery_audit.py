"""Regressões descobertas na auditoria de recuperação de 23/12."""
import pytest
from PIL import Image
from PySide6.QtTest import QTest

from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.core.image_asset import InvalidImageError
from animaface2d.core.project import Project
from animaface2d.engine.image_source import inspect_image
from animaface2d.io import project_file
from animaface2d.ui.main_window import MainWindow, PREVIEW_SETTLE_MS
from support import FakeServices


def test_missing_save_directory_is_project_error(tmp_path):
    with pytest.raises(project_file.ProjectFileError, match="salvar"):
        project_file.save_project(Project(), tmp_path / "missing" / "file.af2d")


def test_must_not_save_unreadable_json(tmp_path, monkeypatch):
    monkeypatch.setattr(project_file, "MAX_JSON_BYTES", 10)
    with pytest.raises(project_file.ProjectFileError):
        project_file.save_project(Project(), tmp_path / "file.af2d")
    assert not list(tmp_path.iterdir())


def test_must_not_save_too_many_entries(tmp_path, monkeypatch):
    monkeypatch.setattr(project_file, "MAX_ARCHIVE_ENTRIES", 1)
    with pytest.raises(project_file.ProjectFileError):
        project_file.save_project(Project(), tmp_path / "file.af2d")


def test_oversized_image_header_is_mapped(monkeypatch):
    def reject(*args, **kwargs):
        raise Image.DecompressionBombError("header")
    monkeypatch.setattr(Image, "open", reject)
    with pytest.raises(InvalidImageError):
        inspect_image(b"image", "image.png", "a" * 32)


def test_import_respects_aggregate_limit(tmp_path, monkeypatch):
    source = tmp_path / "source.png"
    Image.new("RGBA", (20, 20)).save(source)
    c = ProjectController()
    c.import_image(source)
    monkeypatch.setattr(project_file, "MAX_TOTAL_ASSET_BYTES", source.stat().st_size)
    with pytest.raises(InvalidImageError):
        c.import_image(source)
    assert len(c.project.assets) == 1


def test_import_respects_entry_limit(tmp_path, monkeypatch):
    source = tmp_path / "source.png"
    Image.new("RGBA", (20, 20)).save(source)
    monkeypatch.setattr(project_file, "MAX_ARCHIVE_ENTRIES", 2)
    c = ProjectController()
    with pytest.raises(InvalidImageError):
        c.import_image(source)
    assert not c.project.assets


def test_failed_save_keeps_timestamp(tmp_path):
    c = ProjectController()
    c.project.modified_at = "2020-01-01T00:00:00+00:00"
    with pytest.raises(ProjectError):
        c.save_as(tmp_path / "missing" / "file.af2d")
    assert c.project.modified_at == "2020-01-01T00:00:00+00:00"
    assert c.path is None


def test_pending_preview_does_not_overwrite_crop_source(qapp, tmp_path):
    path = tmp_path / "large.png"
    Image.new("RGBA", (3000, 2000), "red").save(path)
    c = ProjectController()
    c.import_image(path)
    window = MainWindow(c, FakeServices())
    window._panel.slider("brightness").setValue(30)
    window.begin_crop()
    QTest.qWait(PREVIEW_SETTLE_MS + 70)
    assert window._stage.crop_mode
    assert window._stage._image.width() == 3000
    assert window._stage._image.pixelColor(0, 0).red() == 255
