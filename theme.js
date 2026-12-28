function mount(ctx,React,css,images,models,voices){
 const root=document.documentElement, style=document.createElement('style')
 const scene=classroom(models,playVoice),water=ocean(), reduced=matchMedia('(prefers-reduced-motion: reduce)')
 const key='shittim-v2'
 const defaults={enabled:true,sky:'auto',motion:!reduced.matches,intro:!reduced.matches,pose:reduced.matches?'off':'00',clock:true,date:true,sidebar:true,voice:true,subtitles:false,dayStyle:'ocean',nightStyle:'deep',loading:'classic',home:reduced.matches?'static':'dynamic',workspace:'static'}
 const state={...defaults}
 try{
  state.sky=localStorage.getItem('shittim-sky')||'auto'
  const stored=JSON.parse(localStorage.getItem(key))
  Object.assign(state,stored)
  if(stored?.clock===false&&stored.date===undefined)state.date=false
 }catch{}
 if(!['auto','night','day'].includes(state.sky))state.sky='auto'
 const poses=['00','01','02','03','11','extra','off']
 for(const period of ['day','night']){
  const name=period+'Pose'
  defaults[name]=defaults.pose
  state[name]??=state.pose
  if(!poses.includes(state[name]))state[name]=defaults.pose
 }
 delete state.pose
 delete defaults.pose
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
 function still(period){
  return models[period].stills[state[period+'Pose']]||images[period==='day'?0:1]
 }
 function preview(panel){
  for(const el of panel.querySelectorAll('[data-period]')){
   const period=el.dataset.period
   el.dataset.skPalette=state[period+'Style']
   const img=el.querySelector('img')
   if(img.dataset.pose!==state[period+'Pose']){
    img.src=still(period)
    img.dataset.pose=state[period+'Pose']
   }
   el.querySelector('b').hidden=!state.clock
   el.querySelector('small').hidden=!state.date
   el.querySelector('i').hidden=!state.sidebar
  }
 }
 document.head.append(style)
 function customizeBoot(){
  const boot=document.querySelector('[data-dsh-boot]')
  const card=boot?.firstElementChild
  if(!boot||!card)return()=>{}
  const wordmark=card.firstElementChild
  const spinner=card.querySelector('[data-dsh-boot-spinner]')
  const hint=[...card.children].find(el=>el!==wordmark&&el!==spinner)
  const old={wordmark:wordmark?.textContent,hint:hint?.textContent}
  boot.dataset.skBoot='true'
  boot.style.setProperty('--sk-boot-image',`url("${images[3]}")`)
  if(wordmark)wordmark.textContent='什亭之匣'
  if(hint)hint.textContent='正在加载插件…'
  return()=>{
   if(!boot.isConnected)return
   delete boot.dataset.skBoot
   boot.style.removeProperty('--sk-boot-image')
   if(wordmark)wordmark.textContent=old.wordmark
   if(hint)hint.textContent=old.hint
  }
 }
 const restoreBoot=customizeBoot()
 const panels=new Set()
 const checkRow=(key,label)=>'<label>'+label+'<input type="checkbox" name="'+key+'"></label>'
 function selectRow(key,label,options){
  return '<label>'+label+'<select name="'+key+'">'+Object.entries(options).map(([value,title])=>'<option value="'+value+'">'+title+'</option>').join('')+'</select></label>'
 }
 function periodSettings(period,title,names){
  const options=poses.map((value,i)=>'<option value="'+value+'">'+(names[i]||'关闭角色')+'</option>').join('')
  return '<section data-period="'+period+'"><h4>'+title+'</h4>'+
   '<div class="sk-thumb"><img alt="'+title+'场景预览"><i></i><b>'+(period==='day'?'10:16':'21:05')+'</b><small>12月28日</small><em></em></div>'+
   selectRow(period+'Style','配色',palettes[period])+
   '<label>场景<select name="'+period+'Pose">'+options+'</select></label></section>'
 }
 const modes={dynamic:'动态教室',static:'静态教室',native:'原生背景'}
 const settings=[
  checkRow('enabled','启用主题'),
  selectRow('sky','昼夜模式',{auto:'跟随时间',day:'白天',night:'夜晚'}),
  '<p>06:00 切换白天，18:00 进入黄昏，21:00 切换夜晚。</p>',
  selectRow('home','新会话背景',modes),
  selectRow('workspace','常规工作区背景',modes),
  '<p>静态模式保留所选场景，停止角色、水面和光影动画。</p>',
  '<div class="sk-periods">',
  periodSettings('day','白天',['课桌午睡','窗边远眺','桌上小憩','浇花时光','独坐课桌','窗边剪影']),
  periodSettings('night','夜晚',['窗边回眸','独坐课桌','夜间小憩','海边伸展','探头问候','深夜书桌']),
  '</div><h4>界面显示</h4>',
  checkRow('clock','时钟'),checkRow('date','日期'),checkRow('sidebar','左侧栏'),
  '<p>按 Alt + Shift + B 可随时恢复或隐藏左侧栏。</p>',
  checkRow('motion','水面与光影'),checkRow('voice','日语语音'),checkRow('subtitles','显示字幕'),
  '<h4>载入动画</h4>',checkRow('intro','打开 DSH 时播放'),
  selectRow('loading','动画样式',{classic:'图标开场与等待画面',quick:'快速淡入淡出'}),
  '<div class="sk-actions"><button type="button" data-preview="day">预览白天</button><button type="button" data-preview="night">预览夜晚</button></div>',
  '<p>点击画面或按 Esc 跳过。按 Alt + Shift + S 重播当前动画。</p>',
  '<footer><button type="button" data-reset>恢复默认</button><span role="status"></span></footer>'
 ].join('')
 let screen,timer,room,dead=false,voiceAudio,subtitleTimer
 const subtitle=document.createElement('div')
 subtitle.id='sk-subtitle'
 subtitle.setAttribute('aria-live','polite')
 function playVoice(role){
  if(!state.enabled||!state.voice)return
  const prefix=role==='plana'?'NP0035':'Arona'
  const source=voices?.ja?.[prefix+'_Default_TTS']
  if(!source)return
  voiceAudio?.pause()
  voiceAudio=new Audio(source)
  voiceAudio.play().catch(()=>{})
  if(state.subtitles){
   subtitle.textContent=role==='plana'?'普拉纳':'阿罗娜'
   if(!subtitle.isConnected)document.body.append(subtitle)
   clearTimeout(subtitleTimer)
   subtitleTimer=setTimeout(()=>subtitle.remove(),2400)
  }
 }
 function clear(){clearTimeout(timer);screen?.remove();screen=null}
 function sky(){
  const hour=new Date().getHours()
  return state.sky==='auto'?(hour<6||hour>=21?'night':'day'):state.sky
 }
 function detachRoom(){
  if(!room)return
  room.style.removeProperty('--sk-dusk')
  delete room.dataset.skRoom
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
  const period=sky(),preferred=state[period+'Pose']
  const pose=preferred==='extra'?(period==='day'?'12':'04'):preferred
  const dynamic=mode==='dynamic'
  if(room){
   if(room.dataset.skRoom!==mode)room.dataset.skRoom=mode
   const id=period+preferred
   if(backdrop.dataset.scene!==id){
    backdrop.src=still(period)
    backdrop.dataset.scene=id
   }
   if(backdrop.parentNode!==room)room.prepend(backdrop)
   const now=new Date(),hour=now.getHours()+now.getMinutes()/60
   const dusk=state.sky==='auto'?Math.max(0,Math.min(1,(hour-18)/2,21-hour),Math.min(1,7-hour,hour-5)):0
   room.style.setProperty('--sk-dusk',dusk.toFixed(3))
  }
  scene(room,period,dynamic?pose:'off',home&&state.clock,home&&state.date)
  water(dynamic&&state.motion&&room,period==='night')
 }
 function resetRoot(){
  delete root.dataset.sky
  delete root.dataset.skPalette
  delete root.dataset.skSidebar
 }
 function update(){
  if(state.enabled){
   root.dataset.sky=sky()
   root.dataset.skPalette=state[sky()+'Style']
   root.dataset.skSidebar=state.sidebar?'show':'hide'
  }else{resetRoot();clear();voiceAudio?.pause();subtitle.remove()}
  for(const panel of panels){
   preview(panel)
   for(const el of panel.querySelectorAll('input,select,[data-preview]')){
    if(el.type==='checkbox')el.checked=state[el.name]
    else if(el.name)el.value=state[el.name]
    el.disabled=!state.enabled&&el.name!=='enabled'
   }
  }
  syncRoom()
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
  screen.innerHTML='<img class="sk-splash" alt=""><div class="sk-mark"><img alt="什亭之匣"></div><div class="sk-load"><span>Now Loading</span><i></i><i></i><i></i></div><button type="button">跳过 ›</button>'
  screen.querySelector('.sk-splash').src=images[period==='night'?3:2]
  screen.querySelector('.sk-mark img').src=images[4]
  screen.onclick=clear
  screen.onanimationend=e=>{if(e.target===screen)clear()}
  document.body.append(screen)
  timer=setTimeout(clear,state.loading==='quick'?1550:3200)
 }
 function Settings(){
  const ref=React.useRef(null)
  React.useLayoutEffect(()=>{
   const panel=ref.current
   panel.innerHTML=settings
   panel.onchange=e=>{
    const el=e.target
    state[el.name]=el.type==='checkbox'?el.checked:el.value
    save()
   }
   panel.onclick=e=>{
    const el=e.target.closest('button')
    if(el?.dataset.preview)play(el.dataset.preview)
    if(el?.hasAttribute('data-reset')){Object.assign(state,defaults);save()}
   }
   panels.add(panel)
   update()
   return ()=>{panels.delete(panel);panel.replaceChildren();panel.onchange=panel.onclick=null}
  },[])
  return React.createElement('div',{className:'sk-integrated',ref})
 }
 ctx.slots.inject('plugins.bundle.config',()=>ctx.slots.register({name:'plugins.bundle.config',key:'dsh-shittim-local'},Settings))
 function shortcut(e){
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
  if(document.hidden)clear()
  else{
   update()
   if(state.intro&&!document.querySelector('dialog[open]'))play()
  }
 }
 document.addEventListener('visibilitychange',onVisible)
 if(state.intro&&!document.hidden)play()
 const changes=new MutationObserver(entries=>{
  if(entries.some(e=>e.target.matches('[class$="_root"]')))syncRoom()
 })
 changes.observe(document.body,{attributes:true,subtree:true,attributeFilter:['data-phase']})
 const check=setInterval(()=>{
  if(document.hidden)return
  if(state.enabled&&root.dataset.sky!==sky())update()
  else syncRoom()
 },800)
 return ()=>{dead=true;changes.disconnect();document.removeEventListener('visibilitychange',onVisible);clearInterval(check);clearTimeout(subtitleTimer);voiceAudio?.pause();subtitle.remove();clear();detachRoom();scene(null);water(false);restoreBoot();style.remove();resetRoot();document.removeEventListener('keydown',shortcut,true)}
}



