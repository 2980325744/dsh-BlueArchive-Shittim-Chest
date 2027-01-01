import json
from .shared import base,errors,locales,out


def check_duty_gaze(probe,role):
    canvas=probe.locator('#sk-duty')
    box=canvas.bounding_box()
    probe.evaluate("""()=>{
      duty.state.timeScale=0
      const head=duty.skeleton.findBone('Head_Rot')
      const tip=duty.skeleton.findBone('B_Hair_02e')
      window.face=()=>{
        const [l,r]=['L_Eye_01','R_Eye_01'].map(name=>duty.skeleton.findSlot(name).bone)
        return [head.worldX,head.worldY,(l.worldX+r.worldX)/2-head.worldX,(l.worldY+r.worldY)/2-head.worldY,
          head.getWorldRotationX(),tip?.worldX??0]
      }
      const hair=duty.role==='arona'?['F_Hair_02','Head_Hair_03','B_R_Hair_01']:['F_Hair_02','B_L_Hair_04','R_Hair_044']
      const hairPose=()=>hair.flatMap(name=>{
        const slot=duty.skeleton.findSlot(name),mesh=slot.attachment
        const points=new Float32Array(mesh.worldVerticesLength)
        mesh.computeWorldVertices(slot,0,points.length,points,0,2)
        const local=[]
        for(let i=0;i<points.length;i+=2){
          const p=head.worldToLocal({x:points[i],y:points[i+1]})
          local.push(p.x,p.y)
        }
        return local
      })
      const initial=hairPose()
      window.hairError=()=>Math.max(...hairPose().map((n,i)=>Math.abs(n-initial[i])))
      window.rest=face()
    }""")
    x=box['x']+box['width']*.5
    y=box['y']+box['height']*.24
    for name,px,py,axis,sign in [('left',x-180,y,0,-1),('right',995,y,0,1),('up',x,y-240,1,1),('down',x,695,1,-1)]:
        probe.mouse.move(px,py)
        probe.wait_for_function("""([axis,sign])=>{
          const v=face()
          return (v[axis]-rest[axis])*sign>4&&(v[axis+2]-rest[axis+2])*sign>2
        }""",arg=[axis,sign],timeout=2000)
        if name=='left':
            probe.wait_for_timeout(650)
            assert probe.evaluate("Math.abs(face()[0]-rest[0])<12"), f'{role} head drifted'
            assert probe.evaluate("face()[4]-rest[4]>2"), f'{role} head did not tilt'
            if role=='plana':
                assert probe.evaluate("Math.abs(face()[5]-rest[5])<15"), 'Long hair swung rigidly with the head'
        slip=probe.evaluate('hairError()')
        assert slip<.1, f'{role} hair slipped {slip:.2f} units relative to the head looking {name}'
        assert canvas.bounding_box()==box
    centered='face().every((n,i)=>Math.abs(n-rest[i])<.1)&&hairError()<.1'
    probe.evaluate("window.dispatchEvent(new Event('blur'))")
    probe.wait_for_function(centered,timeout=2000)
    probe.mouse.move(25,25)
    probe.wait_for_function("face()[0]<rest[0]-3",timeout=2000)
    probe.emulate_media(reduced_motion='reduce')
    probe.wait_for_function(centered,timeout=1500)
    probe.mouse.move(995,10)
    probe.emulate_media(reduced_motion='no-preference')
    probe.wait_for_timeout(180)
    assert probe.evaluate(centered)
    probe.mouse.move(30,30)
    probe.wait_for_function("face()[0]<rest[0]-3",timeout=2000)
    probe.evaluate("sync(host,'day',null,false,false,duty.role,false)")
    probe.mouse.move(995,690)
    probe.wait_for_timeout(180)
    assert probe.evaluate(centered)
    probe.evaluate("duty.state.timeScale=1;sync(host,'day',null,false,false,duty.role,true)")
    probe.mouse.move(30,30)
    probe.wait_for_function("face()[0]<rest[0]-3&&hairError()>1",timeout=2500)


