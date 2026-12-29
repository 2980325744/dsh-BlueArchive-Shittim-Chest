function classroom(models,voice){
 const reduced=matchMedia('(prefers-reduced-motion: reduce)')
 const triangles=new Image()
 triangles.src=models.triangle
 const clock=document.createElement('time')
 clock.id='sk-clock'
 clock.innerHTML='<b></b><span></span>'
 let current,previous,duty,fadeTimer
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
  front.release?.()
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
  if(!item.closed)voice.back()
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
 function hitsForeground(front,event,slots=front.skeleton.drawOrder){
  const r=front.canvas.getBoundingClientRect()
  const x=event.clientX-r.left,y=event.clientY-r.top
  if(x<0||x>=r.width||y<0||y>=r.height)return false
  const point=front.renderer.camera.screenToWorld(new spine.Vector3(x,y,0),r.width,r.height)
  const bounds=new spine.SkeletonBounds()
  return slots.some(slot=>{
   if(!slot.attachment||slot.color.a<.1||!slot.bone.active)return false
   const polygon=vertices(slot)
   return polygon&&bounds.containsPointPolygon(polygon,point.x,point.y)
  })
 }
 function patAnimation(front,name){
  for(const [i,suffix] of ['_M','_A'].entries()){
   const track=front.state.setAnimation(i+1,name+suffix,false)
   if(name==='PatEnd_01')front.state.addEmptyAnimation(i+1,.12,track.animation.duration)
  }
  front.canvas.dataset.animation=name+'_M'
  front.resize?.()
 }
 function holdHead(front,down){
  const {canvas}=front
  const {pointerId,clientX,clientY}=down
  const controller=new AbortController()
  const {signal}=controller
  let active=false
  function begin(){
   if(active||reduced.matches)return
   active=true
   front.pat={offset:front.pat?.offset||0,target:0}
   patAnimation(front,'Pat_01')
  }
  function move(e){
   if(e.pointerId!==pointerId)return
   const dx=e.clientX-clientX
   if(Math.abs(dx)>=4)begin()
   if(active)front.pat.target=Math.max(-50,Math.min(50,-dx*.6/front.factor))
  }
  function release(e){
   if(e?.pointerId!=null&&e.pointerId!==pointerId)return
   clearTimeout(timer)
   controller.abort()
   front.release=null
   if(canvas.hasPointerCapture(pointerId))canvas.releasePointerCapture(pointerId)
   if(active){
    front.pat.target=0
    if(!reduced.matches)patAnimation(front,'PatEnd_01')
   }else if(e?.type==='pointerup'&&Math.hypot(e.clientX-clientX,e.clientY-clientY)<5){
    voice.reply(front.role)
   }
  }
  down.preventDefault()
  canvas.setPointerCapture(pointerId)
  const timer=setTimeout(begin,160)
  front.release=release
  canvas.addEventListener('pointermove',move,{signal})
  for(const type of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(type,release,{signal})
  window.addEventListener('blur',release,{signal})
  document.addEventListener('visibilitychange',release,{signal})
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
  item.controls?.abort()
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
 function resetMouth(view){
  const mouth=view.mouth,base=mouth?.base
  if(!base)return
  mouth.slot.setAttachment(base.attachment)
  mouth.slot.bone.scaleX=base.scaleX
  mouth.slot.bone.scaleY=base.scaleY
  mouth.base=null
 }
 function animateMouth(view,dt){
  const mouth=view.mouth
  if(!mouth)return
  const target=reduced.matches?null:voice.mouth(view.role)
  if(target==null){mouth.level=0;return}
  mouth.level+=(target-mouth.level)*(1-Math.exp(-36*dt))
  if(mouth.level<.08)return
  const {slot}=mouth,bone=slot.bone
  mouth.base={attachment:slot.attachment,scaleX:bone.scaleX,scaleY:bone.scaleY}
  slot.setAttachment(mouth.open)
  bone.scaleX*=.25+.75*mouth.level
 }
 function prepareGaze({skeleton,offset,size}){
  const head=skeleton.findBone('Head_Rot')
  const left=skeleton.findSlot('L_Eye_01')?.bone,right=skeleton.findSlot('R_Eye_01')?.bone
  const root=head?.parent
  if(!root?.parent||!left||!right)return
  const originX=(left.worldX+right.worldX-size.x)/2-offset.x
  const originY=offset.y+(size.y-left.worldY-right.worldY)/2
  const parts=[root,left,right].map(bone=>{
   const p=bone.parent
   const horizontal=p.worldToLocal({x:p.worldX+(bone===root?4:8),y:p.worldY})
   const vertical=p.worldToLocal({x:p.worldX,y:p.worldY-(bone===root?7:5)})
   return {bone,horizontal,vertical}
  })
  const hair=head.children.filter(bone=>bone.inherit===spine.Inherit.NoRotationOrReflection)
  const turns=[root,...hair].map(bone=>({bone,weight:1}))
  // 普拉纳的长发从肩部往下自然垂落，避免发尾随转头大幅横扫。
  const longHair=skeleton.findBone('B_Hair2b')
  if(longHair)turns.push({bone:longHair,weight:-1})
  return {head,parts,turns,originX,originY,x:0,y:0}
 }
 function animateGaze(view,dt){
  const {gaze,canvas,factor,pointer}=view
  let x=0,y=0
  if(pointer&&view.mouseFollow&&!view.pat&&!reduced.matches){
   const rect=canvas.getBoundingClientRect()
   const dx=pointer.x-rect.left-rect.width/2-gaze.originX*factor
   const dy=pointer.y-rect.top-rect.height/2-gaze.originY*factor
   const distance=Math.hypot(dx,dy,rect.height*.18)
   x=dx/distance
   y=dy/distance
  }
  const ease=reduced.matches||!view.mouseFollow?1:1-Math.exp(-dt*12)
  gaze.x+=(x-gaze.x)*ease
  gaze.y+=(y-gaze.y)*ease
  view.canvas.dataset.gazeX=gaze.x.toFixed(3)
  view.canvas.dataset.gazeY=gaze.y.toFixed(3)
  for(const turn of gaze.turns){
   turn.rotation=turn.bone.rotation
   turn.bone.rotation-=gaze.x*4*turn.weight
  }
  for(const part of gaze.parts){
   const {bone,horizontal,vertical}=part
   part.x=bone.x
   part.y=bone.y
   bone.x+=horizontal.x*gaze.x+vertical.x*gaze.y
   bone.y+=horizontal.y*gaze.x+vertical.y*gaze.y
  }
 }
 function updatePose(view,dt){
  resetMouth(view)
  const {state,skeleton,gaze}=view
  state.update(dt)
  state.apply(skeleton)
  const pat=view.pat
  if(pat){
   if(state.getCurrent(1)){
    pat.offset+=(pat.target-pat.offset)*(1-Math.exp(-24*dt))
    view.touchPoint.y=view.touchPoint.data.y+pat.offset
   }else{
    view.pat=null
    view.touchPoint.y=view.touchPoint.data.y
    view.canvas.dataset.animation=state.getCurrent(0).animation.name
   }
  }
  animateMouth(view,dt)
  if(gaze)animateGaze(view,dt)
  skeleton.update(dt)
  skeleton.updateWorldTransform(spine.Physics.update)
  if(gaze){
   for(const {bone,rotation} of gaze.turns)bone.rotation=rotation
   for(const {bone,x,y} of gaze.parts){bone.x=x;bone.y=y}
  }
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
  canvas.dataset.role=role
  await loadView(front,models[role])
  if(front.closed)return
  const {skeleton,state}=front
  front.size=new spine.Vector2()
  front.offset=new spine.Vector2()
  skeleton.updateWorldTransform(spine.Physics.update)
  skeleton.getBounds(front.offset,front.size,[])
  state.setAnimation(0,'Idle_01',true)
  const mouthSlot=skeleton.findSlot(role==='arona'?'Mouse_01':'Mouth_01')
  const open=mouthSlot&&skeleton.getAttachment(mouthSlot.data.index,role==='arona'?'Mouse_02':'Mouth_04')
  if(open)front.mouth={slot:mouthSlot,open,level:0}
  front.head=['Head_01','B_Head'].map(name=>skeleton.findSlot(name)).filter(Boolean)
  front.touchPoint=skeleton.findBone('Touch_Point_Key')
  updatePose(front,0)
  front.gaze=prepareGaze(front)
  if(front.tracks)front.entering=sparks(skeleton.slots)
  front.loaded=true
 }
 function sizeCharacter(front){
  const {canvas,context,renderer,size}=front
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
  return true
 }
 function animateCharacter(front,dt){
  if(reduced.matches&&(front.release||front.pat)){
   front.release?.()
   front.state.clearTrack(1)
   front.state.clearTrack(2)
   front.skeleton.setToSetupPose()
   updatePose(front,0)
  }else if(!reduced.matches||front.gaze||front.mouth?.base)updatePose(front,reduced.matches?0:dt)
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
  if(!sizeCharacter(front))return
  const progress=Math.min(1,front.elapsed-front.duration)
  const rise=smooth(progress/.7)
  renderer.camera.position.set(offset.x+size.x/2,offset.y+size.y*(.5+.055*(1-rise)),0)
  animateCharacter(front,dt)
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
   voice.greet(role)
  }
 }
 function placeDuty(item){
  const {host,canvas}=item
  const room=host.getBoundingClientRect()
  const right=Math.min(room.right,innerWidth),bottom=Math.min(room.bottom,innerHeight)
  const width=right-Math.max(0,room.left),height=bottom-Math.max(0,room.top)
  const inset=Math.round(Math.min(24,Math.max(12,width*.015)))
  const stack=host.querySelector('[class*="_composerStack"]')
  const card=stack?.querySelector('[class*="_card"]')||stack||host.querySelector('[class*="_composerSeat"],[class*="_composerHero"] [class*="_card"]')
  if(item.card!==card||item.stack!==stack){
   if(item.card)item.observer.unobserve(item.card)
   if(item.stack)item.observer.unobserve(item.stack)
   item.card=card
   item.stack=stack
   if(card)item.observer.observe(card)
   if(stack)item.observer.observe(stack)
  }
  const box=card?.getBoundingClientRect()
  let h=Math.min(320,height*.36,width*.4),lift=inset,caption=0
  if(box?.width&&box.height&&box.top<bottom&&box.bottom>bottom-h-inset){
   const gap=right-inset-box.right-10
   if(gap<320)caption=bottom-Math.min(box.top,stack?.getBoundingClientRect().top??box.top)+10
   if(gap>=84)h=Math.min(h,gap/.55)
   else{
    lift=caption
    h=Math.min(h,156,height-lift-80)
   }
  }
  canvas.hidden=h<64
  if(canvas.hidden)return
  const x=Math.round(room.right-right+inset),y=Math.round(room.bottom-bottom+lift)
  canvas.style.right=x+'px'
  canvas.style.bottom=y+'px'
  canvas.style.width=Math.floor(h*.55)+'px'
  canvas.style.height=Math.floor(h)+'px'
  host.style.setProperty('--sk-duty-right',x+'px')
  host.style.setProperty('--sk-caption-bottom',Math.ceil(Math.max(y+h+6,room.bottom-bottom+caption))+'px')
 }
 function disposeDuty(){
  if(!duty)return
  const old=duty
  duty=null
  old.release?.()
  old.observer?.disconnect()
  old.controls.abort()
  cancelAnimationFrame(old.frame)
  old.host.style.removeProperty('--sk-duty-right')
  old.host.style.removeProperty('--sk-caption-bottom')
  disposeView(old)
  voice.setDuty(null)
 }
 async function startDuty(item){
  const {canvas,host,role,controls:{signal}}=item
  canvas.id='sk-duty'
  canvas.tabIndex=0
  canvas.setAttribute('role','button')
  canvas.setAttribute('aria-label',(role==='plana'?'普拉纳':'阿罗娜')+'值日生。点击听应答，按住头部左右拖动可以摸头。')
  await prepareCharacter(item)
  if(item.closed)return
  host.append(canvas)
  voice.setDuty(item)
  canvas.dataset.animation='Idle_01'
  let tap,last=0
  canvas.addEventListener('pointerdown',e=>{
   if(!e.isPrimary||e.button!==0||item.release)return
   tap=null
   if(!reduced.matches&&hitsForeground(item,e,item.head))holdHead(item,e)
   else if(hitsForeground(item,e))tap={id:e.pointerId,x:e.clientX,y:e.clientY}
  })
  canvas.addEventListener('pointerup',e=>{
   if(e.pointerId!==tap?.id)return
   const distance=Math.hypot(e.clientX-tap.x,e.clientY-tap.y)
   tap=null
   if(distance<5)voice.reply(role)
  })
  canvas.addEventListener('pointercancel',()=>{tap=null})
  function aim(e){
   if(!item.mouseFollow||reduced.matches||!item.gaze||e.pointerType==='touch'||canvas.hidden)return
   item.pointer={x:e.clientX,y:e.clientY}
  }
  function resetAim(){
   item.pointer=null
  }
  window.addEventListener('pointermove',aim,{signal,capture:true,passive:true})
  window.addEventListener('pointerout',e=>{if(!e.relatedTarget)resetAim()},{signal})
  window.addEventListener('pointercancel',resetAim,{signal})
  window.addEventListener('blur',resetAim,{signal})
  document.addEventListener('visibilitychange',resetAim,{signal})
  canvas.addEventListener('keydown',e=>{
   if(e.key!=='Enter'&&e.key!==' ')return
   e.preventDefault()
   e.stopPropagation()
   if(!e.repeat)voice.reply(role)
  })
  function draw(now){
   item.frame=null
   if(item.closed||document.hidden||!canvas.isConnected||canvas.hidden)return
   item.paused=reduced.matches
   if(item.paused)resetAim()
   else{
    item.frame=requestAnimationFrame(draw)
    if(last&&now-last<1000/30-1)return
   }
   if(item.context.gl.isContextLost())return
   const dt=Math.min((now-last)/1000,.08)
   last=now
   animateCharacter(item,dt)
   render(item)
   if(!canvas.dataset.ready)canvas.dataset.ready='true'
  }
  function resize(force=true){
   if(item.closed)return
   placeDuty(item)
   if(!force&&item.paused===reduced.matches&&item.width===canvas.clientWidth&&item.height===canvas.clientHeight)return
   item.width=canvas.clientWidth
   item.height=canvas.clientHeight
   cancelAnimationFrame(item.frame)
   if(!sizeCharacter(item))return
   const {offset,size,renderer}=item
   renderer.camera.position.set(offset.x+size.x/2,offset.y+size.y/2,0)
   last=0
   draw(performance.now())
  }
  item.observer=new ResizeObserver(resize)
  item.observer.observe(host)
  item.resize=resize
  window.addEventListener('resize',resize,{signal})
  reduced.addEventListener('change',resize,{signal})
  document.addEventListener('visibilitychange',resize,{signal})
  resize()
 }
 function syncDuty(host,role,mouseFollow){
  if(duty&&duty.host===host&&duty.role===role){
   if(duty.mouseFollow!==mouseFollow){
    duty.mouseFollow=mouseFollow
    duty.pointer=null
    duty.resize?.()
   }else duty.resize?.(false)
   return
  }
  disposeDuty()
  if(!host||role==='off')return
  const item=duty={host,role,mouseFollow,canvas:document.createElement('canvas'),controls:new AbortController()}
  startDuty(item).catch(error=>{
   if(duty!==item)return
   disposeDuty()
   console.warn('什亭之匣 · 工作区值日生不可用',error)
  })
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
  let last=0,tap
  const controls='button,a,input,textarea,[contenteditable=true],[class*="_card"],[role=button],select,dialog,[role=dialog],.sk-integrated,#sk-duty'
  function aim(e){
   if(!item.mouseFollow||reduced.matches||e.pointerType==='touch')return
   item.pointer={x:e.clientX,y:e.clientY}
  }
  function resetAim(){item.pointer=null}
  function press(e){
   if(!e.isPrimary||e.button!==0||item.front?.release)return
   tap=null
   if(e.target.closest(controls)||!canvas.dataset.ready)return
   const front=item.front
   if(front&&!front.canvas.dataset.ready)return
   if(front&&!reduced.matches&&hitsForeground(front,e,front.head)){
    holdHead(front,e)
    return
   }
   tap={id:e.pointerId,x:e.clientX,y:e.clientY}
  }
  function touch(e){
   if(e.pointerId!==tap?.id||e.button!==0)return
   const distance=Math.hypot(e.clientX-tap.x,e.clientY-tap.y)
   tap=null
   if(distance>=5||e.target.closest(controls))return
   if(item.front&&hitsForeground(item.front,e)){
    voice.reply(item.front.role)
    return
   }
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
   front.mouseFollow=item.mouseFollow
   front.pointer=item.pointer
   front.canvas.id='sk-foreground'
   front.canvas.setAttribute('aria-hidden','true')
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
   voice.wake(role)
   prepareCharacter(front).catch(error=>{
    if(item.front!==front)return
    closeForeground(item)
    console.warn('什亭之匣 · 角色前景不可用',error)
   })
  }
  if(item.interactive){
   item.controls=new AbortController()
   const {signal}=item.controls
   host.addEventListener('pointerdown',press,{signal,capture:true})
   host.addEventListener('pointerup',touch,{signal})
   window.addEventListener('pointermove',aim,{signal,capture:true,passive:true})
   window.addEventListener('pointerout',e=>{if(!e.relatedTarget)resetAim()},{signal})
   window.addEventListener('pointercancel',resetAim,{signal})
   window.addEventListener('blur',resetAim,{signal})
   document.addEventListener('visibilitychange',resetAim,{signal})
  }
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
   if(front){
    front.mouseFollow=item.mouseFollow
    front.pointer=item.pointer
   }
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
    if(item.interactive)voice.enter(item)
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
 return function sync(host,sky,pose,showClock,showDate,dutyRole='off',mouseFollow=false){
  syncDuty(host,dutyRole,mouseFollow)
  if(host&&(showClock||showDate)){
   clock.firstChild.hidden=!showClock
   clock.lastChild.hidden=!showDate
   const d=new Date(),date=d.getFullYear()+'年'+(d.getMonth()+1)+'月'+d.getDate()+'日'
   const time=d.toTimeString().slice(0,5)
   if(clock.firstChild.textContent!==time)clock.firstChild.textContent=time
   if(clock.lastChild.textContent!==date)clock.lastChild.textContent=date
   if(clock.parentNode!==host)host.prepend(clock)
  }else clock.remove()
  const interactive=pose?.id!=='off'&&dutyRole==='off'
  if(current&&current.host===host&&current.sky===sky&&current.pose===pose&&current.interactive===interactive){
   if(current.mouseFollow!==mouseFollow){
    current.mouseFollow=mouseFollow
    current.pointer=null
    if(current.front){
     current.front.mouseFollow=mouseFollow
     current.front.pointer=null
    }
   }
   return
  }
  if(current?.interactive)voice.leave()
  retire()
  if(host&&pose&&current?.host===host&&current.canvas.dataset.ready&&!current.closed&&!current.front){
   previous=current
   previous.canvas.id='sk-previous'
   previous.controls?.abort()
  }else dispose(current)
  current=null
  if(!host||!pose)return
  const canvas=document.createElement('canvas')
  canvas.id='sk-scene';canvas.setAttribute('aria-hidden','true')
  if(previous)previous.canvas.after(canvas)
  else host.prepend(canvas)
  const item=current={host,canvas,sky,pose,interactive,mouseFollow,pointer:null}
  start(item).catch(error=>{if(!item.closed){console.warn('什亭之匣 · 使用静态教室',error);retire();dispose(item)}})
 }
}

