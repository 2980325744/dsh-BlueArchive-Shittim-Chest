function expressionGallery(scene,state,save,locale){
 const cache={arona:new Map(),plana:new Map()}
 let dialog,opener,preview
 function close(){
  if(!dialog)return
  preview?.dispose()
  preview=null
  dialog.close()
  dialog.remove()
  dialog=null
  if(opener.isConnected)opener.focus({preventScroll:true})
  opener=null
 }
 function open(button){
  if(dialog||!state.enabled)return
  opener=button
  const {ui,characterNames:names,expressions}=locale
  const roles=Object.keys(names)
  const categories=new Set(roles.flatMap(role=>Object.keys(expressions[role]).sort().map(id=>expressions[role][id].category)))
  const active=document.querySelector('#sk-duty,#sk-foreground')?.dataset.role
  const duty=state.workspaceDuty==='daily'?state.workspaceDutyRole:state.workspaceDuty
  const draft={arona:state.fixedArona,plana:state.fixedPlana}
  let role
  dialog=document.createElement('dialog')
  dialog.id='sk-expressions'
  dialog.setAttribute('aria-labelledby','sk-expressions-title')
  dialog.innerHTML=[
   '<header><h3 id="sk-expressions-title">'+ui.expressionTitle+'</h3>',
   '<div class="sk-roles" role="group" aria-label="'+ui.chooseRole+'">',
   ...Object.entries(names).map(([id,title])=>'<button type="button" data-expression-role="'+id+'">'+title+'<small>'+Object.keys(expressions[id]).length+'</small></button>'),
   '</div><button type="button" class="sk-close" aria-label="'+ui.closeGallery+'" data-close><svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M4 4l10 10M14 4L4 14"/></svg></button></header>',
   '<div class="sk-gallery-body">',
   '<section class="sk-portrait"><div class="sk-portrait-stage"></div>',
   '<div class="sk-portrait-info"><h4 aria-live="polite"></h4><p></p>',
   '<button type="button" data-pin>'+ui.pin+'</button><button type="button" data-natural>'+ui.restoreNatural+'</button></div></section>',
   '<section class="sk-library"><div class="sk-filters">',
   '<input type="search" placeholder="'+ui.expressionSearch+'" aria-label="'+ui.expressionSearchAria+'" autocomplete="off">',
   '<select aria-label="'+ui.expressionCategory+'"><option value="">'+ui.allCategories+'</option>',
   ...[...categories].map(label=>'<option>'+label+'</option>'),
   '</select></div><div class="sk-tiles" role="group" aria-label="'+ui.expressionList+'"></div></section></div>'
  ].join('')
  const find=selector=>dialog.querySelector(selector)
  const list=find('.sk-tiles'),stage=find('.sk-portrait-stage'),info=find('.sk-portrait-info')
  const search=find('input'),filter=find('select')
  function select(id){
   const entry=expressions[role][id]
   if(!entry)return
   draft[role]=id
   info.querySelector('h4').textContent=entry.name+' · '+id
   const duplicate=role==='arona'&&id==='01'
   info.querySelector('p').textContent=names[role]+' · '+ui.expressionInfo+(duplicate?' · '+ui.expressionDuplicate:'')
   for(const el of list.querySelectorAll('button'))el.setAttribute('aria-pressed',String(el.dataset.expressionId===id))
   preview?.select(id)
  }
  function showImage(id){
   const img=list.querySelector('[data-expression-id="'+id+'"] img')
   if(img&&cache[role].has(id))img.src=cache[role].get(id)
  }
  function populate(){
   const query=search.value.trim().toLowerCase(),category=filter.value
   const entries=Object.keys(expressions[role]).sort().filter(id=>{
    const entry=expressions[role][id]
    return (!category||entry.category===category)&&(id.includes(query)||entry.name.toLowerCase().includes(query)||entry.category.toLowerCase().includes(query)||role==='arona'&&id==='01'&&query==='00')
   })
   list.innerHTML=entries.map(id=>'<button type="button" data-expression-id="'+id+'" aria-pressed="'+(id===draft[role])+'"><img alt="" draggable="false"><span><small>'+id+'</small>'+expressions[role][id].name+'</span></button>').join('')||
    '<p class="sk-no-match">'+ui.noMatches+'</p>'
   for(const id of entries)showImage(id)
   list.scrollTop=0
  }
  function switchRole(next){
   if(role===next)return
   preview?.dispose()
   role=next
   for(const el of dialog.querySelectorAll('[data-expression-role]'))el.setAttribute('aria-pressed',String(el.dataset.expressionRole===role))
   search.value=filter.value=''
   populate()
   const canvas=document.createElement('canvas')
   canvas.setAttribute('aria-label',ui.expressionPreview.replace('{name}',names[role]))
   stage.replaceChildren(canvas)
   preview=scene.preview(canvas,role,cache[role],showImage,error=>{
    preview?.dispose()
    preview=null
    stage.textContent=ui.previewUnavailable
    console.warn(ui.galleryError,error)
   })
   select(draft[role])
   list.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest'})
  }
  dialog.addEventListener('cancel',event=>{event.preventDefault();close()})
  dialog.addEventListener('click',event=>{
   const target=event.target.closest('button')
   if(!target){
    if(event.target===dialog){
     const box=dialog.getBoundingClientRect()
     if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)close()
    }
    return
   }
   if(target.hasAttribute('data-close'))close()
   else if(target.dataset.expressionRole)switchRole(target.dataset.expressionRole)
   else if(target.dataset.expressionId)select(target.dataset.expressionId)
   else if(target.hasAttribute('data-pin')){
    state[expressionKeys[role]]=draft[role]
    state.expressionMode='fixed'
    close()
    save()
   }else if(target.hasAttribute('data-natural')){
    state.expressionMode='natural'
    close()
    save()
   }
  })
  search.addEventListener('input',populate)
  filter.addEventListener('change',populate)
  document.body.append(dialog)
  dialog.showModal()
  switchRole((active||duty)==='plana'?'plana':'arona')
 }
 function update(panel){
  const el=panel.querySelector('[data-sk-open-expressions]')
  const pinned=state.expressionMode==='fixed'
  el.previousElementSibling.textContent=Object.entries(locale.characterNames).map(([role,name])=>{
   const entries=locale.expressions[role]
   return pinned?name+' · '+entries[state[expressionKeys[role]]].name:locale.ui.expressionCount.replace('{name}',name).replace('{count}',Object.keys(entries).length)
  }).join(pinned?'　':' · ')
  el.disabled=!state.enabled
  panel.querySelector('[name=expressionAuto]').disabled=!state.enabled||state.expressionMode!=='natural'
 }
 return {open,update,close,owns:panel=>opener&&panel.contains(opener)}
}
