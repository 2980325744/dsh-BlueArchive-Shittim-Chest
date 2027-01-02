function roomEffects(settings,starSource){
 function layer(id){
  const canvas=document.createElement('canvas')
  canvas.id=id
  canvas.setAttribute('aria-hidden','true')
  return canvas.getContext('2d')
 }
 const pool=layer('sk-water'),sky=layer('sk-stars')
 // 以 1600 × 900 教室原画为准，避开各个坐姿、桌腿和书包。
 const surface=new Path2D('M500 900 L540 836 L592 815 L598 708 L744 692 L758 654 L864 642 L864 483 L1000 483 L1028 558 L1240 566 L1416 596 L1600 596 V900 Z')
 const stars=[[998,25,0,3.4],[1330,124,4.3,2.9],[974,105,8.9,3.2],[1318,18,13.1,3.6],[1008,74,18.4,3.1]]
 const ripples=[[644,815],[917,704],[976,590],[1195,812],[1436,708]]
 const star=document.createElement('canvas')
 const sprite=new Image()
 sprite.onload=()=>{
  const g=star.getContext('2d')
  star.width=sprite.width
  star.height=sprite.height
  g.drawImage(sprite,0,0)
  g.translate(star.width/2,star.height/2)
  const ray=g.createLinearGradient(-34,0,34,0)
  ray.addColorStop(0,'#bbebff00')
  ray.addColorStop(.5,'#edfcff')
  ray.addColorStop(1,'#bbebff00')
  g.fillStyle=ray
  g.fillRect(-34,-1.3,68,2.6)
  g.rotate(Math.PI/2)
  g.fillRect(-34,-1.3,68,2.6)
 }
 sprite.src=starSource
 let timer,night,pose,light
 function prepare(g,w,h,scale,top){
  const cw=Math.round(w*scale),ch=Math.round(g.canvas.clientHeight*scale)
  if(g.canvas.width!==cw||g.canvas.height!==ch){
   g.canvas.width=cw
   g.canvas.height=ch
  }
  const s=Math.max(w/1600,h/900)
  g.resetTransform()
  g.clearRect(0,0,cw,ch)
  g.setTransform(scale*s,0,0,scale*s,(w-1600*s)*pose.focus/100*scale,((h-900*s)/2-top)*scale)
  g.globalCompositeOperation='lighter'
 }
 function twinkle(t,scale,strength){
  const moon=night?1:light.moon
  sky.save()
  if(pose.id==='off'){
   sky.scale(3040/2880,3040/2880)
   sky.translate(-80/1.9,-95/1.9)
  }
  const clock=document.getElementById('sk-clock')
  const transform=sky.getTransform()
  const center=sky.canvas.width/2
  const width=clock?.offsetWidth*scale/2,top=clock?.offsetTop*scale,bottom=top+clock?.offsetHeight*scale
  sky.imageSmoothingQuality='high'
  for(const [x,y,start,duration] of stars){
   const age=(t%23-start)/duration
   const pulse=age>0&&age<1?Math.sin(age*Math.PI)**2:0
   const size=36+22*pulse
   let gain=moon*strength
   if(clock){
    const px=x*transform.a+transform.e,py=y*transform.d+transform.f
    const gap=Math.max(Math.abs(px-center)-width,top-py,py-bottom)
    gain*=Math.min(1,Math.max(0,gap/(24*scale)))
   }
   sky.globalAlpha=gain*(.22+.78*pulse)
   sky.drawImage(star,x-size/2,y-size/2,size,size)
  }
  sky.restore()
 }
 function shimmer(t,strength){
  const phase=t*.56
  pool.save()
  pool.clip(surface)
  pool.lineWidth=1.4
  pool.strokeStyle='rgb(188,246,255)'
  for(let j=0;j<22;j++){
   const y=478+((j*20+t*7)%440)
   for(let i=4;i<17;i++){
    const a=i*17.7+j*53.5+i*j*1.31,x=i*104+52*Math.sin(a+t*.72)
    const l=29+17*Math.sin(a+t*1.23)
    const opacity=(.5+.5*Math.sin(a*3+phase))**3
    pool.globalAlpha=opacity*strength*(night ? .25 : .48)
    pool.beginPath()
    pool.moveTo(x,y)
    pool.quadraticCurveTo(x+l*.41,y+7*Math.cos(a+t),x+l,y-4*Math.sin(t+a))
    pool.stroke()
   }
  }
  pool.strokeStyle='rgb(196,250,255)'
  for(const [n,[x,y]] of ripples.entries()){
   const age=(t*.28+n*.2)%1
   pool.globalAlpha=Math.sin(age*Math.PI)*strength*(night ? .32 : .5)
   pool.beginPath()
   pool.ellipse(x,y,age*104,age*19,0,0,Math.PI*2)
   pool.stroke()
  }
  pool.restore()
 }
 function draw(){
  const host=pool.canvas.parentElement
  if(!host||document.hidden||!host.isConnected||document.getElementById('sk-previous'))return
  const w=host.clientWidth,h=host.clientHeight
  if(!w||!h)return
  const k=Math.min(devicePixelRatio,1920/w,1440/h)
  const t=performance.now()/1000,strength=settings.effectStrength/100
  if(sky.canvas.parentElement){
   prepare(sky,w,h,k,0)
   twinkle(t,k,strength)
  }
  prepare(pool,w,h,k,h/2)
  shimmer(t,strength)
 }
 return function sync(host,isNight,choice,lighting){
  if(!host){
   clearInterval(timer)
   timer=null
   pool.canvas.remove()
   sky.canvas.remove()
   return
  }
  const showStars=isNight||lighting?.moon>0
  const changed=pool.canvas.parentElement!==host||sky.canvas.parentElement!==(showStars?host:null)||night!==isNight||pose!==choice
  night=isNight
  pose=choice
  light=lighting
  if(!changed)return
  if(pool.canvas.parentElement!==host)host.prepend(pool.canvas)
  if(!showStars)sky.canvas.remove()
  else if(sky.canvas.parentElement!==host)host.prepend(sky.canvas)
  draw()
  timer??=setInterval(draw,50)
 }
}
