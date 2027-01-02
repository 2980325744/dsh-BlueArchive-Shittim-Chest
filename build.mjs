import {build} from 'esbuild'
import {readFileSync as read,writeFileSync as write,mkdirSync,copyFileSync,rmSync} from 'node:fs'
import {join,dirname,resolve,sep} from 'node:path'
import {fileURLToPath} from 'node:url'
import {cursorStyles} from './scripts/cursors.mjs'
import {sceneMedia,voiceMedia} from './scripts/media.mjs'
import {readLocales} from './scripts/locales.mjs'

const root=dirname(fileURLToPath(import.meta.url))
const source=join(root,'src')
const syncRoot=process.argv[2]==='--sync-root'
const out=syncRoot||!process.argv[2]?join(root,'dist'):resolve(process.argv[2])
if(out===root||out===source||out.startsWith(source+sep))throw new Error('Output must be outside the source tree')
const assets=join(source,'assets')
const locales=readLocales(join(source,'locale'))
const script=name=>read(join(source,'runtime',name+'.js'),'utf8')
const solarLicense=read(join(root,'node_modules/suncalc/LICENSE'),'utf8').trim()
const solar=await build({entryPoints:[join(source,'runtime','solar.js')],format:'iife',globalName:'solar',bundle:true,write:false,minify:true,banner:{js:'/*! SunCalc\n'+solarLicense+'\n*/'}})
const boot=solar.outputFiles[0].text+script('boot')
const runtimeSource=[boot,...['expressions','expression-gallery','lighting','scene','water','voice','settings','solar-settings','theme'].map(script)].join('\n')
const cursorDir=join(assets,'cursors')
const loadingCss=read(join(source,'styles','loading.css'),'utf8')
const themeCss=read(join(source,'styles','theme.css'),'utf8')
const css=loadingCss+'\n'+themeCss.replace('/*__SK_CURSOR_RULES__*/',await cursorStyles(cursorDir))
const voices=voiceMedia(assets,locales)
const {pictures,models}=await sceneMedia(assets)
const opening={...pictures,text:JSON.parse(read(join(source,'data','loading.json'),'utf8'))}

mkdirSync(out,{recursive:true})
const {devDependencies,scripts,...manifest}=JSON.parse(read(join(root,'package.json'),'utf8'))
const repository=manifest.repository.url.replace(/^git\+/,'').replace(/\.git$/,'')
manifest.description=locales.zh.meta.description
write(join(out,'package.json'),JSON.stringify(manifest,null,2))
write(join(out,'README.md'),read(join(root,'readme.md'),'utf8'))
write(join(out,'LICENSE'),read(join(root,'LICENSE'),'utf8'))
mkdirSync(join(out,'locale'),{recursive:true})
const previews=JSON.parse(read(join(root,'screenshots.json'),'utf8'))
const previewDir=join(out,'src','preview')
rmSync(previewDir,{recursive:true,force:true})
mkdirSync(previewDir,{recursive:true})
for(const file of previews){
 if(!/^src\/preview\/[a-z-]+\.png$/.test(file))throw new Error('Invalid preview path: '+file)
 write(join(out,file),read(join(root,file)))
}
for(const [lang,locale] of Object.entries(locales)){
 const detail=locale.meta.detail
 if(detail!=='overview.'+lang+'.md')throw new Error('Invalid overview path: '+detail)
 copyFileSync(join(source,'locale',lang+'.json'),join(out,'locale',lang+'.json'))
 const overview=read(join(source,detail),'utf8').replace(/!\[([^\]]+)\]\((preview\/[a-z-]+\.png)\)/g,
  (_,alt,path)=>`[![${alt}](src/${path})](${repository}/blob/main/src/${path})`)
 write(join(out,detail),overview)
}
write(join(out,'icon.svg'),read(join(source,'icon.svg')))
write(join(out,'cordis.patch.yml'),'- insert:\n    - id: dsh-bluearchive-shittim-chest\n      name: dsh-bluearchive-shittim-chest\n')

const injections=[
 {kind:'style',text:loadingCss},
 {kind:'script',placement:'body',text:`(()=>{${boot}\nwaitForBoot(${JSON.stringify(opening)})})()`}
]
write(join(out,'index.js'),`export function apply(ctx){
 ctx.on('webserver/index-inject',rows=>{rows.push(...${JSON.stringify(injections)})},{prepend:true})
}
`)
const runtime=await build({stdin:{contents:'export * from "@esotericsoftware/spine-webgl"',resolveDir:root},format:'iife',bundle:true,globalName:'spine',write:false,minify:true})
write(join(out,'SPINE-LICENSE.txt'),read(join(root,'node_modules/@esotericsoftware/spine-webgl/LICENSE')))
write(join(out,'CURSORS-LICENSE.txt'),read(join(cursorDir,'LICENSE'),'utf8'))
write(join(out,'client.js'),'window.__ModuleLoader__.load({id:"dsh-bluearchive-shittim-chest",factory:(require)=>{'+runtime.outputFiles[0].text+runtimeSource+'\nreturn {inject:["slots"],apply(ctx){ctx.effect(()=>mount(ctx,require("react"),'+[css,opening,models,voices,locales].map(v=>JSON.stringify(v)).join(',')+'))}}}})')

if(syncRoot){
 mkdirSync(join(root,'locale'),{recursive:true})
 const files=['client.js','index.js','icon.svg','cordis.patch.yml','CURSORS-LICENSE.txt','SPINE-LICENSE.txt']
 for(const [lang,locale] of Object.entries(locales))files.push('locale/'+lang+'.json',locale.meta.detail)
 for(const file of files)copyFileSync(join(out,file),join(root,file))
}
