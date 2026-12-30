import {build} from 'esbuild'
import sharp from 'sharp'
import {TextureAtlas} from '@esotericsoftware/spine-webgl'
import {expressions,foreground,rooms,subtitles} from './src/voice-lines.mjs'

import {readFileSync as read,writeFileSync as write,mkdirSync,unlinkSync} from 'node:fs'
import {join,dirname} from 'node:path'
import {fileURLToPath} from 'node:url'
const root=dirname(fileURLToPath(import.meta.url)),out=process.argv[2]||join(root,'dist')
const source=join(root,'src'),assets=process.env.SHITTIM_ASSETS||join(source,'assets')
const data=(path,mime)=>'data:image/'+mime+';base64,'+read(path).toString('base64')
const images=['room-day_1-2560x1440','room-night_1-2560x1440','enter_splash_day','enter_splash']
const boot=read(join(source,'boot.js'),'utf8')
const runtimeSource=[boot,...['expressions.js','expression-gallery.js','scene.js','water.js','voice.js','theme.js'].map(n=>read(join(source,n),'utf8'))].join('\n')
const cursorDir=join(source,'assets','cursors')
const cursorSets={
 regular:{default:'normal.cur',pointer:'pen.cur',link:'link.cur',help:'help.cur',wait:'loading.ani',text:'text.ani',move:'move.cur',blocked:'block.cur',cross:'areaselect.cur',ew:'resizeWE.cur',ns:'resizeNS.cur',nwse:'resizeDIAG1.cur',nesw:'resizeDIAG2.cur'},
 millennium:{default:'millennium_base.cur',pointer:'millennium_pen.cur',link:'millennium_link.cur',help:'millennium_help_rio.cur',wait:'millennium_loading_v1.ani',text:'millennium_text.ani',move:'millennium_move.cur',blocked:'millennium_block.cur',cross:'millennium_areaselect.cur',ew:'millennium_EW.cur',ns:'millennium_NS.cur',nwse:'millennium_diag1.cur',nesw:'millennium_diag2.cur'}
}
const cursorSizes={small:24,normal:32,large:40,extra:48}
const cursorPng=async name=>{
 let bytes=read(join(cursorDir,name))
 if(name.endsWith('.ani')){
  let found=null
  for(let i=12;i+12<bytes.length;){
   const id=bytes.toString('ascii',i,i+4),size=bytes.readUInt32LE(i+4),start=i+8
   if(id==='LIST')for(let j=start+4;j+8<=start+size;){
    const childSize=bytes.readUInt32LE(j+4)
    if(bytes.toString('ascii',j,j+4)==='icon'){found=bytes.subarray(j+8,j+8+childSize);break}
    j+=8+childSize+(childSize&1)
   }
   if(found)break
   i=start+size+(size&1)
  }
  if(!found)throw new Error('No cursor frame in '+name)
  bytes=found
 }
 if(bytes.readUInt16LE(2)!==2)throw new Error('Unsupported cursor '+name)
 const count=bytes.readUInt16LE(4),entry=6
 const hotspotX=bytes.readUInt16LE(entry+4),hotspotY=bytes.readUInt16LE(entry+6),offset=bytes.readUInt32LE(entry+12)
 const width=bytes[offset+4]||256,height=(bytes[offset+8]||256)/2,bits=bytes.readUInt16LE(offset+14),header=bytes.readUInt32LE(offset)
 if(!count||bits!==32||header!==40||!Number.isInteger(height))throw new Error('Unsupported cursor image '+name)
 const stride=width*4,rgba=Buffer.alloc(width*height*4),pixels=offset+header
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  const src=pixels+(height-1-y)*stride+x*4,dst=(y*width+x)*4
  rgba[dst]=bytes[src+2];rgba[dst+1]=bytes[src+1];rgba[dst+2]=bytes[src];rgba[dst+3]=bytes[src+3]
 }
 const png=await sharp(rgba,{raw:{width,height,channels:4}}).png().toBuffer()
 return {png,hotspotX,hotspotY,width,height}
}
let css=read(join(source,'theme.css'),'utf8')
let cursorRules=''
for(const [set,roles] of Object.entries(cursorSets))for(const [sizeKey,size] of Object.entries(cursorSizes)){
 cursorRules+=`html[data-sk-cursor-enabled="true"][data-sk-cursor-style="${set}"][data-sk-cursor-size="${sizeKey}"]{`
 for(const [role,name] of Object.entries(roles)){
  const image=await cursorPng(name)
  const encoded=(await sharp(image.png).resize(size,size,{fit:'contain',background:{r:0,g:0,b:0,alpha:0}}).png().toBuffer()).toString('base64')
  const x=Math.round(image.hotspotX*size/image.width),y=Math.round(image.hotspotY*size/image.height)
  cursorRules+=`--sk-cursor-${role}:url(data:image/png;base64,${encoded}) ${x} ${y},auto;`
 }
 cursorRules+='}'
}
css=css.replace('/*__SK_CURSOR_RULES__*/',cursorRules)
mkdirSync(out,{recursive:true})
try{unlinkSync(join(out,'CURSORS-LICENSE.txt'))}catch{}
const repository='https://github.com/2980325744/dsh-BlueArchive-Shittim-Chest'
const {version}=JSON.parse(read(join(root,'package.json'),'utf8'))
const description='碧蓝档案（Blue Archive）什亭之匣主题，为 DeepSeek Harness（DSH）添加阿罗娜（Arona）与普拉纳（Plana）互动角色、昼夜教室、动态壁纸和启动画面。新会话与常规工作区可分别设置背景。'
const keywords=[
 'dsh-plugin','deepseek-harness','碧蓝档案','Blue Archive','BlueArchive','什亭之匣','Shittim Chest',
 '阿罗娜','Arona','普拉纳','Plana','DSH主题','主题','动态壁纸','教室背景','昼夜切换','theme','wallpaper'
]
write(join(out,'package.json'),JSON.stringify({
 name:'dsh-bluearchive-shittim-chest',version,description,keywords,icon:'./icon.svg',type:'module',main:'index.js',
 exports:{'.':'./index.js','./client':'./client.js','./icon':'./icon.svg','./locale/*.json':'./locale/*.json'},
 repository:{type:'git',url:'git+'+repository+'.git'},homepage:repository+'#readme',bugs:{url:repository+'/issues'},license:'MITNC-1.0',
 engines:{dsh:'0.4.0-rc.1'},
 dsh:{manifestVersion:1,bundle:{patch:'./cordis.patch.yml'},client:{platform:'web',inject:['@deepseek-ai/dsh-client-ui-slots']}}
},null,2))
write(join(out,'README.md'),read(join(root,'readme.md'),'utf8'))
write(join(out,'LICENSE'),read(join(root,'LICENSE'),'utf8'))
mkdirSync(join(out,'locale'),{recursive:true})
const previews=JSON.parse(read(join(root,'screenshots.json'),'utf8'))
mkdirSync(join(out,'src','preview'),{recursive:true})
for(const file of previews){
 if(!/^src\/preview\/[a-z-]+\.png$/.test(file))throw new Error('Invalid preview path: '+file)
 write(join(out,file),read(join(root,file)))
}
for(const [lang,title,summary] of [
 ['zh','碧蓝档案·什亭之匣',description],
 ['en','Blue Archive - Shittim Chest','A Blue Archive theme for DeepSeek Harness (DSH) with interactive Arona and Plana characters, day and night classroom wallpapers, and a Shittim Chest launch screen. Choose separate backgrounds for new sessions and the workspace.']
]){
 const detail='overview.'+lang+'.md'
 write(join(out,'locale',lang+'.json'),JSON.stringify({meta:{title,description:summary,detail}}))
 const overview=read(join(source,detail),'utf8').replace(/!\[([^\]]+)\]\((preview\/[a-z-]+\.png)\)/g,
  (_,alt,path)=>`[![${alt}](src/${path})](${repository}/blob/main/src/${path})`)
 write(join(out,detail),overview)
}
write(join(out,'icon.svg'),read(join(source,'icon.svg')))
write(join(out,'cordis.patch.yml'),'- insert:\n    - id: dsh-bluearchive-shittim-chest\n      name: dsh-bluearchive-shittim-chest\n')
const wallpaper=process.env.SHITTIM_WALLPAPER||'D:/AnimeLogon/Library/wallpapers/babef41b6293319d'
const pathFor=name=>join(wallpaper,'assets',name)
const webp=async(file,width)=>'data:image/webp;base64,'+(await sharp(file).resize({width,withoutEnlargement:true}).webp({quality:92,alphaQuality:100}).toBuffer()).toString('base64')
const bootImages=await Promise.all(images.slice(2).map(n=>webp(join(assets,n+'.png'),960)))
const injections=[
 {kind:'style',text:css.split('\n').filter(line=>line.includes('[data-dsh-boot]')).join('\n')},
 {kind:'script',placement:'body',text:`(${boot})(...${JSON.stringify(bootImages)})`}
]
write(join(out,'index.js'),`export function apply(ctx){
 ctx.on('webserver/index-inject',rows=>{rows.push(...${JSON.stringify(injections)})},{prepend:true})
}
`)
const roomScenes={
 day:[
  ['00','课桌午睡',17,2],
  ['01','窗边远眺',32,2],
  ['02','桌上小憩',21,2],
  ['03','浇花时光',15,5],
  ['11','普拉纳独坐',35,1],
  ['extra','普拉纳探头',33,2,'12'],
  ['00-11','午睡与独坐',25,1],
  ['00-12','午睡与探头',25,2]
 ],
 night:[
  ['00','普拉纳回眸',14,1],
  ['01','普拉纳独坐',35,2],
  ['02','普拉纳撑伞',42,1],
  ['03','一起看星星',48,1],
  ['11','阿罗娜探头',49,1],
  ['extra','一起看花盆',22,1,'04'],
  ['01-11','独坐与探头',42,2]
 ]
}
const models={triangle:data(pathFor('FX_TEX_Triangle_02_1.png'),'png')}
for(const sky of ['day','night']){
 const name='arona_workpage_'+sky+'time_2'
 const atlas=read(pathFor(name+'.atlas'),'utf8')
 const pages=await Promise.all(new TextureAtlas(atlas).pages.map(p=>webp(pathFor(p.name),Math.round(p.width*.75))))
 const scenes=roomScenes[sky].map(([id,title,focus,room,tracks=id])=>({
  id,title,focus,room,idles:tracks.split('-').map(n=>'Idle_'+n),
  still:data(join(assets,'stills',sky+'-'+id+'.webp'),'webp')
 }))
 const empty={1:await webp(join(assets,images[sky==='day'?0:1]+'.png'),2560)}
 models[sky]={atlas,pages,scenes,empty,binary:read(pathFor(name+'.skel')).toString('base64')}
}
const planaName='NP0035_spr',planaAtlas=read(pathFor(planaName+'.atlas'),'utf8')
models.plana={atlas:planaAtlas,pages:await Promise.all(new TextureAtlas(planaAtlas).pages.map(p=>webp(pathFor(p.name),Math.round(p.width)))),binary:read(pathFor(planaName+'.skel')).toString('base64')}
const aronaName='arona_spr',aronaAtlas=read(pathFor(aronaName+'.atlas'),'utf8')
models.arona={atlas:aronaAtlas,pages:await Promise.all(new TextureAtlas(aronaAtlas).pages.map(p=>webp(pathFor(p.name),Math.round(p.width)))),binary:read(pathFor(aronaName+'.skel')).toString('base64')}
const voiceFile=read(pathFor('voice.pak'))
if(voiceFile.toString('ascii',0,4)!=='SLVP')throw new Error('Unsupported voice pack')
const voiceCount=voiceFile.readUInt32LE(8),voiceTable=176,voiceDataStart=voiceTable+voiceCount*56
const voices={ja:{},subtitles,foreground,rooms,expressions}
for(const group of Object.values(foreground)){
 for(const id of Object.values(group).flat(2))if(!expressions[id])throw new Error('Missing voice expression: '+id)
}
for(let i=0;i<voiceCount;i++){
 const offset=voiceTable+i*56,name=voiceFile.toString('utf8',offset,offset+48).replace(/\0.*$/s,'')
 const start=voiceDataStart+voiceFile.readUInt32LE(offset+48),size=voiceFile.readUInt32LE(offset+52)
 if(!name||!size||start+size>voiceFile.length||voiceFile.toString('ascii',start,start+4)!=='OggS'||Object.hasOwn(voices.ja,name))throw new Error('Invalid voice: '+name)
 voices.ja[name]='data:audio/ogg;base64,'+voiceFile.subarray(start,start+size).toString('base64')
}
for(const name of Object.keys(subtitles))if(!voices.ja[name])throw new Error('Missing voice: '+name)
for(const [sky,scenes] of Object.entries(roomScenes)){
 for(const [id] of scenes)if(!rooms[sky][id])throw new Error('Missing scene voices: '+sky+id)
}
const runtime=await build({stdin:{contents:'export * from "@esotericsoftware/spine-webgl"',resolveDir:root},format:'iife',bundle:true,globalName:'spine',write:false,minify:true})
const pictures={
 day:await webp(join(assets,'enter_splash_day.png'),1920),
 night:await webp(join(assets,'enter_splash.png'),1920),
 icon:data(pathFor('Tran_Shitim_Icon.png'),'png')
}
write(join(out,'SPINE-LICENSE.txt'),read(join(root,'node_modules/@esotericsoftware/spine-webgl/LICENSE')))
write(join(out,'CURSORS-LICENSE.txt'),read(join(cursorDir,'LICENSE'),'utf8'))
write(join(out,'client.js'),'window.__ModuleLoader__.load({id:"dsh-bluearchive-shittim-chest",factory:(require)=>{'+runtime.outputFiles[0].text+runtimeSource+'\nreturn {inject:["slots"],apply(ctx){ctx.effect(()=>mount(ctx,require("react"),'+[css,pictures,models,voices].map(v=>JSON.stringify(v)).join(',')+'))}}}})')


