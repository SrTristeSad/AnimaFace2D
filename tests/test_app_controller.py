import pytest

from animaface2d.app.controller import NoProjectPathError, ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.io.project_file import ProjectFileError


def test_new_controller_is_clean_and_untitled():
    controller = ProjectController()
    assert controller.is_dirty is False
    assert controller.display_name == "Sem título"
    assert controller.path is None


def test_rename_makes_project_dirty():
    controller = ProjectController()
    controller.rename("Novo nome")
    assert controller.is_dirty is True


def test_save_as_clears_dirty_and_sets_path(tmp_path):
    controller = ProjectController()
    controller.rename("Projeto A")
    target = tmp_path / "a.af2d"
    controller.save_as(target)
    assert controller.is_dirty is False
    assert controller.path == target
    assert target.exists()


def test_save_without_path_raises(tmp_path):
    controller = ProjectController()
    with pytest.raises(NoProjectPathError):
        controller.save()


def test_open_loads_project_and_clears_dirty(tmp_path):
    source = ProjectController()
    source.rename("Carregado")
    target = tmp_path / "c.af2d"
    source.save_as(target)

    controller = ProjectController()
    controller.rename("Outro")
    controller.open(target)
    assert controller.display_name == "Carregado"
    assert controller.is_dirty is False


def test_failed_open_keeps_current_state(tmp_path):
    controller = ProjectController()
    controller.rename("Atual")
    bad = tmp_path / "ruim.af2d"
    bad.write_text("não é zip", encoding="utf-8")
    with pytest.raises(ProjectFileError):
        controller.open(bad)
    assert controller.display_name == "Atual"
    assert controller.is_dirty is True


def test_save_after_open_writes_to_same_path(tmp_path):
    first = ProjectController()
    target = tmp_path / "x.af2d"
    first.save_as(target)
    controller = ProjectController()
    controller.open(target)
    controller.rename("Editado")
    controller.save()
    reopened = ProjectController()
    reopened.open(target)
    assert reopened.display_name == "Editado"


def test_rename_rejects_blank_and_keeps_state():
    controller = ProjectController()
    with pytest.raises(ProjectError):
        controller.rename("   ")
    assert controller.is_dirty is False
