"""Benchmark isolado da bancada de visemas, sem reconhecimento ou reprodução.
PYTHONPATH pode apontar para a árvore anterior para comparar a mesma carga.
"""
import os
import sys
import time
import json
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
if not os.environ.get("PYTHONPATH"):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from PIL import Image
from PySide6.QtWidgets import QApplication,QComboBox
from animaface2d.app.controller import ProjectController
from animaface2d.core.face import FaceRig
from animaface2d.core.viseme import LipTrack,VisemeSegment
from animaface2d.io.error_log import ErrorLog
from animaface2d.ui.lipsync_dialog import LipSyncDialog

def main():
    n=int(sys.argv[1]) if len(sys.argv)>1 else 4000
    if not 1<=n<=18000:raise ValueError("1–18000 segmentos")
    app=QApplication([]);track=LipTrack(120.,tuple(VisemeSegment(i*120/n,(i+1)*120/n,"a","AI") for i in range(n)))
    dialog=LipSyncDialog(ProjectController(),FaceRig(),Image.new("RGBA",(128,128),"tan"),ErrorLog())
    before=time.perf_counter();cpu=time.process_time()
    dialog._ready("/nonexistent.wav",track);app.processEvents()
    report={"segments":n,"wall_s":round(time.perf_counter()-before,3),"cpu_s":round(time.process_time()-cpu,3),"comboboxes":len(dialog.table.findChildren(QComboBox))}
    try:
        import resource
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        report["peak_rss_mib"]=round(peak/(1024*1024 if sys.platform=="darwin" else 1024),2)
    except ImportError:report["peak_rss_mib"]=None
    print(json.dumps(report));dialog.reject()

if __name__=="__main__":main()
