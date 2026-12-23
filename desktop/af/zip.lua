-- Bounded ZIP32 container. Read only known project entries; no filesystem extraction.
local M={}
local function le(n,k)local t={};for i=1,k do t[i]=string.char(n%256);n=math.floor(n/256)end;return table.concat(t)end
local function u(s,i,k)
 assert(i>=1 and i+k-1<=#s,"ZIP truncado");local n=0;for j=k-1,0,-1 do n=n*256+s:byte(i+j)end;return n
end
local MiB=1024*1024
local function limit(name)
 if name=="manifest.json" or name=="project.json"then return 16*MiB end
 if name=="audio/voice.wav"then return 96*MiB end
 local id,ext=name:match("^assets/([0-9a-f]+)%.([a-z]+)$")
 if id and #id==32 and (ext=="png"or ext=="jpg"or ext=="bmp"or ext=="webp")then return 64*MiB end
 error("Entrada de projeto não reconhecida: "..name)
end
function M.pack(entries,crc)
 local localparts,central,offset,count,total={},{},0,0,0
 local names={};for name in pairs(entries)do names[#names+1]=name end;table.sort(names)
 assert(#names<=512,"Entradas demais")
 for _,name in ipairs(names)do
  local data=entries[name];assert(type(data)=="string"and #data<=limit(name),"Entrada grande demais")
  total=total+#data;assert(total<=640*MiB,"Projeto grande demais")
  local hash=le(crc(data),4);local sizes=le(#data,4):rep(2)
  local head="PK\3\4"..le(20,2)..le(0,2):rep(3)..le(33,2)..hash..sizes..le(#name,2)..le(0,2)..name
  localparts[#localparts+1]=head;localparts[#localparts+1]=data
  central[#central+1]="PK\1\2"..le(20,2):rep(2)..le(0,2):rep(3)..le(33,2)..hash..sizes..le(#name,2)..le(0,2):rep(4)..le(0,4)..le(offset,4)..name
  offset=offset+#head+#data;count=count+1
 end
 local dir=table.concat(central)
 return table.concat(localparts)..dir.."PK\5\6"..le(0,2):rep(2)..le(count,2):rep(2)..le(#dir,4)..le(offset,4)..le(0,2)
end
function M.inspect(s)
 assert(#s>=22 and #s<=640*MiB,"Tamanho de projeto inválido")
 local e
 for i=#s-21,math.max(1,#s-65556),-1 do if s:sub(i,i+3)=="PK\5\6"and i+21+u(s,i+20,2)==#s then e=i;break end end
 assert(e,"Diretório ZIP ausente")
 local count=u(s,e+10,2);local size=u(s,e+12,4);local offset=u(s,e+16,4)
 assert(u(s,e+4,4)==0 and u(s,e+8,2)==count and count<=512 and size<=MiB and offset+size==e-1,"Diretório ZIP inválido")
 local entries,total,pos={},0,offset+1
 for _=1,count do
  assert(s:sub(pos,pos+3)=="PK\1\2","Entrada ZIP inválida")
  local flags=u(s,pos+8,2);local method=u(s,pos+10,2);local crc=u(s,pos+16,4)
  local zipped,raw=u(s,pos+20,4),u(s,pos+24,4)
  local n,x,c=u(s,pos+28,2),u(s,pos+30,2),u(s,pos+32,2);local off=u(s,pos+42,4)+1
  assert(n>0 and n<=100 and (flags==0 or flags==2048) and (method==0 or method==8) and u(s,pos+34,2)==0,"ZIP não suportado")
  local name=s:sub(pos+46,pos+45+n);assert(not entries[name]and raw<=limit(name),"Entrada duplicada ou acima do limite")
  total=total+raw;assert(total<=640*MiB and off+30<=offset,"Projeto excede limites")
  assert(s:sub(off,off+3)=="PK\3\4"and u(s,off+6,2)==flags and u(s,off+8,2)==method and u(s,off+14,4)==crc and u(s,off+18,4)==zipped and u(s,off+22,4)==raw,"Cabeçalho ZIP divergente")
  local ln,lx=u(s,off+26,2),u(s,off+28,2);local start=off+30+ln+lx
  assert(ln==n and s:sub(off+30,off+29+ln)==name and start+zipped-1<=offset,"Entrada ZIP fora dos limites")
  assert(method~=0 or zipped==raw,"Entrada ZIP inconsistente")
  entries[name]={size=raw,crc=crc,first=off,last=start+zipped-1}
  pos=pos+46+n+x+c;assert(pos<=e,"Diretório ZIP truncado")
 end
 assert(pos==e and entries["manifest.json"]and entries["project.json"],"Metadados ausentes")
 local intervals={};for _,v in pairs(entries)do intervals[#intervals+1]=v end;table.sort(intervals,function(a,b)return a.first<b.first end)
 for i=2,#intervals do assert(intervals[i].first>intervals[i-1].last,"Entradas ZIP sobrepostas")end
 return entries
end
function M.unpack(bytes,crc)
 local entries=M.inspect(bytes);local data=love.filesystem.newFileData(bytes,"import.af2d")
 local mount="__af2d_read";assert(love.filesystem.mount(data,mount,false),"Projeto ilegível")
 local ok,result=pcall(function()
  local out={}
  for name,e in pairs(entries)do
   local raw=love.filesystem.read(mount.."/"..name,e.size+1)
   assert(raw and #raw==e.size and crc(raw)==e.crc,"Entrada de projeto corrompida")
   out[name]=raw
  end
  return out
 end)
 love.filesystem.unmount(data)
 if not ok then error(result)end;return result
end
return M
