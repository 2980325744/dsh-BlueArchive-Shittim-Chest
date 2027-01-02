function loadingScreen(images,period,mode){
 const screen=document.createElement('div')
 screen.id='sk-start'
 screen.dataset.period=period
 screen.dataset.loading=mode==='quick'?'quick':'classic'
 screen.lang='en'
 screen.setAttribute('role','status')
 screen.setAttribute('aria-label',images.text.label)
 screen.style.setProperty('--sk-triangle',`url("${images.triangle}")`)
 screen.innerHTML='<div class="sk-field" aria-hidden="true"><div class="sk-plate"><img class="sk-splash" alt="" draggable="false"><div class="sk-emblem"><i class="sk-aura"></i><i class="sk-wave"></i><i class="sk-trace"></i><i class="sk-arc"></i><i class="sk-ray"></i></div></div></div><div class="sk-load" aria-hidden="true"><i></i><i></i><i></i></div>'
 screen.querySelector('.sk-load').prepend(images.text.loading)
 screen.querySelector('.sk-splash').src=images[period]
 const field=screen.querySelector('.sk-field'),emblem=screen.querySelector('.sk-emblem')
 for(const [x,y,size,delay] of [[3,20,15,0],[13,33,8,200],[25,7,10,500],[19,76,18,730],[9,89,12,850],[34,92,8,500],[85,13,18,150],[95,57,14,610],[76,76,10,910],[70,0,10,720],[82,40,6,1150],[14,60,7,1240]]){
  const facet=document.createElement('i')
  facet.className='sk-facet'
  facet.style.cssText=`left:${x}%;top:${y}%;width:${size}cqmin;animation-delay:${delay}ms`
  field.append(facet)
 }
 for(const [angle,delay,size] of [[31,470,4],[155,660,2.6],[237,890,3],[338,1190,2],[64,1630,2.5],[203,1780,3.8]]){
  const glint=document.createElement('i')
  glint.className='sk-glint'
  glint.style.cssText=`--angle:${angle}deg;--size:${size}%;animation-delay:${delay}ms`
  emblem.append(glint)
 }
 return screen
}

function showLoading(screen){
 document.body.append(screen)
 document.body.style.setProperty('--sk-loading-ink',screen.dataset.period==='day'?'#174d6b':'#493678')
}

function removeLoading(screen){
 screen.remove()
 if(!document.getElementById('sk-start'))document.body.style.removeProperty('--sk-loading-ink')
}

function skyMode(mode){
 return ['day','night','dusk','system'].includes(mode)?mode:'auto'
}

function skyPeriod(mode,systemDark,sun){
 if(sun)return sun.period
 if(mode==='dusk')return 'day'
 if(mode==='night'||mode==='day')return mode
 if(mode==='system')return systemDark?'night':'day'
 const hour=new Date().getHours()
 return hour<6||hour>=21?'night':'day'
}

function customizeBoot(images){
 const spinner=document.querySelector('[data-dsh-boot] > div > [data-dsh-boot-spinner]')
 if(!spinner)return
 const card=spinner.parentElement,host=card.parentElement
 const wordmark=spinner.previousElementSibling,hint=spinner.nextElementSibling
 if(card.dataset.skBoot)return document.querySelector('#sk-start[data-booting]')
 const originalBrand=wordmark?.textContent
 if(originalBrand!=='HARNESS'||hint?.textContent!==images.text.hint)return
 let prefs,sky
 try{
  prefs=JSON.parse(localStorage.getItem('shittim-v2'))
  sky=prefs?.sky||localStorage.getItem('shittim-sky')
 }catch{}
 if(prefs?.enabled===false||document.getElementById('sk-start'))return
 const mode=skyMode(sky)
 const period=skyPeriod(mode,matchMedia('(prefers-color-scheme: dark)').matches,solar.position({...prefs,sky:mode}))
 const screen=loadingScreen(images,period,prefs?.loading)
 screen.dataset.booting=performance.now()
 card.dataset.skBoot=period
 wordmark.textContent=images.text.brand
 showLoading(screen)
 function restore(){
  observer.disconnect()
  card.removeEventListener('sk-restore-boot',restore)
  delete card.dataset.skBoot
  if(wordmark.textContent===images.text.brand)wordmark.textContent=originalBrand
  if(screen.hasAttribute('data-booting')){
   screen.dispatchEvent(new Event('sk-boot-cancel'))
   removeLoading(screen)
  }
 }
 function sync(){
  if(!host.isConnected){
   screen.dispatchEvent(new Event('sk-boot-ready'))
   restore()
  }else if(!card.contains(spinner)||!host.contains(card)){
   restore()
  }else{
   const progress=spinner.style.getPropertyValue('--dsh-boot-arc')||'72deg'
   if(screen.style.getPropertyValue('--sk-progress')!==progress)screen.style.setProperty('--sk-progress',progress)
  }
 }
 const observer=new MutationObserver(sync)
 observer.observe(document.body,{childList:true,subtree:true})
 observer.observe(spinner,{attributes:true,attributeFilter:['style']})
 card.addEventListener('sk-restore-boot',restore,{once:true})
 sync()
 return screen
}

function waitForBoot(images){
 if(document.querySelector('[data-dsh-boot]'))return customizeBoot(images)
 const observer=new MutationObserver(()=>{
  if(document.querySelector('[data-dsh-boot]')){
   observer.disconnect()
   customizeBoot(images)
  }
 })
 observer.observe(document.documentElement,{childList:true,subtree:true})
 setTimeout(()=>observer.disconnect(),12000)
}
