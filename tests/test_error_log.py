"""Registro de erros em arquivo: formato, rotação, falha de gravação e gancho de exceções inesperadas."""

import sys

from animaface2d.io.error_log import FILE_NAME, ErrorLog, default_log_dir
from animaface2d.ui.launcher import install_excepthook
from animaface2d.ui.main_window import MainWindow
from animaface2d.app.controller import ProjectController
from support import FakeServices


def _raised(message="falha de teste"):
    try:
        raise ValueError(message)
    except ValueError as exc:
        return exc


def test_entry_has_time_context_type_message_and_traceback(tmp_path):
    log = ErrorLog(tmp_path / "logs")
    assert log.record("abrir projeto x.af2d", _raised()) is True
    text = log.path.read_text(encoding="utf-8")
    assert "abrir projeto x.af2d: ValueError: falha de teste" in text
    assert "Traceback" in text and "_raised" in text


def test_entries_are_appended_in_order(tmp_path):
    log = ErrorLog(tmp_path)
    log.record("primeira", _raised("um"))
    log.record("segunda", _raised("dois"))
    text = log.path.read_text(encoding="utf-8")
    assert text.index("primeira") < text.index("segunda")


def test_directory_is_created_when_missing(tmp_path):
    target = tmp_path / "nova" / "pasta"
    ErrorLog(target).record("contexto", _raised())
    assert (target / FILE_NAME).exists()


def test_file_is_rotated_when_it_grows_past_the_limit(tmp_path):
    log = ErrorLog(tmp_path, max_bytes=200)
    log.record("antigo", _raised("primeiro"))
    log.record("depois", _raised("segundo"))  # o arquivo anterior já passou de 200 bytes
    rotated = tmp_path / (FILE_NAME + ".1")
    assert "antigo" in rotated.read_text(encoding="utf-8")
    assert "antigo" not in log.path.read_text(encoding="utf-8")
    assert "depois" in log.path.read_text(encoding="utf-8")


def test_unwritable_location_falls_back_to_stderr_without_raising(tmp_path, capsys):
    blocker = tmp_path / "arquivo_no_lugar"
    blocker.write_text("não é uma pasta", encoding="utf-8")
    log = ErrorLog(blocker)
    assert log.record("contexto", _raised("sem disco")) is False
    err = capsys.readouterr().err
    assert "Não foi possível gravar o registro de erros" in err
    assert "sem disco" in err


def test_default_directory_honours_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("ANIMAFACE2D_LOG_DIR", str(tmp_path / "x"))
    assert default_log_dir() == tmp_path / "x"


def test_default_directory_is_in_the_user_folder_without_override(monkeypatch, tmp_path):
    monkeypatch.delenv("ANIMAFACE2D_LOG_DIR")
    monkeypatch.setattr("animaface2d.io.error_log.Path.home", lambda: tmp_path)
    assert default_log_dir() == tmp_path / ".animaface2d" / "logs"


def test_unhandled_exception_hook_records_and_keeps_the_previous_hook(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: calls.append(args))
    log = ErrorLog(tmp_path)
    hook = install_excepthook(log, previous=lambda *args: calls.append(args))
    exc = _raised("inesperada")
    hook(type(exc), exc, exc.__traceback__)
    assert "erro inesperado: ValueError: inesperada" in log.path.read_text(encoding="utf-8")
    assert len(calls) == 1
    monkeypatch.setattr(sys, "excepthook", sys.__excepthook__)


def test_window_failures_reach_the_error_log_and_the_user(qapp, tmp_path, monkeypatch):
    log = ErrorLog(tmp_path / "janela")
    services = FakeServices()
    window = MainWindow(ProjectController(), services, error_log=log)
    window.show()
    from PIL import Image
    image = tmp_path / "pequena.png"
    Image.new("RGBA", (40, 20)).save(image)
    window._controller.import_image(image)
    window._refresh(stage_changed=True)
    monkeypatch.setattr("animaface2d.app.controller.MAX_OUTPUT_PIXELS", 100)

    window._panel.slider("scale").setValue(150)  # recusado pelo limite
    qapp.processEvents()

    assert services.errors and services.errors[-1][0] == "Ajuste recusado"
    recorded = log.path.read_text(encoding="utf-8")
    assert "ajustar camada: ProjectError" in recorded
    assert "milhões de pixels" in recorded


def test_tests_do_not_write_into_the_user_folder(tmp_path):
    """O fixture de conftest.py aponta o registro para uma pasta temporária."""
    assert default_log_dir() == tmp_path / "logs"
