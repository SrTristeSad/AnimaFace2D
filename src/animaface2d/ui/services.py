"""Diálogos de sistema, isolados para que os testes possam substituí-los."""

from __future__ import annotations

from typing import Literal

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox, QWidget

from animaface2d.io.project_file import FILE_EXTENSION

PROJECT_FILTER = f"Projeto AnimaFace2D (*{FILE_EXTENSION})"
IMAGE_FILTER = "Imagens (*.png *.jpg *.jpeg *.bmp *.webp)"
SaveChoice = Literal["save", "discard", "cancel"]


class DialogServices:
    def ask_save_changes(self, parent: QWidget) -> SaveChoice:
        box = QMessageBox(parent)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("Alterações não salvas")
        box.setText("O projeto tem alterações não salvas. Deseja salvá-las antes de continuar?")
        save = box.addButton("Salvar", QMessageBox.ButtonRole.AcceptRole)
        discard = box.addButton("Descartar", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(save)
        box.exec()
        clicked = box.clickedButton()
        if clicked is save:
            return "save"
        if clicked is discard:
            return "discard"
        return "cancel"

    def choose_open_path(self, parent: QWidget) -> str | None:
        path, _ = QFileDialog.getOpenFileName(parent, "Abrir projeto", "", PROJECT_FILTER)
        return path or None

    def choose_image_path(self, parent: QWidget) -> str | None:
        path, _ = QFileDialog.getOpenFileName(parent, "Importar imagem", "", IMAGE_FILTER)
        return path or None

    def choose_save_path(self, parent: QWidget, suggested_name: str) -> str | None:
        path, _ = QFileDialog.getSaveFileName(parent, "Salvar projeto como", suggested_name, PROJECT_FILTER)
        return path or None

    def ask_text(self, parent: QWidget, title: str, label: str, current: str) -> str | None:
        text, accepted = QInputDialog.getText(parent, title, label, text=current)
        return text if accepted else None

    def show_error(self, parent: QWidget, title: str, message: str) -> None:
        box=QMessageBox(QMessageBox.Icon.Critical,title,"",QMessageBox.StandardButton.Ok,parent)
        box.setTextFormat(Qt.TextFormat.PlainText);box.setText(message);box.exec()
