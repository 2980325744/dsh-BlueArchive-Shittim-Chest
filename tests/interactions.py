from .shared import base,body_point,check_character_drag,interaction_page,out


def check_drag_and_size(browser):
    page=interaction_page(browser)
    duty=page.locator('#sk-duty')
    page.evaluate("option('voice',true)")
    b=check_character_drag(page,duty,'dutyPosition',-285,-208)
    page.evaluate("dispose();mount()")
    page.wait_for_selector('#sk-duty[data-ready]',timeout=6000)
    assert duty.bounding_box()==b
    page.evaluate("option('workspaceDutySize',150)")
    large=duty.bounding_box()
    assert abs(large['height']/b['height']-1.5)<.02,(b,large)
    assert page.evaluate('saved().workspaceDutySize')==150
    page.evaluate("option('workspaceDutySize',65);option('cursorEnabled',false)")
    assert abs(duty.bounding_box()['height']/b['height']-.65)<.02
    page.mouse.move(*body_point(duty))
    page.mouse.down()
    page.wait_for_selector('html[data-sk-dragging]',timeout=1500)
    assert duty.evaluate("el=>getComputedStyle(el).cursor")=='grabbing'
    page.mouse.move(0,0)
    page.mouse.up()
    page.wait_for_timeout(100)
    assert duty.bounding_box()['x']>=0 and duty.bounding_box()['y']>=0
    page.evaluate("option('workspaceDutySize',200)")
    page.set_viewport_size({'width':412,'height':610})
    page.wait_for_timeout(150)
    page.mouse.move(*body_point(duty))
    page.mouse.down()
    page.wait_for_selector('html[data-sk-dragging]',timeout=1500)
    page.mouse.move(240,604)
    page.mouse.up()
    page.wait_for_timeout(100)
    assert duty.evaluate("""d=>{
        const r=d.getBoundingClientRect(),c=document.querySelector('.a_card').getBoundingClientRect()
        return r.x>=0&&r.y>=0&&r.right<=innerWidth&&r.bottom<=c.top
    }""")
    page.evaluate("document.querySelector('[data-sk-reset-position]').click()")
    assert page.evaluate('!saved().dutyPosition')
    page.set_viewport_size({'width':730,'height':750})
    page.wait_for_timeout(150)
    heights=[]
    for size in [50,75,95,100,105,125,150,200]:
        page.evaluate("s=>option('workspaceDutySize',s)",size)
        heights.append(duty.bounding_box()['height'])
    assert sorted(heights)==heights and heights[-1]>heights[0]*3,heights
    page.mouse.move(*body_point(duty))
    page.mouse.down()
    page.wait_for_selector('html[data-sk-dragging]',timeout=1500)
    page.evaluate("option('enabled',false)")
    page.mouse.up()
    assert page.locator('[data-sk-dragging],#sk-duty').count()==0
    page.evaluate('dispose()')
    page.close()


