"""Mede deformação de malha, sem Qt, usando imagem sintética RGBA."""
import argparse
import json
import platform
import statistics
import time
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from PIL import Image, ImageDraw
from animaface2d.core.face import FaceRig, FacePose
from animaface2d.core.appearance import FaceAppearance
from animaface2d.engine.warp import FaceMesh


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--size",type=int,default=512)
    parser.add_argument("--frames",type=int,default=120)
    parser.add_argument("--backend",choices=("auto","native","python"),default="auto")
    parser.add_argument("--transparent",action="store_true")
    parser.add_argument("--composition",action="store_true")
    args=parser.parse_args()
    if not 16 <= args.size <= 4096 or not 1 <= args.frames <= 3600:
        parser.error("Tamanho 16–4096; quadros 1–3600.")
    source=Image.linear_gradient("L").resize((args.size,args.size)).convert("RGBA")
    if args.transparent:
        alpha=Image.new("L",source.size,0)
        ImageDraw.Draw(alpha).ellipse((args.size//12,args.size//12,args.size*11//12,args.size*11//12),fill=200)
        source.putalpha(alpha)
    rig=FaceRig(appearance=FaceAppearance(eyes=True,mouth=True)) if args.composition else FaceRig()
    mesh=FaceMesh(rig,backend=args.backend)
    times=[]
    start_cpu=time.process_time()
    for i in range(args.frames):
        t=(i%30)/29
        pose=FacePose(mouth_open=t,smile=.5,turn=.4,tilt=-.2,blink_left=t*.6)
        start=time.perf_counter()
        out=mesh.render(source,pose)
        times.append(time.perf_counter()-start)
        assert out.size==source.size
    elapsed=sum(times)
    report={"platform":platform.platform(),"python":platform.python_version(),
            "backend":mesh.backend,"transparent":args.transparent,"composition":args.composition,
            "size":args.size,"frames":args.frames,"triangles":len(mesh.triangles),
            "median_ms":round(statistics.median(times)*1000,2),"average_fps":round(args.frames/elapsed,2),
            "max_ms":round(max(times)*1000,2),"cpu_seconds":round(time.process_time()-start_cpu,3)}
    try:
        import resource
        rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        report["peak_rss_mib"]=round(rss/(1024*1024 if sys.platform=="darwin" else 1024),2)
    except ImportError:
        report["peak_rss_mib"]=None
    print(json.dumps(report,ensure_ascii=False))


if __name__=="__main__":
    main()
