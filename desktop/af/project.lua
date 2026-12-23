local json=require("af.json")
local zip=require("af.zip")
local rig=require("af.rig")
local M={}
local formats={PNG="png",JPEG="jpg",BMP="bmp",WEBP="webp"}
local function time()return os.date("!%Y-%m-%dT%H:%M:%S+00:00")end
local function id(bytes)
 return love.data.encode("string","hex",love.data.hash("sha256",bytes..tostring(love.timer.getTime())..tostring(love.math.random()))):sub(1,32)
end
local function path(asset)
 assert(type(asset.id)=="string"and #asset.id==32 and asset.id:match("^[0-9a-f]+$")and formats[asset.format],"Imagem de projeto inválida")
 return "assets/"..asset.id.."."..formats[asset.format]
end
function M.new(data,name,w,h)
 local asset={id=id(data),original_name=name,format="PNG",width=w,height=h}
 local layer={id=id(data),name=name,asset_id=asset.id,adjustments={},face_rig={points=rig.default()}}
 return {metadata={name=name,created_at=time(),modified_at=time(),characters=json.array(),assets=json.array({asset}),layers=json.array({layer})},entries={[path(asset)]=data},version=3,active=1}
end
function M.load(bytes,crc)
 local entries=zip.unpack(bytes,crc)
 local manifest=json.decode(entries["manifest.json"]);local metadata=json.decode(entries["project.json"])
 assert(manifest.format=="af2d"and type(manifest.format_version)=="number"and manifest.format_version>=1 and manifest.format_version<=8,"Versão de projeto incompatível")
 assert(type(metadata.name)=="string"and type(metadata.layers)=="table"and type(metadata.assets)=="table","Projeto inválido")
 assert(#metadata.layers<=2048 and #metadata.assets<=510,"Projeto grande demais")
 local assets,ids={},{}
 for _,a in ipairs(metadata.assets)do assert(not assets[a.id]and entries[path(a)],"Imagem ausente ou repetida");assets[a.id]=a end
 local active
 for i,l in ipairs(metadata.layers)do
  assert(type(l.id)=="string"and not ids[l.id]and assets[l.asset_id],"Camada inválida");ids[l.id]=true
  if l.face_rig then assert(rig.mesh(l.face_rig.points));active=active or i end
  if metadata.timeline and metadata.timeline.layer_id==l.id then active=i end
 end
 assert(#metadata.layers>0,"Projeto sem imagem")
 if metadata.timeline then
  assert(entries["audio/voice.wav"]and metadata.timeline.lip and ids[metadata.timeline.layer_id],"Timeline inválida")
  local hash=love.data.encode("string","hex",love.data.hash("sha256",entries["audio/voice.wav"]))
  assert(hash==metadata.timeline.audio_sha256,"Áudio do projeto está corrompido")
 end
 return {metadata=metadata,entries=entries,version=manifest.format_version,active=active or 1}
end
function M.active(p)
 local l=assert(p.metadata.layers[p.active]);for _,a in ipairs(p.metadata.assets)do
  if l.asset_id==a.id then return l,a,p.entries[path(a)]end
 end;error("Imagem não localizada")
end
function M.save(p,crc)
 p.metadata.modified_at=time()
 p.version=math.max(3,p.version)
 local appearance=false
 for _,l in ipairs(p.metadata.layers)do if l.face_rig and l.face_rig.appearance then appearance=true end end
 if appearance then p.version=math.max(p.version,4)end
 if p.metadata.timeline then p.version=math.max(p.version,5)end
 p.entries["manifest.json"]=json.encode({format="af2d",format_version=p.version,app="AnimaFace2D",app_version="0.2.0"})
 p.entries["project.json"]=json.encode(p.metadata)
 return zip.pack(p.entries,crc)
end
function M.setPoints(p,points)
 local layer=M.active(p)
 layer.face_rig=layer.face_rig or {}
 layer.face_rig.points=rig.copy(points)
end
-- Original source-space fitting is safe even for preexisting masks and adjustments;
-- do not silently replace or flatten unsupported legacy data.
function M.previewLimitations(p)
 local l=M.active(p);local a=l.adjustments or {};local out={}
 if #p.metadata.layers>1 then out[#out+1]="A prévia mostra somente a camada ativa."end
 if l.mask then out[#out+1]="Máscara anterior preservada, mas não aplicada nesta prévia."end
 if a.crop and a.crop~=json.null or (a.rotation_degrees or 0)~=0 or a.flip_horizontal or a.flip_vertical or (a.scale_percent or 100)~=100 or (a.brightness or 0)~=0 or (a.contrast or 0)~=0 or (a.saturation or 0)~=0 or (a.opacity_percent or 100)~=100 then out[#out+1]="Ajustes anteriores preservados; o encaixe usa a imagem original."end
 if p.metadata.timeline and ((p.metadata.timeline.direction and #p.metadata.timeline.direction>0)or (p.metadata.timeline.motion_clips and #p.metadata.timeline.motion_clips>0)or (p.metadata.timeline.clips and #p.metadata.timeline.clips>0)) then out[#out+1]="Direção/movimentos anteriores preservados; prévia parcial."end
 return out
end
return M
