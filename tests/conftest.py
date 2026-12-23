import pytest
import os

# Qt sem janela real: permite rodar os testes de interface em CI e em terminal.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _isolated_error_log(tmp_path, monkeypatch):
    """Nenhum teste grava erros na pasta do usuário: o registro vai para uma pasta temporária."""
    monkeypatch.setenv("ANIMAFACE2D_LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setenv("ANIMAFACE2D_DATA_DIR", str(tmp_path / "data"))
