import pytest

from animaface2d.core.errors import ProjectDataError
from animaface2d.core.project import MAX_NAME_LENGTH, Project


def test_new_project_has_default_name_and_empty_characters():
    project = Project()
    assert project.name == "Sem título"
    assert project.characters == []


def test_round_trip_preserves_content():
    original = Project(name="Teste ção", characters=[{"id": "c1"}])
    restored = Project.from_dict(original.to_dict())
    assert restored.content() == original.content()
    assert restored.created_at == original.created_at


def test_rename_strips_spaces():
    project = Project()
    project.rename("  Meu projeto  ")
    assert project.name == "Meu projeto"


@pytest.mark.parametrize("bad", ["", "   "])
def test_rename_rejects_blank_name(bad):
    with pytest.raises(ProjectDataError):
        Project().rename(bad)


def test_rename_rejects_too_long_name():
    with pytest.raises(ProjectDataError):
        Project().rename("x" * (MAX_NAME_LENGTH + 1))


def test_from_dict_rejects_non_object():
    with pytest.raises(ProjectDataError):
        Project.from_dict(["não", "é", "objeto"])


def test_from_dict_reports_missing_fields():
    with pytest.raises(ProjectDataError, match="name"):
        Project.from_dict({"created_at": "2026-01-01T00:00:00", "modified_at": "2026-01-01T00:00:00", "characters": []})


def test_from_dict_rejects_bad_timestamp():
    data = Project().to_dict()
    data["created_at"] = "ontem"
    with pytest.raises(ProjectDataError, match="ISO 8601"):
        Project.from_dict(data)


def test_from_dict_rejects_non_list_characters():
    data = Project().to_dict()
    data["characters"] = {}
    with pytest.raises(ProjectDataError, match="lista"):
        Project.from_dict(data)


def test_content_ignores_timestamps():
    project = Project()
    before = project.content()
    project.touch()
    project.modified_at = "2030-01-01T00:00:00+00:00"
    assert project.content() == before
