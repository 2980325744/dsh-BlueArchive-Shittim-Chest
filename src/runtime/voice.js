function backgroundMusic(src,state){
 let track,playback,frame,level,blocked=false,speaking=false
 function detach(){
  blocked=false
  document.removeEventListener('click',retry)
  document.removeEventListener('keydown',retry)
 }
 function retry(){
  detach()
  sync()
 }
 function pause(){
  detach()
  playback=level=null
  cancelAnimationFrame(frame)
  track?.pause()
 }
 function volume(duration){
  if(!track||track.paused)return
  const target=state.bgmVolume/100*(speaking ? .35 : 1)
  if(level===target)return
  level=target
  const from=track.volume,start=performance.now()
  cancelAnimationFrame(frame)
  function fade(now){
   const progress=Math.min(1,Math.max(0,(now-start)/duration))
   track.volume=from+(target-from)*progress
   if(progress<1)frame=requestAnimationFrame(fade)
  }
  if(from!==target)frame=requestAnimationFrame(fade)
 }
 function duck(active){
  if(speaking===active)return
  speaking=active
  volume(active?140:480)
 }
 function sync(){
  if(!state.enabled||!state.soundEnabled||!state.bgm||document.hidden||document.getElementById('sk-start')){
   pause()
   return
  }
  if(blocked||playback)return
  if(!track){
   track=new Audio(src)
   track.loop=true
  }
  if(!track.paused){volume(100);return}
  track.volume=0
  level=null
  const start=playback=track.play()
  start.then(()=>{
   if(playback!==start)return
   playback=null
   volume(650)
  },error=>{
   if(playback!==start)return
   playback=null
   if(error.name!=='NotAllowedError')return
   blocked=true
   document.addEventListener('click',retry)
   document.addEventListener('keydown',retry)
  })
 }
 function dispose(){
  pause()
  track=null
 }
 return {sync,duck,dispose}
}

