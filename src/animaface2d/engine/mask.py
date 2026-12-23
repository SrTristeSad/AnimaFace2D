"""Rasteriza traços só no retângulo afetado; preserva o alfa da imagem de origem."""
from PIL import Image, ImageChops, ImageDraw
from animaface2d.core.mask import LayerMask


def apply_mask(source:Image.Image, mask:LayerMask|None)->Image.Image:
    rgba=source.convert("RGBA")
    if mask is None or not mask.strokes:
        return rgba
    w,h=rgba.size
    alpha=Image.new("L",(w,h),255)
    for stroke in mask.strokes:
        if not stroke.opacity:
            continue
        radius=max(1,round(stroke.radius*min(w,h)))
        pts=[(round(x*(w-1)),round(y*(h-1))) for x,y in stroke.points]
        x0=max(0,min(x for x,y in pts)-radius); y0=max(0,min(y for x,y in pts)-radius)
        x1=min(w,max(x for x,y in pts)+radius+1); y1=min(h,max(y for x,y in pts)+radius+1)
        local=[(x-x0,y-y0) for x,y in pts]
        brush=Image.new("L",(x1-x0,y1-y0))
        draw=ImageDraw.Draw(brush)
        value=round(255*stroke.opacity)
        if len(local)>1:
            draw.line(local,fill=value,width=radius*2,joint="curve")
        for x,y in local:
            draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill=value)
        old=alpha.crop((x0,y0,x1,y1))
        patch=ImageChops.screen(old,brush) if stroke.restore else ImageChops.multiply(old,ImageChops.invert(brush))
        alpha.paste(patch,(x0,y0))
    rgba.putalpha(ImageChops.multiply(rgba.getchannel("A"),alpha))
    return rgba
