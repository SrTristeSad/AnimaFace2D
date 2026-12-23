"""Substitutos de diálogos e utilitários compartilhados pelos testes de interface."""


class FakeServices:
    """Substitui diálogos. Cada teste define a resposta que o usuário daria."""

    def __init__(self, save_choice="cancel", open_path=None, save_path=None, text=None):
        self.save_choice = save_choice
        self.open_path = open_path
        self.save_path = save_path
        self.text = text
        self.errors = []

    def ask_save_changes(self, parent):
        return self.save_choice

    def choose_open_path(self, parent):
        return self.open_path

    def choose_save_path(self, parent, suggested_name):
        return self.save_path

    def ask_text(self, parent, title, label, current):
        return self.text

    def choose_image_path(self, parent):
        return getattr(self, 'image_path', None)

    def show_error(self, parent, title, message):
        self.errors.append((title, message))
