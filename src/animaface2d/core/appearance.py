"""Aparência de componentes virtuais 2D, persistente, independente da pose."""
from dataclasses import dataclass, fields
from animaface2d.core.errors import ProjectDataError

@dataclass(frozen=True)
class FaceAppearance:
    eyes: bool = False
    mouth: bool = False
    iris_left: str = "#5c788b"
    iris_right: str = "#5c788b"
    sclera: str = "#eee9e5"
    pupil: str = "#222024"
    cavity: str = "#321820"
    teeth_color: str = "#fff2de"
    tongue_color: str = "#d26c76"
    iris_size: float = .72
    pupil_size: float = .42
    teeth: bool = True
    tongue: bool = True

    def __post_init__(self):
        for name in ("eyes","mouth","teeth","tongue"):
            if type(getattr(self,name)) is not bool:
                raise ProjectDataError("Configuração facial inválida.")
        for name in ("iris_left","iris_right","sclera","pupil","cavity","teeth_color","tongue_color"):
            value=getattr(self,name)
            if not isinstance(value,str) or len(value)!=7 or value[0]!="#" or any(c not in "0123456789abcdefABCDEF" for c in value[1:]):
                raise ProjectDataError("Cor facial inválida.")
        for name in ("iris_size","pupil_size"):
            value=getattr(self,name)
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not .10<=value<=1.0:
                raise ProjectDataError("Tamanho facial inválido.")

    def to_dict(self):
        return {f.name:getattr(self,f.name) for f in fields(self)}

    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict) or set(data)-{f.name for f in fields(cls)}:
            raise ProjectDataError("Aparência facial inválida.")
        return cls(**data)
