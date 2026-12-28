function ocean(){
 const layer=document.createElement('canvas'),g=layer.getContext('2d')
 layer.id='sk-water'
 layer.setAttribute('aria-hidden','true')
 const dots=Array.from({length:94},(_,i)=>[Math.random(),Math.random(),Math.random()*6.28,1+i%4])
 let timer,night
 function draw(){
  if(!layer.isConnected||document.hidden)return
  const w=layer.clientWidth,h=layer.clientHeight
  if(!w||!h)return
  const k=Math.min(1,1440/w)
  if(layer.width!==Math.round(w*k)||layer.height!==Math.round(h*k)){
   layer.width=Math.round(w*k);layer.height=Math.round(h*k)
  }
  const t=performance.now()/1000,s=Math.max(w/1600,h/900)
  g.setTransform(1,0,0,1,0,0)
  g.clearRect(0,0,layer.width,layer.height)
  g.setTransform(k*s,0,0,k*s,(w-1600*s)*.18*k,(h-900*s)*.5*k)
  g.globalCompositeOperation='lighter'
  g.save()
  g.beginPath()
  for(const [x,y] of [[0,880],[430,740],[660,655],[930,555],[1290,570],[1600,650],[1600,910],[0,910]])g.lineTo(x,y)
  g.closePath()
  g.clip()
  g.lineWidth=1.4
  for(let j=0;j<19;j++){
   const y=550+((j*19+t*7)%361)
   for(let i=0;i<17;i++){
    const a=i*17.7+j*53.5,x=i*104+45*Math.sin(a+t*.72)
    const l=32+24*Math.sin(a+t*1.23)
    const opacity=(.5+.5*Math.sin(a*3+t*1.7))**3
    g.strokeStyle='rgba(145,232,255,'+(opacity*(night?.25:.42))+')'
    g.beginPath();g.moveTo(x,y)
    g.quadraticCurveTo(x+l*.41,y+12*Math.cos(a+t),x+l,y-6*Math.sin(t+a))
    g.stroke()
   }
  }
  for(let n=0;n<5;n++){
   const age=(t*.28+n*.2)%1
   g.strokeStyle='rgba(166,246,255,'+(Math.sin(age*Math.PI)*.38)+')'
   g.beginPath();g.ellipse(510+n*195,765+67*Math.sin(n*7),age*116,age*22,0,0,Math.PI*2);g.stroke()
  }
  g.restore()
  for(const [x,y,a,size] of dots){
   const v=.5+.5*Math.sin(a+t*(.65+size*.23))
   const px=x*1600+Math.sin(a+t*.4)*13
   if(y<.38&&x>.34){
    g.fillStyle='rgba(215,246,255,'+v*(night?.78:.29)+')'
    g.beginPath();g.arc(px,y*810,size*.43,0,Math.PI*2);g.fill()
   }else{
    g.fillStyle='rgba(202,251,255,'+v*.64+')'
    g.fillRect(px,294+y*97,4+size*4*v,1.5)
   }
  }
  if(!night){
   const x=800+Math.sin(t*.41)*145
   const beam=g.createLinearGradient(x,0,x+320,190)
   beam.addColorStop(0,'#dfffff00');beam.addColorStop(.45,'#fffadf1e');beam.addColorStop(1,'#cfffff00')
   g.fillStyle=beam;g.fillRect(0,0,1600,900)
  }
 }
 function sync(host,isNight){
  night=isNight
  if(!host){clearInterval(timer);timer=null;layer.remove();return}
  if(layer.parentNode!==host)host.prepend(layer)
  if(!timer){draw();timer=setInterval(draw,50)}
 }
 return sync
}
