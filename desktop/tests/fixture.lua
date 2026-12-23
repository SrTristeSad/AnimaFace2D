package.path="desktop/?.lua;"..package.path
local r=require("af.rig");local m=assert(r.mesh(r.default()))
for _,p in ipairs(m.points)do print(p[1],p[2])end
for _,t in ipairs(m.triangles)do print(t[1]-1,t[2]-1,t[3]-1)end
