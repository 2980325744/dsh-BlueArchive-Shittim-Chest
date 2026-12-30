function expressionGallery(scene,state,save){
 const cache={arona:new Map(),plana:new Map()}
 const names={arona:'阿罗娜',plana:'普拉纳'}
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
  const active=document.querySelector('#sk-duty,#sk-foreground')?.dataset.role
  const duty=state.workspaceDuty==='daily'?state.workspaceDutyRole:state.workspaceDuty
  const draft={arona:state.fixedArona,plana:state.fixedPlana}
  let role,category=''
  dialog=document.createElement('dialog')
  dialog.id='sk-expressions'
  dialog.setAttribute('aria-labelledby','sk-expressions-title')
  dialog.innerHTML=[
   '<header><h3 id="sk-expressions-title">角色表情</h3>',
   '<div class="sk-roles" role="group" aria-label="选择角色">',
   ...Object.entries(names).map(([id,title])=>'<button type="button" data-expression-role="'+id+'">'+title+'<small>'+expressionCatalog[id].length+'</small></button>'),
   '</div><button type="button" class="sk-close" aria-label="关闭表情预览" data-close><svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M4 4l10 10M14 4L4 14"/></svg></button></header>',
   '<div class="sk-gallery-body">',
   '<section class="sk-portrait"><div class="sk-portrait-stage"></div>',
   '<div class="sk-portrait-info"><h4 aria-live="polite"></h4><p></p>',
   '<button type="button" data-pin>设为固定表情</button><button type="button" data-natural>恢复自然互动</button></div></section>',
   '<section class="sk-library"><div class="sk-filters">',
   '<input type="search" placeholder="搜索名称或编号" aria-label="搜索表情名称或编号" autocomplete="off">',
   '<select aria-label="表情分类"><option value="">全部分类</option>',
   ...[...new Set(Object.values(expressionCatalog).flat().map(entry=>entry[2]))].map(label=>'<option>'+label+'</option>'),
   '</select></div><div class="sk-tiles" role="group" aria-label="表情列表"></div></section></div>'
  ].join('')
  const find=selector=>dialog.querySelector(selector)
  const list=find('.sk-tiles'),stage=find('.sk-portrait-stage'),info=find('.sk-portrait-info')
  const search=find('input'),filter=find('select')
  function select(id){
   const entry=expressionCatalog[role].find(item=>item[0]===id)
   if(!entry)return
   draft[role]=id
   info.querySelector('h4').textContent=entry[1]+' · '+id
   const duplicate=role==='arona'&&id==='01'
   info.querySelector('p').textContent=names[role]+' · 支持口型同步'+(duplicate?' · 00 同款':'')
   for(const el of list.querySelectorAll('button'))el.setAttribute('aria-pressed',String(el.dataset.expressionId===id))
   preview?.select(id)
  }
  function showImage(id){
   const img=list.querySelector('[data-expression-id="'+id+'"] img')
   if(img&&cache[role].has(id))img.src=cache[role].get(id)
  }
  function populate(){
   const query=search.value.trim()
   category=filter.value
   const entries=expressionCatalog[role].filter(([id,name,group])=>
    (!category||group===category)&&(id.includes(query)||name.includes(query)||group.includes(query)||role==='arona'&&id==='01'&&query==='00'))
   list.innerHTML=entries.map(([id,name])=>'<button type="button" data-expression-id="'+id+'" aria-pressed="'+(id===draft[role])+'"><img alt="" draggable="false"><span><small>'+id+'</small>'+name+'</span></button>').join('')||
    '<p class="sk-no-match">没有匹配的表情</p>'
   for(const [id] of entries)showImage(id)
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
   canvas.setAttribute('aria-label',names[role]+'表情预览')
   stage.replaceChildren(canvas)
   preview=scene.preview(canvas,role,cache[role],showImage,error=>{
    preview?.dispose()
    preview=null
    stage.textContent='暂时无法显示预览'
    console.warn('什亭之匣 · 表情预览不可用',error)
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
  const current=Object.keys(names).map(role=>names[role]+' · '+expressionCatalog[role].find(([id])=>id===state[expressionKeys[role]])[1])
  el.previousElementSibling.textContent=pinned?current.join('　'):'阿罗娜 33 套 · 普拉纳 22 套'
  el.disabled=!state.enabled
  panel.querySelector('[name=expressionAuto]').disabled=!state.enabled||state.expressionMode!=='natural'
 }
 return {open,update,close,owns:panel=>opener&&panel.contains(opener)}
}
