-- Small JSON codec with bounded recursion and explicit array/null representation.
local M={null={}};local arraymt={}
function M.array(t)return setmetatable(t or {},arraymt)end
local escapes={['"']='\\"',['\\']='\\\\',['\b']='\\b',['\f']='\\f',['\n']='\\n',['\r']='\\r',['\t']='\\t'}
local function quote(s)return '"'..s:gsub('[%z\1-\31\\"]',function(c)return escapes[c]or string.format("\\u%04x",c:byte())end)..'"'end
local function encode(x,depth)
 if depth>64 then error("JSON muito profundo")end
 local t=type(x)
 if x==M.null then return "null" elseif t=="nil"then return "null" elseif t=="boolean"then return tostring(x) elseif t=="number"then
  assert(x==x and x~=math.huge and x~=-math.huge,"Número JSON inválido");return string.format("%.17g",x)
 elseif t=="string"then return quote(x) elseif t=="table"then
  local a={}
  if getmetatable(x)==arraymt or #x>0 then for i=1,#x do a[i]=encode(x[i],depth+1)end;return "["..table.concat(a,",").."]" end
  local keys={};for k in pairs(x)do assert(type(k)=="string","Chave JSON inválida");keys[#keys+1]=k end;table.sort(keys)
  for _,k in ipairs(keys)do a[#a+1]=quote(k)..":"..encode(x[k],depth+1)end;return "{"..table.concat(a,",").."}"
 end
 error("Tipo JSON inválido")
end
function M.encode(x)return encode(x,0)end
local function utf8(n)
 if n<128 then return string.char(n)elseif n<2048 then return string.char(192+math.floor(n/64),128+n%64)
 elseif n<65536 then return string.char(224+math.floor(n/4096),128+math.floor(n/64)%64,128+n%64)
 else return string.char(240+math.floor(n/262144),128+math.floor(n/4096)%64,128+math.floor(n/64)%64,128+n%64)end
end
function M.decode(s)
 assert(type(s)=="string"and #s<=16*1024*1024,"JSON acima do limite")
 local i=1
 local function ws()local _,j=s:find("^[ \t\r\n]*",i);i=j+1 end
 local function str()
  assert(s:sub(i,i)=='"',"Texto JSON esperado");i=i+1;local parts={}
  while true do
   local pos=s:find('[%z\1-\31"\\]',i);assert(pos,"Texto JSON incompleto")
   parts[#parts+1]=s:sub(i,pos-1);i=pos+1;local ch=s:sub(pos,pos)
   if ch=='"'then return table.concat(parts)end
   assert(ch=='\\',"Caractere de controle JSON")
   local e=s:sub(i,i);i=i+1
   local map={['"']='"',['\\']='\\',['/']='/',b='\b',f='\f',r='\r',n='\n',t='\t'}
   if e=="u"then
    local hex=s:sub(i,i+3);assert(hex:match("^%x%x%x%x$"),"Unicode JSON inválido");local n=tonumber(hex,16);i=i+4
    if n>=0xd800 and n<=0xdbff then
     assert(s:sub(i,i+1)=="\\u","Unicode incompleto");local lo=tonumber(s:sub(i+2,i+5),16);assert(lo and lo>=0xdc00 and lo<=0xdfff,"Unicode inválido");i=i+6;n=65536+(n-0xd800)*1024+lo-0xdc00
    end
    assert(n<0xd800 or n>0xdfff,"Unicode inválido");parts[#parts+1]=utf8(n)
   else assert(map[e],"Escape JSON inválido");parts[#parts+1]=map[e]end
  end
 end
 local parse
 parse=function(d)
  assert(d<=64,"JSON muito profundo");ws();local c=s:sub(i,i)
  if c=='"'then return str()elseif c=="{"or c=="["then
   local obj=c=="{";local close=obj and "}"or"]";local out=obj and {}or M.array();i=i+1;ws()
   if s:sub(i,i)==close then i=i+1;return out end
   local count=0
   while true do
    count=count+1;assert(count<=100000,"JSON contém entradas demais");ws()
    if obj then local k=str();ws();assert(s:sub(i,i)==":","JSON espera ':'");i=i+1;assert(out[k]==nil,"Chave JSON duplicada");out[k]=parse(d+1)
    else out[#out+1]=parse(d+1)end
    ws();local token=s:sub(i,i);i=i+1;if token==close then return out end;assert(token==",","JSON espera ','")
   end
  elseif s:sub(i,i+3)=="true"then i=i+4;return true
  elseif s:sub(i,i+4)=="false"then i=i+5;return false
  elseif s:sub(i,i+3)=="null"then i=i+4;return M.null
  else
   local n=s:match("^-?%d+%.?%d*[eE]?[%+%-]?%d*",i);assert(n and #n>0 and not n:match("^%-?0%d"),"Número JSON inválido")
   assert(not n:match("%.$"),"Número JSON inválido");local v=tonumber(n);assert(v and v==v and math.abs(v)<math.huge,"Número JSON inválido");i=i+#n;return v
  end
 end
 local out=parse(0);ws();assert(i>#s,"Dados após JSON");return out
end
return M
