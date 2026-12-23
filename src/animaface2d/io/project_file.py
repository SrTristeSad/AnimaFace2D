"""Formato de projeto .af2d (TD-006): contêiner ZIP com manifest.json, project.json e assets/.

Versão 2 (Etapa 2): as imagens de origem ficam em assets/<id>.<ext>, dentro do próprio arquivo.
Versão 1 (Etapa 1) continua sendo lida, sem imagens.
Versão 3 acrescenta máscara e configuração facial na camada. Versão 4 acrescenta aparência virtual. Sem dados novos, mantém gravação v2/v3.

Leitura defensiva: nenhum arquivo é extraído para o disco. Tudo é lido em memória, com
limites de tamanho e de quantidade, e cada entrada precisa ter um nome conhecido.

Gravação atômica: escreve em arquivo temporário exclusivo, no mesmo diretório, e só troca
o destino ao final. Um erro no meio não deixa o arquivo anterior corrompido.
"""

from __future__ import annotations

import json
from hashlib import sha256
from io import BytesIO
import wave
import os
import re
import tempfile
import struct
from contextlib import contextmanager
import zipfile
import zlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from animaface2d import __version__
from animaface2d.core import image_asset
from animaface2d.core.errors import ProjectDataError, ProjectError
from animaface2d.core.project import Project

FORMAT_NAME = "af2d"
FORMAT_VERSION = 8
AUDIO_NAME = "audio/voice.wav"
MAX_AUDIO_BYTES = 96 * 1024 * 1024
FILE_EXTENSION = ".af2d"
MANIFEST_NAME = "manifest.json"
PROJECT_NAME = "project.json"
ASSETS_PREFIX = "assets/"

MAX_JSON_BYTES = 16 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 512
MAX_TOTAL_ASSET_BYTES = 512 * 1024 * 1024
MAX_CENTRAL_BYTES = 1024 * 1024
MAX_CONTAINER_BYTES = MAX_TOTAL_ASSET_BYTES + MAX_AUDIO_BYTES + 2*MAX_JSON_BYTES + 4*1024*1024

_ASSET_ENTRY = re.compile(r"^assets/[0-9a-f]{32}\.(png|jpg|bmp|webp)$")
_ENCRYPTED_FLAG = 0x1


class ProjectFileError(ProjectError):
    """Arquivo de projeto ausente, corrompido, protegido, incompatível ou acima dos limites."""


@dataclass
class ProjectBundle:
    """Projeto lido do disco com os bytes de cada imagem de origem, indexados pelo id."""

    project: Project
    asset_data: dict[str, bytes] = field(default_factory=dict)


