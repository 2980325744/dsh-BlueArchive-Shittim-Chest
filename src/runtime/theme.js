function themeLanguage(){
 const tag=document.documentElement.lang||navigator.language
 return /^en(?:[-_]|$)/i.test(tag)?'en':'zh'
}

function connectAppearance(scope,state,save){
 const {theme}=scope
 if(!theme?.getTheme||!theme.setTheme)return
 const modes={light:'day',dark:'night',system:'system'}
 const key='shittim-dsh-appearance'
 let current=theme.getTheme().preference,original=current
 // DSH 会持久保存外观，重启后仍需能还原接管前的选择。
 try{
  const saved=JSON.parse(localStorage.getItem(key))
  if(saved?.applied===current&&Object.hasOwn(modes,saved.original))original=saved.original
 }catch{}
 function remember(){
  try{
   if(current===original)localStorage.removeItem(key)
   else localStorage.setItem(key,JSON.stringify({original,applied:current}))
  }catch{}
 }
 function sync(period){
  const next=!period?original:state.sky==='system'?'system':period==='night'||state.sky==='dusk'?'dark':'light'
  if(current===next||!Object.hasOwn(modes,current)||!Object.hasOwn(modes,next))return
  current=next
  remember()
  theme.setTheme(next)
 }
 const off=scope.on('theme/change',({preference})=>{
  if(preference===current)return
  current=original=preference
  remember()
  if(!state.enabled||!Object.hasOwn(modes,preference))return
  state.sky=modes[preference]
  save()
 })
 return {sync,dispose(){off();sync(null)}}
}

