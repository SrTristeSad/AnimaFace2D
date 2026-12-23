-- Offline WAV import; the app never labels an energy estimate as recognized phonemes.
local JSON=require("af.json")
local M={}
local function le(n,k)local s={};for i=1,k do s[i]=string.char(n%256);n=math.floor(n/256)end;return table.concat(s)end
local function u(s,i,n)assert(i+n-1<=#s,"WAV truncado");local v=0;for k=n-1,0,-1 do v=v*256+s:byte(i+k)end;return v end
function M.info(raw)
 assert(#raw>=44 and #raw<=96*1024*1024 and raw:sub(1,4)=="RIFF"and raw:sub(9,12)=="WAVE"and u(raw,5,4)+8==#raw,"WAV inválido")
 local fmt,pcm,i=nil,nil,13
 while i+7<=#raw do
  local name=raw:sub(i,i+3);local len=u(raw,i+4,4);local start=i+8;assert(start+len-1<=#raw,"WAV truncado")
  if name=="fmt "then assert(not fmt and len>=16,"WAV inválido");fmt={code=u(raw,start,2),channels=u(raw,start+2,2),rate=u(raw,start+4,4),bits=u(raw,start+14,2),align=u(raw,start+12,2)}
  elseif name=="data"then assert(not pcm,"WAV inválido");pcm={start=start,size=len}end
  i=start+len+len%2
 end
 assert(fmt and pcm and fmt.code==1 and (fmt.channels==1 or fmt.channels==2)and fmt.rate>=8000 and fmt.rate<=96000 and fmt.bits==16 and fmt.align==fmt.channels*2,"Importe WAV PCM de 16 bits (mono ou estéreo).")
 local frames=pcm.size/fmt.align;assert(frames==math.floor(frames)and frames>0 and frames/fmt.rate<=180,"Áudio deve ter no máximo 180 segundos.")
 fmt.frames=frames;fmt.duration=frames/fmt.rate;fmt.start=pcm.start;fmt.size=pcm.size
 return fmt
end
function M.wav(pcm,rate,channels)
 return "RIFF"..le(36+#pcm,4).."WAVEfmt "..le(16,4)..le(1,2)..le(channels,2)..le(rate,4)..le(rate*channels*2,4)..le(channels*2,2)..le(16,2).."data"..le(#pcm,4)..pcm
end
local function signed(raw,i)local n=raw:byte(i)+raw:byte(i+1)*256;return n>=32768 and n-65536 or n end
function M.levels(raw,info)
 local levels=JSON.array();local n=math.ceil(info.duration*20)
 for j=0,n do
  local first=math.min(info.frames-1,math.floor(j*info.rate/20));local last=math.min(info.frames-1,math.floor((j+1)*info.rate/20))
  local sum,count=0,0
  for k=first,last,4 do local a=info.start+k*info.align;local v=signed(raw,a)/32768
   if info.channels==2 then v=(v+signed(raw,a+2)/32768)/2 end;sum=sum+v*v;count=count+1 end
  levels[#levels+1]=math.min(1,math.sqrt(sum/math.max(1,count))*3)
 end
 return levels
end
function M.timeline(raw,layer)
 local info=M.info(raw)
 local hash=love.data.encode("string","hex",love.data.hash("sha256",raw))
 return {layer_id=layer.id,lip={duration=info.duration,segments=JSON.array()},audio_sha256=hash,fps=30,intensity=1,expressions=JSON.array(),movements=JSON.array(),motion={mode="listen",strength=.65,threshold=.12,smoothing=.65,blink=true,head=1,eyes=1,brows=1},voice={levels=M.levels(raw,info)},has_lips=false}
end
function M.addKey(keys,t,pose,duration)
 assert(t>=0 and t<=duration)
 local p={};for k,v in pairs(pose)do p[k]=v end
 for i,k in ipairs(keys)do if math.abs(k.time-t)<1e-7 then keys[i]={time=t,pose=p};return end end
 keys[#keys+1]={time=t,pose=p};table.sort(keys,function(a,b)return a.time<b.time end)
end
return M