def check_expression_rules(browser):
    page=browser.new_page(reduced_motion='no-preference')
    page.set_content('<canvas data-ready="true"></canvas><dialog></dialog>')
    page.add_script_tag(path=base/'src/runtime/expressions.js')
    page.evaluate("""()=>{
      window.now=1000
      performance.now=()=>now
      window.settings={expressionMode:'natural',expressionAuto:true}
      window.reduced=matchMedia('(prefers-reduced-motion: reduce)')
      window.canvas=document.querySelector('canvas')
      window.view={canvas,role:'arona',controls:new AbortController(),state:{setAnimation(){return {}}}}
      window.behavior=characterReactions(view,settings,reduced,(_,e)=>e.clientX<50)
      window.tick=ms=>{now+=ms;behavior.update();return canvas.dataset.reaction||'rest'}
      window.move=(x,y,ms=0,buttons=0)=>{
        now+=ms
        canvas.dispatchEvent(new PointerEvent('pointermove',{clientX:x,clientY:y,pointerType:'mouse',bubbles:true,buttons}))
        return tick(0)
      }
      window.shake=(step,buttons=0)=>[100,240,100,240,100,240,100].map(y=>move(80,y,step,buttons))
      window.key=type=>document.dispatchEvent(new Event(type))
    }""")
    def run(js):
        return page.evaluate(js)
    assert run('[tick(89999),tick(1)]')==['rest','idle']
    assert run("key('input');tick(0)")=='rest'
    assert run("[move(30,60),tick(500)]")==['rest','rest']
    assert run("key('compositionstart');tick(100000)")=='rest'
    assert 'dizzy' not in run('shake(80)')
    assert run("key('compositionend');tick(5001)")=='rest'
    assert run("document.querySelector('dialog').showModal();tick(90000)")=='rest'
    assert run("document.querySelector('dialog').close();tick(100)")=='rest'
    assert run("[move(20,0),tick(449),tick(1),tick(1001)]")==['rest','rest','hover','rest']
    assert run("[move(70,0),move(20,0),tick(1200)]")==['rest']*3
    assert 'dizzy' not in run("shake(440)")
    assert 'dizzy' not in run("shake(65,1)")
    assert run("behavior.startDrag();shake(65,1).at(-1)")=='dizzy'
    assert run("behavior.endDrag();tick(1801)")=='rest'
    assert run("behavior.speech('playing','31');tick(100000)")=='voice'
    assert run("behavior.startPat();tick(0)")=='pat'
    assert run("behavior.endPat();tick(0)")=='voice'
    assert run('[behavior.tap(true),behavior.tap(true),behavior.tap(true),tick(0)]')==[True,True,False,'repeat']
    assert run("tick(1001)")=='voice'
    assert run("[behavior.tap(true),tick(10)]")==[False,'tap']
    assert run("behavior.speech('playing','31');tick(20)")=='tap'
    assert run("tick(1001)")=='voice'
    assert run("behavior.speech('end','31');[tick(599),tick(2)]")==['voice','rest']
    assert run("settings.expressionMode='fixed';behavior.tap(false,false)")==False
    run("settings.expressionMode='natural'")
    assert run("settings.expressionAuto=false;tick(180001)")=='rest'
    assert run("move(22,0);tick(1000)")=='rest'
    assert run("shake(80).at(-1)")=='dizzy'
    assert run("key('visibilitychange');tick(0)")=='rest'
    assert run("tick(8100);move(370,100);move(80,100,80);shake(80).at(-1)")=='dizzy'
    assert run("key('visibilitychange');tick(0)")=='rest'
    assert run("view.controls.abort();tick(10000);shake(80).at(-1)")=='rest'
    page.close()


def check_expression_interactions(browser):
    page=interaction_page(browser)
    duty=page.locator('#sk-duty')
    def shake():
        for x in (200,410,200,410,200,410,200):
            page.mouse.move(x,270)
    for role,dizzy in [('arona','29'),('plana','13')]:
        page.evaluate("role=>option('workspaceDuty',role)",role)
        page.wait_for_selector(f'#sk-duty[data-role={role}][data-ready]',timeout=6000)
        assert duty.get_attribute('data-expression')=='01'
        page.mouse.move(110,270)
        page.mouse.move(460,270,steps=6)
        for i in range(8):
            page.mouse.move(460+8*(i%2),270)
        page.wait_for_timeout(100)
        assert duty.get_attribute('data-expression')=='01'
        shake()
        page.wait_for_selector(f'#sk-duty[data-expression="{dizzy}"][data-reaction=dizzy]',timeout=1000)
        page.screenshot(path=out/f'sk-dizzy-{role}.png')
        page.wait_for_selector('#sk-duty[data-expression="01"]',timeout=3000)
        shake()
        page.wait_for_timeout(120)
        assert duty.get_attribute('data-expression')=='01'
        x,y=body_point(duty)
        page.mouse.move(x,y)
        page.wait_for_selector('#sk-duty[data-reaction=hover]',timeout=1400)
        for i in range(3):
            page.mouse.click(x,y)
        page.wait_for_selector('#sk-duty[data-reaction=repeat]',timeout=900)
        assert duty.get_attribute('data-expression')!=dizzy
        b=duty.bounding_box()
        page.mouse.move(x,b['y']+b['height']*.23)
        page.mouse.down()
        page.wait_for_selector('#sk-duty[data-reaction=pat][data-animation=Pat_01_M]',timeout=1200)
        page.wait_for_timeout(1570)
        assert duty.get_attribute('data-expression') in (['11','16','19'] if role=='arona' else ['15','17','18'])
        page.mouse.up()
        page.wait_for_selector('#sk-duty[data-animation=Idle_01][data-expression="01"]',timeout=2600)
        assert duty.bounding_box()==b and not page.locator('#sk-subtitle').count()
    page.evaluate("option('workspaceDuty','arona');option('expressionMode','off')")
    page.wait_for_selector('#sk-duty[data-role=arona][data-ready]')
    shake()
    assert not duty.get_attribute('data-expression')
    page.evaluate("option('expressionMode','natural')")
    page.emulate_media(reduced_motion='reduce')
    shake()
    assert duty.get_attribute('data-expression')!='29'
    page.emulate_media(reduced_motion='no-preference')
    page.locator('textarea').fill('正在输入')
    shake()
    page.wait_for_timeout(150)
    assert duty.get_attribute('data-expression')=='01'
    page.evaluate('dispose()')
    page.close()