def _dump(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


# --- gravação ----------------------------------------------------------------------

def save_project(
    project: Project,
    path: str | os.PathLike[str],
    asset_data: Mapping[str, bytes] | None = None,
) -> None:
    """Grava o projeto. Toda imagem do projeto precisa ter seus bytes em `asset_data`."""
    if len(project.layers)>2048:
        raise ProjectFileError("O projeto excede o limite de 2048 camadas.")
    data = dict(asset_data or {})
    missing = [asset.id for asset in project.assets if asset.id not in data]
    if missing:
        raise ProjectFileError("Faltam os dados de uma ou mais imagens do projeto. Nada foi salvo.")
    total = 0
    for asset in project.assets:
        size = len(data[asset.id])
        if size > image_asset.MAX_ASSET_BYTES:
            raise ProjectFileError(f"A imagem '{asset.original_name}' é grande demais para salvar.")
        total += size
    if total > MAX_TOTAL_ASSET_BYTES:
        raise ProjectFileError("O conjunto de imagens é grande demais para um único projeto.")

    _validate_audio(project)
    if len(project.assets) + 2 + bool(project.timeline) > MAX_ARCHIVE_ENTRIES:
        raise ProjectFileError("O projeto tem entradas demais para salvar.")

    target = Path(path)
    manifest = {
        "format": FORMAT_NAME,
        "format_version": 8 if project.timeline and project.timeline.needs_v8 else 7 if project.timeline and project.timeline.needs_v7 else 6 if project.timeline and project.timeline.needs_v6 else 5 if project.timeline else 4 if any(layer.face_rig and layer.face_rig.appearance is not None for layer in project.layers) else (3 if any(layer.face_rig is not None or layer.mask is not None for layer in project.layers) else 2),
        "app": "AnimaFace2D",
        "app_version": __version__,
    }
    manifest_json = _dump(manifest).encode("utf-8")
    project_json = _dump(project.to_dict()).encode("utf-8")
    if max(len(manifest_json), len(project_json)) > MAX_JSON_BYTES:
        raise ProjectFileError("Os metadados do projeto são grandes demais para salvar.")
    temp = None
    try:
        fd, temp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
        temp = Path(temp_name)
        os.close(fd)
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(MANIFEST_NAME, manifest_json)
            archive.writestr(PROJECT_NAME, project_json)
            if project.timeline:
                archive.writestr(AUDIO_NAME, project.audio_wav, compress_type=zipfile.ZIP_STORED)
            for asset in project.assets:
                # Já compactado (PNG/JPEG/WebP): guardar sem nova compactação economiza tempo.
                archive.writestr(asset.archive_path, data[asset.id], compress_type=zipfile.ZIP_STORED)
        with temp.open("rb+") as handle:
            os.fsync(handle.fileno())
        os.replace(temp, target)
    except OSError as exc:
        if temp is not None:
            _remove_quietly(temp)
        raise ProjectFileError(f"Não foi possível salvar o projeto: {exc}") from exc
    except BaseException:
        if temp is not None:
            _remove_quietly(temp)
        raise


# --- leitura ------------------------------------------------------------------------

@contextmanager
def open_project_zip(path):
    """Verifica o diretório central antes de ZipFile alocar suas entradas.
    O escritor af2d nunca precisa de ZIP64 nem de arquivos multi-volume.
    """
    with Path(path).open("rb") as handle:
        size=os.fstat(handle.fileno()).st_size
        if size>MAX_CONTAINER_BYTES:raise ProjectFileError("Arquivo acima do limite de tamanho do projeto.")
        tail_size=min(size,65557)
        handle.seek(size-tail_size);tail=handle.read(tail_size)
        pos=tail.rfind(b"PK\x05\x06")
        if pos<0 or len(tail)-pos<22:raise ProjectFileError("O arquivo não é um projeto AnimaFace2D válido.")
        _,disk,central_disk,disk_count,count,central_size,offset,comment=struct.unpack_from("<4s4H2IH",tail,pos)
        if count>MAX_ARCHIVE_ENTRIES or disk_count>MAX_ARCHIVE_ENTRIES:
            raise ProjectFileError("O projeto tem entradas demais e foi recusado.")
        if (disk or central_disk or disk_count!=count or central_size>MAX_CENTRAL_BYTES
                or offset+central_size!=size-tail_size+pos or pos+22+comment!=len(tail)):
            raise ProjectFileError("Diretório ZIP inválido ou acima do limite.")
        handle.seek(0)
        with zipfile.ZipFile(handle) as archive:
            yield archive


def load_project_bundle(path: str | os.PathLike[str]) -> ProjectBundle:
    source = Path(path)
    if not source.is_file():
        raise ProjectFileError(f"Arquivo não encontrado: {source.name}")

    try:
        with open_project_zip(source) as archive:
            infos = _check_entries(archive)
            names = {info.filename for info in infos}
            for required in (MANIFEST_NAME, PROJECT_NAME):
                if required not in names:
                    raise ProjectFileError(f"Arquivo de projeto incompleto: falta '{required}'.")
            manifest = _json_from(archive, MANIFEST_NAME)
            _check_manifest(manifest)
            project_data = _json_from(archive, PROJECT_NAME)
            try:
                project = Project.from_dict(project_data)
            except ProjectDataError as exc:
                raise ProjectFileError(f"Dados do projeto inválidos: {exc}") from exc
            if manifest["format_version"] < 3 and any(layer.face_rig is not None or layer.mask is not None for layer in project.layers):
                raise ProjectFileError("Configuração facial ou máscara exige formato 3.")
            if manifest["format_version"] < 4 and any(layer.face_rig and layer.face_rig.appearance is not None for layer in project.layers):
                raise ProjectFileError("Aparência facial exige formato 4.")
            if project.timeline:
                if project.timeline.needs_v8 and manifest["format_version"] < 8:
                    raise ProjectFileError("Direção facial exige formato 8.")
                if project.timeline.needs_v7 and manifest["format_version"] < 7:
                    raise ProjectFileError("Clipes exigem formato 7.")
                if project.timeline.needs_v6 and manifest["format_version"] < 6:
                    raise ProjectFileError("Movimentos automáticos exigem formato 6.")
                if manifest["format_version"] < 5 or AUDIO_NAME not in names:
                    raise ProjectFileError("Timeline exige áudio e formato 5.")
                project.audio_wav = _read_limited(archive, AUDIO_NAME, MAX_AUDIO_BYTES)
            elif AUDIO_NAME in names:
                raise ProjectFileError("Áudio sem timeline.")
            _validate_audio(project)
            _check_asset_entries(names, project)
            asset_data = _read_assets(archive, infos, project)
    except ProjectFileError:
        raise
    except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError, OSError, ValueError) as exc:
        raise ProjectFileError("O arquivo de projeto está corrompido ou usa um recurso não suportado.") from exc

    return ProjectBundle(project=project, asset_data=asset_data)


