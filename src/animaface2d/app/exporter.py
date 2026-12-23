"""Renderização offline do mesmo rosto 2D, com escrita atômica e cancelamento."""
from dataclasses import dataclass
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess
from PIL import Image
from animaface2d.core.errors import ProjectError
from animaface2d.core.face import FacePose
from animaface2d.engine.adjustments import apply_adjustments
from animaface2d.io.clip_audio import mixed_wav

class ExportError(ProjectError): pass
class ExportCancelled(ExportError): pass

@dataclass(frozen=True)
class ExportSettings:
    width:int
    height:int
    fps:int=30
    transparent:bool=True
    background:tuple[int,int,int]=(32,32,32)
    def __post_init__(self):
        if (type(self.width) is not int or type(self.height) is not int or not 1<=self.width<=4096 or not 1<=self.height<=4096
            or type(self.fps) is not int or not 1<=self.fps<=60 or type(self.transparent) is not bool
            or not isinstance(self.background,tuple) or len(self.background)!=3 or any(type(x) is not int or not 0<=x<=255 for x in self.background)):
            raise ExportError("Resolução, FPS ou fundo inválido (até 4096 px por lado).")

class ExportRenderer:
    """Snapshot de camada: malha, imagem mascarada, ajustes e timeline imutável."""
    def __init__(self,controller,layer_id,settings):
        self.settings=settings
        layer=next((l for l in controller.project.layers if l.id==layer_id),None)
        if not layer:raise ExportError("Selecione uma camada.")
        self.source=controller._masked_source(layer)
        self.adjustments=layer.adjustments
        t=controller.project.timeline
        self.timeline=t if t and t.layer_id==layer_id else None
        self.audio=controller.project.audio_wav if self.timeline else None
        self.mesh=controller.face_mesh(layer.face_rig) if layer.face_rig and self.timeline else None
        self.duration=self.timeline.lip.duration if self.timeline else 0.
    @property
    def frame_count(self):return max(1,ceil(self.duration*self.settings.fps-1e-9))
    def frame(self,time):
        pose=self.timeline.pose_at(time) if self.timeline else FacePose()
        src=self.mesh.render(self.source,pose) if self.mesh else self.source
        image=apply_adjustments(src,self.adjustments).convert("RGBA")
        w,h=self.settings.width,self.settings.height
        scale=min(w/image.width,h/image.height)
        size=(max(1,round(image.width*scale)),max(1,round(image.height*scale)))
        if image.size!=size:image=image.resize(size,Image.Resampling.LANCZOS)
        canvas=Image.new("RGBA",(w,h),(0,0,0,0) if self.settings.transparent else (*self.settings.background,255))
        canvas.alpha_composite(image,((w-image.width)//2,(h-image.height)//2))
        return canvas
    def wav(self):
        return mixed_wav(self.timeline,self.audio) if self.timeline else None

def _progress(callback,done,total):
    if callback is not None and callback(done,total) is False:raise ExportCancelled("Exportação cancelada.")

def _target(path):
    p=Path(path)
    if not p.parent.is_dir():raise ExportError("Pasta de destino não existe.")
    return p

def export_png(renderer,path,time=0.,progress=None):
    target=_target(path)
    _progress(progress,0,1)
    with TemporaryDirectory(dir=target.parent,prefix=".af2d-export-") as folder:
        tmp=Path(folder)/"frame.png";renderer.frame(time).save(tmp,format="PNG")
        _progress(progress,1,1);os.replace(tmp,target)
    return 1

def export_sequence(renderer,path,progress=None):
    if not renderer.timeline:raise ExportError("Configure uma timeline para exportar uma sequência.")
    target=_target(path)
    if target.exists():raise ExportError("Escolha uma pasta de sequência que ainda não existe.")
    total=renderer.frame_count
    with TemporaryDirectory(dir=target.parent,prefix=".af2d-export-") as folder:
        staging=Path(folder)/"frames";staging.mkdir()
        for i in range(total):
            _progress(progress,i,total);renderer.frame(i/renderer.settings.fps).save(staging/f"frame_{i+1:06d}.png",format="PNG")
        _progress(progress,total,total)
        if target.exists():raise ExportError("O destino passou a existir durante a exportação.")
        os.rename(staging,target)
    return total

def find_ffmpeg():
    configured=os.environ.get("ANIMAFACE_FFMPEG")
    if configured:
        p=Path(configured)
        if p.is_absolute() and p.is_file() and (os.name!="nt" or p.suffix.lower()==".exe"):return str(p.resolve())
        raise ExportError("ANIMAFACE_FFMPEG deve apontar para o caminho absoluto de um executável existente.")
    executable=shutil.which("ffmpeg")
    if not executable:raise ExportError("Instale FFmpeg local e adicione ao PATH ou configure ANIMAFACE_FFMPEG.")
    p=Path(executable).resolve()
    if os.name=="nt" and (p.suffix.lower()!=".exe" or p.parent==Path.cwd().resolve()):
        raise ExportError("Configure o caminho completo de um FFmpeg .exe confiável.")
    return str(p)

def _stop_encoder(process):
    """EOF first: a Windows launcher/shim can own a separate FFmpeg child."""
    if process.stdin and not process.stdin.closed:
        try:process.stdin.close()
        except OSError:pass
    if process.poll() is not None:return
    try:
        process.wait(timeout=3)
        return
    except subprocess.TimeoutExpired:
        pass
    if os.name=="nt":
        # Kill only the tree we launched; never search or kill by executable name.
        taskkill=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"taskkill.exe"
        if taskkill.is_file():
            try:
                subprocess.run([str(taskkill),"/PID",str(process.pid),"/T","/F"],
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,check=False,
                               creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            except (OSError,subprocess.SubprocessError):pass
    if process.poll() is None:process.kill()
    process.wait()

def export_mp4(renderer,path,progress=None,ffmpeg=None):
    if not renderer.timeline:raise ExportError("Configure uma timeline para exportar vídeo.")
    settings=renderer.settings
    if settings.width%2 or settings.height%2:raise ExportError("MP4 H.264 exige largura e altura pares.")
    if settings.transparent:raise ExportError("MP4 não mantém transparência; escolha fundo sólido.")
    target=_target(path);total=renderer.frame_count;seconds=total/settings.fps
    executable=ffmpeg or find_ffmpeg()
    if os.name=="nt" and Path(executable).suffix.lower()!=".exe":raise ExportError("Use um executável FFmpeg .exe confiável.")
    with TemporaryDirectory(dir=target.parent,prefix=".af2d-export-") as folder:
        folder=Path(folder);voice=folder/"audio.wav";voice.write_bytes(renderer.wav())
        tmp=folder/"video.mp4";log=folder/"ffmpeg.log"
        # Relógio de vídeo: i/fps. Áudio inicia em 0, é preenchido até o último
        # quadro e cortado apenas na fronteira final; sem -shortest.
        args=[executable,"-nostdin","-hide_banner","-loglevel","error","-y",
              "-f","rawvideo","-pixel_format","rgb24","-video_size",f"{settings.width}x{settings.height}",
              "-framerate",str(settings.fps),"-protocol_whitelist","pipe","-i","pipe:0","-protocol_whitelist","file","-f","wav","-i",str(voice),"-map","0:v:0","-map","1:a:0",
              "-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p",
              "-c:a","aac","-b:a","192k","-ar","48000","-af","apad","-t",f"{seconds:.9f}",
              "-movflags","+faststart",str(tmp)]
        process=None
        with log.open("wb") as stderr:
            try:
                _progress(progress,0,total)
                process=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=stderr)
                for i in range(total):
                    _progress(progress,i,total)
                    process.stdin.write(renderer.frame(i/settings.fps).convert("RGB").tobytes())
                process.stdin.close()
                if process.wait(timeout=120)!=0:raise ExportError("FFmpeg não conseguiu codificar o MP4.")
                _progress(progress,total,total)
            except (OSError,subprocess.TimeoutExpired,ExportError) as exc:
                if process:_stop_encoder(process)
                if isinstance(exc,ExportCancelled):raise
                stderr.flush()
                with log.open("rb") as handle:
                    handle.seek(max(0,log.stat().st_size-2048));detail=handle.read(2048).decode("utf-8","replace").strip()
                raise ExportError(f"Erro ao exportar MP4: {detail or exc}") from exc
            finally:
                if process and process.poll() is None:_stop_encoder(process)
        if not tmp.is_file() or tmp.stat().st_size==0:raise ExportError("FFmpeg não gerou um vídeo.")
        os.replace(tmp,target)
    return total
