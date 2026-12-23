local Native=require("af.native")
local Images=require("af.images")
local View=require("af.view")
local M={}
function M.new(source,mesh)
 local self={source=source}
 self.original=love.graphics.newImage(source);self.original:setFilter("linear","linear")
 self.preview=Images.preview(source,self.original,768)
 self.output=love.image.newImageData(self.preview:getWidth(),self.preview:getHeight(),"rgba8")
 self.texture=love.graphics.newImage(self.preview);self.model=Native.prepare(mesh)
 self.points=mesh.points;self.texture:setFilter("linear","linear")
 function self:mesh(m) self.model=Native.prepare(m);self.points=m.points;self.last=nil end
 function self:frame(pose,intensity)
  local a={tostring(intensity)};for _,k in ipairs(Native.keys)do a[#a+1]=string.format("%.7f",pose[k]or 0)end
  local key=table.concat(a,",");if self.last==key then return end
  local w,h=self.source:getDimensions()
  self.points=Native.deform(self.model,pose,intensity,w/h)
  Native.warp(self.model,self.preview,self.output);self.texture:replacePixels(self.output);self.last=key
 end
 function self:export(pose,intensity,appearance)
  local w,h=self.source:getDimensions();assert(w*h<=16000000,"Exportação Lua limitada a 16 MP.")
  local points=Native.deform(self.model,pose,intensity,w/h)
  local data=love.image.newImageData(w,h,"rgba8");Native.warp(self.model,self.source,data)
  if appearance and (appearance.eyes or appearance.mouth)then
   local tex=love.graphics.newImage(data);local canvas=love.graphics.newCanvas(w,h,{format="rgba8",dpiscale=1})
   love.graphics.push("all");love.graphics.setCanvas({canvas,stencil=true});love.graphics.clear(0,0,0,0);love.graphics.setBlendMode("replace");love.graphics.setColor(1,1,1,1);love.graphics.draw(tex)
   View.components(points,appearance,pose,0,0,w,h);love.graphics.setCanvas();love.graphics.pop()
   data=canvas:newImageData();canvas:release();tex:release()
  end
  -- af_deform also changes the FFI destination buffer; next preview must regenerate.
  self.last=nil
  return data:encode("png"):getString()
 end
 return self
end
return M
