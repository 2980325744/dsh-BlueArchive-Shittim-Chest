function customizeBoot(day,night){
 const spinner=document.querySelector('[data-dsh-boot] > div > [data-dsh-boot-spinner]')
 if(!spinner){
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',()=>customizeBoot(day,night),{once:true})
  return
 }
 const card=spinner.parentElement,wordmark=spinner.previousElementSibling,hint=spinner.nextElementSibling
 if(wordmark?.textContent!=='HARNESS'||hint?.textContent!=='Loading plugins…')return
 let prefs
 try{prefs=JSON.parse(localStorage.getItem('shittim-v2'))}catch{}
 if(prefs?.enabled===false)return
 const hour=new Date().getHours()
 const dark=prefs?.sky==='night'||(prefs?.sky!=='day'&&(hour<6||hour>=21))
 card.dataset.skBoot=dark?'night':'day'
 card.style.setProperty('--sk-boot-image',`url("${dark?night:day}")`)
 wordmark.textContent='什亭之匣'
 hint.textContent='正在加载插件…'
 card.addEventListener('sk-restore-boot',()=>{
  delete card.dataset.skBoot
  card.style.removeProperty('--sk-boot-image')
  if(wordmark.textContent==='什亭之匣')wordmark.textContent='HARNESS'
  if(hint.textContent==='正在加载插件…')hint.textContent='Loading plugins…'
 },{once:true})
}
