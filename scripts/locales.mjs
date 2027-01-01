import {readFileSync} from 'node:fs'
import {join} from 'node:path'

function checkTranslation(zh,en,key){
 if(typeof zh==='string'){
  if(!zh.trim()||typeof en!=='string'||!en.trim())throw new Error('Missing translation: '+key)
  const placeholders=text=>(text.match(/\{\w+\}/g)||[]).sort().join(',')
  if(placeholders(zh)!==placeholders(en))throw new Error('Translation placeholders differ: '+key)
  return
 }
 if(!zh||!en||typeof zh!=='object'||typeof en!=='object')throw new Error('Invalid locale key: '+key)
 for(const name of new Set([...Object.keys(zh),...Object.keys(en)])){
  checkTranslation(zh[name],en[name],key?key+'.'+name:name)
 }
}

export function readLocales(dir){
 const read=lang=>JSON.parse(readFileSync(join(dir,lang+'.json'),'utf8'))
 const zh=read('zh'),en=read('en')
 checkTranslation(zh,en,'')
 return {zh,en}
}
