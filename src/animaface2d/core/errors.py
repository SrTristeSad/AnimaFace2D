class ProjectError(Exception):
    """Erro de projeto. Base das exceções de dados e de arquivo."""


class ProjectDataError(ProjectError):
    """Dados de projeto inválidos."""
