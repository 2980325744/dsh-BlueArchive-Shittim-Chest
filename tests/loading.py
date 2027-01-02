import json
from subprocess import check_output
from .shared import base,errors,out

dsh_corners=':root{--dsw-corner-shape:superellipse(1.5)}*,*::before,*::after{corner-shape:var(--dsw-corner-shape)}'


def boot_injections():
    return json.loads(check_output(['node','--input-type=module','-e',"""
        import {apply} from './dist/index.js'
        const rows=[]
        apply({on(event,register){if(event==='webserver/index-inject')register(rows)}})
        console.log(JSON.stringify(rows))
    """],cwd=base))


def check_loading_rings(page):
    rings=page.locator('#sk-start .sk-emblem :is(.sk-aura,.sk-wave,.sk-trace,.sk-arc,.sk-ray)')
    shapes=rings.evaluate_all("""els=>els.map(el=>{
        const style=getComputedStyle(el)
        return [el.className,style.borderRadius,style.cornerShape]
    })""")
    assert page.locator('#sk-start').get_attribute('lang')=='en'
    assert page.locator('#sk-start .sk-load').inner_text()=='Now Loading'
    assert page.locator('#sk-start').get_attribute('aria-label')=='Shittim Chest · Loading plugins'
    assert len(shapes)==5 and all(radius=='50%' and shape in ('round','superellipse(1)',None) for _,radius,shape in shapes),shapes


def check_boot(page):
    rows=boot_injections()
    def inject():
        for row in rows:
            if row['kind']=='script':
                page.add_script_tag(content=row['text'])
            elif row['kind']=='style':
                page.add_style_tag(content=row['text'])
    boot_html="""<style>
        body{margin:0;font:14px 'Microsoft YaHei'}
        [data-dsh-boot]{display:grid;place-items:center;height:100vh;background:#151517}
        [data-dsh-boot]>div{display:flex;flex-direction:column;gap:16px;align-items:center}
        [data-dsh-boot-spinner]{position:relative;width:20px;height:20px;border:2px solid;border-radius:50%;animation:spin .8s linear infinite}
        [data-dsh-boot-spinner]::after{content:"";position:absolute;inset:-2px;border-radius:50%;mask:radial-gradient(farthest-side,transparent calc(100% - 2px),#000 0)}
        @keyframes spin{to{transform:rotate(360deg)}}
        </style><div data-dsh-boot><div><div>HARNESS</div><div data-dsh-boot-spinner style="--dsh-boot-arc:144deg"></div><div>Loading plugins…</div></div></div>"""
    boot=page.locator('[data-dsh-boot]')
    spinner=boot.locator('[data-dsh-boot-spinner]')
    for period in ['day','night']:
        page.set_content(boot_html)
        page.add_style_tag(content=dsh_corners)
        page.evaluate("sky=>localStorage.setItem('shittim-v2',JSON.stringify({sky}))",period)
        inject()
        check_loading_rings(page)
        assert boot.locator(':scope > div > div:first-child').inner_text()=='Shittim Chest'
        assert boot.locator('[data-dsh-boot-spinner]+div').inner_text()=='Loading plugins…'
        assert '144deg' in page.locator('#sk-start .sk-trace').evaluate("e=>getComputedStyle(e).backgroundImage")
        assert boot.locator('> div').get_attribute('data-sk-boot')==period
        page.emulate_media(reduced_motion='reduce')
        assert spinner.evaluate("e=>getComputedStyle(e).animationName")=='none'
        assert page.locator('#sk-start .sk-emblem').is_hidden()
        assert page.locator('#sk-start').evaluate('e=>e.getAnimations({subtree:true}).length')==0
        page.screenshot(path=out/('sk-boot-'+period+'.png'))
        page.emulate_media(reduced_motion='no-preference')
    for scheme,period in [('dark','night'),('light','day')]:
        page.emulate_media(color_scheme=scheme)
        page.set_content(boot_html)
        page.evaluate("localStorage.setItem('shittim-v2',JSON.stringify({sky:'system'}))")
        inject()
        assert boot.locator('> div').get_attribute('data-sk-boot')==period
    page.clock.set_fixed_time('2027-01-02T08:50:00Z')
    for mode,city,period in [('auto','beijing','day'),('auto','newyork','night'),('solar','newyork','night')]:
        page.set_content(boot_html)
        page.evaluate("prefs=>localStorage.setItem('shittim-v2',JSON.stringify(prefs))",dict(sky=mode,solarCity=city))
        inject()
        assert boot.locator('> div').get_attribute('data-sk-boot')==period
    page.clock.set_fixed_time('2027-01-02T12:28:00Z')
    for mode,period in [('auto','night'),('solar','night'),('day','day')]:
        page.set_content(boot_html)
        page.evaluate("prefs=>localStorage.setItem('shittim-v2',JSON.stringify(prefs))",dict(sky=mode,solarCity='custom',solarCoords=[31.23,121.47]))
        inject()
        assert boot.locator('> div').get_attribute('data-sk-boot')==period
    page.set_content(boot_html)
    page.evaluate("""document.querySelector('[data-dsh-boot]>div').innerHTML='<div>HARNESS</div><div><b>Failed to load plugins</b><div>Missing dependency</div></div>'""")
    inject()
    assert 'Missing dependency' in boot.inner_text()
    page.set_content('<html lang="en-US">'+boot_html+'</html>')
    inject()
    assert boot.locator('[data-dsh-boot-spinner]+div').inner_text()=='Loading plugins…'
    assert boot.locator(':scope > div > div:first-child').inner_text()=='Shittim Chest'
    assert page.locator('.sk-load').inner_text()=='Now Loading'
    page.evaluate("document.documentElement.lang='zh-CN'")
    assert page.locator('.sk-load').inner_text()=='Now Loading'
    page.set_content(boot_html)
    page.evaluate("localStorage.setItem('shittim-v2',JSON.stringify({enabled:false}))")
    inject()
    assert 'HARNESS' in boot.inner_text() and 'Loading plugins' in boot.inner_text()
    page.evaluate("localStorage.clear()")


