import os
import subprocess
import sys
from pathlib import Path

import pytest

from animaface2d.core.errors import ProjectDataError
from animaface2d.io import portuguese


def test_espeak_requires_trusted_absolute_file(monkeypatch,tmp_path):
    monkeypatch.chdir(tmp_path)
    Path("espeak-ng.exe").touch()
    monkeypatch.setenv("ANIMAFACE_ESPEAK","espeak-ng.exe")
    with pytest.raises(ProjectDataError,match="absoluto"):
        portuguese.espeak_executable()
    monkeypatch.setenv("ANIMAFACE_ESPEAK",str(tmp_path/"espeak-ng.exe"))
    assert portuguese.espeak_executable()==tmp_path/"espeak-ng.exe"


def test_external_phonemes_cache_and_stdin(monkeypatch,tmp_path):
    calls=[]
    def invoke(args,**kwargs):
        calls.append((args,kwargs))
        return subprocess.CompletedProcess(args,0,"m_ˈɐ̃_w\n".encode(),b"")
    monkeypatch.setattr(portuguese.subprocess,"run",invoke)
    p=tmp_path/"espeak-ng.exe"
    phonemes=portuguese.external_phonemes(p,["mão","[unk]","mão"])
    assert phonemes==[["m","ɐ̃","w"],[],["m","ɐ̃","w"]]
    assert len(calls)==1 and calls[0][0][0]==str(p)
    assert calls[0][1]["input"]=="mão".encode() and calls[0][1]["timeout"]==5
    with pytest.raises(ProjectDataError,match="inválida"):
        portuguese.external_phonemes(p,["--bad"])


def test_bundled_model_default(monkeypatch,tmp_path):
    monkeypatch.delenv("ANIMAFACE_PT_MODEL",raising=False)
    monkeypatch.setattr(sys,"frozen",True,raising=False)
    monkeypatch.setattr(sys,"_MEIPASS",str(tmp_path),raising=False)
    directory=tmp_path/"models"/"vosk-model-small-pt-0.3"
    directory.mkdir(parents=True)
    assert portuguese.default_model_path()==str(directory)
    monkeypatch.setenv("ANIMAFACE_PT_MODEL","custom")
    assert portuguese.default_model_path()=="custom"


def test_ffmpeg_rejects_relative_override(tmp_path,monkeypatch):
    from animaface2d.app.exporter import find_ffmpeg,ExportError
    monkeypatch.chdir(tmp_path)
    path=tmp_path/"ffmpeg.exe";path.touch()
    monkeypatch.setenv("ANIMAFACE_FFMPEG",path.name)
    with pytest.raises(ExportError,match="absoluto"):
        find_ffmpeg()
    monkeypatch.setenv("ANIMAFACE_FFMPEG",str(path))
    assert find_ffmpeg()==str(path)