function mount(ctx,React,css,images,models,voices,locales){
 const root=document.documentElement, style=document.createElement('style')
 const reduced=matchMedia('(prefers-reduced-motion: reduce)')
 const systemDark=matchMedia('(prefers-color-scheme: dark)')
 const locale={}
 function setLanguage(language){
  Object.assign(locale,locales[language],{language,date:new Intl.DateTimeFormat(language,{dateStyle:'long'})})
 }
 setLanguage(themeLanguage())
 const key='shittim-v2'
 const introKey='shittim-intro-played-v1'
 let introPlayed=false
 try{introPlayed=sessionStorage.getItem(introKey)==='1'}catch{}
 const defaults={enabled:true,sky:'auto',motion:!reduced.matches,workspaceWater:false,workspaceDuty:'arona',workspaceGaze:true,intro:!reduced.matches,dayPose:'random',nightPose:'random',clock:true,date:true,sidebar:true,voice:true,voiceLipsync:true,sceneVoice:true,voiceIdle:'30',subtitles:true,subtitleStyle:'semi',dayStyle:'ocean',nightStyle:'deep',loading:'classic',home:reduced.matches?'static':'dynamic',workspace:'static',cursorEnabled:true,cursorStyle:'regular',cursorSize:'normal'}
 Object.assign(defaults,{solarCity:'none',solarCoords:null,duskTime:1170,lightSun:100,lightChroma:100,lightPeople:50,lightClouds:true})
 Object.assign(defaults,{effectStrength:45,soundEnabled:true,bgm:false,bgmVolume:40})
 Object.assign(defaults,{workspaceDutySize:100,dutyPosition:null,foregroundPosition:null,expressionMode:'natural',expressionAuto:true,fixedArona:'01',fixedPlana:'01'})
 const state={...defaults}
 try{
  state.sky=localStorage.getItem('shittim-sky')||'auto'
  const stored=JSON.parse(localStorage.getItem(key))
  Object.assign(state,stored)
  if(!stored?.sceneVersion){
   for(const period of ['day','night']){
    const name=period+'Pose'
    state[name]=(stored?.[name]??stored?.pose)==='off'?'off':'random'
   }
  }
  if(stored?.clock===false&&stored.date===undefined)state.date=false
 }catch{}
 state.sky=skyMode(state.sky)
 if(state.solarCity!=='custom'&&!solar.site(state))state.solarCity='none'
 state.solarCoords=state.solarCity==='custom'?solar.coordinates(state.solarCoords):null
 if(!Number.isInteger(state.duskTime)||state.duskTime<1080||state.duskTime>1259)state.duskTime=defaults.duskTime
 for(const name of ['lightSun','lightChroma','lightPeople']){
  if(!Number.isFinite(state[name])||state[name]<0||state[name]>(name==='lightPeople'?100:200))state[name]=defaults[name]
 }
 for(const name of ['lightClouds','soundEnabled','bgm']){
  if(typeof state[name]!=='boolean')state[name]=defaults[name]
 }
 for(const name of ['bgmVolume','effectStrength']){
  if(!Number.isFinite(state[name])||state[name]<0||state[name]>100)state[name]=defaults[name]
 }
 const idleOptions=locale.ui.voiceIdleOptions
 if(!Object.hasOwn(idleOptions,state.voiceIdle))state.voiceIdle=defaults.voiceIdle
 if(!['semi','transparent'].includes(state.subtitleStyle))state.subtitleStyle=defaults.subtitleStyle
 const effects=roomEffects(state,models.night.star)
 const voice=classroomVoice(voices,state,locale),scene=classroom(models,locale,voice,state,(name,point)=>{
  state[name]=point
  save()
 })
 if(!['regular','millennium'].includes(state.cursorStyle))state.cursorStyle=defaults.cursorStyle
 if(!['small','normal','large','extra'].includes(state.cursorSize))state.cursorSize=defaults.cursorSize
 if(!['off','arona','plana','daily'].includes(state.workspaceDuty))state.workspaceDuty=defaults.workspaceDuty
 if(!['natural','fixed','off'].includes(state.expressionMode))state.expressionMode=defaults.expressionMode
 if(typeof state.expressionAuto!=='boolean')state.expressionAuto=defaults.expressionAuto
 for(const [role,key] of Object.entries(expressionKeys)){
  if(!Object.hasOwn(locale.expressions[role],state[key]))state[key]='01'
 }
 if(!Number.isFinite(state.workspaceDutySize)||state.workspaceDutySize<50||state.workspaceDutySize>200)state.workspaceDutySize=100
 for(const key of ['dutyPosition','foregroundPosition']){
  if(!['x','y'].every(axis=>Number.isFinite(state[key]?.[axis])&&state[key][axis]>=0&&state[key][axis]<=1))state[key]=null
 }
 if(typeof state.workspaceGaze!=='boolean')state.workspaceGaze=defaults.workspaceGaze
 function syncDutyDate(){
  if(state.workspaceDuty!=='daily')return
  const day=new Date().toLocaleDateString('sv-SE')
  if(state.workspaceDutyDate===day&&['arona','plana'].includes(state.workspaceDutyRole))return
  state.workspaceDutyDate=day
  state.workspaceDutyRole=Math.random()<.5?'arona':'plana'
  try{localStorage.setItem(key,JSON.stringify(state))}catch{}
 }
 if(typeof state.workspaceWater!=='boolean')state.workspaceWater=defaults.workspaceWater
 state.sceneVersion=1
 delete state.pose
 delete state.waterStyle
 const picks={}
 const emptyScenes={}
 for(const period of ['day','night']){
  const key=period+'Pose',model=models[period]
  emptyScenes[period]={id:'off',focus:18,room:1,still:model.empty[1],idles:[]}
  if(!['random','off'].includes(state[key])&&!model.scenes.some(s=>s.id===state[key]))state[key]='random'
 }
 function pick(period,previous){
  const choices=models[period].scenes.filter(s=>s!==previous)
  return choices[Math.floor(Math.random()*choices.length)]
 }
 function selected(period){
  const id=state[period+'Pose']
  if(id==='off')return emptyScenes[period]
  if(id==='random')return picks[period]??=pick(period)
  return models[period].scenes.find(s=>s.id===id)
 }
 const palettes=locale.ui.palettes
 for(const period of ['day','night']){
  const name=period+'Style'
  if(!Object.hasOwn(palettes[period],state[name]))state[name]=defaults[name]
 }
 style.textContent=css
 const backdrop=document.createElement('img')
 backdrop.id='sk-still'
 backdrop.alt=''
 backdrop.draggable=false
 const locationSettings=solarSettings(state,locale,save)
 function previewLighting(panel,sun=solar.position(state)){
  const dusk=state.enabled&&state.sky==='dusk'
  const live=state.enabled&&sun
  panel.querySelector('[data-sk-dusk]').hidden=!dusk&&!live
  panel.querySelector('[name=duskTime]').closest('label').hidden=!dusk
  panel.querySelector('[data-sk-light-options]').hidden=!dusk&&state.sky!=='auto'
  const light=dusk||live?roomLighting(state,sun):null
  const view=panel.querySelector('[data-sk-dusk-view]')
  view.setAttribute('aria-label',live?locale.ui.solar.preview:locale.ui.duskPreview)
  if(live&&!light){
   const img=view.querySelector('img'),pose=selected(sun.period)
   const id=sun.period+pose.id
   if(img.dataset.still!==id){img.src=pose.still;img.dataset.still=id}
  }else delete view.querySelector('img').dataset.still
  scene.previewLight(panel,light?selected('day'):null,light)
 }
 function preview(panel){
  previewLighting(panel)
  for(const el of panel.querySelectorAll('[data-period]')){
   const period=el.dataset.period
   el.dataset.skPalette=state[period+'Style']
   const img=el.querySelector('img'),choice=selected(period)
   if(img.dataset.pose!==choice.id){
    img.src=choice.still
    img.dataset.pose=choice.id
    img.alt=locale.ui[period]+' · '+(choice.id==='off'?locale.ui.emptyScene:locale.sceneTitles[period][choice.id])
   }
   el.querySelector('b').hidden=!state.clock
   el.querySelector('small').hidden=!state.date
   el.querySelector('i').hidden=!state.sidebar
  }
 }
 document.head.append(style)
 function restoreBoot(){
  document.querySelector('[data-dsh-boot] > [data-sk-boot]')?.dispatchEvent(new Event('sk-restore-boot'))
 }
 if(state.enabled)customizeBoot(images)
 const panels=new Set()
 const gallery=expressionGallery(scene,state,save,locale)
 let screen,timer,captionTimer,room,phase,appearance,dead=false
 function showBackdrop(period,choice){
  const id=choice.id==='off'?'empty-'+period:period+choice.id
  if(backdrop.dataset.scene===id&&backdrop.dataset.room===String(choice.room))return
  backdrop.src=choice.still
  backdrop.dataset.scene=id
  backdrop.dataset.room=choice.room
  backdrop.style.objectPosition=choice.focus+'% center'
 }
 function clear(){
  clearTimeout(timer)
  clearTimeout(captionTimer)
  if(!screen)return
  removeLoading(screen)
  screen=null
  if(!dead)voice.refresh()
 }
 function sky(sun=solar.position(state)){
  return skyPeriod(state.sky,systemDark.matches,sun)
 }
 function detachRoom(){
  if(!room)return
  delete room.dataset.skRoom
  delete room.dataset.skInteraction
  backdrop.remove()
  room=null
 }
 function syncRoom(sun=solar.position(state)){
  const host=state.enabled?document.querySelector('[class*="_mainPanel"] [class$="_root"]:is([data-phase="hero"],[data-phase="active"])'):null
  const home=host?.dataset.phase==='hero'
  const mode=state[home?'home':'workspace']
  const target=mode==='native'?null:host
  if(room!==target){
   detachRoom()
   room=target
  }
  const period=sky(sun),dynamic=mode==='dynamic'
  if(home&&phase==='active'&&state[period+'Pose']==='random'){
   picks[period]=pick(period,picks[period])
   for(const panel of panels)preview(panel)
  }
  if(host)phase=host.dataset.phase
  const lighting=state.enabled?roomLighting(state,sun):null
  if(state.enabled)syncUiPalette(root,state,period,lighting)
  const pose=selected(period),light=room&&lighting
  if(room){
   if(room.dataset.skRoom!==mode)room.dataset.skRoom=mode
   showBackdrop(period,pose)
   if(backdrop.parentNode!==room)room.prepend(backdrop)
   stillLighting(backdrop,light)
  }
  const motion=!reduced.matches&&state.effectStrength>0&&(home?state.motion:state.workspaceWater)
  const dutyRole=state.workspaceDuty==='daily'?state.workspaceDutyRole:state.workspaceDuty
  const animated=dynamic&&(pose.id!=='off'||motion||light?.clouds&&!reduced.matches)
  scene(home?room:host,period,animated||light?pose:null,home&&state.clock,home&&state.date,home?'off':dutyRole,state.workspaceGaze,light,!animated,motion)
  effects(motion&&room,period==='night',pose,light)
 }
 function resetRoot(){
  delete root.dataset.sky
  clearUiPalette(root)
  delete root.dataset.skSidebar
  delete root.dataset.skSubtitleStyle
  delete root.dataset.skCursorStyle
  delete root.dataset.skCursorSize
  delete root.dataset.skCursorEnabled
 }
 function update(sun=solar.position(state)){
  syncDutyDate()
  if(state.enabled){
   root.dataset.sky=sky(sun)
   root.dataset.skSidebar=state.sidebar?'show':'hide'
   root.dataset.skSubtitleStyle=state.subtitleStyle
   if(state.cursorEnabled){
    root.dataset.skCursorEnabled='true'
    root.dataset.skCursorStyle=state.cursorStyle
    root.dataset.skCursorSize=state.cursorSize
   }else{
    delete root.dataset.skCursorEnabled
    delete root.dataset.skCursorStyle
    delete root.dataset.skCursorSize
   }
  }else{gallery.close();resetRoot();restoreBoot();clear()}
  appearance?.sync(root.dataset.sky)
  for(const panel of panels){
   locationSettings.update(panel)
   preview(panel)
   for(const el of panel.querySelectorAll('input,[data-sk-select],[data-preview],[data-sk-reset-position]')){
    if(el.type==='checkbox')el.checked=state[el.name]
    else if(el.type==='range'){
     el.value=state[el.name]
     showRange(el)
    }
    else if(el.dataset.skSelect){
     const value=state[el.dataset.skSelect], trigger=el.querySelector('[data-sk-select-trigger]'), current=el.querySelector('[data-sk-select-value]'), option=el.querySelector('[data-sk-select-option="'+value+'"]')
     if(trigger&&current&&option){current.textContent=option.textContent;trigger.setAttribute('aria-activedescendant',el.dataset.skSelect+'-'+value);el.querySelector('[data-sk-select-input]').value=value}
     el.querySelectorAll('[data-sk-select-option]').forEach(item=>item.setAttribute('aria-selected',String(item===option)))
    }
    el.disabled=!state.enabled&&el.name!=='enabled'
    if(el.dataset.skSelect)el.querySelector('[data-sk-select-trigger]').disabled=!state.enabled
   }
   gallery.update(panel)
  }
  syncRoom(sun)
  voice.refresh()
 }
 function save(){
  let result=locale.ui.saveOk
  try{localStorage.setItem(key,JSON.stringify(state))}catch{result=locale.ui.saveFail}
  update()
  for(const panel of panels)panel.querySelector('footer span').textContent=result
 }
 function play(period=sky(),pending=null,exitOnly=false){
  if(!state.enabled||dead||document.hidden)return
  clear()
  const layer=pending||loadingScreen(images,period,state.loading)
  screen=layer
  function finish(){
   if(screen!==layer)return
   if(pending&&reduced.matches){clear();return}
   const quick=layer.dataset.loading==='quick'
   const duration=quick?480:840
   const elapsed=pending?performance.now()-Number(layer.dataset.booting):0
   const delay=exitOnly?0:Math.max(0,(quick?1350:3000)-duration-elapsed)
   layer.style.setProperty('--sk-duration',duration+'ms')
   layer.style.setProperty('--sk-delay',delay+'ms')
   delete layer.dataset.booting
   layer.onanimationend=e=>{if(e.target===layer&&e.animationName==='sk-exit'&&screen===layer)clear()}
   if(root.hasAttribute('data-windows-titlebar')&&!reduced.matches){
    captionTimer=setTimeout(()=>document.body.style.setProperty('--sk-loading-ink','var(--ink)'),delay+duration*.55)
   }
   timer=setTimeout(clear,delay+duration+200)
  }
  layer.onclick=clear
  if(pending){
   layer.addEventListener('sk-boot-ready',finish,{once:true})
   layer.addEventListener('sk-boot-cancel',()=>{if(screen===layer)clear()},{once:true})
  }else{
   showLoading(layer)
   finish()
  }
  voice.refresh()
 }
 function playIntro(){
  if(!state.intro||!state.enabled||dead||document.hidden)return
  const boot=document.querySelector('#sk-start[data-booting]')
  if(!boot&&(introPlayed||document.querySelector('[data-dsh-boot]')))return
  play(sky(),boot,introPlayed)
  introPlayed=true
  try{sessionStorage.setItem(introKey,'1')}catch{}
 }
 function showRange(el){
  const label=el.name==='duskTime'?lightClock(el.valueAsNumber):el.value+'%'
  el.nextElementSibling.value=label
  el.setAttribute('aria-valuetext',label)
 }
 function Settings(){
  const ref=React.useRef(null)
  React.useLayoutEffect(()=>{
   const panel=ref.current
   panel.innerHTML=settingsMarkup(locale,models)
   panel.oninput=e=>{
    const el=e.target
    if(el.matches('[data-sk-lat],[data-sk-lng]'))locationSettings.cancel()
    if(el.type!=='range')return
    state[el.name]=el.valueAsNumber
    showRange(el)
    if(el.name==='bgmVolume'){voice.refresh();return}
    if(el.name!=='workspaceDutySize'&&el.name!=='effectStrength')previewLighting(panel)
    syncRoom()
   }
   panel.onchange=e=>{
    const el=e.target
    if(!el.name)return
    if(el.name==='solarCity'&&el.value!==state.solarCity)locationSettings.change(panel)
    if(el.value==='random'&&el.name.endsWith('Pose')){
     const period=el.name.slice(0,-4)
     picks[period]=pick(period,selected(period))
    }
    state[el.name]=el.type==='checkbox'?el.checked:el.type==='range'?el.valueAsNumber:el.value
    save()
   }
   panel.onclick=e=>{
    if(!e.target.closest('[data-sk-select]'))panel.querySelectorAll('.sk-select-menu').forEach(item=>{item.hidden=true;item.previousElementSibling?.setAttribute('aria-expanded','false')})
    const option=e.target.closest('[data-sk-select-option]')
    if(option){
     const select=option.closest('[data-sk-select]')
     const input=select.querySelector('[data-sk-select-input]')
     input.value=option.dataset.skSelectOption
     input.dispatchEvent(new Event('change',{bubbles:true}))
     select.querySelector('[data-sk-select-trigger]').click()
     return
    }
    const trigger=e.target.closest('[data-sk-select-trigger]')
    if(trigger){
     const select=trigger.closest('[data-sk-select]'),menu=select.querySelector('.sk-select-menu'),open=!menu.hidden
     panel.querySelectorAll('.sk-select-menu').forEach(item=>{item.hidden=true;item.previousElementSibling?.setAttribute('aria-expanded','false')})
     menu.hidden=open
     trigger.setAttribute('aria-expanded',String(!open))
     if(!open)menu.querySelector('[aria-selected=true]')?.focus()
     return
    }
    const el=e.target.closest('button')
    locationSettings.click(panel,el)
    if(el?.hasAttribute('data-sk-open-expressions'))gallery.open(el)
    if(el?.dataset.preview)play(el.dataset.preview)
    if(el?.hasAttribute('data-sk-reset-position')){state.dutyPosition=state.foregroundPosition=null;save()}
    if(el?.hasAttribute('data-reset')){Object.assign(state,defaults);save()}
   }
   panel.onkeydown=e=>{
    if(e.key==='Enter'&&e.target.matches('[data-sk-lat],[data-sk-lng]')){
     e.preventDefault()
     panel.querySelector('[data-sk-apply-location]').click()
     return
    }
    const trigger=e.target.closest('[data-sk-select-trigger]'),option=e.target.closest('[data-sk-select-option]')
    if(trigger&&(e.key==='ArrowDown'||e.key==='ArrowUp'||e.key==='Enter'||e.key===' ')){
     e.preventDefault()
     if(e.key==='Enter'||e.key===' '){trigger.click();return}
     trigger.click()
     const choices=[...trigger.closest('[data-sk-select]').querySelectorAll('[data-sk-select-option]')],index=choices.findIndex(item=>item.getAttribute('aria-selected')==='true')
     choices[Math.max(0,Math.min(choices.length-1,index+(e.key==='ArrowDown'?1:-1)))]?.focus()
    }else if(option&&['ArrowUp','ArrowDown','Home','End'].includes(e.key)){
     e.preventDefault()
     const choices=option.parentElement.children
     const next={ArrowUp:option.previousElementSibling,ArrowDown:option.nextElementSibling,Home:choices[0],End:choices[choices.length-1]}
     next[e.key]?.focus()
    }else if(option&&(e.key==='Enter'||e.key===' ')){e.preventDefault();option.click()
    }else if(e.key==='Escape'){panel.querySelectorAll('.sk-select-menu').forEach(item=>{item.hidden=true;item.previousElementSibling?.setAttribute('aria-expanded','false')})}
   }
   panels.add(panel)
   update()
   return ()=>{
    locationSettings.cancel()
    if(gallery.owns(panel))gallery.close()
    scene.previewLight(panel,null)
    panels.delete(panel)
    panel.replaceChildren()
    panel.oninput=panel.onchange=panel.onclick=panel.onkeydown=null
   }
  },[])
  return React.createElement('div',{className:'sk-integrated',ref})
 }
 ctx.inject?.(['theme'],scope=>{
  appearance=connectAppearance(scope,state,save)
  appearance?.sync(state.enabled?sky():null)
  return ()=>{appearance?.dispose();appearance=null}
 })
 ctx.slots.inject('plugins.bundle.config',()=>ctx.slots.register({name:'plugins.bundle.config',key:'dsh-bluearchive-shittim-chest'},Settings))
 function shortcut(e){
  if(document.getElementById('sk-expressions')){
   if(e.key==='Escape'&&!e.isComposing){
    e.preventDefault()
    e.stopPropagation()
    gallery.close()
   }
   return
  }
  if(e.key==='Escape'&&screen){
   clear()
   e.preventDefault()
   e.stopPropagation()
   return
  }
  if(!e.altKey||!e.shiftKey||e.repeat)return
  if(!state.enabled)return
  if(e.code==='KeyB'){state.sidebar=!state.sidebar;save()}
  if(e.code==='KeyS')play()
  if(e.code==='KeyD'){state.sky=sky()==='day'?'night':'day';save()}
 }
 document.addEventListener('keydown',shortcut,true)
 update()
 function onVisible(){
  if(document.hidden){clear();voice.refresh()}
  else{
   update()
   if(!document.querySelector('dialog[open]'))playIntro()
  }
 }
 function onMotionChange(){
  if(reduced.matches&&screen&&!screen.hasAttribute('data-booting'))clear()
  syncRoom()
 }
 function onSchemeChange(){
  if(state.enabled&&state.sky==='system')update()
 }
 document.addEventListener('visibilitychange',onVisible)
 reduced.addEventListener('change',onMotionChange)
 systemDark.addEventListener('change',onSchemeChange)
 playIntro()
 function syncLanguage(){
  const language=themeLanguage()
  if(language===locale.language)return
  setLanguage(language)
  locationSettings.cancel()
  gallery.close()
  for(const panel of panels)locationSettings.translate(panel,settingsMarkup(locale,models))
  voice.translate()
  update()
 }
 const changes=new MutationObserver(entries=>{
  if(entries.some(e=>e.attributeName==='lang'))syncLanguage()
  if(entries.some(e=>e.target.matches('[class$="_root"]')))syncRoom()
 })
 changes.observe(root,{attributes:true,attributeFilter:['lang']})
 changes.observe(document.body,{attributes:true,subtree:true,attributeFilter:['data-phase']})
 let lastMinute
 const check=setInterval(()=>{
  if(dead||document.hidden)return
  syncDutyDate()
  const sun=state.enabled?solar.position(state):null
  if(state.enabled&&root.dataset.sky!==sky(sun))update(sun)
  else{
   syncRoom(sun)
   if(sun&&panels.size){
    const minute=Math.floor(Date.now()/60000)
    for(const panel of panels){
     if(lastMinute!==minute)locationSettings.update(panel)
     previewLighting(panel,sun)
    }
    lastMinute=minute
   }
  }
 },800)
 return ()=>{
  dead=true
  locationSettings.cancel()
  appearance?.dispose()
  appearance=null
  gallery.close()
  changes.disconnect()
  reduced.removeEventListener('change',onMotionChange)
  systemDark.removeEventListener('change',onSchemeChange)
  document.removeEventListener('visibilitychange',onVisible)
  document.removeEventListener('keydown',shortcut,true)
  clearInterval(check)
  clear()
  detachRoom()
  for(const panel of panels)scene.previewLight(panel,null)
  scene(null)
  effects(false)
  voice.dispose()
  restoreBoot()
  style.remove()
  resetRoot()
 }
}