def check_duty_models(browser):
    client=(base/'dist/client.js').read_text(encoding='utf8')
    models,_=json.JSONDecoder().raw_decode(client,client.index('{"triangle":'))
    runtime=client[client.index('var spine='):client.index('function customizeBoot(')]
    probe=browser.new_page(viewport={'width':1000,'height':700},reduced_motion='no-preference')
    probe.on('pageerror',lambda error:errors.append(str(error)))
    probe.set_content('<style>body{margin:0}#host{position:relative;height:700px}canvas{position:absolute}</style><div id="host"></div>')
    probe.add_script_tag(content=runtime)
    probe.add_script_tag(path=base/'src/runtime/expressions.js')
    probe.add_script_tag(path=base/'src/runtime/scene.js')
    probe.evaluate('locale=>window.locale=locale',locales['zh'])
    probe.evaluate("""models=>{
      window.levels={arona:null,plana:null}
      window.settings={expressionMode:'natural',expressionAuto:true}
      window.sync=classroom(models,locale,{setDuty(item){window.duty=item},mouth(role){return levels[role]}},settings)
      window.host=document.querySelector('#host')
      window.mouthSlot=()=>duty.skeleton.findSlot(duty.role==='arona'?'Mouse_01':'Mouth_01')
      window.mouthScale=()=>[mouthSlot().bone.scaleX,mouthSlot().bone.scaleY]
      window.mouthSize=()=>{
        const slot=mouthSlot(),attachment=slot.attachment
        const points=new Float32Array(attachment.worldVerticesLength)
        attachment.computeWorldVertices(slot,0,points.length,points,0,2)
        const xs=[],ys=[]
        for(let i=0;i<points.length;i+=2){xs.push(points[i]);ys.push(points[i+1])}
        return {width:Math.max(...xs)-Math.min(...xs),height:Math.max(...ys)-Math.min(...ys)}
      }
    }""",models)
    for role,closed in (('arona','Mouse_01'),('plana','Mouth_01')):
        probe.evaluate("role=>sync(host,'day',null,false,false,role,true)",role)
        probe.wait_for_selector(f'#sk-duty[data-role={role}][data-ready]',timeout=6000)
        assert probe.evaluate('Number.isFinite(duty.gaze.head.worldX)&&Number.isFinite(duty.gaze.head.worldY)'), f'{role} head has invalid coordinates on entry'
        check_duty_gaze(probe,role)
        probe.evaluate("duty.state.timeScale=0;sync(host,'day',null,false,false,duty.role,false)")
        assert probe.evaluate('mouthSlot().attachment.name')==closed
        closed_scale=probe.evaluate('mouthScale()')
        probe.evaluate('role=>{levels[role]=.25;duty.resize()}',role)
        probe.wait_for_timeout(150)
        assert probe.evaluate('mouthSlot().attachment.name')!=closed, f'{role} keeps its mouth closed while speaking'
        small=probe.evaluate('mouthSize()')
        probe.evaluate('role=>levels[role]=.9',role)
        probe.wait_for_timeout(180)
        large=probe.evaluate('mouthSize()')
        assert large['height']>small['height']*1.6, f'{role} mouth does not open vertically: {small} -> {large}'
        assert abs(large['width']-small['width'])<(large['height']-small['height'])*.4, f'{role} mouth stretches sideways: {small} -> {large}'
        probe.screenshot(path=out/f'sk-lipsync-{role}-open.png')
        probe.evaluate('role=>levels[role]=0',role)
        probe.wait_for_timeout(220)
        assert probe.evaluate('mouthSlot().attachment.name')==closed
        assert probe.evaluate('mouthScale()')==closed_scale
        probe.evaluate('role=>levels[role]=.9',role)
        probe.wait_for_timeout(150)
        probe.emulate_media(reduced_motion='reduce')
        probe.wait_for_timeout(150)
        assert probe.evaluate('mouthSlot().attachment.name')==closed
        assert probe.evaluate('mouthScale()')==closed_scale
        probe.emulate_media(reduced_motion='no-preference')
        probe.wait_for_timeout(150)
        assert probe.evaluate('mouthSlot().attachment.name')!=closed
        probe.evaluate('role=>levels[role]=null',role)
        probe.wait_for_timeout(120)
        assert probe.evaluate('mouthSlot().attachment.name')==closed
        assert probe.evaluate('mouthScale()')==closed_scale
        probe.screenshot(path=out/f'sk-lipsync-{role}-closed.png')
        check_expression_transitions(probe,role)
        check_expression_models(probe,role)
    probe.evaluate('sync(null)')
    assert probe.locator('canvas').count()==0
    probe.close()


