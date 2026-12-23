-- Original 26 controls from AnimaFace2D; normalized source-image coordinates.
local M={}
local defaults={{.23,.33},{.50,.16},{.77,.33},{.28,.71},{.50,.86},{.72,.71},
 {.30,.36},{.43,.35},{.57,.35},{.70,.36},{.29,.44},{.36,.42},{.43,.44},{.36,.46},
 {.57,.44},{.64,.42},{.71,.44},{.64,.46},{.50,.40},{.44,.59},{.50,.57},{.56,.59},
 {.40,.68},{.50,.66},{.60,.68},{.50,.70}}
local boundary={{0,0},{.5,0},{1,0},{1,.5},{1,1},{.5,1},{0,1},{0,.5}}
local all={};for i=1,26 do all[i]=i end
M.groups={
 {name="Rosto inteiro",ids=all}, {name="Contorno",ids={1,2,3,6,5,4},closed=true},
 {name="Sobrancelha E",ids={7,8},pair=4},{name="Sobrancelha D",ids={9,10},pair=3},
 {name="Olho E",ids={11,12,13,14},closed=true,pair=6},{name="Olho D",ids={15,16,17,18},closed=true,pair=5},
 {name="Nariz",ids={19,20,21,22}},{name="Boca",ids={23,24,25,26},closed=true},
}
M.mirrorIndex={[1]=3,[3]=1,[4]=6,[6]=4,[7]=10,[10]=7,[8]=9,[9]=8,[11]=17,[17]=11,[12]=16,[16]=12,[13]=15,[15]=13,[14]=18,[18]=14,[20]=22,[22]=20,[23]=25,[25]=23}
function M.copy(p)
 local out={};for i,v in ipairs(p) do out[i]={v[1],v[2]} end;return out
end
function M.default()return M.copy(defaults)end
function M.bounds(points,ids)
 local x1,y1,x2,y2=1,1,0,0
 for _,i in ipairs(ids) do local p=points[i];x1=math.min(x1,p[1]);y1=math.min(y1,p[2]);x2=math.max(x2,p[1]);y2=math.max(y2,p[2]) end
 return x1,y1,x2,y2,(x1+x2)/2,(y1+y2)/2
end
function M.valid(points)
 if type(points)~="table" or #points~=26 then return false,"O rosto precisa de 26 pontos." end
 for i,p in ipairs(points) do
  if type(p)~="table" or #p~=2 then return false,"Ponto inválido." end
  for d=1,2 do local v=p[d];if type(v)~="number" or v~=v or v<.002 or v>.998 then return false,"Mantenha as guias dentro da imagem." end end
  for j=1,i-1 do local q=points[j];if (p[1]-q[1])^2+(p[2]-q[2])^2<1e-6 then return false,"Separe as guias sobrepostas." end end
 end
 return true
end
-- Transform relative to original drag snapshot, not incremental mouse events.
-- Rotation/aspect in pixels prevents elliptical distortion on non-square photos.
function M.transform(points,group,dx,dy,sx,sy,angle,aspect,mirror)
 local ids=M.groups[group].ids
 local _,_,_,_,cx,cy=M.bounds(points,ids);local out=M.copy(points)
 local c,s=math.cos(angle),math.sin(angle)
 for _,i in ipairs(ids) do
  local p=points[i];local x,y=(p[1]-cx)*sx*aspect,(p[2]-cy)*sy
  out[i]={cx+(x*c-y*s)/aspect+dx,cy+x*s+y*c+dy}
 end
 if mirror and M.groups[group].pair then
  for _,i in ipairs(ids) do local j=M.mirrorIndex[i];if j then out[j]={points[j][1]-(out[i][1]-points[i][1]),points[j][2]+out[i][2]-points[i][2]} end end
 end
 local ok,err=M.valid(out);if not ok then return nil,err end
 return out
end
function M.movePoint(points,index,x,y,mirror)
 local out=M.copy(points);local old=points[index];out[index]={x,y}
 local j=mirror and M.mirrorIndex[index]
 if j then out[j]={points[j][1]-(x-old[1]),points[j][2]+y-old[2]} end
 local ok,err=M.valid(out);if not ok then return nil,err end;return out
end
local function area(a,b,c)return (b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1])end
local function contains(a,b,c,p)
 local ax,ay=a[1]-p[1],a[2]-p[2];local bx,by=b[1]-p[1],b[2]-p[2];local cx,cy=c[1]-p[1],c[2]-p[2]
 local det=(ax*ax+ay*ay)*(bx*cy-by*cx)-(bx*bx+by*by)*(ax*cy-ay*cx)+(cx*cx+cy*cy)*(ax*by-ay*bx)
 return det>1e-13
end
-- Bowyer-Watson Delaunay, only 34 vertices, recomputed on confirmed edits.
function M.mesh(points)
 local ok,err=M.valid(points);if not ok then return nil,err end
 local p=M.copy(points);for _,v in ipairs(boundary) do p[#p+1]={v[1],v[2]} end
 p[35]={-16,-16};p[36]={16,-16};p[37]={0,16}
 local tris={{35,36,37}}
 for i=1,34 do
  local edges,keep={},{}
  local function edge(a,b)
   local key=math.min(a,b)..":"..math.max(a,b)
   if edges[key] then edges[key].count=edges[key].count+1 else edges[key]={a,b,count=1} end
  end
  for _,t in ipairs(tris) do
   if contains(p[t[1]],p[t[2]],p[t[3]],p[i]) then edge(t[1],t[2]);edge(t[2],t[3]);edge(t[3],t[1]) else keep[#keep+1]=t end
  end
  local keys={};for k in pairs(edges)do keys[#keys+1]=k end;table.sort(keys)
  for _,k in ipairs(keys)do local e=edges[k];if e.count==1 then
   local a,b=e[1],e[2];local ar=area(p[a],p[b],p[i]);if math.abs(ar)>1e-12 then if ar<0 then a,b=b,a end;keep[#keep+1]={a,b,i} end
  end end
  tris=keep
 end
 local out,used,sum={},{},0
 for _,t in ipairs(tris)do if t[1]<=34 and t[2]<=34 and t[3]<=34 then
  local ar=area(p[t[1]],p[t[2]],p[t[3]]);if ar<1e-9 then return nil,"Triângulo degenerado: afaste as guias." end
  sum=sum+ar/2;for _,i in ipairs(t)do used[i]=true end;out[#out+1]=t
 end end
 for i=1,34 do if not used[i]then return nil,"Ponto sem triangulação." end end
 if #out~=58 or math.abs(sum-1)>1e-8 then return nil,"A malha não cobre toda a imagem." end
 for i=37,35,-1 do p[i]=nil end
 return {points=p,triangles=out}
end

-- Smooth visual guides through the very same editable control points.
-- Sampled Catmull-Rom is presentation only; the native triangulation stays unchanged.
function M.curve(points,ids,closed)
 local out={};local n=#ids
 if n<3 then for _,i in ipairs(ids)do out[#out+1]=points[i]end;return out end
 local function at(i)
  if closed then return points[ids[(i-1)%n+1]] end
  return points[ids[math.max(1,math.min(n,i))]]
 end
 for i=1,closed and n or n-1 do
  local a,b,c,d=at(i-1),at(i),at(i+1),at(i+2)
  for j=0,7 do
   local t=j/8;local q={}
   for k=1,2 do q[k]=.5*((2*b[k])+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t)end
   out[#out+1]=q
  end
 end
 out[#out+1]=at(closed and 1 or n)
 return out
end
return M
