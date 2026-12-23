"""Mede o tempo e a memória de renderizar uma camada. Não faz parte do pacote.

Uso: python tools/bench_render.py [largura altura repetições rotação escala]
Cada cenário roda em um processo novo, para que o pico de memória (ru_maxrss) seja isolado.
Se os ajustes forem recusados pelo limite de pixels, o resultado registra a recusa e o tempo até ela.
"""

from __future__ import annotations

import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def _child(width: int, height: int, repeats: int, rotation: float, scale: float) -> None:
    sys.path.insert(0, str(SRC))
    from PIL import Image

    from animaface2d.app.controller import ProjectController
    from animaface2d.core.errors import ProjectError
    from animaface2d.core.image_adjustments import ImageAdjustments

    # Gradiente em vez de ruído: ruído ultrapassa o limite de 64 MB do arquivo e não representa uma foto.
    base = Image.linear_gradient("L").resize((width, height)).convert("RGBA")
    disc = Image.radial_gradient("L").resize((width, height)).convert("RGBA")
    picture = Image.blend(base, disc, 0.5)
    path = Path(tempfile.mkdtemp()) / "bench.png"
    picture.save(path)
    del base, disc, picture

    controller = ProjectController()
    layer = controller.import_image(path)
    adjustments = ImageAdjustments(rotation_degrees=rotation, scale_percent=scale,
                                   brightness=10, contrast=5, opacity_percent=90)
    try:
        start = time.perf_counter()
        controller.set_adjustments(layer.id, adjustments)
    except ProjectError as exc:
        print(json.dumps({
            "source": [width, height], "rotation": rotation, "scale": scale,
            "refused": True, "refusal_s": round(time.perf_counter() - start, 6), "message": str(exc),
        }))
        return

    # Renderização completa, como a linha de base: o cache é esvaziado antes de cada chamada,
    # então cada medição inclui a decodificação, igual ao código anterior ao cache.
    times = []
    for _ in range(repeats):
        controller._decoded.clear()
        start = time.perf_counter()
        result = controller.render_layer(layer.id)
        times.append(time.perf_counter() - start)
    full_result = {"median_s": round(statistics.median(times), 4), "first_s": round(times[0], 4)}

    # Prévia: a primeira chamada decodifica (cache frio); as seguintes usam o cache (cache quente).
    controller._decoded.clear()
    start = time.perf_counter()
    preview = controller.render_preview(layer.id)
    preview_cold_s = time.perf_counter() - start
    warm = []
    for _ in range(repeats):
        start = time.perf_counter()
        controller.render_preview(layer.id)
        warm.append(time.perf_counter() - start)

    maxrss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({
        "source": [width, height], "rotation": rotation, "scale": scale, "refused": False,
        "output": list(result.size), "output_mpx": round(result.size[0] * result.size[1] / 1e6, 1),
        "full": full_result,
        "preview": {"size": list(preview.size), "cold_s": round(preview_cold_s, 4),
                    "warm_median_s": round(statistics.median(warm), 4)},
        "maxrss_mb": round(maxrss_kb / 1024, 1),
    }))


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        _child(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6]))
        return
    width = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
    height = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
    repeats = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    rotation = float(sys.argv[4]) if len(sys.argv) > 4 else 15.0
    scale = float(sys.argv[5]) if len(sys.argv) > 5 else 150.0
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    print(f"python {platform.python_version()}, {platform.system()} {platform.machine()}, {os.cpu_count()} CPUs")
    out = subprocess.run(
        [sys.executable, __file__, "--child", str(width), str(height), str(repeats), str(rotation), str(scale)],
        capture_output=True, text=True, env=env, check=False,
    )
    print(out.stdout.strip() or out.stderr.strip())


if __name__ == "__main__":
    main()
