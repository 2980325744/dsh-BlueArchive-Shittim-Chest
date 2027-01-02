import {getPosition,getTimes} from 'suncalc'
import {cities} from '../data/cities.mjs'

export function coordinates(pair){
 if(!Array.isArray(pair)||pair.length!==2||!pair.every(Number.isFinite))return null
 if(Math.abs(pair[0])>90||Math.abs(pair[1])>180)return null
 return pair.map(n=>Math.round(n*100)/100)
}

export function site(state){
 if(state.solarCity==='custom')return coordinates(state.solarCoords)
 return typeof state.solarCity==='string'&&Object.hasOwn(cities,state.solarCity)?cities[state.solarCity]:null
}

let zone,clock,calendar
function useZone(timeZone){
 if(clock&&zone===timeZone)return
 const options={timeZone,hour:'2-digit',minute:'2-digit',hourCycle:'h23'}
 clock=new Intl.DateTimeFormat('en-GB',options)
 calendar=new Intl.DateTimeFormat('en-GB',{...options,year:'numeric',month:'2-digit',day:'2-digit'})
 zone=timeZone
}

export function schedule(place,now){
 const [lat,lng,timeZone]=place
 useZone(timeZone||Intl.DateTimeFormat().resolvedOptions().timeZone)
 const parts=Object.fromEntries(calendar.formatToParts(now).map(p=>[p.type,p.value]))
 const {year,month,day,hour,minute}=parts
 const offset=Date.UTC(year,month-1,day,hour,minute)/60000-Math.floor(now.getTime()/60000)
 const times=getTimes(now,lat,lng,0,offset)
 const events=['dawn','sunrise','sunset','dusk'].map(key=>{
  const time=times[key]
  return time?clock.format(new Date(+time+30000)):'—'
 })
 return {date:[year,month,day].join('-'),events,polar:times.alwaysUp?'polarDay':times.alwaysDown?'polarNight':null}
}

// SunCalc 在地平线以下给视高度加约 0.484° 折射修正。晨昏分界使用几何高度 -6°。
export const civilTwilight=-6+.484
export const horizon=-.833+.484
export function position(state,now=new Date()){
 if(state?.sky!=='auto')return null
 const place=site(state)
 if(!place)return null
 const [lat,lng,timeZone]=place
 const altitude=getPosition(now,lat,lng).altitude
 if(altitude<civilTwilight)return {period:'night'}
 if(altitude>=25)return {period:'day'}
 const change=getPosition(new Date(+now+300000),lat,lng).altitude-getPosition(new Date(+now-300000),lat,lng).altitude
 const dawn=Math.max(0,Math.min(1,.5+change*2))
 if(timeZone)useZone(timeZone)
 return {period:'day',altitude,dawn,time:timeZone?clock.format(now):now.toTimeString().slice(0,5)}
}