def check_expression_gallery(browser):
    page=interaction_page(browser)
    page.evaluate("panel.style.display='block'")
    trigger=page.locator('[data-sk-open-expressions]')
    assert trigger.count()==1
    before=page.evaluate('saved()')
    trigger.click()
    dialog=page.locator('#sk-expressions')
    tiles=dialog.locator('[data-expression-id]')
    preview=dialog.locator('canvas')
    def loaded(role,count):
        page.wait_for_function("""([role,count])=>{
          const dialog=document.querySelector('#sk-expressions')
          return dialog?.querySelector('canvas[data-role='+role+'][data-ready]')&&
            [...dialog.querySelectorAll('[data-expression-id] img')].filter(i=>i.complete&&i.naturalWidth>0).length===count
        }""",arg=[role,count],timeout=15000)
        assert preview.count()==1 and tiles.count()==count
        assert tiles.evaluate_all("""items=>items.every(item=>{
          const box=item.getBoundingClientRect(),text=item.querySelector('span').getBoundingClientRect()
          return text.bottom<=box.bottom&&text.left>=box.left&&text.right<=box.right
        })"""), 'Expression thumbnails or names are clipped'
    loaded('arona',33)
    assert dialog.locator('[data-expression-id="00"]').count()==0
    dialog.locator('input[type=search]').fill('00')
    assert tiles.count()==1 and tiles.first.get_attribute('data-expression-id')=='01'
    dialog.locator('input[type=search]').fill('眩晕')
    dialog.locator('[data-expression-id="29"]').click()
    page.wait_for_selector('#sk-expressions canvas[data-expression="29"]')
    assert page.evaluate('saved()')==before
    assert page.locator('#sk-duty').get_attribute('data-expression')=='01'
    page.keyboard.press('Escape')
    assert not dialog.count() and trigger.evaluate('b=>b===document.activeElement')
    trigger.click()
    loaded('arona',33)
    dialog.locator('[data-expression-id="03"]').click()
    page.screenshot(path=out/'sk-expressions-day.png')
    dialog.get_by_role('button',name='设为固定表情').click()
    page.wait_for_selector('#sk-duty[data-expression="03"][data-reaction=fixed]')
    assert page.evaluate("saved().expressionMode==='fixed'&&saved().fixedArona==='03'")
    page.evaluate("option('sky','night')")
    trigger.click()
    dialog.locator('[data-expression-role=plana]').click()
    loaded('plana',22)
    dialog.locator('[data-expression-id="13"]').click()
    page.wait_for_selector('#sk-expressions canvas[data-expression="13"]')
    page.screenshot(path=out/'sk-expressions-night.png')
    dialog.get_by_role('button',name='设为固定表情').click()
    assert page.evaluate("saved().fixedPlana==='13'&&saved().fixedArona==='03'")
    page.evaluate("option('workspaceDuty','plana');dispose();mount()")
    page.wait_for_selector('#sk-duty[data-role=plana][data-expression="13"][data-ready]')
    page.emulate_media(reduced_motion='reduce')
    page.set_viewport_size({'width':390,'height':640})
    trigger.click()
    loaded('plana',22)
    assert dialog.evaluate('d=>d.scrollWidth<=d.clientWidth&&d.getBoundingClientRect().bottom<=innerHeight')
    page.screenshot(path=out/'sk-expressions-narrow.png')
    dialog.locator('[data-expression-id="16"]').click()
    page.evaluate("option('voice',true)")
    dialog.get_by_role('button',name='设为固定表情').click()
    page.wait_for_selector('#sk-duty[data-expression="16"][data-reaction=fixed]',timeout=1800)
    trigger.click()
    page.evaluate("option('enabled',false)")
    assert not dialog.count()
    page.evaluate('dispose()')
    assert not page.locator('[id^=sk-]').count()
    page.close()
