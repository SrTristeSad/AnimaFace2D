"""Executed inside the frozen application, with real libraries and files."""
from pathlib import Path
import tempfile
import os
import json


def run(report: str):
    from PIL import Image
    from PySide6.QtWidgets import QApplication
    from animaface2d.ui.main_window import MainWindow
    from animaface2d.app.controller import ProjectController
    from animaface2d.app.exporter import ExportRenderer,ExportSettings,export_png
    from animaface2d.io.portuguese import default_model_path
    from pocketsphinx import Decoder,get_model_path
    from vosk import Model
    from animaface2d.engine.warp import FaceMesh
    from animaface2d.core.face import FaceRig, FacePose
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        os.environ["ANIMAFACE2D_DATA_DIR"]=str(tmp/"user")
        os.environ["ANIMAFACE2D_LOG_DIR"]=str(tmp/"logs")
        app=QApplication([])
        c=ProjectController()
        image=tmp/"sample.png";Image.new("RGBA",(96,96),"orange").save(image)
        layer=c.import_image(image)
        c.save_as(tmp/"test.af2d")
        c.open(tmp/"test.af2d")
        export_png(ExportRenderer(c,layer.id,ExportSettings(64,64)),tmp/"out.png")
        with Image.open(tmp/"out.png") as result:
            if result.size!=(64,64):raise RuntimeError("PNG inválido")
        # Non-neutral native pose must actually rasterize in the frozen executable.
        native=FaceMesh(FaceRig(),backend="native")
        source=Image.linear_gradient("L").resize((96,96)).convert("RGBA")
        if native.render(source,FacePose(mouth_open=.8,turn=.4)).tobytes()==source.tobytes():
            raise RuntimeError("Motor C++ não deformou a textura")
        window=MainWindow(c);window.show();app.processEvents();window.close()
        model=Path(get_model_path())/"en-us"
        Decoder(hmm=str(model/"en-us"),allphone=str(model/"en-us-phone.lm.bin"),lm=None)
        Model(default_model_path())
        Path(report).write_text(json.dumps({"image_project_png":"ok","qt_window":"ok","pocketsphinx":"ok","vosk_model":"ok","native_face":"ok"}),encoding="utf-8")
    return 0