def load_project(path: str | os.PathLike[str]) -> Project:
    """Atalho para quem só precisa dos metadados e das camadas."""
    return load_project_bundle(path).project


def _check_entries(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    infos = archive.infolist()
    if len(infos) > MAX_ARCHIVE_ENTRIES:
        raise ProjectFileError("O projeto tem entradas demais e foi recusado.")
    seen: set[str] = set()
    for info in infos:
        name = info.filename
        if name in seen:
            raise ProjectFileError(f"Entrada repetida no projeto: '{name}'.")
        seen.add(name)
        if info.flag_bits & _ENCRYPTED_FLAG:
            raise ProjectFileError("Este projeto está protegido por senha e não pode ser aberto.")
        _check_name(name)
        if info.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):
            raise ProjectFileError("Método de compactação não suportado.")
    return infos


def _check_name(name: str) -> None:
    """Só aceita os nomes que o formato define. Caminhos, barras invertidas e diretórios são recusados."""
    unsafe = (
        not name
        or name.startswith("/")
        or "\\" in name
        or ":" in name
        or "\x00" in name
        or name.endswith("/")
        or any(part in ("", ".", "..") for part in name.split("/"))
    )
    if unsafe:
        raise ProjectFileError(f"Caminho inválido dentro do projeto: '{name[:80]}'.")
    if name in (MANIFEST_NAME, PROJECT_NAME, AUDIO_NAME) or _ASSET_ENTRY.match(name):
        return
    raise ProjectFileError(f"Entrada inesperada no projeto: '{name[:80]}'.")


def _check_asset_entries(names: set[str], project: Project) -> None:
    """As imagens do arquivo precisam ser exatamente as que o projeto declara."""
    expected = {asset.archive_path for asset in project.assets}
    present = {name for name in names if name.startswith(ASSETS_PREFIX)}
    if present - expected:
        raise ProjectFileError("O arquivo contém imagens que o projeto não declara.")
    if expected - present:
        missing = sorted(expected - present)[0]
        raise ProjectFileError(f"Arquivo de projeto incompleto: falta a imagem '{missing}'.")


