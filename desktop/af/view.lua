local Rig=require("af.rig")
local M={}
M.appearance={eyes=false,mouth=false,iris_left="#5c788b",iris_right="#5c788b",sclera="#eee9e5",pupil="#222024",cavity="#321820",teeth_color="#fff2de",tongue_color="#d26c76",iris_size=.72,pupil_size=.42,teeth=true,tongue=true}
function M.copyAppearance(a)
 local out={};for k,v in pairs(M.appearance)do if a and a[k]~=nil then out[k]=a[k]else out[k]=v end end;return out
end
local function color(s,default)
 if type(s)~="string"or not s:match("^#%x%x%x%x%x%x$")then s=default end
 love.graphics.setColor(tonumber(s:sub(2,3),16)/255,tonumber(s:sub(4,5),16)/255,tonumber(s:sub(6,7),16)/255,1)
end
-- Draw virtual components inside their fitted regions, using the same deformed vertices.
function M.components(points,appearance,pose,x,y,w,h)
 if not appearance then return end
 local a=M.copyAppearance(appearance);local g=love.graphics
 local function pt(i)return x+points[i][1]*w,y+points[i][2]*h end
 local function shapeFor(ids)
  local shape={};local curve=Rig.curve(points,ids,true)
  for i=1,#curve-1 do local v=curve[i];shape[#shape+1]=x+v[1]*w;shape[#shape+1]=y+v[2]*h end
  return shape
 end
 local function eye(ids,side)
  local ax,ay=pt(ids[1]);local bx,by=pt(ids[3]);local tx,ty=pt(ids[2]);local lx,ly=pt(ids[4])
  local ex,ey=(ax+bx)/2,(ty+ly)/2
  local ew,eh=math.abs(bx-ax)*.5,math.abs(ly-ty)*.5
  if ew<.5 or eh<.7 then return end
  local shape=shapeFor(ids)
  g.stencil(function()g.polygon("fill",shape)end,"replace",1,false)
  g.setStencilTest("equal",1);color(a.sclera,M.appearance.sclera);g.polygon("fill",shape)
  local iris=math.max(1,math.min(ew,eh)*math.max(.1,math.min(1,tonumber(a.iris_size)or .72)))
  local ix=ex+(pose["gaze_"..side.."_x"]or 0)*ew*.45;local iy=ey+(pose["gaze_"..side.."_y"]or 0)*eh*.35
  color(a["iris_"..side],M.appearance["iris_"..side]);g.circle("fill",ix,iy,iris)
  color(a.pupil,M.appearance.pupil);g.circle("fill",ix,iy,iris*math.max(.1,math.min(1,tonumber(a.pupil_size)or .42)))
  g.setColor(1,1,1,.85);g.circle("fill",ix-iris*.22,iy-iris*.24,math.max(.6,iris*.13));g.setStencilTest()
 end
 if a.eyes then eye({11,12,13,14},"left");eye({15,16,17,18},"right")end
 if a.mouth and (pose.mouth_open or 0)>.025 then
  local ax,ay=pt(23);local tx,ty=pt(24);local bx,by=pt(25);local lx,ly=pt(26);local shape=shapeFor({23,24,25,26})
  g.stencil(function()g.polygon("fill",shape)end,"replace",1,false);g.setStencilTest("equal",1)
  color(a.cavity,M.appearance.cavity);g.polygon("fill",shape)
  local ww=math.abs(bx-ax);local hh=math.abs(ly-ty)
  if a.tongue then color(a.tongue_color,M.appearance.tongue_color);g.ellipse("fill",(ax+bx)/2,ly-hh*.12,ww*.26,hh*.21)end
  if a.teeth then color(a.teeth_color,M.appearance.teeth_color);g.rectangle("fill",math.min(ax,bx),ty,ww,hh*.25,1,1)end
  g.setStencilTest()
 end
 g.setColor(1,1,1,1)
end
return M
