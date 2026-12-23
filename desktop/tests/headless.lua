-- Real LÖVE/LuaJIT core smoke without requesting a window or an audio device.
local M={}
function M.run()
 local Native=require("af.native")
 local Rig=require("af.rig")
 local Project=require("af.project")
 local Audio=require("af.audio")
 local src=love.image.newImageData(180,220,"rgba8")
 src:mapPixel(function(x,y)return x/180,y/220,.5,1 end)
 local output=love.image.newImageData(180,220,"rgba8")
 local mesh=Native.prepare(assert(Rig.mesh(Rig.default())))
 Native.deform(mesh,{mouth_open=.9,turn=.2,smile=.4},1,180/220)
 Native.warp(mesh,src,output);assert(src:getString()~=output:getString())
 local png=src:encode("png"):getString()
 local p=Project.new(png,"Teste",180,220)
 local l=Project.active(p)
 local wav=Audio.wav(string.rep("\0",32000),16000,1)
 p.metadata.timeline=Audio.timeline(wav,l);p.entries["audio/voice.wav"]=wav;p.version=6
 local dir=love.filesystem.getSaveDirectory()
 assert(love.filesystem.createDirectory("qa"))
 local path=dir.."/qa/headless.af2d";Native.save(path,Project.save(p,Native.crc))
 local reloaded=Project.load(Native.read(path,640*1024*1024),Native.crc)
 assert(reloaded.metadata.timeline.lip.duration==1 and #reloaded.metadata.layers[1].face_rig.points==26)
 love.filesystem.remove("qa/headless.af2d")
 return "PASS Lua/LOVE headless native smoke"
end
return M