def _read_assets(archive: zipfile.ZipFile, infos: list[zipfile.ZipInfo], project: Project) -> dict[str, bytes]:
    by_name = {info.filename: info for info in infos}
    declared_total = sum(by_name[asset.archive_path].file_size for asset in project.assets)
    if declared_total > MAX_TOTAL_ASSET_BYTES:
        raise ProjectFileError("As imagens do projeto somam mais do que o limite permitido.")
    result: dict[str, bytes] = {}
    total = 0
    for asset in project.assets:
        data = _read_limited(archive, asset.archive_path, image_asset.MAX_ASSET_BYTES)
        total += len(data)
        if total > MAX_TOTAL_ASSET_BYTES:
            raise ProjectFileError("As imagens do projeto somam mais do que o limite permitido.")
        result[asset.id] = data
    return result


def _json_from(archive: zipfile.ZipFile, name: str) -> Any:
    raw = _read_limited(archive, name, MAX_JSON_BYTES)
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise ProjectFileError(f"'{name}' não é um JSON válido.") from exc


def _read_limited(archive: zipfile.ZipFile, name: str, limit: int) -> bytes:
    """Lê a entrada inteira, mas nunca mais que `limit` bytes de fato, mesmo se o cabeçalho mentir."""
    with archive.open(name) as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise ProjectFileError(f"'{name}' é maior que o limite permitido.")
    return data


def _check_manifest(manifest: Any) -> None:
    if not isinstance(manifest, dict):
        raise ProjectFileError("Manifesto inválido.")
    if manifest.get("format") != FORMAT_NAME:
        raise ProjectFileError("O arquivo não é um projeto AnimaFace2D.")
    version = manifest.get("format_version")
    if not isinstance(version, int) or isinstance(version, bool):
        raise ProjectFileError("Versão de formato ausente ou inválida.")
    if version > FORMAT_VERSION:
        raise ProjectFileError(
            f"Este projeto usa a versão {version} do formato, mais nova que a suportada ({FORMAT_VERSION}). "
            "Atualize o AnimaFace2D para abri-lo."
        )
    if version < 1:
        raise ProjectFileError(f"Versão de formato inválida: {version}.")


def _remove_quietly(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass

def _validate_audio(project):
    if not project.timeline:
        if project.audio_wav is not None: raise ProjectFileError("Áudio sem timeline.")
        return
    raw = project.audio_wav
    if not isinstance(raw, bytes) or len(raw) > MAX_AUDIO_BYTES or sha256(raw).hexdigest() != project.timeline.audio_sha256:
        raise ProjectFileError("Áudio ausente, corrompido ou acima do limite.")
    if not any(l.id == project.timeline.layer_id and l.face_rig for l in project.layers):
        raise ProjectFileError("Timeline sem rosto associado.")
    try:
        with wave.open(BytesIO(raw), "rb") as f:
            rate, n, channels, width = f.getframerate(), f.getnframes(), f.getnchannels(), f.getsampwidth()
            if not 8000 <= rate <= 96000 or channels not in (1,2) or width not in (1,2,3,4) or not 0 < n <= rate*180:
                raise ProjectFileError("Formato WAV inválido.")
            if project.timeline.clips and (rate != 48000 or channels!=2 or width!=2 or any(c.source+c.frames>n for c in project.timeline.clips)):
                raise ProjectFileError("Banco de clipes inválido.")
            if not project.timeline.clips and abs(n/rate-project.timeline.lip.duration)>1/rate:
                raise ProjectFileError("Áudio truncado ou duração divergente.")
            remaining=n
            while remaining:
                count=min(remaining,65536)
                if len(f.readframes(count))!=count*channels*width:raise ProjectFileError("Áudio truncado ou duração divergente.")
                remaining-=count
    except (wave.Error, EOFError, OSError) as exc:
        raise ProjectFileError("WAV inválido.") from exc
