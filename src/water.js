function ocean(){
 const layer=document.createElement('canvas'),g=layer.getContext('2d')
 layer.id='sk-water'
 layer.setAttribute('aria-hidden','true')
 // 以 1600 × 900 教室原图为准，避开所有坐姿、桌腿和书包。
 const surface=new Path2D('M500 900 L540 836 L592 815 L598 708 L744 692 L758 654 L864 642 L864 483 L1000 483 L1028 558 L1240 566 L1416 596 L1600 596 V900 Z')
 const ripples=[[644,815],[917,704],[976,590],[1195,812],[1436,708]]
 let timer,night,focus
 function draw(){
  if(!layer.isConnected||document.hidden)return
  const w=layer.clientWidth,h=layer.clientHeight
  if(!w||!h)return
  const k=Math.min(1,1440/w),s=Math.max(w/1600,layer.parentElement.clientHeight/900)
  if(layer.width!==Math.round(w*k)||layer.height!==Math.round(h*k)){
   layer.width=Math.round(w*k);layer.height=Math.round(h*k)
  }
  const t=performance.now()/1000
  g.clearRect(0,0,layer.width,layer.height)
  g.save()
  g.setTransform(k*s,0,0,k*s,(w-1600*s)*focus*k,-450*s*k)
  g.clip(surface)
  g.globalCompositeOperation='lighter'
  g.lineWidth=1.4
  for(let j=0;j<22;j++){
   const y=478+((j*20+t*7)%440)
   for(let i=4;i<17;i++){
    const a=i*17.7+j*53.5+i*j*1.31,x=i*104+52*Math.sin(a+t*.72)
    const l=29+17*Math.sin(a+t*1.23)
    const opacity=(.5+.5*Math.sin(a*3+t*1.7))**3
    g.strokeStyle='rgba(188,246,255,'+(opacity*(night?.25:.48))+')'
    g.beginPath();g.moveTo(x,y)
    g.quadraticCurveTo(x+l*.41,y+7*Math.cos(a+t),x+l,y-4*Math.sin(t+a))
    g.stroke()
   }
  }
  for(const [n,[x,y]] of ripples.entries()){
   const age=(t*.28+n*.2)%1
   g.strokeStyle='rgba(196,250,255,'+(Math.sin(age*Math.PI)*(night?.32:.5))+')'
   g.beginPath();g.ellipse(x,y,age*104,age*19,0,0,Math.PI*2);g.stroke()
  }
  g.restore()
 }
 return function sync(host,isNight,position){
  if(!host){clearInterval(timer);timer=null;layer.remove();return}
  if(layer.parentNode===host&&night===isNight&&focus===position/100)return
  night=isNight
  focus=position/100
  if(layer.parentNode!==host)host.prepend(layer)
  draw()
  timer??=setInterval(draw,50)
 }
}
