"""Fetch only the specific audited model during build, never during runtime."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from urllib.request import urlopen
import shutil
import sys

URL = "https://alphacephei.com/vosk/models/vosk-model-small-pt-0.3.zip"
SHA256 = "6e1ce909032e1afa7a88e68a3d628ecafff302bdf195befab308826c395e93b7"


def main():
    output = Path(sys.argv[1]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    archive = output / "model.zip"
    if not archive.exists():
        with urlopen(URL, timeout=60) as response, archive.open("wb") as handle:
            data = response.read(40 * 1024 * 1024 + 1)
            if len(data) > 40 * 1024 * 1024:
                raise RuntimeError("Modelo excede limite")
            handle.write(data)
    if sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError("Hash SHA-256 do modelo não confere")
    with ZipFile(archive) as z:
        root = output / "vosk-model-small-pt-0.3"
        for entry in z.infolist():
            path = (output / entry.filename).resolve()
            if not path.is_relative_to(root):raise RuntimeError("Entrada fora do modelo")
            if entry.is_dir():path.mkdir(parents=True,exist_ok=True)
            else:
                path.parent.mkdir(parents=True,exist_ok=True)
                with z.open(entry) as source,path.open("wb") as destination:
                    shutil.copyfileobj(source,destination)
    print(root)


if __name__ == "__main__":
    main()
