function lightClock(minutes){
 return String(Math.floor(minutes/60)).padStart(2,'0')+':'+String(Math.floor(minutes%60)).padStart(2,'0')
}

const uiPalettes={
 ocean:{ink:'#113c67',paper:'#f3fbfff2',blue:'#006ca4',rule:'#63c7f2',side:'#e4f4ff',tint:'#1599ea'},
 mint:{ink:'#124e4b',paper:'#f1fffaf2',blue:'#006d60',rule:'#60d8c3',side:'#d7f6ee',tint:'#18cda2'},
 peach:{ink:'#713950',paper:'#fff8f3f2',blue:'#ad3a57',rule:'#ff9f9c',side:'#ffe9e1',tint:'#ff8c68'},
 deep:{ink:'#e1f6ff',paper:'#102b48f2',blue:'#80dbff',rule:'#438dcc',side:'#0a213c',tint:'#2598ff'},
 violet:{ink:'#f3ebff',paper:'#272244f2',blue:'#d6bfff',rule:'#9381e1',side:'#201d3e',tint:'#a77cff'},
 tide:{ink:'#dcfffa',paper:'#0a323df2',blue:'#6de3d6',rule:'#369599',side:'#072935',tint:'#09c9af'}
}
const uiColorKeys=['ink','paper','blue','rule','side','tint']

const sunriseUi={ink:'#f6f8ff',paper:'#465576f2',blue:'#bde7ff',rule:'#acccff',side:'#374869',tint:'#82b6ef'}
const sunsetUi={ink:'#fff3eb',paper:'#524562f2',blue:'#ffcb9d',rule:'#ffab77',side:'#44385a',tint:'#ff936f'}
const twilightUi={ink:'#f7efff',paper:'#343458f2',blue:'#e7c7ff',rule:'#bc9adf',side:'#26274b',tint:'#bf8ddd'}

function mixUiColor(a,b,t){
 return '#'+a.slice(1).replace(/../g,(part,i)=>{
  const x=parseInt(part,16),y=parseInt(b.slice(i+1,i+3),16)
  return Math.round(x+(y-x)*t).toString(16).padStart(2,'0')
 })
}

function mixUiPalette(a,b,t){
 if(t<=0)return a
 if(t>=1)return b
 return Object.fromEntries(uiColorKeys.map(k=>[k,mixUiColor(a[k],b[k],t)]))
}

function uiLighting(state,period,light){
 const day=uiPalettes[state.dayStyle],night=uiPalettes[state.nightStyle]
 if(!light)return {phase:period,values:period==='night'?night:day}
 const {angle,dawn,strength,shade,moon}=light
 if(angle>8){
  const sky=mixUiPalette(uiPalettes.peach,uiPalettes.ocean,dawn)
  return {phase:'day',values:mixUiPalette(day,sky,strength*.65)}
 }
 const phase=dawn>.5?'dawn':'dusk'
 const sunset=mixUiPalette(sunsetUi,sunriseUi,dawn)
 const horizon=mixUiPalette(sunset,twilightUi,(2-angle)/5.5)
 const values={...mixUiPalette(horizon,night,.06+shade*.08+moon*.86)}
 values.side=mixUiColor(values.side,day.ink,.2*(1-moon))
 values.paper=mixUiColor(values.paper,day.ink+'f2',.14*(1-moon))
 if(angle>2){
  const daylight=(angle-2)/6*(1-dawn*.6)
  values.side=mixUiColor(values.side,day.side,.095*daylight)
  values.paper=mixUiColor(values.paper,day.paper,.08*daylight)
  values.blue=mixUiColor(values.blue,values.ink,.2*daylight)
 }
 return {phase,values}
}

function syncUiPalette(root,state,period,light){
 const {phase,values}=uiLighting(state,period,light)
 const name=state.sky==='dusk'?'dusk':state[period+'Style']
 const key=[name,phase,...Object.values(values)].join('/')
 if(root.dataset.skUiKey===key)return
 root.dataset.skUiKey=key
 root.dataset.skTime=phase
 root.dataset.skPalette=name
 for(const k of uiColorKeys)root.style.setProperty('--'+k,values[k])
 // DSH 的原生窗口按钮监听 body 样式变化，仅切换 html 配色不会刷新按钮。
 if(root.hasAttribute('data-windows-titlebar'))document.body.style.setProperty('--sk-caption-palette',name+' '+values.side+' '+values.ink)
}

function clearUiPalette(root){
 delete root.dataset.skUiKey
 delete root.dataset.skTime
 delete root.dataset.skPalette
 for(const k of uiColorKeys)root.style.removeProperty('--'+k)
 document.body.style.removeProperty('--sk-caption-palette')
}

