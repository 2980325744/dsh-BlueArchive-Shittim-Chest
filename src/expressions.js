const expressionCatalog={
 arona:[
  ['01','微笑','日常'],['02','好奇','日常'],['03','眯眼笑','开心'],['04','吓一跳','惊讶'],
  ['05','生气','生气'],['06','气红脸','生气'],['07','紧张','困扰'],['08','慌张','困扰'],
  ['09','苦笑','困扰'],['10','叹气','困扰'],['11','心花怒放','开心'],['12','欢呼','开心'],
  ['13','得意','开心'],['14','鼓脸','生气'],['15','担心','困扰'],['16','害羞','害羞'],
  ['17','晕乎乎','特别'],['18','难为情','害羞'],['19','脸红','害羞'],['20','开朗','开心'],
  ['21','心动','开心'],['22','星星眼','特别'],['23','陶醉','开心'],['24','嘀咕','日常'],
  ['25','惊喜','惊讶'],['26','半信半疑','困扰'],['27','委屈','困扰'],['28','愣住','惊讶'],
  ['29','眩晕','特别'],['30','眼冒金星','特别'],['31','浅笑','日常'],['32','灿烂笑容','开心'],
  ['99','安静闭眼','日常']
 ],
 plana:[
  ['00','沉静','日常'],['01','平静','日常'],['02','倾听','日常'],['03','微笑','开心'],
  ['04','无奈','困扰'],['05','抗议','生气'],['06','疑惑','困扰'],['07','意外','惊讶'],
  ['08','好奇','惊讶'],['09','星星眼','特别'],['10','生气','生气'],['11','不满','生气'],
  ['12','为难','困扰'],['13','眩晕','特别'],['14','害羞','害羞'],['15','浅笑','开心'],
  ['16','眯眼笑','开心'],['17','心动','害羞'],['18','脸红','害羞'],['19','严肃','生气'],
  ['20','苦笑','困扰'],['99','安静闭眼','日常']
 ]
}
const expressionKeys={arona:'fixedArona',plana:'fixedPlana'}
const expressionOptions={
 arona:{hover:['02','31','03'],tap:['31','32','20','22'],pat:['03','32'],blush:['11','16','19'],repeat:['14','04','05'],idle:['03','99','31'],drag:'04',dizzy:'29'},
 plana:{hover:['08','03','02'],tap:['03','15','08','09'],pat:['03','16'],blush:['18','15','17'],repeat:['11','06','07'],idle:['99','03','15'],drag:'07',dizzy:'13'}
}

function detectShake(){
 let last=0,x,y
 function reset(){x=y=null}
 function axis(peak){return {peak,sign:0,turns:[]}}
 function reversed(a,value,now){
  const distance=value-a.peak
  if(distance*a.sign>0){
   a.peak=value
   return false
  }
  if(Math.abs(distance)<56)return false
  if(a.sign)a.turns.push(now)
  a.sign=Math.sign(distance)
  a.peak=value
  while(now-a.turns[0]>1200)a.turns.shift()
  return a.turns.length>=4
 }
 function move(e,now){
  if(!x||now-last>330){
   x=axis(e.clientX)
   y=axis(e.clientY)
  }
  last=now
  if(!reversed(x,e.clientX,now)&&!reversed(y,e.clientY,now))return false
  reset()
  return true
 }
 return {move,reset}
}

