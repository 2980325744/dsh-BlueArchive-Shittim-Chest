import {readFileSync as read} from 'node:fs'
import {join} from 'node:path'
import sharp from 'sharp'

const cursorSets={
 regular:{default:'normal.cur',pointer:'pen.cur',link:'link.cur',help:'help.cur',wait:'loading.ani',text:'text.ani',move:'move.cur',blocked:'block.cur',cross:'areaselect.cur',ew:'resizeWE.cur',ns:'resizeNS.cur',nwse:'resizeDIAG1.cur',nesw:'resizeDIAG2.cur'},
 millennium:{default:'millennium_base.cur',pointer:'millennium_pen.cur',link:'millennium_link.cur',help:'millennium_help_rio.cur',wait:'millennium_loading_v1.ani',text:'millennium_text.ani',move:'millennium_move.cur',blocked:'millennium_block.cur',cross:'millennium_areaselect.cur',ew:'millennium_EW.cur',ns:'millennium_NS.cur',nwse:'millennium_diag1.cur',nesw:'millennium_diag2.cur'}
}
const cursorSizes={small:24,normal:32,large:40,extra:48}

async function cursorPng(cursorDir,name){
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

export async function cursorStyles(cursorDir){
 let cursorRules=''
 for(const [set,roles] of Object.entries(cursorSets))for(const [sizeKey,size] of Object.entries(cursorSizes)){
  cursorRules+=`html[data-sk-cursor-enabled="true"][data-sk-cursor-style="${set}"][data-sk-cursor-size="${sizeKey}"]{`
  for(const [role,name] of Object.entries(roles)){
   const image=await cursorPng(cursorDir,name)
   const encoded=(await sharp(image.png).resize(size,size,{fit:'contain',background:{r:0,g:0,b:0,alpha:0}}).png().toBuffer()).toString('base64')
   const x=Math.round(image.hotspotX*size/image.width),y=Math.round(image.hotspotY*size/image.height)
   cursorRules+=`--sk-cursor-${role}:url(data:image/png;base64,${encoded}) ${x} ${y},auto;`
  }
  cursorRules+='}'
 }
 return cursorRules
}