def check_expression_transitions(probe,role):
    samples=probe.evaluate("""role=>{
      const key=role==='arona'?'fixedArona':'fixedPlana'
      const draw=duty.renderer.drawSkeleton
      const idle=duty.state.getCurrent(0)
      let now=performance.now(),cover
      performance.now=()=>now
      duty.state.timeScale=1
      settings.expressionMode='fixed'
      duty.renderer.drawSkeleton=function(model,...args){
        const layers=model.drawOrder.filter(s=>s.data.name==='R_Eye_Cover_01'&&s.attachment)
        cover=layers.reduce((sum,s)=>sum+s.color.a,0)
        if(model.drawOrder.filter(s=>s.data.name==='Head_01').length!==1)throw Error('Head duplicated')
        return draw.call(this,model,...args)
      }
      function frame(id,ms=32){
        settings[key]=id
        now+=ms
        duty.resize()
        if(duty.state.getCurrent(0)!==idle)throw Error('Idle restarted')
        return cover
      }
      try{
        const frames=id=>Array.from({length:11},()=>frame(id))
        frames('01')
        const close=frames('99'),open=frames('01')
        frame('99')
        frame('99')
        const before=frame('99'),after=frame('01',0)
        const back=frames('01')
        return {close,open,before,after,back}
      }finally{
        delete performance.now
        duty.renderer.drawSkeleton=draw
        duty.resize()
      }
    }""",role)
    for values in (samples['close'],samples['open'][::-1]):
        assert min(values)<.15 and max(values)>.99 and values==sorted(values),(role,values)
        assert len([v for v in values if .01<v<.99])>=3,(role,values)
    assert 0<samples['before']<1 and abs(samples['before']-samples['after'])<.02,(role,samples)
    assert samples['back'][-1]==0,(role,samples)
    probe.emulate_media(reduced_motion='reduce')
    probe.wait_for_function('duty.paused')
    assert probe.evaluate("""role=>{
        settings[role==='arona'?'fixedArona':'fixedPlana']='99'
        duty.resize()
        return !!duty.skeleton.findSlot('R_Eye_Cover_01').attachment&&!duty.frame
    }""",role)
    probe.emulate_media(reduced_motion='no-preference')
    probe.wait_for_function('!duty.paused')


def check_expression_models(probe,role):
    results=probe.evaluate("""role=>{
      const slot=mouthSlot(),key=role==='arona'?'fixedArona':'fixedPlana'
      const count=role==='arona'?32:20
      const ids=Array.from({length:count+(role==='arona'?0:1)},(_,i)=>String(i+(role==='arona'?1:0)).padStart(2,'0')).concat('99')
      const bounds=duty.canvas.getBoundingClientRect()
      const signature=()=>[slot.attachment.name,...mouthScale(),duty.skeleton.findSlot('R_Eye_01').attachment?.name]
      const errors=[]
      let now=performance.now()
      performance.now=()=>now
      function advance(count=1){
        for(let i=0;i<count;i++){now+=80;duty.resize()}
      }
      settings.expressionMode='fixed'
      duty.state.timeScale=1
      for(const id of ids){
        settings[key]=id
        advance(4)
        duty.state.timeScale=0
        const actual=duty.state.getCurrent(3)?.animation.name
        if(actual!==id||duty.canvas.dataset.expression!==id)errors.push([id,'expression',actual])
        const rest=signature()
        levels[role]=.23
        advance()
        const small=mouthSize()
        levels[role]=.96
        advance()
        const large=mouthSize()
        const vertical=large.height-small.height
        if(!(vertical>1&&Math.abs(large.width-small.width)<vertical*.45))errors.push([id,'mouth',small,large])
        levels[role]=0
        advance(3)
        const closed=role==='arona'?[1,6,7,8,10]:[1,2,3,5,6,9,10,11]
        if(!closed.includes(Number(slot.attachment.name.slice(-2))))errors.push([id,'silence',slot.attachment.name])
        levels[role]=null
        advance()
        if(String(signature())!==String(rest))errors.push([id,'restore',rest,signature()])
        const box=duty.canvas.getBoundingClientRect()
        if(box.width!==bounds.width||box.height!==bounds.height||box.x!==bounds.x||box.y!==bounds.y)errors.push([id,'box'])
        duty.state.timeScale=1
      }
      settings.expressionMode='off'
      advance(5)
      if(duty.state.getCurrent(3)||duty.canvas.dataset.expression)errors.push(['track not cleared'])
      settings.expressionMode='natural'
      delete performance.now
      duty.resize()
      return errors
    }""",role)
    assert not results,(role,results)
    probe.evaluate("""role=>{
      settings.expressionMode='fixed'
      settings[role==='arona'?'fixedArona':'fixedPlana']='01'
      duty.resize()
      window.faceSlots=()=>duty.skeleton.slots.filter(s=>/Eye_Cover|Eyebrows|Mouth|Mouse|Flush|halo_normal/i.test(s.data.name)).map(s=>s.attachment?.name)
    }""",role)
    probe.wait_for_function('!duty.blend')
    rest=probe.evaluate('faceSlots()')
    box=probe.locator('#sk-duty').bounding_box()
    probe.mouse.move(box['x']+box['width']*.52,box['y']+box['height']*.23)
    probe.mouse.down()
    probe.wait_for_selector('#sk-duty[data-animation=Pat_01_M]')
    assert rest==probe.evaluate('faceSlots()'),f'{role} head pat overrides the fixed face'
    probe.mouse.up()
    probe.wait_for_selector('#sk-duty[data-animation=Idle_01]')
    probe.evaluate("settings.expressionMode='natural'")
