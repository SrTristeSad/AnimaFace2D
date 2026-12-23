-- CI must terminate on bootstrap errors instead of leaving LÖVE's error screen open.
for _,v in pairs(arg or {})do
 if v=="--self-test"or v=="--headless-test"then
  love.errorhandler=function(message)
   io.stderr:write(debug.traceback(tostring(message),2).."\n")
   os.exit(1)
  end
  break
 end
end
for _,v in pairs(arg or {})do
 if v=="--headless-test"then
  function love.load(args)
   love.filesystem.setIdentity("AnimaFace2D-QA")
   local Native=require("af.native")
   local ok,result=xpcall(function()return require("tests.headless").run()end,debug.traceback)
   local out=args[2]or "headless-smoke.txt"
   Native.save(out,tostring(result));print(result)
   love.event.quit(ok and 0 or 1)
  end
  return
 end
end
local Rig=require("af.rig")
local History=require("af.history")
local Project=require("af.project")
local JSON=require("af.json")
local Images=require("af.images")
local Pose=require("af.pose")
local View=require("af.view")
local Native=require("af.native")
local Renderer=require("af.renderer")
local Audio=require("af.audio")
local g=love.graphics
local S={mode="fit",step=1,group=1,fine=false,mirror=false,zoom=1,panX=0,panY=0,
 pose={},expression="Neutra",strength=1,play=false,time=0,duration=0,buttons={},msg="Importe uma imagem PNG, JPEG ou BMP para começar.",tab="expressions"}
local colors={bg={.105,.125,.145},panel={.155,.18,.205},line={.24,.28,.31},text={.9,.93,.94},muted={.63,.70,.73},accent={.31,.81,.71},stage={.21,.24,.27},selected={.18,.35,.35},warn={1,.73,.37}}
local function color(k,a)local c=type(k)=="table"and k or colors[k];g.setColor(c[1],c[2],c[3],a or 1)end
local function rect(k,x,y,w,h,r)color(k);g.rectangle("fill",x,y,w,h,r or 0,r or 0)end
local function text(s,x,y,k,font)color(k or"text");g.setFont(font or S.font);g.print(tostring(s),x,y)end
local function para(s,x,y,w,k,font)color(k or"muted");g.setFont(font or S.small);g.printf(s,x,y,w)end
local function notify(s)S.msg=s end
local function safe(f,...)
 local ok,err=pcall(f,...);if not ok then notify(tostring(err):gsub("^.-:%d+: ",""));print("AnimaFace2D: "..tostring(err))end;return ok
