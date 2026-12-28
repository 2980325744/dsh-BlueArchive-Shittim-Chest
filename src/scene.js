function classroom(models,onTouch){
 const reduced=matchMedia('(prefers-reduced-motion: reduce)')
 const triangles=new Image()
 triangles.src=models.triangle
 const clock=document.createElement('time')
 clock.id='sk-clock'
 clock.innerHTML='<b></b><span></span>'
 let current,previous,fadeTimer
 function vertices(slot){
  const attachment=slot.attachment
  if(attachment instanceof spine.RegionAttachment){
   const points=new Float32Array(8)
   attachment.computeWorldVertices(slot,points,0,2)
   return points
  }
  if(attachment instanceof spine.MeshAttachment){
   const points=new Float32Array(attachment.hullLength)
   attachment.computeWorldVertices(slot,0,points.length,points,0,2)
   return points
  }
 }
 function placeCharacter(host,front){
  const room=host.getBoundingClientRect()
  const card=host.querySelector('[class*="_composerHero"] [class*="_card"],[class*="_composerStack"] [class*="_card"]')?.getBoundingClientRect()
  const right=Math.min(innerWidth,room.right),bottom=Math.min(innerHeight,room.bottom)
  const top=Math.max(0,room.top),height=bottom-top,width=right-Math.max(0,room.left)
  const gap=card?.width?right-card.right:Math.min(width*.26,360)
  let h=Math.min(height*.62,680),x=right-gap/2,y=card?.height?card.top+card.height*.42:top+height*.56
  let w=Math.min(gap-12,h*.58)
  if(card?.width&&gap<Math.min(height*.19,126)){
   const above=card.top-top,below=bottom-card.bottom
   h=Math.min(h,Math.max(above,below)-16,height*.42)
   w=Math.min(width*.34,h*.58)
   x=right-w/2-8
   y=above>=below?card.top-8-h/2:card.bottom+8+h/2
  }
  h=Math.min(h,w*1.9)
  if(w<1||h<1){front.hidden=true;return}
  front.hidden=false
  y=Math.max(top+h/2,Math.min(y,bottom-h/2))
  const style=front.style
  style.left=Math.round(x)+'px'
  style.top=Math.round(y)+'px'
  style.width=Math.floor(w)+'px'
  style.height=Math.floor(h)+'px'
 }
 function closeForeground(item){
  const front=item.front
  if(!front)return
  item.front=null
  document.removeEventListener('keydown',front.keydown,true)
  delete item.host.dataset.skInteraction
  delete item.canvas.dataset.action
  if(!item.closed){
   for(const track of front.tracks)item.state.clearTrack(track.trackIndex)
   item.skeleton.setToSetupPose()
   item.state.apply(item.skeleton)
   item.skeleton.updateWorldTransform(spine.Physics.update)
  }
  disposeView(front)
  item.onForegroundEnd?.()
  item.onForegroundEnd=null
 }
 function pairRole(name){
  if(name.startsWith('G_'))return name.startsWith('G_01_')?'arona':'plana'
  return name.startsWith('F_01_00_')||name.startsWith('F_00_0_')?'plana':'arona'
 }
 function touchAnimation(skeleton,sky,idle,suffix,role){
  const action=skeleton.data.findAnimation(idle+suffix)
  if(sky!=='night'||(idle!=='Idle_03'&&idle!=='Idle_04'))return action
  const timelines=action.timelines.filter(t=>{
   if(t.slotIndex!=null)return pairRole(skeleton.slots[t.slotIndex].data.name)===role
   let bone=skeleton.bones[t.boneIndex]
   if(!bone)return true
   while(bone.parent&&!['Arona_03_00','Arona_04'].includes(bone.parent.data.name))bone=bone.parent
   const plana=['Arona_03_1_hip','Arona_05','Arona_022','Arona_023'].includes(bone.data.name)
   return plana===(role==='plana')
  })
  return new spine.Animation(action.name,timelines,action.duration)
 }
 function characterAt(skeleton,sky,point){
  const bounds=new spine.SkeletonBounds()
  for(let i=skeleton.drawOrder.length-1;i>=0;i--){
   const slot=skeleton.drawOrder[i],attachment=slot.attachment,name=slot.data.name
   if(!attachment||slot.color.a<.1||!slot.bone.active||/desk|chair|shadow|light|_pot/i.test(name))continue
   let bone=slot.bone
   while(bone.parent&&bone.parent.data.name!=='All_Layer')bone=bone.parent
   const layer=bone.data.name
   if(!layer.includes('Arona_'))continue
   const polygon=vertices(slot)
   if(!polygon||!bounds.containsPointPolygon(polygon,point.x,point.y))continue
   if(sky==='day')return layer.startsWith('Back_')?'plana':'arona'
   if(layer==='Arona_04'||layer.startsWith('Arona_03'))return pairRole(name)
   return layer==='Arona_13'?'arona':'plana'
  }
 }
 function disposeView(view){
  view.closed=true
  view.canvas.remove()
  view.fxTexture?.dispose()
  view.atlas?.dispose()
  view.renderer?.dispose()
  view.context?.dispose()
  view.context?.gl?.getExtension('WEBGL_lose_context')?.loseContext()
 }
 function dispose(item){
  if(!item||item.closed)return
  item.closed=true
  closeForeground(item)
  cancelAnimationFrame(item.frame)
  item.host.removeEventListener('pointerup',item.touch)
  disposeView(item)
 }
 async function loadView(item,model){
  const {canvas}=item
  const textures=await Promise.all(model.pages.map(async src=>{
   const img=new Image();img.src=src;await img.decode();return img
  }))
  if(item.closed)return
  const context=item.context=new spine.ManagedWebGLRenderingContext(canvas,{alpha:true,antialias:false})
  if(!context.gl)throw new Error('WebGL unavailable')
  const gl=context.gl
  item.renderer=new spine.SceneRenderer(canvas,context)
  const atlas=item.atlas=new spine.TextureAtlas(model.atlas)
  atlas.pages.forEach((p,i)=>{
   if(typeof WebGL2RenderingContext!=='undefined'&&gl instanceof WebGL2RenderingContext)p.minFilter=spine.TextureFilter.MipMapLinearLinear
   p.setTexture(new spine.GLTexture(context,textures[i]))
  })
  const binary=new spine.SkeletonBinary(new spine.AtlasAttachmentLoader(atlas))
  const data=binary.readSkeletonData(Uint8Array.from(atob(model.binary),c=>c.charCodeAt(0)))
  item.skeleton=new spine.Skeleton(data)
  item.state=new spine.AnimationState(new spine.AnimationStateData(data))
 }
 function updatePose(view,dt){
  const {state,skeleton}=view
  state.update(dt)
  state.apply(skeleton)
  skeleton.update(dt)
  skeleton.updateWorldTransform(spine.Physics.update)
 }
 function bodySlots(skeleton,animation){
  return animation.timelines.filter(t=>t instanceof spine.RGBATimeline)
   .map(t=>skeleton.slots[t.slotIndex])
   .filter(slot=>!/desk|chair|shadow|light|_pot|_water\d*$/i.test(slot.data.name))
 }
 function smooth(t){
  t=Math.max(0,Math.min(t,1))
  return t*t*(3-2*t)
 }
 function sparks(slots){
  const points=[]
  for(const slot of slots){
   if(!slot.attachment||slot.color.a<.1)continue
   const poly=vertices(slot)
   if(!poly)continue
   for(let i=0;i<poly.length;i+=2)points.push([poly[i],poly[i+1]])
  }
  if(!points.length)return []
  return Array.from({length:76},(_,i)=>{
   const [x,y]=points[Math.floor(points.length*(i+.5)/76)]
   return {x,y,dx:Math.random()-.5,dy:Math.random(),delay:Math.random()*.4,size:.3+Math.random()*.7}
  })
 }
 function drawSparks(view,particles,t,role){
  if(t<=0||t>=1||!triangles.naturalWidth)return
  const {renderer,context}=view
  const texture=view.fxTexture??=new spine.GLTexture(context,triangles,true)
  const unit=renderer.camera.viewportHeight
  const color=new spine.Color()
  for(const p of particles){
   const life=(t-p.delay)/.6
   if(life<=0||life>=1)continue
   const a=Math.sin(Math.PI*life),size=p.size*unit*.017*(.35+a*.65)
   const x=p.x+p.dx*life*unit*.22,y=p.y+life*unit*(.035+p.dy*.16)
   const u=p.dx>0?.5:0
   color.set(p.size>.76?1:role==='plana'?.73:.4,p.size>.76?1:role==='plana'?.77:.9,1,a*.94)
   renderer.drawTextureUV(texture,x-size/2,y-size/2,size,size,u,0,u+.5,1,color)
  }
 }
 function render(view,slots,light,particles,t,role){
  const {context:{gl},renderer,skeleton}=view
  gl.clearColor(0,0,0,0)
  gl.clear(gl.COLOR_BUFFER_BIT)
  renderer.begin()
  if(light>0){
   const white=new spine.Color(light,light,light,1)
   for(const slot of slots)slot.darkColor=white
  }
  renderer.drawSkeleton(skeleton,false)
  if(light>0)for(const slot of slots)slot.darkColor=slot.data.darkColor
  if(particles)drawSparks(view,particles,t,role)
  renderer.end()
 }
 function drawRoom(item){
  const {front,host}=item
  if(!front||reduced.matches||front.elapsed>=front.duration+.55){
   render(item)
   return
  }
  const left=front.duration-front.elapsed
  if(left<=.49&&left>0&&host.dataset.skInteraction!=='leaving')host.dataset.skInteraction='leaving'
  if(left<=.39&&!front.leaving)front.leaving=sparks(front.slots)
  const light=left>0?smooth((.49-left)/.28):0
  render(item,front.slots,light,front.leaving,(.39-left)/.94,front.role)
 }
 async function prepareCharacter(front){
  const {canvas,role}=front
  canvas.id='sk-foreground'
  canvas.dataset.role=role
  canvas.setAttribute('aria-hidden','true')
  await loadView(front,models[role])
  if(front.closed)return
  const {skeleton,state}=front
  front.size=new spine.Vector2()
  front.offset=new spine.Vector2()
  skeleton.updateWorldTransform(spine.Physics.update)
  skeleton.getBounds(front.offset,front.size,[])
  state.setAnimation(0,'Idle_01',true)
  if(!reduced.matches){
   for(const [i,suffix] of ['_M','_A'].entries()){
    state.setAnimation(i+1,'Pat_01'+suffix,false)
    state.addAnimation(i+1,'PatEnd_01'+suffix,false,.48)
    state.addEmptyAnimation(i+1,.14,0)
   }
  }
  updatePose(front,0)
  front.entering=sparks(skeleton.slots)
  front.loaded=true
 }
 function drawCharacter(item,front,dt){
  const {canvas,context,renderer,skeleton,offset,size,role}=front
  if(context.gl.isContextLost()){closeForeground(item);return}
  if(!canvas.isConnected){
   item.host.dataset.skInteraction=canvas.dataset.ready?'idle':'entering'
   delete item.canvas.dataset.action
   document.body.append(canvas)
  }
  placeCharacter(item.host,canvas)
  const w=canvas.clientWidth,h=canvas.clientHeight
  if(!w||!h)return
  const scale=Math.min(Math.max(devicePixelRatio,2),3,1920/w,1440/h),cw=Math.round(w*scale),ch=Math.round(h*scale)
  if(canvas.width!==cw||canvas.height!==ch||!front.factor){
   canvas.width=cw
   canvas.height=ch
   context.gl.viewport(0,0,cw,ch)
   front.factor=Math.min(w/size.x,h/size.y)*.91
   renderer.camera.setViewport(w/front.factor,h/front.factor)
  }
  const progress=Math.min(1,front.elapsed-front.duration)
  const rise=smooth(progress/.7)
  renderer.camera.position.set(offset.x+size.x/2,offset.y+size.y*(.5+.055*(1-rise)),0)
  if(!reduced.matches)updatePose(front,dt)
  const light=1-smooth((progress-.22)/.52)
  if(!canvas.dataset.ready){
   canvas.style.opacity=smooth(progress/.35)
   canvas.style.filter=light?'drop-shadow(0 0 '+Math.round(14*light)+'px #78eaff)':''
  }
  render(front,skeleton.slots,light,front.entering,1-progress,role)
  if(progress>=.999&&!canvas.dataset.ready){
   item.host.dataset.skInteraction='idle'
   canvas.dataset.animation=front.state.tracks[0].animation.name
   canvas.dataset.ready='true'
   onTouch(role,item)
  }
 }
 async function start(item){
  const {canvas,host,sky,pose}=item
  await loadView(item,models[sky])
  if(item.closed)return
  const {skeleton,state,renderer,context:{gl}}=item
  const {idles}=pose
  state.data.defaultMix=.16
  idles.forEach((name,i)=>state.setAnimation(i,name,true))
  canvas.dataset.idle=state.tracks.map(track=>track.animation.name).join(' ')
  let last=0
  item.touch=e=>{
   if(e.button!==0||e.target.closest('button,a,input,textarea,[contenteditable=true],[class*="_card"],[role=button],select'))return
   if(item.front&&!item.front.canvas.dataset.ready)return
   const r=canvas.getBoundingClientRect()
   const point=renderer.camera.screenToWorld(new spine.Vector3(e.clientX-r.left,e.clientY-r.top,0),r.width,r.height)
   const role=characterAt(skeleton,sky,point)
   if(!role||role===item.front?.role)return
   closeForeground(item)
   retire()
   const secondary=sky==='day'?'plana':'arona'
   const idle=idles.length>1&&role===secondary?idles[1]:idles[0]
   const tracks=['_Touch_M','_Touch_A'].map((suffix,i)=>{
    const action=touchAnimation(skeleton,sky,idle,suffix,role)
    return state.setAnimationWith(idles.length+i,action,false)
   })
   const front=item.front={canvas:document.createElement('canvas'),role,tracks,elapsed:0}
   front.duration=tracks[0].animation.duration
   front.slots=bodySlots(skeleton,tracks[0].animation)
   for(const track of tracks)track.timeScale=0
   front.keydown=event=>{
    if(event.key!=='Escape'||event.defaultPrevented||event.isComposing||event.target.closest?.('dialog[open],[role=dialog],.sk-integrated'))return
    event.preventDefault()
    event.stopPropagation()
    closeForeground(item)
   }
   document.addEventListener('keydown',front.keydown,true)
   if(!reduced.matches)canvas.dataset.action=tracks[0].animation.name
   host.dataset.skInteraction='selecting'
   prepareCharacter(front).catch(error=>{
    if(item.front!==front)return
    closeForeground(item)
    console.warn('什亭之匣 · 角色前景不可用',error)
   })
  }
  if(pose.id!=='off')host.addEventListener('pointerup',item.touch)
  function draw(now){
   if(item.closed)return
   item.frame=requestAnimationFrame(draw)
   if(now-last<1000/30-1||document.hidden||!canvas.isConnected||gl.isContextLost())return
   const w=canvas.clientWidth,h=canvas.clientHeight
   if(!w||!h)return
   const scale=Math.min(devicePixelRatio,2560/w,1440/h)
   const cw=Math.round(w*scale),ch=Math.round(h*scale)
   if(canvas.width!==cw||canvas.height!==ch||!last){
    canvas.width=cw;canvas.height=ch;gl.viewport(0,0,cw,ch)
    const k=Math.max(w/3040,h/1710)
    renderer.camera.setViewport(w/k,h/k)
    renderer.camera.position.set((w/k-3040)*(.5-pose.focus/100),950,0)
   }
   const dt=Math.min((now-last)/1000,.08);last=now
   const front=item.front
   if(front&&!front.canvas.dataset.ready){
    const duration=front.duration
    if(reduced.matches)front.elapsed=front.loaded?duration+1:0
    else front.elapsed=Math.min(front.elapsed+dt,front.loaded?duration+1:duration*.5)
    for(const track of front.tracks)track.trackTime=Math.min(front.elapsed,duration)
   }
   updatePose(item,dt)
   drawRoom(item)
   if(front&&front.loaded&&front.elapsed>=front.duration)drawCharacter(item,front,dt)
   if(!canvas.dataset.ready){
    canvas.dataset.ready='true'
    if(previous)fadeTimer=setTimeout(retire,1000)
   }
  }
  draw(performance.now())
 }
 function retire(){
  clearTimeout(fadeTimer)
  dispose(previous)
  previous=null
 }
 return function sync(host,sky,pose,showClock,showDate){
  if(host&&(showClock||showDate)){
   clock.firstChild.hidden=!showClock
   clock.lastChild.hidden=!showDate
   const d=new Date(),date=d.getFullYear()+'年'+(d.getMonth()+1)+'月'+d.getDate()+'日'
   const time=d.toTimeString().slice(0,5)
   if(clock.firstChild.textContent!==time)clock.firstChild.textContent=time
   if(clock.lastChild.textContent!==date)clock.lastChild.textContent=date
   if(clock.parentNode!==host)host.prepend(clock)
  }else clock.remove()
  if(current&&current.host===host&&current.sky===sky&&current.pose===pose)return
  retire()
  if(host&&pose&&current?.host===host&&current.canvas.dataset.ready&&!current.closed&&!current.front){
   previous=current
   previous.canvas.id='sk-previous'
   previous.host.removeEventListener('pointerup',previous.touch)
  }else dispose(current)
  current=null
  if(!host||!pose)return
  const canvas=document.createElement('canvas')
  canvas.id='sk-scene';canvas.setAttribute('aria-hidden','true')
  if(previous)previous.canvas.after(canvas)
  else host.prepend(canvas)
  const item=current={host,canvas,sky,pose}
  start(item).catch(error=>{if(!item.closed){console.warn('什亭之匣 · 使用静态教室',error);retire();dispose(item)}})
 }
}