// 关键时刻分别给出太阳高度、天顶、地平线、海面、地面和桌面受光色。
const classroomSunsets=[
 [990,25,0x84c3e5,0xb2d6e5,0x93dbe5,0x7ed7e5,0xe5d3a6],
 [1050,13.67,0x9cccef,0xc7deea,0x98cfd8,0x84cede,0xf9e3b6],
 [1080,8,0xbecbf3,0xffe3c2,0x96acbf,0x779fb5,0xffe2a6],
 [1140,4,0xbbb2dd,0xffd0aa,0x9c9fae,0x718ca8,0xffd9ac],
 [1170,2,0xb2a0cf,0xffc09a,0x998e9d,0x697e9d,0xffbd86],
 [1185,.88,0xa892c5,0xffb49b,0x93889b,0x647898,0xedac80],
 [1200,-.25,0x9a83bb,0xffad96,0x918094,0x5d7094,0xc68f77],
 [1215,-1.36,0x7f72af,0xf5a398,0x877891,0x526892,0x887c99],
 [1230,-2.43,0x7169a6,0xea9d9f,0x817596,0x4b618d,0x797799],
 [1245,-3.5,0x63629f,0xd997a6,0x777196,0x435d8b,0x706b88],
 [1260,-12,0x363e80,0x726c9b,0x435681,0x395883,0x747590]
]
const classroomSunrises=[
 [360,-12,0x354681,0x6b739a,0x435681,0x395883,0x747590],
 [390,-4,0x6271b0,0x8d8cb7,0x6478a3,0x476c9b,0x74748c],
 [405,-1,0x7a8bc8,0xbcadca,0x7e92b3,0x5a7ea8,0x7d7991],
 [420,2,0x8aa2df,0xded1e5,0x90a8c0,0x6d90ac,0xb5a2a8],
 [450,7.14,0xb4c9ee,0xefe8ed,0x97bccd,0x8ebaca,0xf4c595],
 [480,13.67,0x8cc4ea,0xc4e3ed,0x94d9e5,0x84ddea,0xf5ddad],
 [530,...classroomSunsets[0].slice(1)]
]
const solarAngles=[[solar.civilTwilight,-12],[solar.civilTwilight+2,-3.5],[solar.horizon,-.8],[25,25]]

function lightingFrame(stops,value,axis){
 const ascending=stops[0][axis]<stops[1][axis]
 let i=1
 while(i<stops.length-1&&(ascending?value>stops[i][axis]:value<stops[i][axis]))i++
 const a=stops[i-1],b=stops[i],t=(value-a[axis])/(b[axis]-a[axis])
 const mix=(x,y)=>x+(y-x)*t
 return {angle:mix(a[1],b[1]),color:k=>[16,8,0].map(n=>mix(a[k]>>n&255,b[k]>>n&255)/255)}
}

function roomLighting(settings,sun){
 if(settings.sky!=='auto'&&settings.sky!=='dusk')return null
 if(sun&&sun.altitude===undefined)return null
 const now=new Date()
 const minute=settings.sky==='dusk'?settings.duskTime:now.getHours()*60+now.getMinutes()+now.getSeconds()/60
 if(!sun&&(minute<360||minute>=1260||minute>=530&&minute<990))return null
 const dawn=sun?sun.dawn:Number(minute<530)
 const value=sun?lightingFrame(solarAngles,sun.altitude,0).angle:minute
 const frame=lightingFrame(dawn?classroomSunrises:classroomSunsets,value,sun?1:0)
 const {angle}=frame
 let {color}=frame
 if(dawn>0&&dawn<1){
  const evening=lightingFrame(classroomSunsets,angle,1)
  color=k=>{
   const dusk=evening.color(k)
   return frame.color(k).map((c,i)=>dusk[i]+dawn*(c-dusk[i]))
  }
 }
 function smooth(x){
  x=Math.max(0,Math.min(1,x))
  return x*x*(3-2*x)
 }
 const strength=smooth((25-angle)/17)
 const moon=sun?smooth((-angle-3.5)/5):smooth(dawn?(390-minute)/9:(minute-1245)/6)
 const glow=dawn&&!sun?0:strength*smooth((angle+.8)/1.8)*settings.lightSun/100
 const shade=strength*(.26+.74*smooth((8-angle)/11))
 const chroma=settings.lightChroma/100,people=settings.lightPeople/100
 const time=sun?sun.time:lightClock(minute)
 const key=[time,angle,dawn,moon,glow,chroma,people].join('/')
 return {key,time,angle,dawn,strength,moon,glow,shade,chroma,people,clouds:settings.lightClouds,
  top:color(2),horizon:color(3),sea:color(4),floor:color(5),desk:color(6)}
}

