function classroom(models,onTouch){
 const clock=document.createElement('time')
 clock.id='sk-clock'
 clock.innerHTML='<b></b><span></span>'
 let current,previous,fadeTimer
 function dispose(item){
  if(!item||item.closed)return
  item.closed=true
  clearTimeout(item.foregroundTimer)
  if(item.planaFrame)cancelAnimationFrame(item.planaFrame)
  item.planaCanvas?.remove()
  item.planaAtlas?.dispose()
  item.planaRenderer?.dispose()
  item.planaContext?.dispose()
  item.planaContext?.gl?.getExtension('WEBGL_lose_context')?.loseContext()
  cancelAnimationFrame(item.frame)
  item.host.removeEventListener('pointerup',item.touch)
  item.canvas.remove()
  item.atlas?.dispose()
  item.renderer?.dispose()
  item.context?.dispose()
  item.context?.gl?.getExtension('WEBGL_lose_context')?.loseContext()
 }
 async function start(item){
  const {canvas,host,sky,pose}=item,model=models[sky]
  const textures=await Promise.all(model.pages.map(async src=>{
   const img=new Image();img.src=src;await img.decode();return img
  }))
  if(item.closed)return
  const context=item.context=new spine.ManagedWebGLRenderingContext(canvas,{alpha:true,antialias:false})
  if(!context.gl)throw new Error("WebGL unavailable")
  const gl=context.gl,renderer=item.renderer=new spine.SceneRenderer(canvas,context)
  const atlas=item.atlas=new spine.TextureAtlas(model.atlas)
  atlas.pages.forEach((p,i)=>{
   if(typeof WebGL2RenderingContext!=='undefined'&&gl instanceof WebGL2RenderingContext)p.minFilter=spine.TextureFilter.MipMapLinearLinear
   p.setTexture(new spine.GLTexture(context,textures[i]))
  })
  const binary=new spine.SkeletonBinary(new spine.AtlasAttachmentLoader(atlas))
  const data=binary.readSkeletonData(Uint8Array.from(atob(model.binary),c=>c.charCodeAt(0)))
  const skeleton=new spine.Skeleton(data),state=new spine.AnimationState(new spine.AnimationStateData(data))
  const focus=sky==='night'?{'00':.14,'01':.35,'02':.42,'03':.5,'04':.5,'11':.5}:{'00':.17,'01':.32,'02':.21,'03':.15,'11':.35,'12':.5}
  const idle='Idle_'+pose
  state.data.defaultMix=.16
  state.setAnimation(0,idle,true)
  state.addListener({
   start(entry){if(entry.trackIndex===1)canvas.dataset.action=entry.animation.name},
   end(entry){if(entry.trackIndex===1)delete canvas.dataset.action}
  })
  const tracks=[idle+'_Touch_M',idle+'_Touch_A']
  const bones=new Set(tracks.flatMap(name=>data.findAnimation(name).timelines.map(t=>t.boneIndex)))
  function hitsCharacter(x,y){
   const camera=renderer.camera
   const point=camera.screenToWorld(new spine.Vector3(x,y,0),canvas.clientWidth,canvas.clientHeight)
   const margin=camera.viewportHeight*.045
   return skeleton.bones.some(b=>bones.has(b.data.index)&&Math.hypot(b.worldX-point.x,b.worldY-point.y)<margin)
  }
  async function startPlana(){
   const model=models.plana
   if(!model||item.closed)return
   const canvas=item.planaCanvas=document.createElement('canvas')
   canvas.id='sk-plana'
   host.prepend(canvas)
   const images=await Promise.all(model.pages.map(async src=>{const img=new Image();img.src=src;await img.decode();return img}))
   if(item.closed)return
   const context=item.planaContext=new spine.ManagedWebGLRenderingContext(canvas,{alpha:true,antialias:false})
   if(!context.gl)throw new Error('WebGL unavailable')
   const renderer=item.planaRenderer=new spine.SceneRenderer(canvas,context),atlas=item.planaAtlas=new spine.TextureAtlas(model.atlas)
   atlas.pages.forEach((p,i)=>p.setTexture(new spine.GLTexture(context,images[i])))
   const data=new spine.SkeletonBinary(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(Uint8Array.from(atob(model.binary),c=>c.charCodeAt(0)))
   const plana=new spine.Skeleton(data),actions=new spine.AnimationState(new spine.AnimationStateData(data))
   plana.setToSetupPose();plana.updateWorldTransform(spine.Physics.update)
   const offset=new spine.Vector2(),size=new spine.Vector2();plana.getBounds(offset,size,[])
   actions.setAnimation(0,'Idle_01',true)
   let last=0
   item.planaTouch=e=>{
    const rect=canvas.getBoundingClientRect()
    if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom)return false
    onTouch?.('plana')
    canvas.classList.add('sk-foreground')
    clearTimeout(item.foregroundTimer)
    item.foregroundTimer=setTimeout(()=>canvas.classList.remove('sk-foreground'),2200)
    actions.setAnimation(0,'Pat_01_M',false)
    actions.addAnimation(0,'Idle_01',true,.1)
    canvas.dataset.action='Pat_01_M'
    setTimeout(()=>delete canvas.dataset.action,900)
    return true
   }
   function drawPlana(now){
    if(item.closed)return
    item.planaFrame=requestAnimationFrame(drawPlana)
    if(now-last<1000/30-1||document.hidden||!canvas.isConnected||context.gl.isContextLost())return
    const w=canvas.clientWidth,h=canvas.clientHeight
    if(!w||!h)return
    const scale=Math.min(devicePixelRatio,1920/w,1440/h),cw=Math.round(w*scale),ch=Math.round(h*scale)
    if(canvas.width!==cw||canvas.height!==ch||!last){
     canvas.width=cw;canvas.height=ch;context.gl.viewport(0,0,cw,ch)
     const factor=Math.max(w/1300,h/2800)
     renderer.camera.setViewport(w/factor,h/factor)
     renderer.camera.position.set(offset.x+size.x/2,offset.y+size.y/2,0)
    }
    const dt=Math.min((now-last)/1000,.08);last=now
    actions.update(dt);actions.apply(plana);plana.update(dt);plana.updateWorldTransform(spine.Physics.update)
    context.gl.clearColor(0,0,0,0);context.gl.clear(context.gl.COLOR_BUFFER_BIT)
    renderer.begin();renderer.drawSkeleton(plana,false);renderer.end()
   }
   drawPlana(performance.now())
  }
  let last=0
  item.touch=e=>{
   if(e.button!==0||e.target.closest('button,a,input,textarea,[contenteditable=true],[class*="_card"],[role=button],select'))return
   if(item.planaTouch?.(e))return
   const r=canvas.getBoundingClientRect()
   if(!hitsCharacter(e.clientX-r.left,e.clientY-r.top))return
   onTouch?.('arona')
   canvas.classList.add('sk-foreground')
   clearTimeout(item.foregroundTimer)
   item.foregroundTimer=setTimeout(()=>canvas.classList.remove('sk-foreground'),2200)
   if(state.getCurrent(1)?.animation.name.includes('Touch'))return
   tracks.forEach((name,i)=>{
    state.setAnimation(i+1,name,false)
    state.addEmptyAnimation(i+1,.18,0)
   })
  }
  host.addEventListener('pointerup',item.touch)
  startPlana().catch(error=>{if(!item.closed)console.warn('什亭之匣 · 普拉纳场景不可用',error)})
  function draw(now){
   if(item.closed)return
   item.frame=requestAnimationFrame(draw)
   if(now-last<1000/30-1||document.hidden||!canvas.isConnected||gl.isContextLost())return
   const w=canvas.clientWidth,h=canvas.clientHeight
   if(!w||!h)return
   const scale=Math.min(devicePixelRatio,1920/w,1440/h)
   const cw=Math.round(w*scale),ch=Math.round(h*scale)
   if(canvas.width!==cw||canvas.height!==ch||!last){
    canvas.width=cw;canvas.height=ch;gl.viewport(0,0,cw,ch)
    const k=Math.max(w/3040,h/1710)
    renderer.camera.setViewport(w/k,h/k)
    renderer.camera.position.set((w/k-3040)*(.5-focus[pose]),950,0)
   }
   const dt=Math.min((now-last)/1000,.08);last=now
   state.update(dt);state.apply(skeleton);skeleton.update(dt);skeleton.updateWorldTransform(spine.Physics.update)
   gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT)
   renderer.begin();renderer.drawSkeleton(skeleton,false);renderer.end()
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
  if(host&&pose!=='off'&&current?.host===host&&current.canvas.dataset.ready&&!current.closed){
   previous=current
   previous.canvas.id='sk-previous'
   previous.host.removeEventListener('pointerup',previous.touch)
  }else dispose(current)
  current=null
  if(!host||pose==='off')return
  const canvas=document.createElement('canvas')
  canvas.id='sk-scene';canvas.setAttribute('aria-hidden','true')
  if(previous)previous.canvas.after(canvas)
  else host.prepend(canvas)
  const item=current={host,canvas,sky,pose}
  start(item).catch(error=>{if(!item.closed){console.warn('什亭之匣 · 使用静态教室',error);retire();dispose(item)}})
 }
}

