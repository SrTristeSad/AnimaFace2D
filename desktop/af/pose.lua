local M={}
M.names={"Neutra","Felicidade","Tristeza","Raiva","Medo","Surpresa","Nojo"}
M.expressions={
 Neutra={},Felicidade={smile=.83,brows=.16,blink_left=.17,blink_right=.17,mouth_wide=.34},
 Tristeza={smile=-.65,brows=.38,blink_left=.22,blink_right=.22,gaze_left_y=.22,gaze_right_y=.22,tilt=.12},
 Raiva={smile=-.57,brows=-.82,blink_left=.28,blink_right=.28,mouth_wide=.20},
 Medo={smile=-.36,brows=.88,mouth_open=.28,mouth_wide=.65,tilt=-.14},
 Surpresa={brows=.95,mouth_open=.65,mouth_round=.75},
 Nojo={smile=-.85,brows=-.35,blink_left=.48,blink_right=.30,mouth_open=.12,mouth_wide=.16,turn=.16}}
M.keys={"mouth_open","smile","brows","blink_left","blink_right","turn","tilt","mouth_round","mouth_wide","gaze_left_x","gaze_left_y","gaze_right_x","gaze_right_y"}
local positive={mouth_open=true,blink_left=true,blink_right=true,mouth_round=true,mouth_wide=true}
local shapes={REST={},MBP={},FV={mouth_open=.16,mouth_wide=.20},AI={mouth_open=.78,mouth_wide=.25},EE={mouth_open=.30,mouth_wide=.85},O={mouth_open=.58,mouth_round=.70},U={mouth_open=.28,mouth_round=1},L={mouth_open=.37,mouth_wide=.2},TH={mouth_open=.25,mouth_wide=.30},CH={mouth_open=.32,mouth_round=.35},CONS={mouth_open=.20,mouth_wide=.18}}
function M.mix(a,b)
 local p={};for _,k in ipairs(M.keys)do p[k]=math.max(positive[k]and 0 or -1,math.min(1,(a[k]or 0)+(b[k]or 0)))end;return p
end
function M.blend(a,b,t)
 t=math.max(0,math.min(1,t));t=t*t*(3-2*t)
 local p={};for _,k in ipairs(M.keys)do p[k]=(a[k]or 0)*(1-t)+(b[k]or 0)*t end;return p
end
function M.interpolate(keys,t)
 if not keys or #keys==0 then return {}end
 local i=1;while i<=#keys and keys[i].time<=t do i=i+1 end
 if i==1 then return M.blend({},keys[1].pose,t/math.max(.00001,keys[1].time))end
 if i>#keys then return keys[#keys].pose end
 local a,b=keys[i-1],keys[i]
 return M.blend(a.pose,b.pose,(t-a.time)/math.max(.00001,b.time-a.time))
end
function M.viseme(lip,t)
 local seg=lip and lip.segments or {}
 local lo,hi=1,#seg
 while lo<=hi do local i=math.floor((lo+hi)/2);local s=seg[i];if t<s.start then hi=i-1 elseif t>=s["end"]then lo=i+1 else
  local target=shapes[s.viseme]or {}
  local prev,nxt=seg[i-1],seg[i+1]
  if prev and math.abs(prev["end"]-s.start)<1e-6 then local edge=math.min(.045,(s["end"]-s.start)*.35,(prev["end"]-prev.start)*.35);if edge>0 and t-s.start<edge then return M.blend(shapes[prev.viseme]or {},target,.5+.5*(t-s.start)/edge),s.viseme end end
  if nxt and math.abs(nxt.start-s["end"])<1e-6 then local edge=math.min(.045,(s["end"]-s.start)*.35,(nxt["end"]-nxt.start)*.35);if edge>0 and s["end"]-t<edge then return M.blend(target,shapes[nxt.viseme]or {},.5*(1-(s["end"]-t)/edge)),s.viseme end end
  return target,s.viseme
 end end
 return {},"REST"
end
function M.timeline(tl,t,mode)
 if not tl then return {}end
 local l,v=M.viseme(tl.lip,t);l=M.blend({},l,tl.intensity or 1)
 if mode=="listen"then l={}end
 if mode=="lip"then return l end
 local e,m=M.interpolate(tl.expressions,t),M.interpolate(tl.movements,t)
 local out=M.mix(M.mix(e,m),l)
 if mode~="listen" and v~="REST"then
  for _,k in ipairs({"mouth_open","mouth_round","mouth_wide"})do out[k]=l[k]or 0 end
 end

 local settings=tl.motion or {}
 if mode~="lip" then
  local levels=tl.voice and tl.voice.levels or {}
  local n=math.floor(t*20)+1
  local v=levels[n]or 0;local strength=settings.strength or .65
  local energy=math.max(0,v-(settings.threshold or .12))
  local blink=(settings.blink~=false)and math.max(0,1-math.abs((t%3.73)-3.55)/.10)or 0
  local movement={turn=math.sin(t*1.7)*(.06+energy*.22)*strength*(settings.head or 1),
   tilt=math.sin(t*1.12)*(.04+energy*.14)*strength*(settings.head or 1),brows=energy*.45*strength*(settings.brows or 1),
   blink_left=blink,blink_right=blink,gaze_left_x=math.sin(t*.83)*.2*strength,gaze_right_x=math.sin(t*.83)*.2*strength}
  out=M.mix(out,movement)
 end
 return out
end
return M