function stillLighting(image,light){
 if(!light){
  image.style.removeProperty('--sk-still-filter')
  return
 }
 const warm=Math.min(1,light.glow)
 const dim=1-.46*light.shade-.08*light.moon
 const hue=light.shade*(1-warm)*(48-24*light.dawn)
 const saturation=1+(light.chroma-1)*light.strength
 image.style.setProperty('--sk-still-filter','brightness('+dim.toFixed(3)+') sepia('+(.65*warm).toFixed(3)+') hue-rotate('+hue.toFixed(1)+'deg) saturate('+saturation.toFixed(2)+')')
}

async function nightLightMap(model){
 const [room,wide]=await Promise.all([model.empty[1],model.scenes.find(s=>s.id==='11').still].map(async src=>{
  const image=new Image()
  image.src=src
  await image.decode()
  return image
 }))
 // 空教室比动态镜头窄。用同一教室的宽景补齐边缘，避免镜像出重复的桌椅。
 const canvas=document.createElement('canvas')
 canvas.width=2432
 canvas.height=1368
 const ctx=canvas.getContext('2d')
 ctx.scale(.8,.8)
 ctx.drawImage(wide,0,0,3040,1710)
 ctx.drawImage(room,80,95,2880,1620)
 return canvas
}

const lightVertex=`
attribute vec4 a_position,a_color,a_color2;
attribute vec2 a_texCoords;
uniform mat4 u_projTrans;
varying vec4 tint,layer;
varying vec2 uv,world;
void main(){
 tint=a_color;
 layer=a_color2;
 uv=a_texCoords;
 world=a_position.xy;
 gl_Position=u_projTrans*a_position;
}`

const lightFragment=`
precision highp float;
uniform sampler2D u_texture,nightRoom;
uniform vec4 sun;
uniform vec3 zenith,horizon,sea,floorLight,desk;
uniform vec3 ambient;
uniform vec3 effects;
varying vec4 tint,layer;
varying vec2 uv,world;

float bell(vec2 p){
 return exp(-dot(p,p));
}
void main(){
 float kind=layer.r;
 vec2 coord=uv;
 if(kind< -5.5){
  float clouds=ambient.y>.5?1.-smoothstep(1250.,1450.,world.y):smoothstep(1250.,1500.,world.y);
  coord.y+=ambient.z*clouds*smoothstep(.001,.025,uv.y);
  gl_FragColor=texture2D(u_texture,coord)*tint;
  return;
 }
 if(kind<-.5&&kind> -1.5)coord.y+=ambient.z*sun.y*smoothstep(1250.,1500.,world.y);
 vec4 texel=texture2D(u_texture,coord);
 vec3 paint=texel.rgb*tint.rgb;
 float power=sun.y,moon=sun.z,glow=sun.w;
 float shade=ambient.x,dawn=ambient.y;
 vec2 p=world-vec2(352.,1246.);
 vec3 lit=paint;
 float opacity=texel.a*tint.a;
 if(kind<-.5){
  if(kind> -1.5){
   float height=clamp(p.y/470.,0.,1.);
   float cloud=smoothstep(.04,.32,paint.r-.74+.18*height);
   vec3 sky=mix(horizon,zenith,pow(height,.85));
   sky+=dawn*vec3(.17,.064,.04)*bell(vec2(0.,(height-.28)*4.));
   sky+=cloud*mix(vec3(.085,.026,.006),vec3(.09,.061,.08),dawn);
   vec2 delta=p-vec2(0.,21.2*sun.x);
   float disc=1.-smoothstep(22.,25.,length(delta));
   float shine=bell(delta/vec2(395.,262.))*.29+bell(delta/vec2(158.,123.))*.47;
   sky+=glow*vec3(.9,.50,.22)*shine*(1.-.34*cloud);
   sky=mix(sky,vec3(1.,.99,.91),min(1.,glow)*bell(delta/vec2(94.,77.)));
   sky=mix(sky,vec3(1.,1.,.99),disc*smoothstep(-.92,-.18,sun.x)*min(1.,glow*5.));
   float foam=smoothstep(.62,.92,paint.r);
   vec3 water=sea+vec3(.035,.03,.04)*(foam-.3);
   water+=glow*vec3(.45,.31,.18)*bell(p/vec2(280.,205.))*(.81+.19*foam);
   lit=mix(water,sky,smoothstep(-1.5,1.5,p.y));
  }else if(kind> -2.5){
   float value=dot(paint,vec3(.16,.65,.19));
   float light=bell((p+vec2(0.,320.))/vec2(322.,420.));
   lit=floorLight+(value-.81)*vec3(.51,.55,.47);
   lit+=glow*light*vec3(.25,.16,.10);
   lit+=vec3(.036,.005,.027)*bell((p+vec2(-100.,395.))/vec2(1350.,400.));
   lit*=.80+.2*smoothstep(-1300.,70.,world.x);
  }else if(kind> -3.5){
   lit=mix(vec3(.89,.52,.54),vec3(1.,.84,.69),min(1.,glow));
   float reflection=bell((p+vec2(0.,320.))/vec2(455.,503.));
   opacity*=mix(1.,.29+.24*reflection+.13*glow,power);
  }else if(kind> -4.5){
   float sunlit=smoothstep(.46,.98,paint.r);
   vec3 cool=paint*mix(vec3(.88,.79,.81),vec3(.44,.42,.56),shade);
   cool+=vec3(.014,.02,.048)*shade;
   vec3 warm=desk*(paint*.84+.16);
   warm+=vec3(0.,.038,.165)*paint.b;
   warm*=.78+.24*bell((world-vec2(-108.,940.))/vec2(1230.,650.));
   lit=mix(cool,warm,sunlit);
  }else{
   lit=paint*mix(vec3(1.,.92,.88),vec3(.63,.60,.76),shade);
   lit+=vec3(.022,.005,.017)*shade;
   lit+=glow*vec3(.07,.015,0.)*paint.r;
   lit=mix(lit,paint*vec3(.76,.82,.98),moon);
   lit=paint+(lit-paint)*effects.y*2.;
  }
  float grey=dot(lit,vec3(.213,.715,.072));
  if(kind> -4.5)lit=mix(vec3(grey),lit,effects.x);
  if(kind> -4.5&&moon>0.){
   vec2 pos=vec2(world.x/3040.+.5,(1805.-world.y)/1710.);
   vec3 stars=texture2D(nightRoom,pos).rgb;
   if(kind< -2.5&&kind> -3.5)stars+=vec3(.24,.50,.64)*effects.z;
   lit=mix(lit,stars,moon);
  }
  lit=mix(paint,lit,power);
 }else{
  lit+=(1.-texel.rgb)*layer.rgb;
 }
 gl_FragColor=vec4(lit,opacity);
}`

