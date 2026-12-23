"""Registro de erros em arquivo, fora do projeto (AGENTS.md, regra 13).

Cada falha vira um bloco com data, contexto, tipo, mensagem e rastreamento. Quando o arquivo passa
do limite, o conteúdo anterior vai para `erros.log.1`, e só essas duas versões são mantidas.
Se nem o registro puder ser gravado, a falha é escrita no stderr. Nunca é engolida.
"""

from __future__ import annotations

import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

LOG_DIR_ENV = "ANIMAFACE2D_LOG_DIR"
FILE_NAME = "erros.log"
MAX_BYTES = 1024 * 1024  # proposta, ver TECH_DECISIONS.md (TD-015)


def default_log_dir() -> Path:
    """Pasta do usuário, ou a indicada em ANIMAFACE2D_LOG_DIR (usada pelos testes)."""
    override = os.environ.get(LOG_DIR_ENV)
    if override:
        return Path(override)
    return Path.home() / ".animaface2d" / "logs"


class ErrorLog:
    def __init__(self, directory: Path | None = None, *, max_bytes: int = MAX_BYTES) -> None:
        self._directory = directory if directory is not None else default_log_dir()
        self._path = self._directory / FILE_NAME
        self._max_bytes = max_bytes

    @property
    def path(self) -> Path:
        return self._path

    def record(self, context: str, exc: BaseException) -> bool:
        """Grava a falha. Devolve False se não foi possível gravar no arquivo (então vai para o stderr)."""
        entry = self._format(context, exc)
        try:
            self._directory.mkdir(parents=True, exist_ok=True)
            self._rotate_if_needed()
            with open(self._path, "a", encoding="utf-8") as handle:
                handle.write(entry)
            return True
        except OSError as failure:
            sys.stderr.write(f"Não foi possível gravar o registro de erros em {self._path}: {failure}\n{entry}")
            return False

    def _format(self, context: str, exc: BaseException) -> str:
        stamp = datetime.now().astimezone().isoformat(timespec="seconds")
        trace = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        return f"[{stamp}] {context}: {type(exc).__name__}: {exc}\n{trace}\n"

    def _rotate_if_needed(self) -> None:
        if self._path.exists() and self._path.stat().st_size > self._max_bytes:
            os.replace(self._path, self._path.with_name(FILE_NAME + ".1"))
