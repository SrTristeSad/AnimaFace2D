-- LuaJIT FFI, not a Python extension. The DLL is shipped beside the source app.
local ffi=require("ffi")
ffi.cdef[[
 int af_version(void);
 int af_deform(const double*,int,const int32_t*,int,const double*,int,double,double,double*,int);
 int af_warp(const uint8_t*,size_t,const double*,const double*,int,const int32_t*,int,int,int,uint8_t*,size_t);
 uint32_t af_crc32(const uint8_t*,size_t);
 int af_dialog(int,char*,size_t);
 int af_file_size(const char*,uint64_t*);
 int af_file_read(const char*,uint8_t*,size_t);
 int af_file_save(const char*,const uint8_t*,size_t);
]]
local root=love.filesystem.isFused() and love.filesystem.getSourceBaseDirectory() or love.filesystem.getSource()
local filename=love.system.getOS()=="Windows" and "af_face.dll" or "libaf_face.so"
local lib=ffi.load(root.."/native/"..filename)
assert(lib.af_version()==1,"Biblioteca facial incompatível.")
local M={keys={"mouth_open","smile","brows","blink_left","blink_right","turn","tilt","mouth_round","mouth_wide"}}
function M.prepare(mesh)
 local self={mesh=mesh,src=ffi.new("double[68]"),dest=ffi.new("double[68]"),indices=ffi.new("int32_t[192]"),pose=ffi.new("double[9]")}
 for i,p in ipairs(mesh.points)do self.src[2*(i-1)]=p[1];self.src[2*(i-1)+1]=p[2]end
 for i,t in ipairs(mesh.triangles)do for j=1,3 do self.indices[3*(i-1)+j-1]=t[j]-1 end end
 self.n=#mesh.triangles*3;return self
end
function M.deform(m,pose,intensity,aspect)
 for i,k in ipairs(M.keys)do m.pose[i-1]=pose[k] or 0 end
 assert(lib.af_deform(m.src,68,m.indices,m.n,m.pose,9,intensity,aspect,m.dest,68)==1,"Pose ou malha inválida.")
 local out={};for i=1,34 do out[i]={tonumber(m.dest[2*(i-1)]),tonumber(m.dest[2*(i-1)+1])} end;return out
end
function M.warp(m,src,out)
 local w,h=src:getDimensions()
 assert(out:getWidth()==w and out:getHeight()==h,"Tamanho da saída inválido.")
 assert(lib.af_warp(ffi.cast("const uint8_t*",src:getFFIPointer()),src:getSize(),m.src,m.dest,68,m.indices,m.n,w,h,ffi.cast("uint8_t*",out:getFFIPointer()),out:getSize())==1,"Falha na rasterização facial.")
end
function M.crc(s)return tonumber(lib.af_crc32(s,#s))end

function M.dialog(kind)
 local out=ffi.new("char[131072]")
 if lib.af_dialog(kind,out,131072)==1 then return ffi.string(out) end
end
function M.read(path,limit)
 local size=ffi.new("uint64_t[1]")
 assert(lib.af_file_size(path,size)==1,"Arquivo inacessível ou acima do limite.")
 local n=tonumber(size[0]);assert(n>0 and n<=limit,"Arquivo vazio ou acima do limite.")
 local data=love.data.newByteData(n)
 assert(lib.af_file_read(path,ffi.cast("uint8_t*",data:getFFIPointer()),n)==1,"Erro de leitura.")
 return data:getString()
end
function M.save(path,bytes)
 assert(lib.af_file_save(path,bytes,#bytes)==1,"Não foi possível gravar o arquivo.")
end
return M
