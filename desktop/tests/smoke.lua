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
  local u,v=x/180,y/220
  local function oval(cx,cy,rx,ry)return ((u-cx)/rx)^2+((v-cy)/ry)^2<=1 end
  if not oval(.5,.49,.39,.44)then return 0,0,0,0 end
  if v<.23+.04*math.cos(u*12)then return .18,.16,.15,1 end
  if oval(.36,.44,.073,.023)or oval(.64,.44,.073,.023)then
   if oval(.36,.44,.016,.019)or oval(.64,.44,.016,.019)then return .16,.18,.21,1 end
   return .97,.93,.87,1
  end
  if oval(.365,.355,.072,.011)or oval(.635,.355,.072,.011)then return .24,.17,.14,1 end
  if oval(.5,.58,.025,.018)then return .73,.40,.28,1 end
  if oval(.5,.68,.10,.023)then return .47,.17,.18,1 end
  return .83+u*.10,.56+v*.10,.41+u*.06,1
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
 S.dirty=true;S.play=false;S.autosaveClock=59;love.update(1.1)
 local recovery=Native.read(love.filesystem.getSaveDirectory().."/recovery/recovery.af2d",640*1024*1024)
 assert(Project.load(recovery,Native.crc).metadata.timeline.lip.segments[1].viseme=="AI")
 love.filesystem.remove("recovery/recovery.af2d")
 S.dirty=false
end
return M
