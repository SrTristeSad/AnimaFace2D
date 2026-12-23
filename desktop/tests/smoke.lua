local M={}
local Rig=require("af.rig")
local Native=require("af.native")
local Project=require("af.project")
local View=require("af.view")
local Images=require("af.images")
local Audio=require("af.audio")
local Pose=require("af.pose")
local JSON=require("af.json")
function M.run(S,a,report)
 local data=love.image.newImageData(180,220,"rgba8")
 data:mapPixel(function(x,y)
  local inside=((x-90)/76)^2+((y-110)/100)^2<1
  if not inside then return 0,0,0,0 end
  return x/180,y/220,.55,1
 end)
 local raw=data:encode("png"):getString()
 a.import(raw,"Teste.png")
 assert(S.renderer and S.project and S.mode=="fit"and #S.history.value==26)
 local function screenshot(suffix)
  local g=love.graphics;local w,h=g.getDimensions();local canvas=g.newCanvas(w,h,{format="rgba8",dpiscale=1})
  g.setCanvas({canvas,stencil=true});love.draw();g.setCanvas()
  Native.save(report..suffix..".png",canvas:newImageData():encode("png"):getString());canvas:release()
 end
 screenshot(".fit")
 -- Draw the real editor, exercise pointer drag and undo/redo.
 love.draw()
 local c=S.handles.center;local before=S.history.value[1][1]
 love.mousepressed(c[1],c[2],1);love.mousemoved(c[1]+8,c[2]+4);love.mousereleased(c[1]+8,c[2]+4,1)
 assert(S.history.value[1][1]>before,"group drag did not move")
 a.undo();assert(S.history.value[1][1]==before);a.redo();assert(S.history.value[1][1]>before)
 a.commit(assert(Rig.transform(S.history.value,5,0,0,1.1,1.1,.08,180/220,true)))
 local original=S.renderer.preview:getString()
 a.switch("animate");S.pose={mouth_open=.8,tilt=.3,brows=.5};S.renderer:frame(S.pose,1)
 assert(S.renderer.output:getString()~=original,"Native raster did not animate")
 local layer=Project.active(S.project);layer.face_rig.appearance=View.copyAppearance({eyes=true,mouth=true})
 love.draw()
 local png=S.renderer:export(S.pose,1,layer.face_rig.appearance);assert(Images.dimensions(png)==180)
 local wav=Audio.wav(string.rep("\0",16000*2),16000,1)
 local tl=Audio.timeline(wav,layer);Audio.addKey(tl.expressions,.25,{smile=.5},1);assert(#tl.expressions==1)
 tl.has_lips=true;tl.motion.mode="talk";tl.lip.segments=JSON.array({{start=0,["end"]=.7,phone="manual",viseme="AI"}})
 S.project.metadata.timeline=tl;S.project.entries["audio/voice.wav"]=wav;S.project.version=6
 local bytes=Project.save(S.project,Native.crc);local restored=Project.load(bytes,Native.crc)
 assert(restored.metadata.timeline.lip.segments[1].viseme=="AI")
 assert(restored.metadata.layers[1].face_rig.appearance.eyes)
 a.activate(restored,nil);assert(S.audio and math.abs(S.duration-1)<.001)
 a.switch("animate");a.seek(.4);assert(S.pose.mouth_open>.7)
 screenshot(".animate")
 S.dirty=false
end
return M
