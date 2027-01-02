function solarMarkup(ui,selectRow){
 const events=['dawn','sunrise','sunset','dusk'].map(key=>'<div><dt>'+ui[key]+'</dt><dd data-sk-event="'+key+'"></dd></div>')
 return [
  '<div data-sk-solar hidden>',
  selectRow('solarCity',ui.location,{none:ui.none,custom:ui.custom,...ui.cities}),
  '<div class="sk-coordinates" hidden>',
  '<label>'+ui.latitude+'<input data-sk-lat type="number" step="any" min="-90" max="90" placeholder="39.90" title="'+ui.signs+'"></label>',
  '<label>'+ui.longitude+'<input data-sk-lng type="number" step="any" min="-180" max="180" placeholder="116.41" title="'+ui.signs+'"></label>',
  '<button type="button" data-sk-apply-location>'+ui.apply+'</button></div>',
  '<div class="sk-location"><span></span><button type="button" data-sk-locate>'+ui.locate+'</button></div>',
  '<p role="status" data-sk-location-status></p>',
  '<div class="sk-solar-day" hidden><div class="sk-solar-date"><span></span><time></time></div><dl>'+events.join('')+'</dl></div>',
  '<p data-sk-solar-help></p></div>'
 ].join('')
}

function solarSettings(state,locale,save){
 let pending
 const savedCoords=new WeakMap()
 function cancel(){
  if(!pending)return
  clearTimeout(pending.timer)
  pending.button.disabled=false
  pending.button.textContent=locale.ui.solar.locate
  pending=null
 }
 function status(panel,message){
  panel.querySelector('[data-sk-location-status]').textContent=message
 }
 function apply(panel,pair){
  const coords=solar.coordinates(pair)
  if(!coords){status(panel,locale.ui.solar.invalid);return}
  cancel()
  state.solarCity='custom'
  state.solarCoords=coords
  savedCoords.delete(panel)
  status(panel,'')
  save()
 }
 function locate(panel,button){
  cancel()
  status(panel,'')
  const request=pending={button}
  button.disabled=true
  button.textContent=locale.ui.solar.locating
  function finish(pair){
   if(request!==pending)return
   cancel()
   if(!button.isConnected||!state.enabled||state.sky!=='auto')return
   if(pair)apply(panel,pair)
   else status(panel,locale.ui.solar.unavailable)
  }
  request.timer=setTimeout(()=>finish(),12000)
  try{
   navigator.geolocation.getCurrentPosition(
    ({coords})=>finish([coords.latitude,coords.longitude]),()=>finish(),
    {enableHighAccuracy:false,timeout:9000,maximumAge:300000}
   )
  }catch{finish()}
 }
 function click(panel,button){
  if(!button||!state.enabled||state.sky!=='auto')return
  if(button.hasAttribute('data-sk-locate'))locate(panel,button)
  if(button.hasAttribute('data-sk-apply-location')){
   apply(panel,[panel.querySelector('[data-sk-lat]').valueAsNumber,panel.querySelector('[data-sk-lng]').valueAsNumber])
  }
 }
 function update(panel){
  const ui=locale.ui.solar
  const section=panel.querySelector('[data-sk-solar]')
  section.hidden=!state.enabled||state.sky!=='auto'
  panel.querySelector('[data-sk-sky-help]').hidden=state.sky==='auto'
  if(section.hidden){cancel();status(panel,'');return}
  const custom=state.solarCity==='custom'
  section.querySelector('.sk-coordinates').hidden=!custom
  section.querySelector('.sk-location span').textContent=custom?ui.signs+' '+ui.storage:ui.privacy
  if(savedCoords.get(panel)!==state.solarCoords){
   section.querySelector('[data-sk-lat]').value=state.solarCoords?.[0]??''
   section.querySelector('[data-sk-lng]').value=state.solarCoords?.[1]??''
   savedCoords.set(panel,state.solarCoords)
  }
  const place=solar.site(state)
  const day=section.querySelector('.sk-solar-day')
  day.hidden=!place
  let help=ui.fallback
  if(place){
   const {date,events,polar}=solar.schedule(place,new Date())
   day.querySelector('time').textContent=date
   day.querySelector('span').textContent=custom?ui.deviceTime:ui.cityTime.replace('{city}',ui.cities[state.solarCity])
   day.querySelectorAll('dd').forEach((el,i)=>el.textContent=events[i])
   help=(polar?ui[polar]+' ':'')+ui.help
  }
  section.querySelector('[data-sk-solar-help]').textContent=help
 }
 function change(panel){
  cancel()
  status(panel,'')
  state.solarCoords=null
  savedCoords.delete(panel)
 }
 function translate(panel,markup){
  const draft=[...panel.querySelectorAll('.sk-coordinates input')].map(input=>input.value)
  panel.innerHTML=markup
  panel.querySelectorAll('.sk-coordinates input').forEach((input,i)=>input.value=draft[i]??'')
 }
 return {click,update,change,cancel,translate}
}
