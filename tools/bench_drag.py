"""Mede o palco durante um arraste de controle. Não faz parte do pacote.

Uso: python tools/bench_drag.py [largura altura eventos intervalo_ms]
Simula um arraste: um evento de controle a cada `intervalo_ms`. Conta as renderizações de prévia
e o tempo gasto nelas, e confere o valor final mostrado. Roda na própria árvore do repositório.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def _child(width: int, height: int, events: int, interval_ms: int) -> None:
    sys.path.insert(0, str(SRC))
    from PIL import Image
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from animaface2d.app.controller import ProjectController
    from animaface2d.ui.main_window import MainWindow
    from animaface2d.ui.services import DialogServices

    app = QApplication.instance() or QApplication([])
    base = Image.linear_gradient("L").resize((width, height)).convert("RGBA")
    path = Path(tempfile.mkdtemp()) / "drag.png"
    base.save(path)
    del base

    controller = ProjectController()
    controller.import_image(path)
    window = MainWindow(controller, DialogServices())
    window.show()
    window._refresh(stage_changed=True)
    app.processEvents()

    renders = {"count": 0, "seconds": 0.0}
    original = controller.render_preview

    def counting(*args, **kwargs):
        start = time.perf_counter()
        try:
            return original(*args, **kwargs)
        finally:
            renders["count"] += 1
            renders["seconds"] += time.perf_counter() - start

    controller.render_preview = counting
    slider = window._panel.slider("brightness")
    start = time.perf_counter()
    for index in range(events):
        slider.setValue(-50 + index % 101)
        QTest.qWait(interval_ms)
    released = time.perf_counter()
    window._panel.gesture_finished.emit()
    QTest.qWait(400)
    app.processEvents()
    end = time.perf_counter()

    layer = controller.project.layers[0]
    print(json.dumps({
        "source": [width, height], "events": events, "interval_ms": interval_ms,
        "preview_renders": renders["count"],
        "render_time_s": round(renders["seconds"], 3),
        "drag_wall_s": round(released - start, 3),
        "total_wall_s": round(end - start, 3),
        "final_brightness_model": layer.adjustments.brightness,
        "final_brightness_sent": slider.value(),
    }))


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        _child(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
        return
    width = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
    height = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
    events = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    interval = int(sys.argv[4]) if len(sys.argv) > 4 else 16
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    import subprocess
    out = subprocess.run([sys.executable, __file__, "--child", str(width), str(height), str(events), str(interval)],
                         capture_output=True, text=True, env=env, check=False)
    print(out.stdout.strip() or out.stderr.strip())


if __name__ == "__main__":
    main()
