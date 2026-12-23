local M={}
local function be(s,i,n)
 assert(i>=1 and i+n-1<=#s,"Cabeçalho de imagem truncado");local v=0
 for j=0,n-1 do v=v*256+s:byte(i+j)end;return v
end
local function le(s,i,n)local v=0;for j=n-1,0,-1 do v=v*256+assert(s:byte(i+j),"Imagem truncada")end;return v end
function M.dimensions(s)
 local w,h
 if s:sub(1,8)=="\137PNG\r\n\26\n"and s:sub(13,16)=="IHDR"then w,h=be(s,17,4),be(s,21,4)
 elseif s:sub(1,2)=="BM"then
  local header=le(s,15,4)
  if header==12 then w,h=le(s,19,2),le(s,21,2)
  elseif header>=40 then w,h=le(s,19,4),le(s,23,4);if h>=2147483648 then h=4294967296-h end end
 elseif s:sub(1,2)=="\255\216"then
  local i=3
  while i<#s do
   assert(s:byte(i)==255,"JPEG inválido");while s:byte(i)==255 do i=i+1 end;local mark=s:byte(i);i=i+1
   if not mark or mark==218 or mark==217 then break end
   if mark~=1 and not(mark>=208 and mark<=215)then
    local len=be(s,i,2);assert(len>=2 and i+len<=#s+1,"JPEG inválido")
    if mark>=192 and mark<=207 and mark~=196 and mark~=200 and mark~=204 then h,w=be(s,i+3,2),be(s,i+5,2);break end
    i=i+len
   end
  end
 end
 assert(w and h and w>=2 and h>=2 and w<=8192 and h<=8192 and w*h<=40000000,"Imagem inválida ou acima do limite (PNG, JPEG, BMP; até 8192 px/40 MP)")
 return w,h
end
function M.decode(s,name)
 local w,h=M.dimensions(s)
 local d=love.image.newImageData(love.filesystem.newFileData(s,name or "image.png"))
 assert(d:getWidth()==w and d:getHeight()==h,"Dimensões da imagem inconsistentes")
 -- Rasterizer takes RGBA8; convert unusual formats through a canvas.
 if d:getFormat()~="rgba8"then
  local img=love.graphics.newImage(d)
  local canvas=love.graphics.newCanvas(w,h,{format="rgba8",dpiscale=1})
  love.graphics.push("all");love.graphics.setCanvas(canvas);love.graphics.setBlendMode("replace");love.graphics.setColor(1,1,1,1);love.graphics.draw(img);love.graphics.setCanvas();love.graphics.pop()
  d=canvas:newImageData();canvas:release();img:release()
 end
 return d
end
function M.preview(data,image,maxside)
 local w,h=data:getDimensions();local scale=math.min(1,maxside/math.max(w,h))
 if scale==1 then return data end
 local a,b=math.max(2,math.floor(w*scale+.5)),math.max(2,math.floor(h*scale+.5))
 local canvas=love.graphics.newCanvas(a,b,{format="rgba8",dpiscale=1})
 love.graphics.push("all");love.graphics.setCanvas(canvas);love.graphics.clear(0,0,0,0)
 love.graphics.setBlendMode("replace");love.graphics.setColor(1,1,1,1);love.graphics.draw(image,0,0,0,a/w,b/h);love.graphics.setCanvas();love.graphics.pop()
 local out=canvas:newImageData();canvas:release();return out
end
return M
