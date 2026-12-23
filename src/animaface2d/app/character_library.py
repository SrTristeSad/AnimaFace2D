"""Biblioteca local de personagens: pacotes portáteis com origem, máscara, ajustes e rig."""
from dataclasses import dataclass
from pathlib import Path
import uuid
import zipfile
import zlib

from animaface2d.app.controller import _verify_bundle
from animaface2d.core.errors import ProjectError
from animaface2d.core.project import Project
from animaface2d.io import project_file as pf
from animaface2d.io.user_storage import data_directory

EXTENSION=".afchar"
MAX_CHARACTERS=256

@dataclass(frozen=True)
class CharacterEntry:
    path: Path
    name: str
    size: int
    error: str = ""


def _check_character(project):
    if (len(project.assets)!=1 or len(project.layers)!=1 or project.timeline
            or project.characters or not project.layers[0].face_rig):
        raise ProjectError("Pacote inválido: esperado um personagem 2D configurado, sem timeline.")


def load_character(path):
    bundle=pf.load_project_bundle(path)
    _check_character(bundle.project)
    _verify_bundle(bundle)
    return bundle


class CharacterLibrary:
    def __init__(self, directory=None):
        self.directory=Path(directory) if directory is not None else data_directory()/"characters"

    def entries(self):
        if not self.directory.exists():return []
        entries=[]
        for path in sorted(self.directory.glob("*"+EXTENSION)):
            if path.is_symlink() or not path.is_file():continue
            try:
                # Lê só metadados, nunca todas as texturas da biblioteca.
                with pf.open_project_zip(path) as archive:
                    pf._check_entries(archive)
                    pf._check_manifest(pf._json_from(archive,pf.MANIFEST_NAME))
                    project=Project.from_dict(pf._json_from(archive,pf.PROJECT_NAME))
                    _check_character(project)
                entries.append(CharacterEntry(path,project.name,path.stat().st_size))
            except (ProjectError,OSError,ValueError,KeyError,TypeError,AttributeError,EOFError,zlib.error,zipfile.BadZipFile,RuntimeError) as exc:
                entries.append(CharacterEntry(path,path.stem,0,str(exc)))
        return sorted(entries,key=lambda e:e.name.casefold())

    def _target(self,path):
        path=Path(path)
        if path.parent.resolve()!=self.directory.resolve() or path.suffix!=EXTENSION or path.is_symlink():
            raise ProjectError("Arquivo fora da biblioteca.")
        return path

    def save(self,bundle):
        _check_character(bundle.project);_verify_bundle(bundle)
        self.directory.mkdir(parents=True,exist_ok=True)
        if len(list(self.directory.glob("*"+EXTENSION)))>=MAX_CHARACTERS:
            raise ProjectError("Limite de 256 personagens na biblioteca.")
        target=self.directory/(uuid.uuid4().hex+EXTENSION)
        pf.save_project(bundle.project,target,bundle.asset_data)
        return target

    def import_file(self,path):
        return self.save(load_character(path))

    def load(self,path):
        return load_character(self._target(path))

    def rename(self,path,name):
        target=self._target(path);bundle=self.load(target)
        bundle.project.rename(name)
        from dataclasses import replace
        bundle.project.layers=[replace(bundle.project.layers[0],name=bundle.project.name)]
        pf.save_project(bundle.project,target,bundle.asset_data)

    def export_file(self,path,destination):
        bundle=self.load(path)
        pf.save_project(bundle.project,destination,bundle.asset_data)

    def delete(self,path):
        self._target(path).unlink()
