import json
from pathlib import Path
from tempfile import gettempdir

base=Path(__file__).resolve().parents[1]
out=Path(gettempdir())
errors=[]
locales={lang:json.loads((base/'src/locale'/f'{lang}.json').read_text(encoding='utf8')) for lang in ('zh','en')}


def interaction_page(browser,language='zh-CN',fixed_time=None):
    page=browser.new_page(locale=language,viewport={'width':1100,'height':750},reduced_motion='no-preference')
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((base/'dist').as_uri()+'/')
    if fixed_time:
        page.clock.set_fixed_time(fixed_time)
    page.set_content("""<style>body{margin:0;font:14px 'Microsoft YaHei'}.a_root{height:100vh;position:relative}
        .a_composerStack{position:absolute;bottom:14px;left:20%;width:60%}.a_card{height:96px}
        .sk-integrated{position:fixed;inset:0 auto 0 0;width:min(460px,100%);padding:12px;overflow:auto;z-index:30;box-sizing:border-box}</style>
        <div class="a_mainPanel"><div class="a_root" data-phase="active"><div class="a_composerStack"><div class="a_card"><textarea></textarea></div></div></div></div>
        <div class="sk-integrated" style="display:none"></div><script>
        const panel=document.querySelector('.sk-integrated')
        const react={useRef:()=>({current:panel}),useLayoutEffect:f=>window.cleanup=f(),createElement(){}}
        window.__ModuleLoader__={load({factory}){window.mount=()=>factory(()=>react).apply({slots:{inject(k,f){f()},register(config,render){render()}},effect(f){const stop=f();window.dispose=()=>{cleanup();stop()}}});mount()}}
        localStorage.setItem('shittim-v2',JSON.stringify({intro:false,sceneVoice:false,voice:false,sky:'day',workspace:'static',workspaceDuty:'arona'}))
        window.option=(name,value)=>{
          const el=panel.querySelector('[name='+name+']')
          el[el.type==='checkbox'?'checked':'value']=value
          el.dispatchEvent(new Event('change',{bubbles:true}))
        }
        window.saved=()=>JSON.parse(localStorage.getItem('shittim-v2'))
        </script>""")
    page.add_script_tag(path=base/'dist/client.js')
    page.wait_for_selector('#sk-duty[data-ready]',timeout=6000)
    return page


def body_point(canvas):
    b=canvas.bounding_box()
    return b['x']+b['width']*.5,b['y']+b['height']*.5


def check_character_drag(page,canvas,key,dx,dy):
    start=canvas.bounding_box()
    x,y=body_point(canvas)
    page.mouse.move(x,y)
    cursor=canvas.evaluate("c=>getComputedStyle(c).cursor")
    page.mouse.down()
    page.wait_for_timeout(130)
    assert not canvas.get_attribute('data-dragging')
    page.wait_for_selector('html[data-sk-dragging] canvas[data-dragging]',timeout=1500)
    assert canvas.evaluate("c=>getComputedStyle(c).cursor")!=cursor
    assert page.locator('textarea').first.evaluate("c=>getComputedStyle(c).cursor===getComputedStyle(document.querySelector('[data-dragging]')).cursor")
    page.mouse.move(x+dx,y+dy,steps=4)
    page.mouse.up()
    page.wait_for_timeout(140)
    end=canvas.bounding_box()
    assert abs(end['x']-start['x']-dx)<3 and abs(end['y']-start['y']-dy)<3,(start,end)
    assert page.locator('[data-sk-dragging],[data-dragging],#sk-subtitle').count()==0
    position=page.evaluate("key=>JSON.parse(localStorage.getItem('shittim-v2'))[key]",key)
    assert all(0<=position[axis]<=1 for axis in ('x','y'))
    x,y=body_point(canvas)
    for px in (x-40,x+40,x-40,x+40,x-40,x+40,x-40):
        page.mouse.move(px,y)
        page.wait_for_timeout(90)
    page.wait_for_selector('[data-reaction=dizzy]',timeout=1200)
    for cancel in ['blur','Escape']:
        page.mouse.move(*body_point(canvas))
        page.mouse.down()
        page.wait_for_selector('html[data-sk-dragging]',timeout=1500)
        page.mouse.move(3,4)
        if cancel=='Escape':
            page.keyboard.press('Escape')
        else:
            page.evaluate("window.dispatchEvent(new Event('blur'))")
        page.mouse.up()
        page.wait_for_timeout(120)
        assert canvas.bounding_box()==end
        assert page.locator('[data-sk-dragging],[data-dragging]').count()==0
        assert page.evaluate("key=>JSON.parse(localStorage.getItem('shittim-v2'))[key]",key)==position
    return end
