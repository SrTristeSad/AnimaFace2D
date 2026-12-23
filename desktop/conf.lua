function love.conf(t)
 t.identity="AnimaFace2D"
 t.version="11.5"
 t.window.title="AnimaFace2D"
 t.window.width=1250;t.window.height=820;t.window.minwidth=980;t.window.minheight=680
 t.window.resizable=true;t.window.vsync=1;t.window.highdpi=true
 t.modules.physics=false;t.modules.joystick=false
 for _,v in pairs(arg or {})do
  if v=="--headless-test"then
   t.window=false;t.modules.graphics=false;t.modules.window=false;t.modules.audio=false
   break
  end
 end
end
