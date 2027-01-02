function classroom(models,locale,voice,settings={},savePosition=()=>{}){
 const reduced=matchMedia('(prefers-reduced-motion: reduce)')
 const triangles=new Image()
 triangles.src=models.triangle
 const lightPreviews=new Map()
 let nightImage,nightPending=false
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
 function layoutBox(view,room,card,x,y,w,h){
  const {canvas}=view
  const left=Math.max(0,room.left)+4,top=Math.max(0,room.top)+4
  const right=Math.min(innerWidth,room.right)-w-4,bottom=Math.min(innerHeight,room.bottom)-h-4
  const saved=settings[view.positionKey]
  if(view.drag){
   x=view.drag.x
   y=view.drag.y
  }else if(saved){
   x=left+(right-left)*saved.x
   y=top+(bottom-top)*saved.y
  }
  x=Math.max(left,Math.min(right,x))
  y=Math.max(top,Math.min(bottom,y))
  if(!view.drag&&saved&&card?.width&&card.height&&x<card.right+6&&x+w>card.left-6&&y<card.bottom+6&&y+h>card.top-6){
   const choices=[[card.left-w-8,y],[card.right+8,y],[x,card.top-h-8],[x,card.bottom+8]]
   let nearest=Infinity,best
   for(const [cx,cy] of choices){
    if(cx<left||cx>right||cy<top||cy>bottom)continue
    const distance=Math.hypot(cx-x,cy-y)
    if(distance<nearest){
     nearest=distance
     best=[cx,cy]
    }
   }
   if(best)[x,y]=best
  }
  view.box={x,y,left,top,right,bottom}
  canvas.style.width=w+'px'
  canvas.style.height=h+'px'
  return view.box
 }
 function placeCharacter(host,view){
  const front=view.canvas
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
  w=Math.floor(w)
  h=Math.floor(h)
  const box=layoutBox(view,room,card,x-w/2,y-h/2,w,h)
  front.style.left=Math.round(box.x+w/2)+'px'
  front.style.top=Math.round(box.y+h/2)+'px'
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
  const tracks=front.pat.originalFace?['_M','_A']:['_M']
  for(const [i,suffix] of tracks.entries()){
   let animation=front.skeleton.data.findAnimation(name+suffix)
   if(!front.pat.originalFace){
    // 原版摸头会强制换眉毛和闭眼，启用独立表情时只保留触摸动作。
    const motion=animation.timelines.filter(t=>t.boneIndex===front.touchPoint.data.index)
    animation=new spine.Animation(animation.name,motion,animation.duration)
   }
   const track=front.state.setAnimationWith(i+1,animation,false)
   if(name==='PatEnd_01')front.state.addEmptyAnimation(i+1,.12,track.animation.duration)
  }
  front.canvas.dataset.animation=name+'_M'
  front.resize?.()
 }
 function holdBody(view,down){
  const {pointerId,clientX,clientY}=down
  const {canvas}=view,root=document.documentElement
  const controller=new AbortController(),{signal}=controller
  const anchor=canvas.getBoundingClientRect()
  let moved=false
  function begin(){
   if(moved||view.closed||canvas.hidden||!canvas.isConnected)return
   view.drag={x:anchor.x,y:anchor.y}
   canvas.dataset.dragging='true'
   root.dataset.skDragging='true'
   view.reactions?.startDrag()
  }
  function move(e){
   if(e.pointerId!==pointerId)return
   const dx=e.clientX-clientX,dy=e.clientY-clientY
   if(Math.hypot(dx,dy)>=5)moved=true
   if(!view.drag){
    if(Math.hypot(dx,dy)>8)clearTimeout(timer)
    return
   }
   view.drag={x:anchor.x+dx,y:anchor.y+dy}
   view.layout()
  }
  function release(e){
   if(e?.pointerId!=null&&e.pointerId!==pointerId)return
   clearTimeout(timer)
   controller.abort()
   view.release=null
   if(canvas.hasPointerCapture(pointerId))canvas.releasePointerCapture(pointerId)
   if(view.drag){
    delete root.dataset.skDragging
    delete canvas.dataset.dragging
    view.drag=null
    view.reactions?.endDrag()
    if(e?.type==='pointerup'&&moved&&view.box){
     const {x,y,left,top,right,bottom}=view.box
     savePosition(view.positionKey,{x:(x-left)/Math.max(1,right-left),y:(y-top)/Math.max(1,bottom-top)})
    }
    if(!view.closed)view.layout()
   }else if(e?.type==='pointerup'&&!moved&&Math.hypot(e.clientX-clientX,e.clientY-clientY)<5){
    reply(view,true)
   }
  }
  down.preventDefault()
  canvas.setPointerCapture(pointerId)
  const timer=setTimeout(begin,350)
  view.release=release
  canvas.addEventListener('pointermove',move,{signal})
  for(const type of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(type,release,{signal})
  window.addEventListener('blur',release,{signal})
  document.addEventListener('visibilitychange',release,{signal})
  document.addEventListener('keydown',e=>{
   if(e.key!=='Escape')return
   e.preventDefault()
   e.stopPropagation()
   release()
  },{signal,capture:true})
 }
 function reply(view,body=false){
  const allow=voice.canReply?.(view.role)!==false
  if(view.reactions?.tap(body,allow)!==false)voice.reply(view.role)
 }
 function pressCharacter(view,e){
  if(!view.canvas.dataset.ready||view.canvas.hidden||view.release)return false
  if(hitsForeground(view,e,view.head)){
   holdHead(view,e)
  }else if(hitsForeground(view,e,view.body)){
   holdBody(view,e)
  }else return false
  return true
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
   front.pat={offset:front.pat?.offset||0,target:0,originalFace:settings.expressionMode==='off'}
   front.reactions.startPat()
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
    front.reactions.endPat()
    front.pat.target=0
    if(!reduced.matches)patAnimation(front,'PatEnd_01')
   }else if(e?.type==='pointerup'&&Math.hypot(e.clientX-clientX,e.clientY-clientY)<5){
    reply(front)
   }
  }
  down.preventDefault()
  canvas.setPointerCapture(pointerId)
  const timer=reduced.matches?null:setTimeout(begin,160)
  front.release=release
  canvas.addEventListener('pointermove',move,{signal})
  for(const type of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(type,release,{signal})
  window.addEventListener('blur',release,{signal})
  document.addEventListener('visibilitychange',release,{signal})
 }
 function disposeView(view){
  view.closed=true
  view.controls?.abort()
  view.canvas.remove()
  view.lighting?.dispose()
  view.observer?.disconnect()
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
  const context=item.context=new spine.ManagedWebGLRenderingContext(canvas,{alpha:true,antialias:false,preserveDrawingBuffer:!!item.frozen})
  if(!context.gl)throw new Error(locale.ui.webglUnavailable)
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
  const {slot}=mouth,bone=slot.bone
  const quiet=mouth.level<.08
  const shape=quiet?mouth.closed[slot.attachment?.name]:mouth.shapes[slot.attachment?.name]||mouth.open
  if(!shape)return
  mouth.base={attachment:slot.attachment,scaleX:bone.scaleX,scaleY:bone.scaleY}
  slot.setAttachment(shape)
  if(!quiet)bone.scaleX*=.25+.75*mouth.level
  if(Math.abs(bone.scaleY)>1.2)bone.scaleY=bone.data.scaleY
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
 function beginBlend(view,duration){
  if(reduced.matches||!view.canvas.dataset.ready){
   view.blend=null
   return 0
  }
  // Spine 只插值骨骼和颜色。切换贴图时保留当前可见的各层，连点时也从当前帧接续。
  const before=new Map()
  for(const layer of view.blend?.model?.drawOrder||view.skeleton.drawOrder){
   if(!layer.attachment||layer.color.a<.005)continue
   const slot=view.skeleton.slots[layer.data.index]
   if(!before.has(slot))before.set(slot,new Map())
   before.get(slot).set(layer.attachment,layer.color.a)
  }
  view.blend={before,duration,elapsed:0}
  return duration
 }
 function mixAttachments(view,dt){
  const {blend,skeleton}=view
  if(!blend)return
  if(!blend.before)blend.elapsed+=dt
  if(reduced.matches||blend.elapsed>=blend.duration){
   view.blend=null
   return
  }
  if(blend.before){
   const order=[]
   blend.layers=[]
   for(const slot of skeleton.drawOrder){
    const from=blend.before.get(slot)
    if(!from&&!slot.attachment||from?.size===1&&from.get(slot.attachment)===slot.color.a||slot===view.mouth?.slot&&view.mouth.base){
     order.push(slot)
     continue
    }
    const images=from||new Map()
    if(slot.attachment&&!images.has(slot.attachment))images.set(slot.attachment,0)
    for(const [attachment,alpha] of images){
     const layer=new spine.Slot(slot.data,slot.bone)
     layer.setAttachment(attachment)
     order.push(layer)
     blend.layers.push({slot,layer,alpha,incoming:attachment===slot.attachment})
    }
   }
   blend.model=Object.create(skeleton)
   blend.model.drawOrder=order
   blend.before=null
  }
  const amount=smooth(blend.elapsed/blend.duration)
  for(const {slot,layer,alpha,incoming} of blend.layers){
   if(incoming)layer.setAttachment(slot.attachment)
   layer.color.setFromColor(slot.color)
   layer.color.a=alpha*(1-amount)+(incoming?slot.color.a*amount:0)
  }
 }
 function setExpression(view,id,time=0){
  const {state,canvas,skeleton}=view
  if((canvas.dataset.expression||null)===id&&!(reduced.matches&&view.blend))return
  const duration=beginBlend(view,canvas.dataset.reaction==='tap'?.16:.22)
  if(!duration&&state.getCurrent(3)){
   state.clearTrack(3)
   skeleton.setToSetupPose()
  }
  if(!id){
   if(duration)state.setEmptyAnimation(3,duration)
   delete canvas.dataset.expression
   return
  }
  const track=state.setAnimation(3,id,true)
  track.mixDuration=duration
  track.trackTime=time
  canvas.dataset.expression=id
 }
 function updatePose(view,dt){
  resetMouth(view)
  if(view.reactions)setExpression(view,view.reactions.update())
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
  mixAttachments(view,dt)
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
  if(light>0){
   const white=new spine.Color(light,light,light,1)
   for(const slot of slots)slot.darkColor=white
  }
  const drift=!view.frozen&&!reduced.matches&&(view.light?.clouds||view.motion&&settings.lightClouds)
  if(view.light||drift){
   view.lighting??=sceneLighting(view)
   view.lighting.begin(view.light,drift ? .011*Math.sin(performance.now()/24500) : 0,nightImage)
  }else renderer.begin()
  renderer.drawSkeleton(view.blend?.model||skeleton,false)
  if(light>0)for(const slot of slots)slot.darkColor=slot.data.darkColor
  if(particles)drawSparks(view,particles,t,role)
  renderer.end()
  if(view.light||drift)view.lighting.end()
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
  if(open){
   const shapes={},closed={}
   const talk=role==='arona'?{6:4,7:5,8:5,10:4}:{3:12,9:4,11:8}
   const quiet=role==='arona'?{2:1,3:6,4:6,5:6,9:1,11:7,12:1,13:1}:{4:1,8:9,12:3}
   const name=i=>(role==='arona'?'Mouse_':'Mouth_')+String(i).padStart(2,'0')
   const shape=i=>skeleton.getAttachment(mouthSlot.data.index,name(i))
   for(const [rest,id] of Object.entries(talk))shapes[name(rest)]=shape(id)
   for(const [rest,id] of Object.entries(quiet)){
    shapes[name(rest)]=shape(rest)
    closed[name(rest)]=shape(id)
   }
   front.mouth={slot:mouthSlot,open,shapes,closed,level:0}
  }
  front.reactions=characterReactions(front,settings,reduced,hitsForeground)
  front.head=['Head_01','B_Head'].map(name=>skeleton.findSlot(name)).filter(Boolean)
  front.body=skeleton.slots.filter(slot=>/Torso|Arm|Hand|Coat|Skirt|Thigh|Leg|Finger|Thumb|Weapon|Neck/.test(slot.data.name))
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
  if(reduced.matches&&front.pat){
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
  front.layout()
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
  const scale=(settings.workspaceDutySize??100)/100
  const gap=box?.width&&box.height&&box.top<bottom?right-inset-box.right-10:Infinity
  const base=Math.min(320,height*.36,width*.4,gap<84?156:gap/.55)
  let h=Math.min(Math.max(64,base*scale),height-inset*2,(width-inset*2)/.55)
  const caption=gap<Math.max(320,h*.55)?bottom-Math.min(box.top,stack?.getBoundingClientRect().top??box.top)+10:0
  const lift=gap<h*.55&&box.bottom>bottom-h-inset?caption:inset
  if(lift>inset)h=Math.min(h,height-lift-16)
  canvas.hidden=h<64
  if(canvas.hidden)return
  const w=Math.floor(h*.55)
  h=Math.floor(h)
  const pos=layoutBox(item,room,box,right-inset-w,bottom-lift-h,w,h)
  const x=Math.round(room.right-pos.x-w),y=Math.round(room.bottom-pos.y-h)
  canvas.style.right=x+'px'
  canvas.style.bottom=y+'px'
  host.style.setProperty('--sk-duty-right',Math.max(8,Math.min(x,room.width-328))+'px')
  const below=pos.y<Math.max(0,room.top)+92
  host.style.setProperty('--sk-caption-top',below?Math.ceil(pos.y+h-room.top+6)+'px':'auto')
  host.style.setProperty('--sk-caption-bottom',below?'auto':Math.ceil(Math.max(y+h+6,room.bottom-bottom+caption))+'px')
 }
 function disposeDuty(){
  if(!duty)return
  const old=duty
  duty=null
  old.release?.()
  old.controls.abort()
  cancelAnimationFrame(old.frame)
  old.host.style.removeProperty('--sk-duty-right')
  old.host.style.removeProperty('--sk-caption-top')
  old.host.style.removeProperty('--sk-caption-bottom')
  disposeView(old)
  voice.setDuty(null)
 }
 async function startDuty(item){
  const {canvas,host,role,controls:{signal}}=item
  canvas.id='sk-duty'
  canvas.tabIndex=0
  canvas.setAttribute('role','button')
  item.positionKey='dutyPosition'
  item.layout=()=>placeDuty(item)
  await prepareCharacter(item)
  if(item.closed)return
  host.append(canvas)
  voice.setDuty(item)
  canvas.dataset.animation='Idle_01'
  let last=0
  canvas.addEventListener('pointerdown',e=>{
   if(!e.isPrimary||e.button!==0||item.release)return
   pressCharacter(item,e)
  })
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
   if(!e.repeat)reply(item)
  })
  function draw(now,force=false){
   item.frame=null
   if(item.closed||document.hidden||!canvas.isConnected||canvas.hidden)return
   item.paused=reduced.matches
   if(item.paused)resetAim()
   else{
    item.frame=requestAnimationFrame(draw)
    if(!force&&last&&now-last<1000/30-1)return
   }
   if(item.context.gl.isContextLost())return
   const dt=last?Math.max(0,Math.min((now-last)/1000,.08)):0
   last=now
   animateCharacter(item,dt)
   render(item)
   if(!canvas.dataset.ready)canvas.dataset.ready='true'
  }
  function resize(force=true){
   if(item.closed)return
   item.layout()
   const fixed=settings[expressionKeys[role]]
   if(!force&&item.mode===settings.expressionMode&&item.fixed===fixed&&item.paused===reduced.matches&&item.width===canvas.clientWidth&&item.height===canvas.clientHeight)return
   item.mode=settings.expressionMode
   item.fixed=fixed
   item.width=canvas.clientWidth
   item.height=canvas.clientHeight
   cancelAnimationFrame(item.frame)
   if(!sizeCharacter(item))return
   const {offset,size,renderer}=item
   renderer.camera.position.set(offset.x+size.x/2,offset.y+size.y/2,0)
   draw(performance.now(),true)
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
   console.warn(locale.ui.dutyError,error)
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
  const idle=skeleton.data.findAnimation('Idle_background_00')
  // 只保留水面运动，星芒由静态和动态教室共用的图层控制。
  const water=idle.timelines.filter(t=>!skeleton.bones[t.boneIndex]?.data.name.startsWith('starsource_'))
  const background=state.setAnimationWith(idles.length,new spine.Animation(idle.name,water,idle.duration),true)
  if(item.frozen)for(const track of state.tracks)track.trackTime=.6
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
   if(front&&pressCharacter(front,e))return
   tap={id:e.pointerId,x:e.clientX,y:e.clientY}
  }
  function touch(e){
   if(e.pointerId!==tap?.id||e.button!==0)return
   const distance=Math.hypot(e.clientX-tap.x,e.clientY-tap.y)
   tap=null
   if(distance>=5||e.target.closest(controls))return
   if(item.front&&hitsForeground(item.front,e)){
    reply(item.front)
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
    return state.setAnimationWith(background.trackIndex+1+i,action,false)
   })
   const front=item.front={canvas:document.createElement('canvas'),role,tracks,elapsed:0,controls:new AbortController()}
   front.positionKey='foregroundPosition'
   front.layout=()=>placeCharacter(host,front)
   front.mouseFollow=item.mouseFollow
   front.pointer=item.pointer
   front.canvas.id='sk-foreground'
   front.canvas.setAttribute('aria-hidden','true')
   front.duration=tracks[0].animation.duration
   front.slots=bodySlots(skeleton,tracks[0].animation)
   for(const track of tracks)track.timeScale=0
   front.keydown=event=>{
    if(event.key!=='Escape'||event.defaultPrevented||event.isComposing||event.target.closest?.('dialog[open],[role=dialog],.sk-integrated'))return
    if(front.drag)return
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
    console.warn(locale.ui.foregroundError,error)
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
   if(!item.frozen)item.frame=requestAnimationFrame(draw)
   if(document.hidden||!canvas.isConnected||gl.isContextLost())return
   if(item.light?.moon&&nightPending)return
   if(!item.frozen&&now-last<1000/30-1)return
   const w=canvas.clientWidth,h=canvas.clientHeight
   if(!w||!h)return
   const scale=Math.min(devicePixelRatio,2560/w,1440/h)
   const cw=Math.round(w*scale),ch=Math.round(h*scale)
   if(canvas.width!==cw||canvas.height!==ch||!last){
    canvas.width=cw;canvas.height=ch;gl.viewport(0,0,cw,ch)
    const empty=pose.id==='off'
    const width=empty?2880:3040
    const k=Math.max(w/width,h/(width*9/16))
    renderer.camera.setViewport(w/k,h/k)
    renderer.camera.position.set((w/k-width)*(.5-pose.focus/100),empty?900:950,0)
   }
   const dt=item.frozen?0:Math.min((now-last)/1000,.08);last=now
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
   const moving=item.motion&&!item.frozen&&!reduced.matches
   background.alpha=moving?settings.effectStrength/100:0
   background.timeScale=background.alpha>0?1:0
   item.waterStrength=background.alpha
   updatePose(item,dt)
   drawRoom(item)
   if(item.light){
    if(canvas.dataset.time!==item.light.time)canvas.dataset.time=item.light.time
    item.drawn=item.light.key
   }else if(canvas.dataset.time)delete canvas.dataset.time
   if(front&&front.loaded&&front.elapsed>=front.duration)drawCharacter(item,front,dt)
   if(!canvas.dataset.ready){
    canvas.dataset.ready='true'
    if(item.interactive)voice.enter(item)
    if(previous&&current===item)fadeTimer=setTimeout(retire,1000)
   }
  }
  if(item.frozen){
   item.redraw=()=>draw(performance.now())
   item.observer=new ResizeObserver(item.redraw)
   item.observer.observe(canvas)
  }
  draw(performance.now())
 }
 function retire(){
  clearTimeout(fadeTimer)
  dispose(previous)
  previous=null
 }
 function preview(canvas,role,cache,onImage,onError){
  const view={canvas,role,controls:new AbortController()}
  const {signal}=view.controls
  const pending=Object.keys(locale.expressions[role]).sort().filter(id=>!cache.has(id))
  const tile=document.createElement('canvas')
  tile.width=tile.height=176
  const copy=tile.getContext('2d')
  let sample,selected,last=0,ready=false
  canvas.dataset.role=role
  const center=role==='arona'?40:0
  function thumbnail(id){
   const {renderer,context}=view
   sample.setToSetupPose()
   for(const name of ['Idle_01',id]){
    sample.data.findAnimation(name).apply(sample,0,.6,true,null,1,spine.MixBlend.replace,spine.MixDirection.mixIn)
   }
   sample.updateWorldTransform(spine.Physics.reset)
   context.gl.viewport(0,0,tile.width,tile.height)
   render({renderer,context,skeleton:sample})
   copy.clearRect(0,0,tile.width,tile.height)
   copy.drawImage(canvas,0,canvas.height-tile.height,tile.width,tile.height,0,0,tile.width,tile.height)
   cache.set(id,tile.toDataURL('image/webp',.9))
   onImage(id)
  }
  function refresh(){
   cancelAnimationFrame(view.frame)
   last=0
   if(ready&&!view.closed&&!document.hidden)view.frame=requestAnimationFrame(draw)
  }
  function draw(now){
   if(view.closed||document.hidden)return
   try{
    const {renderer:{camera},context:{gl}}=view
    if(gl.isContextLost())throw new Error(locale.ui.webglLost)
    if(!last||pending.length||now-last>=32){
     if(!last){
      const scale=Math.max(2,176/Math.max(1,Math.min(canvas.clientWidth,canvas.clientHeight)))
      canvas.width=Math.max(176,Math.round(canvas.clientWidth*scale))
      canvas.height=Math.max(176,Math.round(canvas.clientHeight*scale))
     }
     if(pending.length){
      camera.setViewport(800,800)
      camera.position.set(center,985,0)
      for(let i=0;i<2&&pending.length;i++)thumbnail(pending.shift())
     }
     const factor=Math.min(canvas.width/740,canvas.height/800)
     camera.setViewport(canvas.width/factor,canvas.height/factor)
     camera.position.set(center,1390-camera.viewportHeight/2,0)
     gl.viewport(0,0,canvas.width,canvas.height)
     setExpression(view,selected,.6)
     updatePose(view,reduced.matches||!last?0:Math.min(.08,(now-last)/1000))
     render(view)
     if(!canvas.dataset.ready)canvas.dataset.ready='true'
     last=now
    }
    if(pending.length||!reduced.matches)view.frame=requestAnimationFrame(draw)
   }catch(error){onError(error)}
  }
  loadView(view,models[role]).then(()=>{
   if(view.closed)return
   const {skeleton,state}=view
   sample=new spine.Skeleton(skeleton.data)
   state.setAnimation(0,'Idle_01',true).trackTime=.6
   ready=true
   refresh()
  }).catch(error=>{if(!view.closed)onError(error)})
  document.addEventListener('visibilitychange',refresh,{signal})
  reduced.addEventListener('change',refresh,{signal})
  const observer=new ResizeObserver(refresh)
  observer.observe(canvas)
  return {
   select(id){selected=id;refresh()},
   dispose(){observer.disconnect();dispose(view)}
  }
 }
 function sync(host,sky,pose,showClock,showDate,dutyRole='off',mouseFollow=false,light=null,frozen=false,motion=false){
  prepareNight(light)
  syncDuty(host,dutyRole,mouseFollow)
  if(duty&&duty.language!==locale.language){
   duty.language=locale.language
   duty.canvas.setAttribute('aria-label',locale.ui.dutyLabel.replace('{name}',locale.characterNames[duty.role]))
  }
  if(host&&(showClock||showDate)){
   clock.firstChild.hidden=!showClock
   clock.lastChild.hidden=!showDate
   const d=new Date(),date=locale.date.format(d)
   const time=d.toTimeString().slice(0,5)
   if(clock.firstChild.textContent!==time)clock.firstChild.textContent=time
   if(clock.lastChild.textContent!==date)clock.lastChild.textContent=date
   if(clock.parentNode!==host)host.prepend(clock)
  }else clock.remove()
  const interactive=!frozen&&pose?.id!=='off'&&dutyRole==='off'
  if(current&&current.host===host&&current.sky===sky&&current.pose===pose&&current.interactive===interactive&&current.frozen===frozen){
   if(current.light&&!light&&current.lighting){
    current.lighting.dispose()
    current.lighting=null
   }
   current.light=light
   current.motion=motion
   if(frozen&&current.drawn!==light.key)current.redraw?.()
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
  if(host&&pose&&!frozen&&current?.host===host&&current.canvas.dataset.ready&&!current.closed&&!current.front){
   previous=current
   previous.canvas.id='sk-previous'
   previous.controls?.abort()
  }else dispose(current)
  current=null
  if(!host||!pose)return
  const canvas=document.createElement('canvas')
  canvas.id=frozen?'sk-light':'sk-scene';canvas.setAttribute('aria-hidden','true')
  if(previous)previous.canvas.after(canvas)
  else host.prepend(canvas)
  const item=current={host,canvas,sky,pose,interactive,mouseFollow,pointer:null,light,frozen,motion}
  start(item).catch(error=>{if(!item.closed){console.warn(locale.ui.staticSceneError,error);retire();dispose(item)}})
 }
 async function prepareNight(light){
  if(!light?.moon||nightPending||nightImage!==undefined)return
  nightPending=true
  try{nightImage=await nightLightMap(models.night)}
  catch(error){nightImage=null;console.warn(locale.ui.staticSceneError,error)}
  nightPending=false
  current?.redraw?.()
  for(const item of lightPreviews.values())item.redraw?.()
 }
 sync.previewLight=(panel,pose,light)=>{
  prepareNight(light)
  const host=panel.querySelector('[data-sk-dusk-view]')
  const old=lightPreviews.get(panel)
  const image=host.querySelector('img')
  stillLighting(image,light)
  if(old&&pose&&old.pose===pose&&old.host===host){
   old.light=light
   if(old.drawn!==light.key)old.redraw?.()
   return
  }
  if(old){dispose(old);lightPreviews.delete(panel)}
  if(!pose)return
  const canvas=document.createElement('canvas')
  image.src=pose.still
  host.append(canvas)
  const item={host,canvas,sky:'day',pose,frozen:true,light}
  lightPreviews.set(panel,item)
  start(item).catch(error=>{if(!item.closed){console.warn(locale.ui.staticSceneError,error);dispose(item)}})
 }
 sync.preview=preview
 return sync
}