end
local function button(label,x,y,w,h,action,selected,disabled)
 local mx,my=love.mouse.getPosition();local hover=mx>=x and my>=y and mx<x+w and my<y+h
 rect(selected and"selected"or hover and not disabled and"line"or{.19,.215,.24},x,y,w,h,5)
 if selected then color("accent");g.rectangle("line",x+.5,y+.5,w-1,h-1,5,5)end
 color(disabled and"muted"or selected and"accent"or"text",disabled and .5 or 1)
 g.setFont(S.font);g.printf(label,x+4,y+(h-S.font:getHeight())/2,w-8,"center")
 if not disabled then S.buttons[#S.buttons+1]={x=x,y=y,w=w,h=h,action=action}end
end
local function slide(label,x,y,w,val,action,lo,hi)
 lo,hi=lo or 0,hi or 1
 text(label,x,y,"muted",S.small);color("text");g.setFont(S.small);g.printf(string.format("%d%%",val*100),x,y,w,"right")
 rect("line",x,y+23,w,5,3);rect("accent",x,y+23,w*(val-lo)/(hi-lo),5,3)
 color("accent");g.circle("fill",x+w*(val-lo)/(hi-lo),y+25,6)
 S.buttons[#S.buttons+1]={x=x,y=y+14,w=w,h=24,action=function(mx)action(math.max(lo,math.min(hi,lo+(mx-x)/w*(hi-lo))));S.slider={x=x,w=w,lo=lo,hi=hi,action=action}end}
end
local function stop()
 S.play=false;if S.audio then S.audio:pause()end
end
local function setRig(points)
 local mesh=assert(Rig.mesh(points));S.renderer:mesh(mesh);Project.setPoints(S.project,points);S.dirty=true
end
local function resetView()S.zoom=1;S.panX=0;S.panY=0 end
local function commit(points)
 local mesh,err=Rig.mesh(points)
 if not mesh then notify(err);return false end
 S.history:commit(points);S.renderer:mesh(mesh);Project.setPoints(S.project,points);S.dirty=true;return true
end
local function undo()
 if S.history and S.history:back()then setRig(S.history.value);notify("Ajuste desfeito.")end
end
local function redo()
 if S.history and S.history:forward()then setRig(S.history.value);notify("Ajuste refeito.")end
end
local function activate(project,path)
 local l,a,bytes=Project.active(project);local source=Images.decode(bytes,a.original_name)
 assert(source:getWidth()==a.width and source:getHeight()==a.height,"Imagem não corresponde ao projeto.")
 local points=l.face_rig and l.face_rig.points or Rig.default()
 local mesh=assert(Rig.mesh(points));local rend=Renderer.new(source,mesh)
 -- Prepare before modifying the currently open document.
 local audio,duration
 if project.metadata.timeline then
  local tl=project.metadata.timeline
  duration=tl.lip.duration
  assert(type(duration)=="number"and duration>0 and duration<=180,"Duração inválida")
  -- A multi-clip bank must not be played as if it were the assembled timeline.
  if not tl.clips or #tl.clips==0 then audio=love.audio.newSource(love.filesystem.newFileData(project.entries["audio/voice.wav"],"voice.wav"),"stream") end
 end
 stop();if S.audio then S.audio:release()end
 S.project=project;S.path=path;S.renderer=rend;S.history=History.new(Rig.copy,points)
 S.mode="fit";S.step=1;S.group=1;S.fine=false;S.mirror=false;S.drag=nil;S.dirty=false
 S.pose={};S.expression="Neutra";S.audio=audio;S.duration=duration or 0;S.time=0
 resetView()
 local warnings=Project.previewLimitations(project)
 if project.metadata.timeline and project.metadata.timeline.clips and #project.metadata.timeline.clips>0 then warnings[#warnings+1]="Banco de clipes preservado; reprodução ainda não migrada."end
 S.warnings=warnings
 notify("Encaixe o rosto inteiro. Depois ajuste as regiões separadamente.")
end
local function importImage(bytes,name)
 assert(#bytes<=64*1024*1024,"Imagem acima do limite de 64 MiB.")
 local data=Images.decode(bytes,name);local w,h=data:getDimensions()
 local png=data:encode("png"):getString();assert(#png<=64*1024*1024,"PNG de origem acima do limite.")
 local p=Project.new(png,name:gsub("%.[^.]+$",""),w,h);activate(p,nil);S.dirty=true
end
local function loadBytes(bytes,name,path)
 if name:lower():match("%.af2d$")then activate(Project.load(bytes,Native.crc),nil);notify("Projeto aberto. Salvar criará uma cópia, preservando o original.")
 else importImage(bytes,name)end
end
local function recoveryPath()assert(love.filesystem.createDirectory("recovery"),"Diretório de recuperação indisponível.");return love.filesystem.getSaveDirectory().."/recovery/recovery.af2d"end
local function clearRecovery()if love.filesystem.getInfo("recovery/recovery.af2d")then love.filesystem.remove("recovery/recovery.af2d")end end
local function confirmReplace(fn)
 if S.dirty then
  local choice=love.window.showMessageBox("Alterações não salvas","Descartar a edição atual?",{"Descartar","Cancelar"},"warning",true)
  if choice~=1 then return end
  clearRecovery()
 end
 fn()
end
local function choose(kind)
 if love.system.getOS()~="Windows"then notify("Arraste a imagem ou o projeto para a janela.");return end
 local path=Native.dialog(kind)
 if path then confirmReplace(function()loadBytes(Native.read(path,kind==1 and 640*1024*1024 or 64*1024*1024),path:match("[^/\\]+$")or path,path)end)end
end
local function save(as)
 if not S.project then return end
 local path=not as and S.path
 if not path then
  if love.system.getOS()=="Windows"then path=Native.dialog(2)
  else love.filesystem.createDirectory("projects");path=love.filesystem.getSaveDirectory().."/projects/Personagem-"..os.date("%Y%m%d-%H%M%S")..".af2d" end
 end
 if not path then return end
 if not path:lower():match("%.af2d$")then path=path..".af2d"end
 Native.save(path,Project.save(S.project,Native.crc));S.path=path;S.dirty=false;clearRecovery();notify("Projeto salvo: "..path)
end
local function appearance()
 local layer=Project.active(S.project);return layer.face_rig and layer.face_rig.appearance
end
local function setAppearance(key,v)
 local l=Project.active(S.project);l.face_rig=l.face_rig or {points=Rig.copy(S.history.value)}
 local a=View.copyAppearance(l.face_rig.appearance);a[key]=v;l.face_rig.appearance=a;S.dirty=true
end
local function export()
 if #S.warnings>0 then notify("Exportação bloqueada: o projeto contém recursos anteriores ainda não renderizados nesta interface.");return end
 local path
 if love.system.getOS()=="Windows"then path=Native.dialog(3)
 else assert(love.filesystem.createDirectory("exports"),"Diretório de exportação indisponível.");path=love.filesystem.getSaveDirectory().."/exports/quadro-"..os.date("%Y%m%d-%H%M%S")..".png"end
 if not path then return end;if not path:lower():match("%.png$")then path=path..".png"end
 local bytes=S.renderer:export(S.pose,S.strength,appearance());Native.save(path,bytes);notify("PNG exportado: "..path)
end
local function stageRect()
 local w,h=g.getDimensions();local bottom=S.mode=="fit"and 70 or 166
 return 220,60,w-220-258,h-60-bottom
end
local function layoutImage()
 local x,y,w,h=stageRect();local iw,ih=S.renderer.source:getDimensions()
 local scale=math.min((w-62)/iw,(h-62)/ih)*S.zoom
 return x+w/2-iw*scale/2+S.panX,y+h/2-ih*scale/2+S.panY,iw*scale,ih*scale
end
local function points()return S.drag and S.drag.points or S.history.value end
local function fittingGuides()
 local x,y,w,h=layoutImage();local p=points();local function px(i)return x+p[i][1]*w,y+p[i][2]*h end
 for j=2,#Rig.groups do
  local group=Rig.groups[j];local line={}
  local route=Rig.curve(p,group.ids,group.closed)
  for _,v in ipairs(route)do line[#line+1]=x+v[1]*w;line[#line+1]=y+v[2]*h end
  color((S.group==j or S.group==1)and"accent"or"muted",.96);g.setLineWidth(S.group==j and 2.5 or 1.4);g.line(line)
 end
 local ids=Rig.groups[S.group].ids
 local x1,y1,x2,y2,cx,cy=Rig.bounds(p,ids)
 local ax,ay,bx,by=x+x1*w,y+y1*h,x+x2*w,y+y2*h
 local pad=10;ax,ay,bx,by=ax-pad,ay-pad,bx+pad,by+pad
 color("accent");g.setLineWidth(1);g.rectangle("line",ax,ay,bx-ax,by-ay,3,3)
 local cxpx=x+cx*w
 S.handles={box={ax,ay,bx,by},size={{ax,ay},{bx,ay},{bx,by},{ax,by}},rotate={cxpx,ay-22},center={x+cx*w,y+cy*h}}
 g.line(cxpx,ay,cxpx,ay-22);g.circle("fill",cxpx,ay-22,5)
 for _,v in ipairs(S.handles.size)do rect("accent",v[1]-4,v[2]-4,8,8,1)end
 if S.fine then
  for i=1,#p do
   local a,b=px(i);color("bg");g.circle("fill",a,b,5)
   color("accent");g.circle("fill",a,b,3.5)
  end
 end
end
local function drawStage()
 local sx,sy,sw,sh=stageRect();rect("stage",sx,sy,sw,sh)
 if not S.renderer then
  para("Importe um rosto frontal",sx+20,sy+sh/2-32,sw-40,"text",S.title)
  g.setFont(S.small);color("muted");g.printf("Arraste uma foto ou ilustração para esta área.",sx+15,sy+sh/2+8,sw-30,"center")
  return
 end
 g.setScissor(sx,sy,sw,sh)
 local x,y,w,h=layoutImage()
 -- checkerboard under the actual image, not a baked background.
 local step=16;local x0=math.max(sx,x);local y0=math.max(sy,y);local x1=math.min(sx+sw,x+w);local y1=math.min(sy+sh,y+h)
 if x1>x0 and y1>y0 then
  local ix0=math.floor((x0-x)/step);local iy0=math.floor((y0-y)/step)
  for ix=ix0,math.floor((x1-x)/step)do for iy=iy0,math.floor((y1-y)/step)do
   rect((ix+iy)%2==0 and {.30,.33,.35}or{.37,.40,.42},x+ix*step,y+iy*step,math.min(step,x+w-(x+ix*step)),math.min(step,y+h-(y+iy*step)))
  end end
 end
 color({1,1,1})
 if S.mode=="fit"then g.draw(S.renderer.original,x,y,0,w/S.renderer.original:getWidth(),h/S.renderer.original:getHeight());fittingGuides()
 else
  local t=S.renderer.texture;g.draw(t,x,y,0,w/t:getWidth(),h/t:getHeight());View.components(S.renderer.points,appearance(),S.pose,x,y,w,h)
 end
 g.setScissor()
end
local function switch(mode)
 if not S.project then return end
 stop();S.mode=mode;S.drag=nil;S.pose={};S.expression="Neutra";S.renderer.last=nil
 if mode=="animate"then notify("Escolha uma expressão ou teste os movimentos.")else notify("Ajuste as guias. A imagem original não será alterada.")end
end

local function attachAudio(raw)
 assert(S.project,"Importe um personagem primeiro.")
 local l=Project.active(S.project)
 if S.project.metadata.timeline then
  assert(love.window.showMessageBox("Substituir áudio","A trilha atual e suas chaves serão substituídas. Salve uma cópia primeiro.",{"Substituir","Cancelar"},"warning",true)==1,"Operação cancelada")
 end
 local tl=Audio.timeline(raw,l);l.face_rig=l.face_rig or {points=Rig.copy(S.history.value)}
 local audio=love.audio.newSource(love.filesystem.newFileData(raw,"voice.wav"),"stream")
 stop();if S.audio then S.audio:release()end
 S.audio=audio;S.project.metadata.timeline=tl;S.project.entries["audio/voice.wav"]=raw;S.project.version=math.max(S.project.version,6);S.duration=tl.lip.duration;S.time=0;S.dirty=true
 S.warnings=Project.previewLimitations(S.project)
 notify("Áudio anexado. Modo Escutar; análise fonética automática ainda não migrada.")
end
local function audioImport()
 if love.system.getOS()=="Windows"then local p=Native.dialog(4);if p then attachAudio(Native.read(p,96*1024*1024))end
 else notify("Arraste um WAV PCM 16 bits na janela.")end
end
local function recording()
 if S.recording then
  local r=S.recording;local d=r.device:getData();if d then r.parts[#r.parts+1]=d:getString()end
  r.device:stop();S.recording=nil
  local pcm=table.concat(r.parts);assert(#pcm>0,"Nenhum áudio capturado.");attachAudio(Audio.wav(pcm,16000,1))
 else
  local devices=love.audio.getRecordingDevices();assert(devices[1],"Nenhum microfone disponível.")
  assert(devices[1]:start(16000*2,16000,16,1),"Microfone indisponível.")
  S.recording={device=devices[1],parts={},start=love.timer.getTime()};notify("Gravando pelo microfone. Clique novamente para parar.")
 end
end
local manualShapes={"REST","MBP","FV","AI","EE","O","U","L","TH","CH","CONS"}
local function addViseme(v)
 local tl=S.project.metadata.timeline;assert(tl and S.time<S.duration,"Posicione na trilha de áudio.")
 local start=math.floor(S.time*30)/30;local finish=math.min(S.duration,start+.12)
 local seg=JSON.array()
 for _,s in ipairs(tl.lip.segments or{})do
  if s["end"]<=start or s.start>=finish then seg[#seg+1]=s
  else
   if s.start<start then seg[#seg+1]={start=s.start,["end"]=start,phone=s.phone,viseme=s.viseme}end
   if s["end"]>finish then seg[#seg+1]={start=finish,["end"]=s["end"],phone=s.phone,viseme=s.viseme}end
  end
 end
 seg[#seg+1]={start=start,["end"]=finish,phone="manual",viseme=v};table.sort(seg,function(a,b)return a.start<b.start end)
 tl.lip.segments=seg;tl.has_lips=true;tl.motion=tl.motion or {};tl.motion.mode="talk";S.project.version=math.max(S.project.version,6);S.dirty=true;notify("Visema manual inserido: "..v)
end

local function drawSidebar()
 local w,h=g.getDimensions();rect("panel",0,60,220,h-60);rect("panel",w-258,60,258,h-60)
 text(S.mode=="fit"and"Configurar rosto"or"Animar personagem",16,76,"text",S.title)
 if not S.project then
  para("1. Importe uma imagem frontal.\n\n2. Encaixe as guias do rosto.\n\n3. Teste expressões e movimentos.",16,120,188)
  return
 end
 if S.mode=="fit"then
  local steps={"Encaixe geral","Olhos e sobrancelhas","Nariz e boca"}
  for i,n in ipairs(steps)do
   button(i..". "..n,12,115+(i-1)*43,196,36,function()
    S.step=i;S.group=({1,5,8})[i];S.fine=false
   end,S.step==i)
  end
  local hints={"Arraste a caixa para posicionar o rosto inteiro. Puxe os cantos para redimensionar. A alça de cima gira as guias.","Encaixe cada olho e sobrancelha como uma região. Ative Espelhar para ajustar os dois lados juntos.","Posicione o nariz e a boca. Use o ajuste fino apenas para detalhes."}
  para(hints[S.step],16,251,190,"muted")
  text("Navegação",16,340,"text",S.small)
  para("Roda: zoom\nBotão do meio: mover imagem\nR: restaurar visualização\nCtrl+Z / Ctrl+Y: histórico",16,365,190)
  local groups= S.step==1 and {1,2} or S.step==2 and {5,6,3,4}or {7,8}
  text("Regiões",w-242,78,"text",S.title)
  for i,id in ipairs(groups)do button(Rig.groups[id].name,w-246,114+(i-1)*37,234,32,function()S.group=id end,S.group==id)end
  local y=114+#groups*37+14
  button("Ajuste fino: "..(S.fine and"ligado"or"desligado"),w-246,y,234,34,function()S.fine=not S.fine end,S.fine)
  button("Espelhar: "..(S.mirror and"ligado"or"desligado"),w-246,y+42,234,34,function()S.mirror=not S.mirror end,S.mirror)
  button("Restaurar guias",w-246,y+84,234,34,function()if love.window.showMessageBox("Restaurar guias","Voltar à configuração inicial do rosto?",{"Restaurar","Cancelar"},"warning",true)==1 then commit(Rig.default())end end)
  if #S.warnings>0 then para(table.concat(S.warnings,"\n"),w-242,y+132,226,"warn")end
 else
  text("Expressões",w-242,78,"text",S.title)
  for i,n in ipairs(Pose.names)do button(n,w-246,111+(i-1)*33,234,28,function()stop();S.expression=n;S.pose=Pose.expressions[n]end,S.expression==n)end
  slide("Intensidade",w-240,350,222,S.strength,function(v)S.strength=v end)
  text("Testar regiões",w-242,396,"text",S.small)
  button("Piscar",w-246,417,112,30,function()stop();S.blinkStart=love.timer.getTime()end)
  button("Abrir boca",w-126,417,114,30,function()stop();S.pose={mouth_open=.85};S.expression=""end)
  button("Inclinar",w-246,454,112,30,function()stop();S.pose={tilt=.75,turn=.35};S.expression=""end)
  button("Olhar",w-126,454,114,30,function()stop();S.pose={gaze_left_x=.75,gaze_right_x=.75};S.expression=""end)
  local a=appearance()or View.appearance
  text("Olhos e boca virtuais",16,130,"text",S.small)
  button("Olhos: "..(a.eyes and"virtuais"or"originais"),12,154,196,35,function()setAppearance("eyes",not a.eyes)end,a.eyes)
  button("Boca: "..(a.mouth and"virtual"or"original"),12,196,196,35,function()setAppearance("mouth",not a.mouth)end,a.mouth)
  if a.eyes then
   slide("Tamanho da íris",16,242,188,a.iris_size or .72,function(v)setAppearance("iris_size",v)end,.1,1)
   slide("Tamanho da pupila",16,291,188,a.pupil_size or .42,function(v)setAppearance("pupil_size",v)end,.1,1)
   local palette={"#5c788b","#79583c","#62834d","#413735","#9e8d67","#8767a6"}
   for i,c in ipairs(palette)do
    local col={tonumber(c:sub(2,3),16)/255,tonumber(c:sub(4,5),16)/255,tonumber(c:sub(6,7),16)/255}
    local x=16+(i-1)*31;rect(col,x,342,26,26,4);S.buttons[#S.buttons+1]={x=x,y=342,w=26,h=26,action=function()setAppearance("iris_left",c);setAppearance("iris_right",c)end}
   end
  end
  if a.mouth then
   button("Dentes: "..(a.teeth and"sim"or"não"),12,381,196,32,function()setAppearance("teeth",not a.teeth)end,a.teeth)
   button("Língua: "..(a.tongue and"sim"or"não"),12,419,196,32,function()setAppearance("tongue",not a.tongue)end,a.tongue)
  end
  if #S.warnings>0 then para(table.concat(S.warnings,"\n"),16,462,188,"warn")end
  local tl=S.project.metadata.timeline
  if tl then
   local yy=516
   button("Adicionar expressão",12,yy,196,29,function()Audio.addKey(tl.expressions,S.time,S.pose,S.duration);S.dirty=true;notify("Chave de expressão adicionada.")end)
   button("Adicionar movimento",12,yy+34,196,29,function()Audio.addKey(tl.movements,S.time,S.pose,S.duration);S.dirty=true;notify("Chave de movimento adicionada.")end)
  end
 end
end
local function seek(t)
 S.time=math.max(0,math.min(S.duration,t));if S.audio then S.audio:seek(math.min(S.time,math.max(0,S.audio:getDuration()-0.001)))end
 if S.project and S.project.metadata.timeline then S.pose=Pose.timeline(S.project.metadata.timeline,S.time,(S.project.metadata.timeline.motion or {}).mode or"lip");S.expression=""end
end
local function play()
 if not S.audio then notify("Nenhuma trilha de voz reproduzível neste projeto.");return end
 if S.play then stop()else if S.time>=S.duration then seek(0)end;S.audio:play();S.play=true end
end
local function bottom()
 local w,h=g.getDimensions();local y=h-(S.mode=="fit"and 70 or 166)
 rect("bg",220,y,w-220,h-y)
 if S.mode=="fit"then
  if S.project then
   button("Anterior",w-258-224,y+10,96,36,function()if S.step>1 then S.step=S.step-1;S.group=({1,5,8})[S.step]end end,false,S.step==1)
   button(S.step==3 and"Testar rosto"or"Próximo",w-258-122,y+10,112,36,function()if S.step==3 then switch("animate")else S.step=S.step+1;S.group=({1,5,8})[S.step]end end,true)
   text(string.format("Zoom %d%%",S.zoom*100),236,y+18,"muted",S.small)
  end
 else
  button(S.play and"Pausar"or"Reproduzir",232,y+8,110,30,play,false,not S.audio)
  button("|<",348,y+8,34,30,function()stop();seek(S.time-1/30)end,false,S.duration==0)
  button(">|",388,y+8,34,30,function()stop();seek(S.time+1/30)end,false,S.duration==0)
  text(string.format("%05.2f / %05.2f s",S.time,S.duration),432,y+16,"text",S.small)
  button("Áudio",w-258-160,y+8,73,30,audioImport,false,not S.project)
  button(S.recording and"Parar rec."or"Gravar",w-258-82,y+8,72,30,recording,false,not S.project)
  local sx,sw=316,w-258-326
  rect("stage",sx,y+46,sw,82,3);local labels={"Voz","Visemas","Expressões","Movimentos"}
  for i,n in ipairs(labels)do text(n,232,y+46+(i-1)*19,"muted",S.small);color("line");g.line(sx,y+43+i*19,sx+sw,y+43+i*19)end
  if S.duration>0 then
   local tl=S.project.metadata.timeline
   -- Clicking a viseme cell opens a manual selector (keyboard-free).
   local modes={{"Falar","talk"},{"Escutar","listen"},{"Lip","lip"}}
   for i,m in ipairs(modes)do button(m[1],w-246+(i-1)*78,y+9,74,27,function()
    if m[2]~="listen" and tl.has_lips==false then notify("Insira visemas manualmente antes de falar.");return end
    tl.motion=tl.motion or {};tl.motion.mode=m[2];S.project.version=math.max(S.project.version,6);S.dirty=true
   end,(tl.motion or{}).mode==m[2])end
   local function tx(t)return sx+math.max(0,math.min(1,t/S.duration))*sw end
   rect({.20,.37,.37},sx,y+46,sw,17,2)
   local levels=tl.voice and tl.voice.levels or {}
   if #levels>0 then
    color("accent",.85)
    for px=0,math.floor(sw)-1 do local v=levels[math.floor(px/sw*(#levels-1))+1]or 0;local hh=math.min(8,v*8);g.line(sx+px,y+54-hh,sx+px,y+54+hh)end
   end
   for _,v in ipairs(tl.lip.segments or {})do rect({.30,.48,.66},tx(v.start),y+65,math.max(1,tx(v["end"])-tx(v.start)),15,1)end
   for _,k in ipairs(tl.expressions or{})do rect({.66,.43,.65},tx(k.time)-2,y+85,5,13,1)end
   for _,k in ipairs(tl.movements or{})do rect({.64,.57,.26},tx(k.time)-2,y+104,5,13,1)end
   color("accent");g.setLineWidth(1.5);g.line(tx(S.time),y+42,tx(S.time),y+129)
   S.buttons[#S.buttons+1]={x=sx,y=y+46,w=sw,h=82,action=function(mx,my)stop();seek((mx-sx)/sw*S.duration)
    if my>=y+65 and my<y+83 then
     local i=love.window.showMessageBox("Visema manual","Escolha a forma da boca no instante atual.",manualShapes,"info",true)
     if i and manualShapes[i]then addViseme(manualShapes[i]);seek(S.time)end
    end
   end}
  else para("Abra um projeto com áudio para reproduzir a trilha existente.",sx+6,y+65,sw-12)end
 end
 rect("bg",0,h-21,w,21);local status=S.msg or "";g.setFont(S.small);color("muted");g.setScissor(0,h-21,w,21);g.print(status,10,h-19);g.setScissor()
end
function love.draw()
 g.clear(colors.bg);S.buttons={};local w,h=g.getDimensions()
 text("AnimaFace2D",15,18,"text",S.title)
 local x=176
 for _,item in ipairs({{"Importar",function()choose(0)end},{"Abrir",function()choose(1)end},{"Salvar",function()save(false)end},{"Salvar como",function()save(true)end},{"Desfazer",undo},{"Refazer",redo}})do
  local bw=item[1]=="Salvar como"and 112 or 80;button(item[1],x,14,bw,33,item[2],false,(item[1]~="Importar"and item[1]~="Abrir")and not S.project);x=x+bw+5
 end
 button("Encaixe",w-250,14,75,33,function()switch("fit")end,S.mode=="fit",not S.project)
 button("Animar",w-170,14,75,33,function()switch("animate")end,S.mode=="animate",not S.project)
 button("PNG",w-90,14,76,33,export,false,not S.project or S.mode~="animate")
 drawSidebar();drawStage();bottom()
end
local function near(x,y,p)return (x-p[1])^2+(y-p[2])^2<=64 end
function love.mousepressed(x,y,b)
 if b==2 or b==3 then local sx,sy,sw,sh=stageRect();if x>=sx and x<sx+sw and y>=sy and y<sy+sh then S.pan={x=x,y=y,px=S.panX,py=S.panY}end;return end
 if b~=1 then return end
 for i=#S.buttons,1,-1 do local q=S.buttons[i];if x>=q.x and x<q.x+q.w and y>=q.y and y<q.y+q.h then safe(q.action,x,y);return end end
 if not S.renderer or S.mode~="fit"or not S.handles then return end
 local sx,sy,sw,sh=stageRect();if x<sx or x>sx+sw or y<sy or y>sy+sh then return end
 local ix,iy,iw,ih=layoutImage();local p=S.history.value;local handles=S.handles
 local kind,index
 if S.fine then for i,v in ipairs(p)do if near(x,y,{ix+v[1]*iw,iy+v[2]*ih})then kind="point";index=i;break end end end
 if not kind and near(x,y,handles.rotate)then kind="rotate"end
 if not kind then for i,v in ipairs(handles.size)do if near(x,y,v)then kind="scale";index=i;break end end end
 if not kind then
  local a=handles.box
  if x>=a[1]and x<=a[3]and y>=a[2]and y<=a[4]then kind="move"
  else
   -- Select any region by clicking close to its bounds.
   for i=3,#Rig.groups do local x1,y1,x2,y2=Rig.bounds(p,Rig.groups[i].ids)
    if x>=ix+x1*iw-8 and x<=ix+x2*iw+8 and y>=iy+y1*ih-8 and y<=iy+y2*ih+8 then S.group=i;S.step=i<=6 and 2 or 3;return end end
  end
 end
 if kind then S.drag={kind=kind,index=index,x=x,y=y,points=Rig.copy(p),base=Rig.copy(p),layout={ix,iy,iw,ih},center=handles.center,changed=false}end
end
function love.mousemoved(x,y)
 if S.slider then local q=S.slider;q.action(math.max(q.lo,math.min(q.hi,q.lo+(x-q.x)/q.w*(q.hi-q.lo))));return end
 if S.pan then S.panX=S.pan.px+x-S.pan.x;S.panY=S.pan.py+y-S.pan.y;return end
 local d=S.drag;if not d then return end
 local ix,iy,w,h=unpack(d.layout);local cx,cy=unpack(d.center);local p,err
 if d.kind=="point"then p,err=Rig.movePoint(d.base,d.index,(x-ix)/w,(y-iy)/h,S.mirror)
 else
  local dx,dy,sx,sy,angle=0,0,1,1,0
  if d.kind=="move"then dx,dy=(x-d.x)/w,(y-d.y)/h
  elseif d.kind=="scale"then
   sx=math.max(.15,math.min(5,math.abs(x-cx)/math.max(5,math.abs(d.x-cx))))
   sy=math.max(.15,math.min(5,math.abs(y-cy)/math.max(5,math.abs(d.y-cy))))
   if love.keyboard.isDown("lshift","rshift")then sx=(sx+sy)/2;sy=sx end
  elseif d.kind=="rotate"then angle=math.atan2(y-cy,x-cx)-math.atan2(d.y-cy,d.x-cx)end
  p,err=Rig.transform(d.base,S.group,dx,dy,sx,sy,angle,w/h,S.mirror)
 end
 if p then d.points=p;d.changed=true else notify(err)end
end
function love.mousereleased(x,y,b)
 if b==1 then S.slider=nil;if S.drag then local d=S.drag;S.drag=nil;if d.changed then safe(commit,d.points)end end
 else S.pan=nil end
end
function love.wheelmoved(_,dy)
 if not S.renderer then return end;local x,y=love.mouse.getPosition();local sx,sy,sw,sh=stageRect()
 if x<sx or y<sy or x>sx+sw or y>sy+sh then return end
 local ix,iy,iw,ih=layoutImage();local u,v=(x-ix)/iw,(y-iy)/ih
 S.zoom=math.max(.3,math.min(6,S.zoom*1.15^dy));local nx,ny,nw,nh=layoutImage()
 S.panX=S.panX+x-(nx+u*nw);S.panY=S.panY+y-(ny+v*nh)
end
function love.keypressed(k)
 local ctrl=love.keyboard.isDown("lctrl","rctrl")
 if ctrl and k=="z"then safe(undo)elseif ctrl and k=="y"then safe(redo)elseif ctrl and k=="s"then safe(save,love.keyboard.isDown("lshift","rshift"))
 elseif ctrl and k=="o"then safe(choose,1)elseif ctrl and k=="i"then safe(choose,0)
 elseif k=="space"and S.mode=="animate"then play()
 elseif k=="r"then resetView()
 elseif k=="escape"then S.drag=nil;S.slider=nil end
end
function love.filedropped(file)
 safe(function()
  local name=file:getFilename()
  if name:lower():match("%.wav$") then
   assert(file:open("r"),"Áudio inacessível");local n=file:getSize();if n>96*1024*1024 then file:close();error("Áudio grande demais")end
   local raw=file:read(n);file:close();attachAudio(raw);return
  end
  confirmReplace(function()
   assert(file:open("r"),"Não foi possível abrir o arquivo.");local size=file:getSize();local max=name:lower():match("%.af2d$")and 640*1024*1024 or 64*1024*1024
   if size>max then file:close();error("Arquivo acima do limite")end
   local raw=file:read(size);file:close();loadBytes(raw,name:match("[^/\\]+$")or name)
  end)
 end)
end
function love.update(dt)
 S.autosaveClock=(S.autosaveClock or 0)+dt
 if S.autosaveClock>=60 then
  S.autosaveClock=0
  if S.project and S.dirty and not S.drag and not S.play and not S.recording then safe(function()Native.save(recoveryPath(),Project.save(S.project,Native.crc));notify("Cópia de recuperação atualizada.")end)end
 end
 if S.recording then
  local r=S.recording;local d=r.device:getData();if d then r.parts[#r.parts+1]=d:getString()end
  if love.timer.getTime()-r.start>=179 then safe(recording)end
 end
 if S.mode~="animate"or not S.renderer then return end
 if S.play and S.audio then
  S.time=S.audio:tell();if not S.audio:isPlaying()then S.time=S.duration;stop()end
  local tl=S.project.metadata.timeline;S.pose=Pose.timeline(tl,S.time,(tl.motion or{}).mode or"lip")
 end
 if S.blinkStart then
  local t=(love.timer.getTime()-S.blinkStart)/.32
  if t>=1 then S.blinkStart=nil;S.pose={}else S.pose={blink_left=math.sin(math.pi*t),blink_right=math.sin(math.pi*t)}end
 end
 S.renderer:frame(S.pose,S.strength)
end
function love.quit()
 if S.recording then S.recording.device:stop();S.recording=nil end
 if S.dirty then
  local n=love.window.showMessageBox("Alterações não salvas","Fechar sem salvar?",{"Fechar","Cancelar"},"warning",true)
  if n==1 then clearRecovery()end;return n~=1
 end
end
function love.load(args)
 S.font=g.newFont(14);S.small=g.newFont(12);S.title=g.newFont(19)
 g.setDefaultFilter("linear","linear");love.keyboard.setKeyRepeat(true)
 if args and args[1]=="--self-test"then
  love.filesystem.setIdentity("AnimaFace2D-QA")
  local ok,err=xpcall(function()
   print("Renderer:",love.graphics.getRendererInfo())
   require("tests.smoke").run(S,{import=importImage,commit=commit,activate=activate,switch=switch,seek=seek,undo=undo,redo=redo,save=save},args[2]or"lua-smoke.txt")
  end,debug.traceback)
  local out=args[2]or"lua-smoke.txt"
  Native.save(out,ok and"PASS Lua/LOVE native smoke"or tostring(err));S.dirty=false;love.event.quit(ok and 0 or 1)
 elseif love.filesystem.getInfo("recovery/recovery.af2d") then
  local choice=love.window.showMessageBox("Recuperar projeto","Foi encontrada uma cópia de recuperação. Abrir a edição recuperada?",{"Recuperar","Descartar"},"warning",true)
  if choice==1 then safe(function()activate(Project.load(Native.read(recoveryPath(),640*1024*1024),Native.crc),nil);S.dirty=true;notify("Projeto recuperado. Use Salvar para criar um arquivo definitivo.")end)
  elseif choice==2 then clearRecovery()end
 end
end