def check_loading_handoff(browser):
    page=browser.new_page(viewport={'width':1280,'height':720},reduced_motion='no-preference')
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((base/'dist').as_uri()+'/')
    rows=boot_injections()
    host='<div data-dsh-boot><div><div>HARNESS</div><div data-dsh-boot-spinner style="--dsh-boot-arc:144deg"></div><div>Loading plugins…</div></div></div>'
    transparent='rgba(0, 0, 0, 0)'
    splash={'night':[transparent,'rgb(73, 54, 120)'],'day':[transparent,'rgb(23, 77, 107)']}
    workspace={'night':['rgb(10, 33, 60)','rgb(225, 246, 255)'],'day':['rgb(228, 244, 255)','rgb(17, 60, 103)']}
    def check_caption(expected):
        colors=page.evaluate("window.captions.at(-1)")
        assert colors==expected,(colors,expected)
    def start(period='night',mode='classic',intro=True):
        page.set_content("""<html data-windows-titlebar><style>
            body{margin:0;background:#123;--dsw-specific-sidebar-fill:#1b1b1b;--dsw-alias-label-primary:#eee}
            </style><div id="host"></div>
            <script>window.__ModuleLoader__={load({factory}){
              factory(()=>({})).apply({slots:{inject(){}},effect(f){window.dispose=f()}})
            }}</script>""")
        page.evaluate("""prefs=>{
            sessionStorage.clear()
            localStorage.setItem('shittim-v2',JSON.stringify(prefs))
            const probe=document.createElement('span')
            probe.style.cssText='position:fixed;visibility:hidden;pointer-events:none;background-color:var(--dsw-specific-sidebar-fill);color:var(--dsw-alias-label-primary)'
            document.body.append(probe)
            window.captions=[]
            const sync=()=>{
                const style=getComputedStyle(probe)
                captions.push([style.backgroundColor,style.color])
            }
            const observer=new MutationObserver(sync)
            observer.observe(document.body,{attributes:true,attributeFilter:['data-ds-dark-theme','style']})
            observer.observe(document.head,{childList:true,subtree:true,characterData:true})
            sync()
        }""",dict(sky=period,loading=mode,intro=intro,voice=False,home='native',workspace='native'))
        for row in rows:
            if row['kind']=='style':
                page.add_style_tag(content=row['text'])
            else:
                page.add_script_tag(content=row['text'])
        page.evaluate("html=>document.querySelector('#host').innerHTML=html",host)
        page.wait_for_selector('#sk-start[data-booting]')
        check_caption(splash[period])
        page.evaluate("""()=>{
            window.before=document.getElementById('sk-start')
            window.orbit=before.querySelector('.sk-ray').getAnimations()[0]
            document.querySelector('[data-dsh-boot-spinner]').style.setProperty('--dsh-boot-arc','216deg')
        }""")
        assert page.evaluate("getComputedStyle(before).getPropertyValue('--sk-progress')==='216deg'")
        assert page.locator('.sk-splash').evaluate('img=>img.decode().then(()=>img.naturalWidth)')==1920
        assert not page.locator('.sk-mark').count()
    for period,mode in [('night','classic'),('day','quick')]:
        start(period,mode)
        check_loading_rings(page)
        page.screenshot(path=out/('sk-pending-'+period+'.png'))
        page.add_script_tag(path=base/'dist/client.js')
        check_caption(splash[period])
        assert page.locator('#sk-start').count()==1
        assert page.evaluate('before.isConnected && before.getAnimations().length===0')
        assert page.evaluate("""async ()=>{
            before.dataset.booting=performance.now()-4200
            document.querySelector('#host').remove()
            await Promise.resolve()
            const screen=document.getElementById('sk-start')
            return screen===before && !screen.hasAttribute('data-booting') &&
                screen.querySelector('.sk-ray').getAnimations()[0]===orbit &&
                screen.getAnimations()[0].effect.getTiming().delay===0 &&
                getComputedStyle(screen).opacity==='1' &&
                getComputedStyle(screen).getPropertyValue('--sk-progress')==='360deg'
        }""")
        page.wait_for_selector('#sk-start',state='detached',timeout=1600)
        check_caption(workspace[period])
        assert [transparent,workspace[period][1]] in page.evaluate('captions')
        page.evaluate('dispose()')
    start()
    page.evaluate("sessionStorage.setItem('shittim-intro-played-v1','1')")
    page.add_script_tag(path=base/'dist/client.js')
    page.evaluate("before.dataset.booting=performance.now();document.querySelector('#host').remove()")
    assert page.evaluate("before.isConnected && before.getAnimations()[0].effect.getTiming().delay===0")
    page.keyboard.press('Escape')
    assert not page.locator('#sk-start').count()
    check_caption(workspace['night'])
    page.keyboard.press('Alt+Shift+s')
    page.wait_for_selector('#sk-start')
    check_caption(splash['night'])
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_selector('#sk-start',state='detached',timeout=1000)
    check_caption(workspace['night'])
    page.emulate_media(reduced_motion='no-preference')
    page.evaluate('dispose()')
    start()
    page.emulate_media(reduced_motion='reduce')
    page.add_script_tag(path=base/'dist/client.js')
    page.evaluate("document.querySelector('#host').remove()")
    assert not page.locator('#sk-start').count()
    check_caption(workspace['night'])
    page.evaluate('dispose()')
    page.emulate_media(reduced_motion='no-preference')
    start()
    page.add_script_tag(path=base/'dist/client.js')
    page.evaluate("document.querySelector('[data-dsh-boot]>div').textContent='Missing dependency'")
    assert not page.locator('#sk-start').count()
    check_caption(workspace['night'])
    assert page.get_by_text('Missing dependency').is_visible()
    page.evaluate('dispose()')
    start(intro=False)
    page.add_script_tag(path=base/'dist/client.js')
    page.evaluate("document.querySelector('[data-dsh-boot]').remove()")
    assert not page.locator('#sk-start').count()
    check_caption(workspace['night'])
    assert not page.evaluate("sessionStorage.getItem('shittim-intro-played-v1')")
    page.evaluate('dispose()')
    start()
    page.add_script_tag(path=base/'dist/client.js')
    page.evaluate('dispose()')
    assert not page.locator('#sk-start').count()
    check_caption(['rgb(27, 27, 27)','rgb(238, 238, 238)'])
    assert page.locator('[data-dsh-boot]>div>div').first.inner_text()=='HARNESS'
    page.close()