function classroomVoice(voices,state,locale){
 const music=backgroundMusic(voices.bgm,state)
 const subtitle=document.createElement('div')
 subtitle.id='sk-subtitle'
 subtitle.setAttribute('role','status')
 subtitle.setAttribute('aria-atomic','true')
 const speaker=document.createElement('b'),text=document.createElement('span')
 subtitle.append(speaker,text)
 const last=new Map(),envelopes=new Map(),reduced=matchMedia('(prefers-reduced-motion: reduce)')
 let room,dutyRoom,lines,audio,idleTimer,captionTimer,pending=false,interval,greeting,spoken,decoder,replyRole=null
 function available(){
  return state.enabled&&state.soundEnabled!==false&&state.voice&&(room?.canvas?.isConnected||dutyRoom?.canvas?.isConnected)&&!document.hidden&&!document.getElementById('sk-start')
 }
 function speech(event){
  music.duck(event==='playing')
  const face=voices.expressions?.[spoken]
  const role=spoken?.startsWith('NP0035_')?'plana':'arona'
  const view=[room?.front,dutyRoom].find(item=>item?.role===role)
  if(face)view?.reactions?.speech(event,face)
 }
 function stop(){
  clearTimeout(idleTimer)
  clearTimeout(captionTimer)
  idleTimer=null
  greeting=null
  replyRole=null
  speech('stop')
  spoken=null
  document.removeEventListener('click',retry)
  document.removeEventListener('keydown',retry)
  if(audio){
   audio.onplaying=audio.onpause=audio.onended=audio.onerror=null
   audio.pause()
   audio=null
  }
  subtitle.remove()
  dutyRoom?.resize?.()
 }
 async function decodeMouth(id){
  envelopes.set(id,null)
  try{
   decoder??=new OfflineAudioContext(1,1,24000)
   const bytes=Uint8Array.from(atob(voices.ja[id].split(',')[1]),c=>c.charCodeAt(0))
   const decoded=await decoder.decodeAudioData(bytes.buffer)
   const channels=Array.from({length:decoded.numberOfChannels},(_,i)=>decoded.getChannelData(i))
   const step=Math.round(decoded.sampleRate/60),levels=new Float32Array(Math.ceil(decoded.length/step))
   let peak=0
   for(let frame=0;frame<levels.length;frame++){
    const start=frame*step,end=Math.min(start+step,decoded.length)
    let energy=0
    for(const channel of channels)for(let i=start;i<end;i++)energy+=channel[i]*channel[i]
    const level=Math.sqrt(energy/((end-start)*channels.length))
    levels[frame]=level
    peak=Math.max(peak,level)
   }
   const ceiling=Math.max(.04,peak*.7)
   for(let i=0;i<levels.length;i++)levels[i]=Math.min(1,Math.max(0,(levels[i]-.006)/ceiling))
   envelopes.set(id,levels)
   if(spoken===id)dutyRoom?.resize?.()
  }catch{}
 }
 function mouth(role){
  if(!state.voiceLipsync||reduced.matches||!available()||!audio||audio.paused||audio.ended||audio.muted||audio.volume===0||!spoken)return null
  if((spoken.startsWith('NP0035_')?'plana':'arona')!==role)return null
  if(!envelopes.has(spoken))decodeMouth(spoken)
  const levels=envelopes.get(spoken)
  return levels?.[Math.floor(audio.currentTime*60)]??null
 }
 function idle(){
  if(!available()||!room||room.front||!state.sceneVoice||!interval||audio||idleTimer)return
  idleTimer=setTimeout(()=>{
   idleTimer=null
   if(!available()||!room||room.front||!state.sceneVoice)return
   if(!room.canvas.getClientRects().length||document.querySelector('dialog[open],[role=dialog][aria-modal=true]'))idle()
   else play(lines.idle)
  },interval)
 }
 function translate(){
  const id=subtitle.dataset.voice
  if(!id)return
  speaker.textContent=locale.characterNames[id.startsWith('NP0035_')?'plana':'arona']
  text.textContent=locale.subtitles[id]
 }
 function caption(){
  if(!audio||audio.paused||!state.subtitles){subtitle.remove();return}
  const host=(dutyRoom||room)?.host
  if(!host){subtitle.remove();return}
  if(subtitle.parentNode!==host)host.append(subtitle)
 }
 function retry(){
  if(pending&&available())refresh()
 }
 function play(pool){
  stop()
  pending=false
  if(!available()||!pool?.length)return
  const choices=pool.length>1?pool.filter(entry=>entry!==last.get(pool)):pool
  const choice=choices[Math.floor(Math.random()*choices.length)]
  last.set(pool,choice)
  const queue=[].concat(choice)
  function next(){
   if(!available()){stop();return}
   const id=queue.shift()
   spoken=id
   const clip=audio=new Audio(voices.ja[id])
   subtitle.dataset.voice=id
   translate()
   clip.onplaying=()=>{
    if(audio!==clip)return
    speech('playing')
    caption()
    dutyRoom?.resize?.()
   }
   clip.onpause=()=>{if(audio===clip&&!clip.ended)speech('pause')}
   clip.onended=()=>{
    if(audio!==clip)return
    speech('end')
    audio=null
    spoken=null
    replyRole=null
    dutyRoom?.resize?.()
    if(greeting){play(greeting);return}
    if(queue.length){subtitle.remove();next();return}
    const tail=Math.max(0,1200-clip.currentTime*1000)
    captionTimer=setTimeout(()=>subtitle.remove(),tail)
    idle()
   }
   function failed(error){
    if(audio!==clip)return
    if(greeting){play(greeting);return}
    stop()
    if(error?.name==='NotAllowedError'&&room&&!room.front){
     pending='enter'
     document.addEventListener('click',retry)
     document.addEventListener('keydown',retry)
    }else idle()
   }
   clip.onerror=failed
   clip.play().catch(failed)
   if(dutyRoom)caption()
  }
  next()
 }
 function refresh(){
  music.sync()
  if(state.soundEnabled===false)pending=false
  const delay=Number(state.voiceIdle)*1000
  if(interval!==delay){
   interval=delay
   clearTimeout(idleTimer)
   idleTimer=null
  }
  if(!available()||(room&&!state.sceneVoice&&!room.front)){stop();return}
  if(audio){caption();dutyRoom?.resize?.()}
  else if(!state.subtitles)subtitle.remove()
  if(pending==='fade')return
  if(pending==='enter'&&room&&!room.front)play(lines.enter)
  else idle()
 }
 function enter(item){
  room=item
  lines=voices.rooms[item.sky][item.pose.id]
  const fades=item.canvas.getAnimations().filter(a=>a.transitionProperty==='opacity')
  pending=state.soundEnabled===false?false:'fade'
  function ready(){
   if(room!==item||pending!=='fade')return
   pending='enter'
   refresh()
  }
  if(fades.length)Promise.allSettled(fades.map(a=>a.finished)).then(ready)
  else ready()
 }
 function leave(){
  stop()
  pending=false
  room=lines=null
 }
 function setDuty(item){
  if(dutyRoom===item)return
  stop()
  pending=false
  dutyRoom=item
 }
 function wake(role){
  play(lines[role])
 }
 function greet(role){
  const pool=voices.foreground[role].greeting
  if(audio)greeting=pool
  else play(pool)
 }
 function reply(role){
  play(voices.foreground[role].reply)
  if(audio)replyRole=role
 }
 function canReply(role){
  if(!audio||audio.ended)return true
  return replyRole!==role
 }
 function back(){
  stop()
  idle()
 }
 function dispose(){
  leave()
  music.dispose()
 }
 return {translate,enter,leave,wake,greet,reply,canReply,back,refresh,setDuty,mouth,dispose}
}
