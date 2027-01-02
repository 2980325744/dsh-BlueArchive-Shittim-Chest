import assert from 'node:assert/strict'
import {getTimes} from 'suncalc'
import {cities} from '../src/data/cities.mjs'
import {coordinates,site,position,schedule,horizon} from '../src/runtime/solar.js'
import {readLocales} from '../scripts/locales.mjs'

for(const locale of Object.values(readLocales('src/locale'))){
 assert.deepEqual(Object.keys(locale.ui.solar.cities).sort(),Object.keys(cities).sort())
}
for(const invalid of [null,[],[null,0],['0',0],[Infinity,1],[1,NaN],[90.01,0],[0,-180.01]]){
 assert.equal(coordinates(invalid),null)
}
for(const solarCity of ['__proto__','constructor','unknown',['beijing'],'custom']){
 assert.equal(site({solarCity}),null)
}
const evening=new Date('2027-01-02T12:28:00Z')
const manual={sky:'auto',solarCity:'custom',solarCoords:[31.23,121.47]}
assert.equal(position({sky:'auto',solarCity:'shanghai'},evening)?.period,'night')
assert.equal(position(manual,evening)?.period,'night')
assert.equal(position({...manual,solarCity:'none'},evening),null)
assert.equal(position({...manual,solarCoords:null},evening),null)
assert.equal(position({...manual,sky:'day'},evening),null)
for(const [solarCity,place] of Object.entries(cities)){
 const state={sky:'auto',solarCity}
 const [lat,lng]=place
 const at=t=>position(state,new Date(t))
 for(let i=1;i<=365;i++){
  const date=new Date(Date.UTC(2027,0,i,12)-Math.round(lng*240000))
  const {dawn,sunrise,sunset,dusk}=getTimes(date,lat,lng)
  const {events}=schedule(place,date)
  const label=solarCity+' '+date.toISOString()
  assert.ok(events.every(time=>/^([01]\d|2[0-3]):[0-5]\d$/.test(time)),label)
  assert.equal(at(+dawn-3000).period,'night',label)
  assert.equal(at(+dawn+3000).period,'day',label)
  assert.equal(at(+dusk-3000).period,'day',label)
  assert.equal(at(+dusk+3000).period,'night',label)
  assert.ok(Math.abs(at(+sunrise).altitude-horizon)<.0002,label)
  assert.ok(Math.abs(at(+sunset).altitude-horizon)<.0002,label)
 }
}
