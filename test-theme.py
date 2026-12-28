from pathlib import Path
from tempfile import gettempdir
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parent
out=Path(gettempdir())
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader'])
    page=browser.new_page(viewport={'width':1152,'height':648},reduced_motion='no-preference')
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((base/'dist').as_uri()+'/')
    page.set_content("""<style>body{margin:0}.a_root{height:100vh}</style><div data-dsh-boot><div><div>HARNESS</div><div data-dsh-boot-spinner></div><div>Loading plugins…</div></div></div><div class="a_mainPanel"><div class="a_root" data-phase="hero"><div class="a_composerHero"></div></div></div><script>
    const panel=document.createElement('div')
    panel.className='sk-integrated'
    panel.style.display='none'
    document.body.append(panel)
    const react={useRef:()=>({current:panel}),useLayoutEffect:f=>window.cleanup=f(),createElement(){}}
    window.__ModuleLoader__={load({factory}){window.mount=()=>factory(()=>react).apply({slots:{inject(k,f){f()},register(config,render){render()}},effect(f){const stop=f();window.dispose=()=>{cleanup();stop()}}});mount()}}
    </script>""")
    page.clock.set_fixed_time('2026-12-28T21:05:00')
    page.add_script_tag(path=base/'dist/client.js')
    assert page.locator('[data-dsh-boot] [data-dsh-boot-spinner]').count()==1
    assert page.locator('[data-dsh-boot]>:first-child>:first-child').inner_text()=='什亭之匣'
    assert page.locator('[data-dsh-boot]>:first-child>:last-child').inner_text()=='正在加载插件…'
    assert page.locator('[data-dsh-boot]').get_attribute('data-sk-boot')=='true'
    def snap(name):
        page.screenshot(path=out/('sk-'+name+'.png'))
    def set_option(name,value):
        page.evaluate("""([name,value])=>{const el=document.querySelector('.sk-integrated [name='+name+']');el[el.type==='checkbox'?'checked':'value']=value;el.dispatchEvent(new Event('change',{bubbles:true}))}""",[name,value])
    def ready():
        page.wait_for_selector('#sk-scene[data-ready]',timeout=7000)
    page.wait_for_selector('#sk-plana')
    page.wait_for_selector('#sk-start')
    page.wait_for_timeout(1250)
    snap('intro')
    page.keyboard.press('Escape')
    assert page.locator('#sk-start').count()==0
    ready()
    assert page.locator('#sk-clock b').inner_text()=='21:05'
    assert page.locator('html').get_attribute('data-sky')=='night'
    assert page.locator('.sk-integrated [name=voice]').count()==1
    assert page.locator('.sk-integrated [name=subtitles]').count()==1
    set_option('subtitles',True)
    snap('night')
    page.mouse.click(153,183)
    assert page.locator('#sk-scene').get_attribute('data-action')=='Idle_00_Touch_M'
    assert 'sk-foreground' in page.locator('#sk-scene').get_attribute('class')
    assert page.locator('#sk-subtitle').inner_text()=='阿罗娜'
    page.mouse.click(1000,500)
    assert page.locator('#sk-plana').get_attribute('data-action')=='Pat_01_M'
    assert page.locator('#sk-subtitle').inner_text()=='普拉纳'
    set_option('voice',False)
    set_option('subtitles',False)
    page.keyboard.press('Alt+Shift+d')
    ready()
    snap('day')
    page.mouse.click(180,314)
    assert page.locator('#sk-scene').get_attribute('data-action')=='Idle_00_Touch_M'
    page.wait_for_timeout(380)
    snap('touch')
    assert page.locator('#sk-panel,#sk-gear').count()==0
    set_option('clock',False)
    assert page.locator('#sk-clock b').is_hidden() and page.locator('#sk-clock span').is_visible()
    set_option('date',False)
    assert page.locator('#sk-clock').count()==0
    set_option('clock',True)
    assert page.locator('#sk-clock span').is_hidden()
    set_option('date',True)
    set_option('sidebar',False)
    assert page.locator('html').get_attribute('data-sk-sidebar')=='hide'
    page.keyboard.press('Alt+Shift+b')
    assert page.locator('html').get_attribute('data-sk-sidebar')=='show'
    set_option('home','static')
    assert page.locator('#sk-scene,#sk-water').count()==0
    assert page.locator('#sk-still').count()==1
    set_option('home','dynamic')
    set_option('dayStyle','peach')
    set_option('nightStyle','violet')
    assert page.locator('html').get_attribute('data-sk-palette')=='peach'
    for sky in ['day','night']:
        set_option('sky',sky)
        for pose in ['01','02','03','11','extra','00']:
            set_option(sky+'Pose',pose)
            page.wait_for_selector('#sk-scene[data-ready]',timeout=6000)
    set_option('sky','auto')
    for hour,sky in [(5,'night'),(6,'day'),(19,'day'),(21,'night')]:
        page.clock.set_fixed_time(f'2026-12-28T{hour:02d}:30:00')
        page.wait_for_function("s=>document.documentElement.dataset.sky===s",arg=sky)
        ready()
        if hour==19:
            page.wait_for_timeout(900)
            snap('dusk')
    page.evaluate("document.querySelector('.a_root').dataset.phase='active'")
    page.wait_for_selector('#sk-scene',state='detached')
    assert page.locator('#sk-water,#sk-clock').count()==0
    assert page.locator('#sk-still').count()==1
    set_option('workspace','dynamic')
    ready()
    assert page.locator('#sk-clock').count()==0
    set_option('workspace','native')
    assert page.locator('#sk-still,#sk-water,#sk-scene').count()==0
    page.evaluate("document.querySelector('.a_root').dataset.phase='hero'")
    ready()
    page.evaluate("dispose();mount()")
    page.wait_for_selector('#sk-start')
    page.wait_for_selector('#sk-start',state='detached',timeout=5000)
    page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_selector('#sk-start')
    page.mouse.click(350,250)
    assert page.locator('#sk-start').count()==0
    set_option('enabled',False)
    assert page.locator('#sk-water,#sk-clock,#sk-scene').count()==0
    page.evaluate('dispose();mount()')
    assert page.locator('#sk-start,#sk-scene').count()==0
    page.evaluate("dispose();localStorage.clear()")
    page.emulate_media(reduced_motion='reduce')
    page.evaluate('mount()')
    assert page.locator('#sk-start,#sk-scene,#sk-water').count()==0
    page.evaluate('dispose()')
    assert page.locator('[id^=sk-]').count()==0
    assert not errors,errors
    print('PASS')
    browser.close()
