from __future__ import annotations

import logging
import sys
from collections.abc import Callable
from types import TracebackType

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

from animaface2d.io.error_log import ErrorLog
from animaface2d.ui.main_window import MainWindow


def install_excepthook(error_log: ErrorLog, previous: Callable | None = None) -> Callable:
    """Exceções não tratadas vão para o arquivo de erros antes do tratamento padrão do Python."""
    fallback = previous if previous is not None else sys.excepthook

    def hook(exc_type: type[BaseException], exc: BaseException, tb: TracebackType | None) -> None:
        exc = exc.with_traceback(tb)
        error_log.record("erro inesperado", exc)
        fallback(exc_type, exc, tb)

    sys.excepthook = hook
    return hook


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    error_log = ErrorLog()
    install_excepthook(error_log)
    app = QApplication.instance() or QApplication(sys.argv if argv is None else argv)
    app.setApplicationName("AnimaFace2D")
    window = MainWindow(error_log=error_log)
    window.show()
    QTimer.singleShot(0,window.offer_recovery)
    return app.exec()
