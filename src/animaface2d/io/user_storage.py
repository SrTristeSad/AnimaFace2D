"""Diretórios locais por usuário; não há serviços externos."""
import os
from pathlib import Path


def data_directory():
    override = os.environ.get("ANIMAFACE2D_DATA_DIR")
    if override:
        return Path(override)
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "AnimaFace2D"
    return Path.home() / ".animaface2d"