function characterReactions(view,settings,reduced,hit){
 const {canvas,role,controls:{signal}}=view
 const choices=expressionOptions[role],shake=detectShake(),recent=[],taps=[]
 let reaction,automatic,speaking,pat,dragging=false
 let hoverAt=0,hoverAfter=0,autoAfter=0,idleAt=performance.now()+90000
 let repeatAfter=0,dizzyAfter=0,quietUntil=0,composing=false,selecting=false
 function natural(){
  return !reduced.matches&&(settings.expressionMode??'natural')==='natural'
 }
 function choose(type){
  const pool=choices[type]
  const candidates=pool.filter(id=>!recent.includes(id))
  const options=candidates.length?candidates:pool.filter(id=>id!==recent.at(-1))
  const id=options[Math.floor(Math.random()*options.length)]??pool[0]
  recent.push(id)
  if(recent.length>2)recent.shift()
  return id
 }
 function busy(now){
  return composing||selecting||now<quietUntil||document.hidden||!canvas.isConnected||canvas.hidden||
   document.querySelector('dialog[open],[role=dialog][aria-modal=true],#sk-start')||!canvas.getClientRects().length
 }
 function activity(){
  hoverAt=0
  idleAt=performance.now()+90000
  automatic=null
  shake.reset()
 }
 function input(){
  activity()
  quietUntil=performance.now()+5000
 }
 function cancel(){
  activity()
  reaction=pat=null
  taps.length=0
  composing=false
 }
 function move(e){
  const now=performance.now()
  idleAt=now+90000
  if(automatic?.type==='idle')automatic=null
  if(!natural()||!canvas.dataset.ready||e.pointerType!=='mouse'||(!dragging&&(e.buttons||view.release))||pat?.until===Infinity||composing||selecting||now<quietUntil){
   hoverAt=0
   shake.reset()
   return
  }
  if(now>=dizzyAfter&&shake.move(e,now)&&!busy(now)){
   reaction={type:'dizzy',id:choices.dizzy,until:now+1800}
   dizzyAfter=now+8000
   hoverAt=0
  }
  if(dragging||!settings.expressionAuto||now<hoverAfter||now<autoAfter||speaking||reaction)return
  if(!hit(view,e))hoverAt=0
  else if(!hoverAt)hoverAt=now+450
 }
 window.addEventListener('pointermove',move,{signal,capture:true,passive:true})
 window.addEventListener('pointerout',e=>{if(!e.relatedTarget)activity()},{signal})
 window.addEventListener('blur',cancel,{signal})
 for(const type of ['pointerdown','wheel','dragstart'])document.addEventListener(type,activity,{signal,capture:true,passive:true})
 for(const type of ['keydown','input','compositionend'])document.addEventListener(type,e=>{
  if(e.type==='compositionend')composing=false
  input()
 },{signal,capture:true})
 document.addEventListener('compositionstart',()=>{composing=true;input()},{signal,capture:true})
 document.addEventListener('selectionchange',()=>{
  selecting=document.getSelection()?.isCollapsed===false
  if(selecting)activity()
 },{signal})
 document.addEventListener('visibilitychange',cancel,{signal})
 reduced.addEventListener('change',cancel,{signal})
 function tap(body){
  if(!natural())return true
  const now=performance.now()
  activity()
  if(body&&now>=repeatAfter){
   taps.push(now)
   while(now-taps[0]>2000)taps.shift()
   if(taps.length>=3){
    taps.length=0
    repeatAfter=now+8000
    reaction={type:'repeat',id:choose('repeat'),until:now+1000}
    return false
   }
  }
  const silent=body&&now<repeatAfter
  if(reaction?.type!=='repeat'||now>=reaction.until)reaction={type:'tap',id:choose('tap'),until:now+950,silent}
  return !silent
 }
 function speech(event,id){
  activity()
  if(event==='playing'){
   speaking={type:'voice',id,until:Infinity}
   if(reaction?.type==='tap'&&!reaction.silent)reaction=null
  }else if(event==='end')speaking={type:'voice',id,until:performance.now()+600}
  else speaking=null
 }
 function startPat(){
  activity()
  if(natural())pat={type:'pat',id:choose('pat'),change:performance.now()+1500,until:Infinity}
 }
 function endPat(){
  if(pat)pat.until=performance.now()+1200
 }
 function startDrag(){
  activity()
  dragging=true
  reaction=null
 }
 function endDrag(){
  dragging=false
  activity()
 }
 function select(now){
  if(speaking&&now>=speaking.until)speaking=null
  if(reaction&&now>=reaction.until)reaction=null
  if(pat&&now>=pat.until)pat=null
  if(!natural()){
   if(pat||reaction||automatic||hoverAt||taps.length)cancel()
   if(settings.expressionMode==='fixed')return {type:'fixed',id:settings[expressionKeys[role]]||'01'}
   return
  }
  if(pat){
   if(pat.until===Infinity&&now>=pat.change){
    pat.id=choose('blush')
    pat.change=Infinity
   }
   if(pat.until===Infinity||!dragging&&!reaction&&!speaking)return pat
  }
  if(reaction?.type==='dizzy'||reaction?.type==='repeat'||reaction?.silent)return reaction
  if(dragging)return {type:'drag',id:choices.drag}
  if(speaking)return speaking
  if(reaction)return reaction
  if(!settings.expressionAuto||view.release||automatic&&now>=automatic.until){
   automatic=null
   hoverAt=0
  }else if(automatic||hoverAt&&now>=hoverAt||now>=idleAt){
   if(busy(now))activity()
   else if(!automatic&&now>=autoAfter){
    const type=hoverAt?'hover':'idle'
    automatic={type,id:choose(type),until:now+(hoverAt?1000:1500+Math.random()*1000)}
    hoverAt=0
    hoverAfter=now+12000
    autoAfter=now+30000
    idleAt=now+90000+Math.random()*90000
   }
  }
  return automatic
 }
 function update(){
  const face=select(performance.now())
  const id=face?.id
  if(canvas.dataset.reaction!==face?.type){
   if(face)canvas.dataset.reaction=face.type
   else delete canvas.dataset.reaction
  }
  const code=id||(settings.expressionMode==='off'?null:'01')
  if((canvas.dataset.expression||null)===code)return
  if(!code){
   delete canvas.dataset.expression
   view.state.clearTrack(3)
   view.skeleton.setToSetupPose()
   return
  }
  const track=view.state.setAnimation(3,code,true)
  track.mixDuration=canvas.dataset.expression&&!reduced.matches?.18:0
  canvas.dataset.expression=code
 }
 return {update,speech,tap,startPat,endPat,startDrag,endDrag}
}
