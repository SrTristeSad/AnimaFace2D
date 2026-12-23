from animaface2d.app.controller import ProjectController
from animaface2d.ui.main_window import MainWindow
from support import FakeServices


def _window(qapp, services):
    window = MainWindow(ProjectController(), services)
    window.show()
    return window


def test_title_shows_untitled_project(qapp):
    window = _window(qapp, FakeServices())
    assert window.windowTitle() == "AnimaFace2D — Sem título"


def test_shortcuts_are_bound(qapp):
    window = _window(qapp, FakeServices())
    assert window.act_new.shortcut().toString() == "Ctrl+N"
    assert window.act_open.shortcut().toString() == "Ctrl+O"
    assert window.act_save.shortcut().toString() == "Ctrl+S"
    assert window.act_save_as.shortcut().toString() == "Ctrl+Shift+S"


def test_rename_marks_title_dirty(qapp):
    window = _window(qapp, FakeServices(text="Meu filme"))
    window.rename_project()
    assert window.windowTitle() == "AnimaFace2D — Meu filme *"


def test_rename_cancel_changes_nothing(qapp):
    window = _window(qapp, FakeServices(text=None))
    window.rename_project()
    assert window.windowTitle() == "AnimaFace2D — Sem título"


def test_new_project_is_cancelled_when_user_cancels(qapp):
    services = FakeServices(save_choice="cancel")
    window = _window(qapp, services)
    window._controller.rename("Não quero perder")
    window.new_project()
    assert window._controller.display_name == "Não quero perder"


def test_new_project_discards_when_user_discards(qapp):
    services = FakeServices(save_choice="discard")
    window = _window(qapp, services)
    window._controller.rename("Descartável")
    window.new_project()
    assert window._controller.display_name == "Sem título"
    assert window._controller.is_dirty is False


def test_save_as_appends_extension(qapp, tmp_path):
    services = FakeServices(save_path=str(tmp_path / "sem_extensao"))
    window = _window(qapp, services)
    assert window.save_project_as() is True
    assert (tmp_path / "sem_extensao.af2d").exists()
    assert window.windowTitle() == "AnimaFace2D — Sem título"


def test_open_reports_error_and_keeps_state(qapp, tmp_path):
    bad = tmp_path / "ruim.af2d"
    bad.write_text("não é zip", encoding="utf-8")
    services = FakeServices(open_path=str(bad))
    window = _window(qapp, services)
    window.open_project()
    assert services.errors and "Não foi possível abrir" in services.errors[0][0]
    assert window._controller.display_name == "Sem título"


def test_save_then_reopen_restores_name(qapp, tmp_path):
    target = tmp_path / "round.af2d"
    writer = _window(qapp, FakeServices(save_path=str(target), text="Persistido"))
    writer.rename_project()
    assert writer.save_project_as() is True

    reader = _window(qapp, FakeServices(open_path=str(target), save_choice="discard"))
    reader.open_project()
    assert reader.windowTitle() == "AnimaFace2D — Persistido"


def test_close_is_blocked_when_user_cancels(qapp):
    window = _window(qapp, FakeServices(save_choice="cancel"))
    window._controller.rename("Pendente")
    assert window.close() is False


def test_close_allowed_when_clean(qapp):
    window = _window(qapp, FakeServices())
    assert window.close() is True
