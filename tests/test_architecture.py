"""Verifica a regra de dependências de ARCHITECTURE.md por análise estática dos imports."""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "animaface2d"

# Para cada camada, os prefixos internos que ela não pode importar.
FORBIDDEN = {
    "core": ("animaface2d.app", "animaface2d.io", "animaface2d.ui", "animaface2d.engine"),
    "io": ("animaface2d.app", "animaface2d.ui", "animaface2d.engine"),
    "app": ("animaface2d.ui",),  # app orquestra core, engine e io (ARCHITECTURE.md, regra 3)
}


def _imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            yield node.module


def _violations(layer: str):
    found = []
    for path in (SRC / layer).rglob("*.py"):
        for module in _imports(path):
            if module.startswith(FORBIDDEN[layer]):
                found.append(f"{path.relative_to(SRC)} importa {module}")
    return found


def test_core_depends_on_nothing_internal_except_itself():
    assert _violations("core") == []


def test_io_does_not_depend_on_app_or_ui():
    assert _violations("io") == []


def test_app_does_not_depend_on_ui():
    """app/ orquestra engine/ e io/, mas não importa ui/ (ARCHITECTURE.md, regra 3)."""
    assert _violations("app") == []