def check_login_exit(page):
    mode,duration,total,frames=page.locator('#sk-start').evaluate("""e=>{
        const animations=e.getAnimations({subtree:true})
        for(const animation of animations)animation.pause()
        const {delay,duration}=e.getAnimations()[0].effect.getTiming()
        const label=e.querySelector('.sk-load'),plate=e.querySelector('.sk-plate')
        const emblem=e.querySelector('.sk-emblem'),field=e.querySelector('.sk-field')
        const frames=[0,.21,.48,.76,.96].map(fraction=>{
            for(const animation of animations)animation.currentTime=delay+duration*fraction
            const rect=e.getBoundingClientRect(),style=getComputedStyle(e)
            const ripple=getComputedStyle(emblem,'::after')
            const centerX=rect.x+rect.width/2,centerY=rect.y+rect.height/2
            return {
                scale:rect.width/innerWidth,
                transform:style.transform,
                opacity:Number(style.opacity),
                label:Number(getComputedStyle(label).opacity),
                focus:plate.getBoundingClientRect().width/plate.offsetWidth,
                ripple:ripple.transform==='none'?0:new DOMMatrix(ripple.transform).a,
                glow:Number(ripple.opacity),
                reveal:parseFloat(getComputedStyle(field).getPropertyValue('--sk-reveal')),
                centered:Math.abs(centerX-innerWidth/2)<1&&Math.abs(centerY-innerHeight/2)<1,
                covers:style.clipPath==='none'&&e.contains(document.elementFromPoint(0,0))
                    &&e.contains(document.elementFromPoint(innerWidth-1,innerHeight-1))
            }
        })
        return [e.dataset.loading,duration,delay+duration,frames]
    }""")
    hold,focus,opening,fade,end=frames
    assert all(abs(f['scale']-1)<.01 for f in frames),frames
    assert hold['opacity']==focus['opacity']==1>opening['opacity']>fade['opacity']>end['opacity']>=0,frames
    assert end['opacity']<.02 and hold['label']==1>focus['label']>opening['label']==0,frames
    assert all(f['transform']=='none' for f in frames),frames
    assert all(f['centered'] and f['covers'] for f in frames),frames
    if mode=='classic':
        assert total==3000 and duration>=750
        assert .96<focus['focus']<1<opening['focus']<fade['focus'],frames
        assert focus['glow']>opening['glow']>fade['glow']>=0,frames
        assert focus['ripple']<opening['ripple']<fade['ripple'],frames
        assert focus['reveal']==0<opening['reveal']<fade['reveal']<end['reveal'],frames
    else:
        assert total==1350 and duration<600
        assert all(abs(f['focus']-1)<.01 and not f['ripple'] for f in frames),frames