function sceneLighting(item){
 const {context,renderer,skeleton}=item
 const shader=new spine.Shader(context,lightVertex,lightFragment)
 const normal=renderer.batcherShader
 const sky=new spine.Color(-1),floor=new spine.Color(-2),pool=new spine.Color(-3)
 const furniture=new spine.Color(-4),person=new spine.Color(-5)
 const clouds=new spine.Color(-6),nightSky=item.sky==='night'
 const skySlot=skeleton.findSlot(nightSky?'BG_sky':'Black_Floor')
 // 使用未占用的负色值标记受光材质，保留角色退场时的白色闪光。
 function material(slot){
  const name=slot.data.name
  if(name==='Black_Floor')return sky
  if(name==='Black_Floor_02')return floor
  if(name==='Black_Waterlight_01')return pool
  if(/desk|chair|_pot|class_room|shadow/i.test(name))return furniture
  return person
 }
 const materials=skeleton.slots.map(material)
 let night
 return {
  begin(light,drift,nightImage){
   renderer.batcherShader=shader
   renderer.begin()
   if(!light){
    skySlot.darkColor=clouds
    shader.setUniform3f('ambient',0,+nightSky,drift)
    return
   }
   if(light.moon&&!night&&nightImage)night=new spine.GLTexture(context,nightImage,typeof WebGL2RenderingContext!=='undefined'&&context.gl instanceof WebGL2RenderingContext)
   night?.bind(1)
   shader.setUniformi('nightRoom',night?1:0)
   shader.setUniform4f('sun',light.angle,light.strength,night?light.moon:0,light.glow)
   shader.setUniform3f('ambient',light.shade,+light.dawn,drift)
   shader.setUniform3f('effects',light.chroma,light.people,item.waterStrength)
   shader.setUniform3f('zenith',...light.top)
   shader.setUniform3f('horizon',...light.horizon)
   shader.setUniform3f('sea',...light.sea)
   shader.setUniform3f('floorLight',...light.floor)
   shader.setUniform3f('desk',...light.desk)
   for(const slot of skeleton.slots)if(!slot.darkColor)slot.darkColor=materials[slot.data.index]
  },
  end(){
   if(skySlot.darkColor===clouds)skySlot.darkColor=null
   else for(const slot of skeleton.slots)if(slot.darkColor===materials[slot.data.index])slot.darkColor=null
   renderer.batcherShader=normal
  },
  dispose(){
   shader.dispose()
   night?.dispose()
  }
 }
}
