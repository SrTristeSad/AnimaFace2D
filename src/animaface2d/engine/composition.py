"""Componentes virtuais vetoriais originais, recortados por contornos da malha.
Rasterização localizada 2x, com alfa preservado e sem assets externos.
"""
from __future__ import annotations
import numpy as np
from PIL import Image, ImageDraw

def _curve(points):
    # Curva Catmull-Rom fechada pelos quatro pontos editados pelo usuário.
    pts=np.asarray(points,float)
    a,b,c,d=np.roll(pts,1,axis=0),pts,np.roll(pts,-1,axis=0),np.roll(pts,-2,axis=0)
    a,b,c,d=(v[:,None,:] for v in (a,b,c,d))
    t=np.linspace(0,1,12,endpoint=False)[None,:,None]
    return (.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)).reshape(-1,2)

def _feature(image, points, painter, opacity=1.):
    contour=_curve(points)
    low=np.floor(contour.min(axis=0)-2).astype(int)
    high=np.ceil(contour.max(axis=0)+2).astype(int)
    x0,y0=np.maximum(low,0)
    x1,y1=np.minimum(high,image.size)
    if x1-x0<2 or y1-y0<2: return
    w,h=(int(x1-x0),int(y1-y0))
    scale=2
    # limite de superamostragem para imagens enormes
    if w*h>1_000_000: scale=1
    local=(contour-(x0,y0))*scale
    mask=Image.new("L",(w*scale,h*scale))
    ImageDraw.Draw(mask).polygon([tuple(p) for p in local], fill=round(255*opacity))
    patch=Image.new("RGB",mask.size)
    painter(patch,local)
    if scale!=1:
        mask=mask.resize((w,h),Image.Resampling.LANCZOS)
        patch=patch.resize((w,h),Image.Resampling.LANCZOS)
    original=image.crop((x0,y0,x1,y1))
    mixed=Image.composite(patch,original.convert("RGB"),mask)
    mixed.putalpha(original.getchannel("A"))
    image.paste(mixed,(x0,y0))

def compose(image, vertices, pose, appearance, intensity=1., motion_scale=None, copy_image=True):
    if appearance is None: return image
    if copy_image:image=image.copy()
    p=vertices*np.array(image.size)
    if motion_scale is None: motion_scale=intensity
    if appearance.eyes:
        for indices,iris,gx,gy,blink in (
            ((10,11,12,13),appearance.iris_left,pose.gaze_left_x,pose.gaze_left_y,pose.blink_left),
            ((14,15,16,17),appearance.iris_right,pose.gaze_right_x,pose.gaze_right_y,pose.blink_right)):
            # A abertura acompanha os vértices deformados. A íris conserva proporção
            # mesmo durante piscadas; a máscara é que oculta o globo ocular.
            def eye(patch, contour):
                d=ImageDraw.Draw(patch)
                d.rectangle((0,0,*patch.size),fill=appearance.sclera)
                x0,y0=contour.min(axis=0);x1,y1=contour.max(axis=0)
                w,h=x1-x0,y1-y0
                radius=max(1.,w*.26*appearance.iris_size)
                cx=(x0+x1)/2+gx*intensity*w*.30;cy=(y0+y1)/2+gy*intensity*h*.36
                d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),fill=iris,outline="#392c29",width=max(1,round(radius*.08)))
                r=radius*appearance.pupil_size
                d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=appearance.pupil)
                q=max(.7,r*.25)
                d.ellipse((cx-r*.35-q,cy-r*.4-q,cx-r*.35+q,cy-r*.4+q),fill="#ffffff")
            outline=p[list(indices)]
            # Fecha pela própria malha; a pele amostrada do entorno cobre o restante
            # da abertura quando a pálpebra se aproxima do limite.
            closure=max(0.,min(1.,(blink*motion_scale-.65)/.35))
            _feature(image,outline,eye)
            if closure:
                lo=outline.min(axis=0);hi=outline.max(axis=0)
                sample=(round((lo[0]+hi[0])/2),max(0,round(lo[1]-max(3,(hi[0]-lo[0])*.13))))
                sample=(min(image.width-1,max(0,sample[0])),min(image.height-1,sample[1]))
                skin=image.getpixel(sample)[:3]
                def lid(patch,contour):
                    d=ImageDraw.Draw(patch);d.rectangle((0,0,*patch.size),fill=skin)
                    x0,y0=contour.min(axis=0);x1,y1=contour.max(axis=0);mid=(y0+y1)/2
                    dark=tuple(round(c*.55) for c in skin)
                    d.line((x0,mid,x1,mid),fill=dark,width=max(1,round((x1-x0)*.025)))
                _feature(image,outline,lid,closure)
    if appearance.mouth and pose.mouth_open*motion_scale>.015:
        def mouth(patch,contour):
            d=ImageDraw.Draw(patch)
            d.rectangle((0,0,*patch.size),fill=appearance.cavity)
            x0,y0=contour.min(axis=0);x1,y1=contour.max(axis=0);w,h=x1-x0,y1-y0
            if appearance.teeth:
                d.rounded_rectangle((x0+w*.07,y0-h*.04,x1-w*.07,y0+h*.32),radius=max(1,h*.12),fill=appearance.teeth_color)
                d.rounded_rectangle((x0+w*.15,y1-h*.13,x1-w*.15,y1+h*.02),radius=max(1,h*.06),fill=appearance.teeth_color)
            if appearance.tongue:
                d.ellipse((x0+w*.18,y0+h*.58,x1-w*.18,y1+h*.16),fill=appearance.tongue_color)
        _feature(image,p[[22,23,24,25]],mouth,opacity=min(1.,pose.mouth_open*motion_scale*12))
    return image
