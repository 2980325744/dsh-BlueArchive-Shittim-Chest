import {readFileSync as read} from 'node:fs'
import {join} from 'node:path'
import {TextureAtlas} from '@esotericsoftware/spine-webgl'
import sharp from 'sharp'
import {roomScenes} from '../src/data/scenes.mjs'
import {expressions,foreground,rooms} from '../src/data/voice-lines.mjs'

const data=(path,mime)=>'data:image/'+mime+';base64,'+read(path).toString('base64')
const webp=async(file,width)=>'data:image/webp;base64,'+(await sharp(file).resize({width,withoutEnlargement:true}).webp({quality:92,alphaQuality:100}).toBuffer()).toString('base64')

export async function sceneMedia(assets){
 const pathFor=name=>join(assets,'spine',name)
 async function model(name,scale=1){
  const atlas=read(pathFor(name+'.atlas'),'utf8')
  const pages=await Promise.all(new TextureAtlas(atlas).pages.map(p=>webp(pathFor(p.name),Math.round(p.width*scale))))
  return {atlas,pages,binary:read(pathFor(name+'.skel')).toString('base64')}
 }
 const pictures={
  day:await webp(join(assets,'enter_splash_day.png'),1920),
  night:await webp(join(assets,'enter_splash.png'),1920),
  triangle:data(join(assets,'FX_TEX_Triangle_02_1.png'),'png')
 }
 const models={triangle:pictures.triangle}
 for(const sky of ['day','night']){
  const name='arona_workpage_'+sky+'time_2'
  const scenes=roomScenes[sky].map(([id,focus,room,tracks=id])=>({
   id,focus,room,idles:tracks.split('-').map(n=>'Idle_'+n),
   still:data(join(assets,'stills',sky+'-'+id+'.webp'),'webp')
  }))
  const empty={1:await webp(join(assets,'room-'+sky+'_1-2560x1440.png'),2560)}
  models[sky]={...await model(name,.75),scenes,empty}
 }
 const {page,x:left,y:top,width,height}=new TextureAtlas(models.night.atlas).findRegion('BG/starsource_1')
 const star=await sharp(pathFor(page.name)).extract({left,top,width,height}).png().toBuffer()
 models.night.star='data:image/png;base64,'+star.toString('base64')
 models.plana=await model('NP0035_spr')
 models.arona=await model('arona_spr')
 return {pictures,models}
}

export function voiceMedia(assets,locales){
 const voiceFile=read(join(assets,'voice.pak'))
 if(voiceFile.toString('ascii',0,4)!=='SLVP')throw new Error('Unsupported voice pack')
 const voiceCount=voiceFile.readUInt32LE(8),voiceTable=176,voiceDataStart=voiceTable+voiceCount*56
 const music=read(join(assets,'midnight-trip.mp3'))
 if(music.toString('ascii',0,3)!=='ID3')throw new Error('Invalid Midnight Trip audio')
 const voices={ja:{},foreground,rooms,expressions,bgm:'data:audio/mpeg;base64,'+music.toString('base64')}
 for(const group of Object.values(foreground)){
  for(const id of Object.values(group).flat(2))if(!expressions[id])throw new Error('Missing voice expression: '+id)
 }
 for(let i=0;i<voiceCount;i++){
  const offset=voiceTable+i*56,name=voiceFile.toString('utf8',offset,offset+48).replace(/\0.*$/s,'')
  const start=voiceDataStart+voiceFile.readUInt32LE(offset+48),size=voiceFile.readUInt32LE(offset+52)
  if(!name||!size||start+size>voiceFile.length||voiceFile.toString('ascii',start,start+4)!=='OggS'||Object.hasOwn(voices.ja,name))throw new Error('Invalid voice: '+name)
  voices.ja[name]='data:audio/ogg;base64,'+voiceFile.subarray(start,start+size).toString('base64')
 }
 for(const [lang,locale] of Object.entries(locales)){
  for(const id of Object.keys(voices.ja))if(!locale.subtitles[id]?.trim())throw new Error('Missing '+lang+' subtitle: '+id)
  for(const id of Object.keys(locale.subtitles))if(!voices.ja[id])throw new Error('Missing voice: '+id)
  for(const [sky,scenes] of Object.entries(roomScenes)){
   for(const [id] of scenes)if(!locale.sceneTitles[sky][id])throw new Error('Missing '+lang+' scene title: '+sky+id)
  }
 }
 for(const [sky,scenes] of Object.entries(roomScenes)){
  for(const [id] of scenes)if(!rooms[sky][id])throw new Error('Missing scene voices: '+sky+id)
 }
 return voices
}
