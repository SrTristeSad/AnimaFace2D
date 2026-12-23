"""Triangulação Delaunay e deformação afim inversa por triângulo, sem Qt/3D."""
from __future__ import annotations

from math import cos, sin, radians, isfinite
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import Delaunay, QhullError

from animaface2d.core.errors import ProjectDataError
from animaface2d.core.face import BOUNDARY, FaceRig, FacePose
from animaface2d.engine.composition import compose

try:
    from animaface2d.engine import _face_native
except ImportError:
    _face_native = None


class FaceMesh:
    """Topologia fixa por rig. Contorno da imagem ancorado, poses relativas ao original."""

    def __init__(self, rig: FaceRig, *, backend: str = "auto"):
        if backend not in ("auto", "native", "python"):
            raise ValueError("Backend facial inválido.")
        if _face_native is None and (backend == "native" or (backend == "auto" and getattr(sys, "frozen", False))):
            raise RuntimeError("Motor facial C++ não compilado.")
        self.backend = "native" if backend != "python" and _face_native is not None else "python"
        self.rig = rig
        self.vertices = np.array(rig.points + BOUNDARY, dtype=np.float64)
        try:
            self.triangles = Delaunay(self.vertices).simplices
        except QhullError as exc:
            raise ProjectDataError("Não foi possível triangular o rosto.") from exc
        self._areas = self._signed_areas(self.vertices)
        if np.any(np.abs(self._areas) < 1e-9):
            raise ProjectDataError("A malha tem triângulos degenerados. Separe os pontos.")
        self.vertices.setflags(write=False)
        self.triangles.setflags(write=False)
        self._native_vertices = self.vertices.tobytes()
        self._native_triangles = np.asarray(self.triangles, dtype=np.int32).tobytes()

    def _signed_areas(self, vertices):
        a, b, c = vertices[self.triangles].transpose(1, 0, 2)
        u, v = b-a, c-a
        return u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]

    def deform(self, pose: FacePose, intensity: float = 1., aspect: float = 1.) -> np.ndarray:
        """Combina regiões e reduz a intensidade se alguma face inverter/esticar demais."""
        if not isinstance(intensity, (float,int)) or isinstance(intensity,bool) or not 0 <= intensity <= 1:
            raise ProjectDataError("Intensidade geral inválida.")
        if not isfinite(aspect) or aspect <= 0:
            raise ProjectDataError("Proporção de imagem inválida.")
        if intensity == 0 or pose == FacePose():
            return self.vertices.copy()
        if self.backend == "native":
            controls = (pose.mouth_open, pose.smile, pose.brows, pose.blink_left,
                        pose.blink_right, pose.turn, pose.tilt, pose.mouth_round, pose.mouth_wide)
            try:
                result = _face_native.deform(self._native_vertices, self._native_triangles,
                                             controls, intensity, aspect)
            except ValueError as exc:
                raise ProjectDataError(str(exc)) from exc
            return np.frombuffer(result, dtype=np.float64).reshape(self.vertices.shape).copy()
        vertices = self.vertices.copy()
        p = vertices[:len(self.rig.points)]
        # Movimento em frações das dimensões locais, não em pixels da resolução.
        mouth_width = max(.01, abs(p[24,0] - p[22,0]))
        mouth_height = max(.01, abs(p[25,1] - p[23,1]))
        p[25,1] += mouth_width * aspect * .34 * pose.mouth_open
        p[4,1] += mouth_width * aspect * .20 * pose.mouth_open
        p[[3,5],1] += mouth_width * aspect * .12 * pose.mouth_open
        p[[22,24],1] -= mouth_width * aspect * .17 * pose.smile
        p[22,0] -= mouth_width * .09 * pose.smile
        p[24,0] += mouth_width * .09 * pose.smile
        p[23,1] -= mouth_height * .12 * pose.smile
        p[22,0] += mouth_width * (.20*pose.mouth_round-.10*pose.mouth_wide)
        p[24,0] -= mouth_width * (.20*pose.mouth_round-.10*pose.mouth_wide)
        p[23,1] -= mouth_height*.35*pose.mouth_round
        p[6:10,1] -= max(.015, abs(p[11,1]-p[6,1])) * .6 * pose.brows
        for upper, lower, amount in ((11,13,pose.blink_left),(15,17,pose.blink_right)):
            middle = (p[upper]+p[lower])*.5
            # Não colapsa triângulos completamente; composição de pálpebra vem depois.
            p[upper] += (middle-p[upper]) * amount * .88
            p[lower] += (middle-p[lower]) * amount * .88
        # Virada aparente: compressão horizontal e deslocamento assimétrico do nariz.
        center = (p[1]+p[4])*.5
        if pose.turn:
            p[:,0] = center[0] + (p[:,0]-center[0]) * (1-.13*abs(pose.turn))
            face_width = max(.05, abs(p[2,0]-p[0,0]))
            p[:,0] += face_width * .055 * pose.turn
            p[18:22,0] += face_width * .12 * pose.turn
        if pose.tilt:
            angle = radians(12*pose.tilt)
            transform = np.array(((cos(angle), -sin(angle)),(sin(angle),cos(angle))))
            scale = np.array((aspect, 1.))
            p[:] = (((p-center)*scale) @ transform.T) / scale + center
        delta = (vertices - self.vertices) * intensity
        # Backoff conservador: não aceita dobras, triângulos quase planos ou excessivamente ampliados.
        for i in range(16):
            candidate = self.vertices + delta * (0.5**i)
            ratios = self._signed_areas(candidate) / self._areas
            if np.all((ratios >= .16) & (ratios <= 5.0)) and np.all((candidate >= 0) & (candidate <= 1)):
                return candidate
        return self.vertices.copy()

    def render(self, source: Image.Image, pose: FacePose, intensity: float = 1.) -> Image.Image:
        """Reamostra textura original em RGBA, com máscaras triangulares de substituição."""
        if source.width < 2 or source.height < 2:
            raise ProjectDataError("A imagem precisa ter pelo menos 2 pixels por lado.")
        dest = self.deform(pose, intensity, source.width/source.height)
        original = source if source.mode=="RGBA" else source.convert("RGBA")
        if np.array_equal(dest, self.vertices):
            return compose(original.copy(),dest,pose,self.rig.appearance,intensity,copy_image=False)
        if self.backend == "native":
            try:
                rgba = _face_native.warp_rgba(original.tobytes(), self._native_vertices,
                                             dest.tobytes(), self._native_triangles,
                                             original.width, original.height)
            except ValueError as exc:
                raise ProjectDataError(str(exc)) from exc
            # Pillow maps this immutable output without copying; mutation triggers copy-on-write.
            result = Image.frombuffer("RGBA", original.size, rgba, "raw", "RGBA", 0, 1)
            return compose(result,dest,pose,self.rig.appearance,intensity,copy_image=False)
        size = np.array(original.size, dtype=np.float64)
        src, dst = self.vertices * size, dest * size
        premultiplied = original.convert("RGBa")
        result = premultiplied.copy()
        for tri in self.triangles:
            a, b = src[tri], dst[tri]
            if np.array_equal(a,b):
                continue
            x0, y0 = np.maximum(0, np.floor(b.min(axis=0))).astype(int)
            x1, y1 = np.minimum(size, np.ceil(b.max(axis=0))).astype(int)
            if x0 >= x1 or y0 >= y1:
                continue
            # Mapeia coordenada local do retângulo de destino para coordenadas de origem.
            local = b - (x0,y0)
            matrix = np.column_stack((local, np.ones(3)))
            coeff = np.linalg.solve(matrix, a).T.flatten()
            patch = premultiplied.transform((x1-x0,y1-y0), Image.Transform.AFFINE,
                                       tuple(coeff), Image.Resampling.BILINEAR)
            mask = Image.new("L", patch.size)
            ImageDraw.Draw(mask).polygon([tuple(q) for q in local], fill=255)
            result.paste(patch, (x0,y0), mask)
        return compose(result.convert("RGBA"),dest,pose,self.rig.appearance,intensity,copy_image=False)
