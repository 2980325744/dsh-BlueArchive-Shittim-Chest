import {build} from 'esbuild'
import sharp from 'sharp'
import {TextureAtlas} from '@esotericsoftware/spine-webgl'

import {readFileSync as read,writeFileSync as write,mkdirSync,unlinkSync} from 'node:fs'
import {join,dirname} from 'node:path'
import {fileURLToPath} from 'node:url'
const root=dirname(fileURLToPath(import.meta.url)),out=process.argv[2]||join(root,'dist')
const assets=process.env.SHITTIM_ASSETS||join(root,'assets')
const data=(path,mime)=>'data:image/'+mime+';base64,'+read(path).toString('base64')
const images=['room-day_1-2560x1440','room-night_1-2560x1440','enter_splash_day','enter_splash']
const src=['scene.js','water.js','theme.js'].map(n=>read(join(root,n),'utf8')).join('\n')
const css=read(join(root,'theme.css'),'utf8')
mkdirSync(out,{recursive:true})
try{unlinkSync(join(out,'CURSORS-LICENSE.txt'))}catch{}
write(join(out,'package.json'),JSON.stringify({name:'dsh-shittim-local',version:'0.5.0',icon:'./icon.svg',type:'module',main:'index.js',exports:{'.':'./index.js','./client':'./client.js','./icon':'./icon.svg','./locale/*.json':'./locale/*.json'},engines:{dsh:'0.4.0-rc.1'},dsh:{manifestVersion:1,bundle:{patch:'./cordis.patch.yml'},client:{platform:'web',inject:['@deepseek-ai/dsh-client-ui-slots']}}},null,2))
mkdirSync(join(out,'locale'),{recursive:true})
for(const [lang,title,description] of [
 ['zh','什亭之匣','昼夜教室与常规工作区可分别选择动态、静态或原生背景，并预览场景配色。可分别隐藏侧栏、时钟和日期。壁纸、Spine 角色动画及启动图标取自网络安装的 Shittim Logon 主题。项目不内置第三方光标文件。'],
 ['en','Shittim Chest','Choose dynamic, static, or native backgrounds for the home and regular workspace, preview scene palettes, and hide the sidebar, clock, or date. Wallpaper, Spine character animation, and launch artwork are from the Shittim Logon theme distributed online. The project does not bundle third-party cursor files.']
])write(join(out,'locale',lang+'.json'),JSON.stringify({meta:{title,description}}))
write(join(out,'icon.svg'),read(join(root,'icon.svg')))
write(join(out,'cordis.patch.yml'),'- insert:\n    - id: shittim-local\n      name: dsh-shittim-local\n')
write(join(out,'index.js'),'export function apply() {}\n')
const wallpaper=process.env.SHITTIM_WALLPAPER||'D:/AnimeLogon/Library/wallpapers/babef41b6293319d'
const pathFor=name=>join(wallpaper,'assets',name)
const webp=async(file,width)=>'data:image/webp;base64,'+(await sharp(file).resize({width,withoutEnlargement:true}).webp({quality:92,alphaQuality:100}).toBuffer()).toString('base64')
const models={}
for(const sky of ['day','night']){
 const name='arona_workpage_'+sky+'time_2'
 const atlas=read(pathFor(name+'.atlas'),'utf8')
 const pages=await Promise.all(new TextureAtlas(atlas).pages.map(p=>webp(pathFor(p.name),Math.round(p.width*.625))))
 const stills=Object.fromEntries(['00','01','02','03','11','extra'].map(id=>[id,data(join(assets,'stills',sky+'-'+id+'.webp'),'webp')]))
 models[sky]={atlas,pages,stills,binary:read(pathFor(name+'.skel')).toString('base64')}
}
const planaName='NP0035_spr',planaAtlas=read(pathFor(planaName+'.atlas'),'utf8')
models.plana={atlas:planaAtlas,pages:await Promise.all(new TextureAtlas(planaAtlas).pages.map(p=>webp(pathFor(p.name),Math.round(p.width*.625)))),binary:read(pathFor(planaName+'.skel')).toString('base64')}
const voiceFile=read(pathFor('voice.pak'))
if(voiceFile.toString('ascii',0,4)!=='SLVP')throw new Error('Unsupported voice pack')
const voiceCount=voiceFile.readUInt32LE(8),voiceTable=176,voiceDataStart=voiceTable+voiceCount*56
const voices={ja:{}}
for(let i=0;i<voiceCount;i++){
 const offset=voiceTable+i*56,name=voiceFile.toString('utf8',offset,offset+48).replace(/\0.*$/s,'')
 const start=voiceDataStart+voiceFile.readUInt32LE(offset+48),size=voiceFile.readUInt32LE(offset+52)
 if(name&&size&&voiceFile.toString('ascii',start,start+4)==='OggS')voices.ja[name]='data:audio/ogg;base64,'+voiceFile.subarray(start,start+size).toString('base64')
}
const runtime=await build({stdin:{contents:'export * from "@esotericsoftware/spine-webgl"',resolveDir:root},format:'iife',bundle:true,globalName:'spine',write:false,minify:true})
const pictures=await Promise.all(images.map(n=>webp(join(assets,n+'.png'),1920)))
pictures.push(data(pathFor('Tran_Shitim_Icon.png'),'png'))
write(join(out,'SPINE-LICENSE.txt'),read(join(root,'node_modules/@esotericsoftware/spine-webgl/LICENSE')))
write(join(out,'client.js'),'window.__ModuleLoader__.load({id:"dsh-shittim-local",factory:(require)=>{'+runtime.outputFiles[0].text+src+'\nreturn {inject:["slots"],apply(ctx){ctx.effect(()=>mount(ctx,require("react"),'+[css,pictures,models,voices].map(v=>JSON.stringify(v)).join(',')+'))}}}})')


