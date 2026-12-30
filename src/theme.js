function mount(ctx,React,css,images,models,voices){
 const root=document.documentElement, style=document.createElement('style')
 const water=ocean(), reduced=matchMedia('(prefers-reduced-motion: reduce)')
 const key='shittim-v2'
 const introKey='shittim-intro-played-v1'
 let introPlayed=false
 try{introPlayed=sessionStorage.getItem(introKey)==='1'}catch{}
 const defaults={enabled:true,sky:'auto',motion:!reduced.matches,workspaceWater:false,workspaceDuty:'arona',workspaceGaze:true,intro:!reduced.matches,dayPose:'random',nightPose:'random',clock:true,date:true,sidebar:true,voice:true,voiceLipsync:true,sceneVoice:true,voiceIdle:'30',subtitles:true,subtitleStyle:'semi',dayStyle:'ocean',nightStyle:'deep',loading:'classic',home:reduced.matches?'static':'dynamic',workspace:'static',cursorEnabled:true,cursorStyle:'regular',cursorSize:'normal'}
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
 if(!['auto','night','day'].includes(state.sky))state.sky='auto'
 const idleOptions={'0':'关闭','15':'15 秒','30':'30 秒','60':'1 分钟','120':'2 分钟','300':'5 分钟','600':'10 分钟'}
 if(!Object.hasOwn(idleOptions,state.voiceIdle))state.voiceIdle=defaults.voiceIdle
 if(!['semi','transparent'].includes(state.subtitleStyle))state.subtitleStyle=defaults.subtitleStyle
 const voice=classroomVoice(voices,state),scene=classroom(models,voice,state,(name,point)=>{
  state[name]=point
  save()
 })
 if(!['regular','millennium'].includes(state.cursorStyle))state.cursorStyle=defaults.cursorStyle
 if(!['small','normal','large','extra'].includes(state.cursorSize))state.cursorSize=defaults.cursorSize
 if(!['off','arona','plana','daily'].includes(state.workspaceDuty))state.workspaceDuty=defaults.workspaceDuty
 if(!['natural','fixed','off'].includes(state.expressionMode))state.expressionMode=defaults.expressionMode
 if(typeof state.expressionAuto!=='boolean')state.expressionAuto=defaults.expressionAuto
 for(const [role,key] of Object.entries(expressionKeys)){
  if(!expressionCatalog[role].some(([id])=>id===state[key]))state[key]='01'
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
 const picks={}
 const emptyScenes={}
 for(const period of ['day','night']){
  const key=period+'Pose',model=models[period]
  emptyScenes[period]={id:'off',title:'关闭角色',focus:18,room:1,still:model.empty[1],idles:['Idle_background_00']}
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
 const palettes={day:{ocean:'晴空蓝',mint:'薄荷绿',peach:'朝霞粉'},night:{deep:'深海蓝',violet:'星云紫',tide:'潮汐青'}}
 for(const period of ['day','night']){
  const name=period+'Style'
  if(!Object.hasOwn(palettes[period],state[name]))state[name]=defaults[name]
 }
 style.textContent=css
 const backdrop=document.createElement('img')
 backdrop.id='sk-still'
 backdrop.alt=''
 backdrop.draggable=false
 function preview(panel){
  for(const el of panel.querySelectorAll('[data-period]')){
   const period=el.dataset.period
   el.dataset.skPalette=state[period+'Style']
   const img=el.querySelector('img'),choice=selected(period)
   if(img.dataset.pose!==choice.id){
    img.src=choice.still
    img.dataset.pose=choice.id
    img.alt=(period==='day'?'白天':'夜晚')+' · '+choice.title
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
 if(state.enabled)customizeBoot(images.day,images.night)
 const panels=new Set()
 const gallery=expressionGallery(scene,state,save)
 const checkRow=(key,label)=>'<label>'+label+'<input type="checkbox" name="'+key+'"></label>'
 function selectRow(key,label,options){
  const native=Object.entries(options).map(([value,title])=>'<option value="'+value+'">'+title+'</option>').join('')
  return '<label>'+label+'<span class="sk-select" data-sk-select="'+key+'"><select name="'+key+'" data-sk-select-input tabindex="-1" aria-hidden="true">'+native+'</select><button type="button" class="sk-select-trigger" data-sk-select-trigger aria-haspopup="listbox" aria-expanded="false"><span data-sk-select-value></span><i aria-hidden="true"></i></button><span class="sk-select-menu" role="listbox" hidden>'+Object.entries(options).map(([value,title])=>'<button type="button" role="option" data-sk-select-option="'+value+'">'+title+'</button>').join('')+'</span></span></label>'
 }
 function periodSettings(period,title){
  const options=Object.fromEntries([{id:'random',title:'随机场景'},...models[period].scenes,emptyScenes[period]].map(s=>[s.id,s.title]))
  return '<section data-period="'+period+'"><h4>'+title+'</h4>'+
   '<div class="sk-thumb"><img alt="'+title+'场景预览"><i></i><b>'+(period==='day'?'10:16':'21:05')+'</b><small>12月28日</small><em></em></div>'+
   selectRow(period+'Style','配色',palettes[period])+
   selectRow(period+'Pose','场景',options)+'</section>'
 }
 const modes={dynamic:'动态教室',static:'静态教室',native:'原生背景'}
 const settings=[
  checkRow('enabled','启用主题'),
  selectRow('sky','昼夜模式',{auto:'跟随时间',day:'白天',night:'夜晚'}),
  '<p>06:00 切换白天，18:00 进入黄昏，21:00 切换夜晚。</p>',
  selectRow('home','新会话背景',modes),
  checkRow('motion','新会话水波纹'),
  selectRow('workspace','常规工作区背景',modes),
  selectRow('workspaceDuty','工作区值日生',{arona:'阿罗娜',plana:'普拉纳',daily:'每日随机',off:'关闭'}),
  '<label>值日生大小<span class="sk-size"><input type="range" name="workspaceDutySize" min="50" max="200" step="5" aria-label="值日生大小"><output></output></span></label>',
  checkRow('workspaceGaze','角色视线跟随鼠标'),
  checkRow('workspaceWater','工作区水波纹'),
  '<div class="sk-placement"><span>长按值日生或前景角色的身体，光标变化后拖动。</span><button type="button" data-sk-reset-position>重置位置</button></div>',
  '<p>每日随机按本地日期更换值日生。两处角色的位置分别保存。</p>',
  '<p>随机场景在进入新会话时更换。水波纹仅显示在教室水面上，系统开启「减少动态效果」时暂停。</p>',
  '<div class="sk-periods">',
  periodSettings('day','白天'),
  periodSettings('night','夜晚'),
  '</div><h4>界面显示</h4>',
  checkRow('clock','时钟'),checkRow('date','日期'),checkRow('sidebar','左侧栏'),
  '<p>按 Alt + Shift + B 可随时恢复或隐藏左侧栏。</p>',
  '<h4>角色表情</h4>',
  selectRow('expressionMode','表情模式',{natural:'自然互动',fixed:'固定表情',off:'关闭'}),
  checkRow('expressionAuto','低频停留与待机表情'),
  '<p>自然互动时，轻点、连点和摸头会有不同回应。快速来回晃动鼠标可触发眩晕。</p>',
  '<div class="sk-placement"><span></span><button type="button" data-sk-open-expressions aria-haspopup="dialog">预览与固定表情</button></div>',
  '<h4>语音与字幕</h4>',checkRow('voice','日语语音'),checkRow('voiceLipsync','语音口型同步'),checkRow('subtitles','显示中文字幕'),selectRow('subtitleStyle','字幕背景',{semi:'半透明',transparent:'透明'}),
  checkRow('sceneVoice','场景入场与待机语音'),selectRow('voiceIdle','待机语音间隔',idleOptions),
  '<p>点击角色唤醒她。站定后，轻点可听应答，按住头部左右拖动可以摸头。</p>',
  '<h4>光标</h4>',checkRow('cursorEnabled','启用配套光标'),selectRow('cursorStyle','样式',{regular:'Blue Archive 普通版',millennium:'Millennium 千年版'}),selectRow('cursorSize','大小',{small:'小（24 px）',normal:'标准（32 px）',large:'大（40 px）',extra:'特大（48 px）'}),
  '<h4>载入动画</h4>',checkRow('intro','首次打开 DSH 时播放'),
  selectRow('loading','动画样式',{classic:'图标开场与等待画面',quick:'快速淡入淡出'}),
  '<div class="sk-actions"><button type="button" data-preview="day">预览白天</button><button type="button" data-preview="night">预览夜晚</button></div>',
  '<p>点击画面或按 Esc 跳过。按 Alt + Shift + S 重播当前动画。</p>',
  '<footer><button type="button" data-reset>恢复默认</button><span role="status"></span></footer>'
 ].join('')
 let screen,timer,room,phase,dead=false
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
  if(!screen)return
  screen.remove()
  screen=null
  if(!dead)voice.refresh()
 }
 function sky(){
  const hour=new Date().getHours()
  return state.sky==='auto'?(hour<6||hour>=21?'night':'day'):state.sky
 }
 function detachRoom(){
  if(!room)return
  room.style.removeProperty('--sk-dusk')
  delete room.dataset.skRoom
  delete room.dataset.skInteraction
  backdrop.remove()
  room=null
 }
 function syncRoom(){
  const host=state.enabled?document.querySelector('[class*="_mainPanel"] [class$="_root"]:is([data-phase="hero"],[data-phase="active"])'):null
  const home=host?.dataset.phase==='hero'
  const mode=state[home?'home':'workspace']
  const target=mode==='native'?null:host
  if(room!==target){
   detachRoom()
   room=target
  }
  const period=sky(),dynamic=mode==='dynamic'
  if(home&&phase==='active'&&state[period+'Pose']==='random'){
   picks[period]=pick(period,picks[period])
   for(const panel of panels)preview(panel)
  }
  if(host)phase=host.dataset.phase
  const pose=selected(period)
  if(room){
   if(room.dataset.skRoom!==mode)room.dataset.skRoom=mode
   showBackdrop(period,pose)
   if(backdrop.parentNode!==room)room.prepend(backdrop)
   const now=new Date(),hour=now.getHours()+now.getMinutes()/60
   const dusk=state.sky==='auto'?Math.max(0,Math.min(1,(hour-18)/2,21-hour),Math.min(1,7-hour,hour-5)):0
   room.style.setProperty('--sk-dusk',dusk.toFixed(3))
  }
  const waves=!reduced.matches&&(home?state.motion:state.workspaceWater)
  const dutyRole=state.workspaceDuty==='daily'?state.workspaceDutyRole:state.workspaceDuty
  scene(home?room:host,period,dynamic&&(pose.id!=='off'||waves)?pose:null,home&&state.clock,home&&state.date,home?'off':dutyRole,state.workspaceGaze)
  water(waves&&room,period==='night',pose.focus)
 }
 function resetRoot(){
  delete root.dataset.sky
  delete root.dataset.skPalette
  delete root.dataset.skSidebar
  delete root.dataset.skSubtitleStyle
  delete root.dataset.skCursorStyle
  delete root.dataset.skCursorSize
  delete root.dataset.skCursorEnabled
 }
 function update(){
  syncDutyDate()
  if(state.enabled){
   root.dataset.sky=sky()
   root.dataset.skPalette=state[sky()+'Style']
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
  for(const panel of panels){
   preview(panel)
   for(const el of panel.querySelectorAll('input,[data-sk-select],[data-preview],[data-sk-reset-position]')){
    if(el.type==='checkbox')el.checked=state[el.name]
    else if(el.type==='range'){
     el.value=state[el.name]
     el.nextElementSibling.value=el.value+'%'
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
  syncRoom()
  voice.refresh()
 }
 function save(){
  let result='已自动保存'
  try{localStorage.setItem(key,JSON.stringify(state))}catch{result='仅本次生效，无法保存'}
  update()
  for(const panel of panels)panel.querySelector('footer span').textContent=result
 }
 function play(period=sky()){
  if(!state.enabled||dead||document.hidden)return
  clear()
  screen=document.createElement('div')
  screen.id='sk-start'
  screen.dataset.loading=state.loading
  screen.setAttribute('role','status')
  screen.innerHTML='<img class="sk-splash" alt=""><div class="sk-mark"><img alt="什亭之匣"></div><div class="sk-load"><span>Now Loading</span><i></i><i></i><i></i></div>'
  screen.querySelector('.sk-splash').src=images[period]
  screen.querySelector('.sk-mark img').src=images.icon
  screen.onclick=clear
  screen.onanimationend=e=>{if(e.target===screen)clear()}
  document.body.append(screen)
  voice.refresh()
  timer=setTimeout(clear,state.loading==='quick'?1550:3200)
 }
 function playIntro(){
  if(introPlayed||!state.intro||!state.enabled||dead||document.hidden)return
  introPlayed=true
  try{sessionStorage.setItem(introKey,'1')}catch{}
  play()
 }
 function Settings(){
  const ref=React.useRef(null)
  React.useLayoutEffect(()=>{
   const panel=ref.current
   panel.innerHTML=settings
   panel.oninput=e=>{
    const el=e.target
    if(el.name!=='workspaceDutySize')return
    state.workspaceDutySize=el.valueAsNumber
    el.nextElementSibling.value=el.value+'%'
    syncRoom()
   }
   panel.onchange=e=>{
    const el=e.target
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
    if(el?.hasAttribute('data-sk-open-expressions'))gallery.open(el)
    if(el?.dataset.preview)play(el.dataset.preview)
    if(el?.hasAttribute('data-sk-reset-position')){state.dutyPosition=state.foregroundPosition=null;save()}
    if(el?.hasAttribute('data-reset')){Object.assign(state,defaults);save()}
   }
   panel.onkeydown=e=>{
    const trigger=e.target.closest('[data-sk-select-trigger]'),option=e.target.closest('[data-sk-select-option]')
    if(trigger&&(e.key==='ArrowDown'||e.key==='ArrowUp'||e.key==='Enter'||e.key===' ')){
     e.preventDefault()
     if(e.key==='Enter'||e.key===' '){trigger.click();return}
     trigger.click()
     const choices=[...trigger.closest('[data-sk-select]').querySelectorAll('[data-sk-select-option]')],index=choices.findIndex(item=>item.getAttribute('aria-selected')==='true')
     choices[Math.max(0,Math.min(choices.length-1,index+(e.key==='ArrowDown'?1:-1)))]?.focus()
    }else if(option&&(e.key==='Enter'||e.key===' ')){e.preventDefault();option.click()
    }else if(e.key==='Escape'){panel.querySelectorAll('.sk-select-menu').forEach(item=>{item.hidden=true;item.previousElementSibling?.setAttribute('aria-expanded','false')})}
   }
   panels.add(panel)
   update()
   return ()=>{
    if(gallery.owns(panel))gallery.close()
    panels.delete(panel)
    panel.replaceChildren()
    panel.oninput=panel.onchange=panel.onclick=panel.onkeydown=null
   }
  },[])
  return React.createElement('div',{className:'sk-integrated',ref})
 }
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
 document.addEventListener('visibilitychange',onVisible)
 reduced.addEventListener('change',syncRoom)
 playIntro()
 const changes=new MutationObserver(entries=>{
  if(entries.some(e=>e.target.matches('[class$="_root"]')))syncRoom()
 })
 changes.observe(document.body,{attributes:true,subtree:true,attributeFilter:['data-phase']})
 const check=setInterval(()=>{
  if(document.hidden)return
  syncDutyDate()
  if(state.enabled&&root.dataset.sky!==sky())update()
  else syncRoom()
 },800)
 return ()=>{dead=true;gallery.close();changes.disconnect();reduced.removeEventListener('change',syncRoom);document.removeEventListener('visibilitychange',onVisible);clearInterval(check);clear();detachRoom();scene(null);water(false);restoreBoot();style.remove();resetRoot();document.removeEventListener('keydown',shortcut,true)}
}



