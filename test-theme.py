import base64
import json
import os
import re
from pathlib import Path
from subprocess import check_output
from tempfile import gettempdir
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parent
out=Path(gettempdir())
errors=[]

def check_discovery_metadata():
    package=base/'dist'
    manifest=json.loads((package/'package.json').read_text(encoding='utf8'))
    published=json.loads((base/'package.json').read_text(encoding='utf8'))
    lock=json.loads((base/'package-lock.json').read_text(encoding='utf8'))
    assert manifest['version']==published['version']==lock['version']==lock['packages']['']['version']
    expected_keywords={'dsh-plugin','deepseek-harness','碧蓝档案','Blue Archive','BlueArchive','什亭之匣','Shittim Chest','阿罗娜','Arona','普拉纳','Plana','主题','动态壁纸','昼夜切换','theme'}
    assert expected_keywords.issubset(set(manifest.get('keywords',[]))), 'Plugin search keywords are incomplete'
    assert manifest['name']=='dsh-shittim-local'
    assert all(word in manifest['description'] for word in ('碧蓝档案','DeepSeek Harness','阿罗娜','普拉纳'))
    for lang,title,names in (
        ('zh','碧蓝档案·什亭之匣',('阿罗娜','普拉纳')),
        ('en','Blue Archive - Shittim Chest',('Arona','Plana'))
    ):
        meta=json.loads((package/'locale'/f'{lang}.json').read_text(encoding='utf8'))['meta']
        assert meta['title']==title
        assert all(name in meta['description'] for name in names)
    readme=(base/'readme.md').read_text(encoding='utf8')
    assert readme.splitlines()[0]==f"# 碧蓝档案·什亭之匣 {manifest['version']}"
    assert all(word in readme for word in ('Blue Archive','Shittim Chest','Arona','Plana'))
    index=json.loads((base/'index.json').read_text(encoding='utf8'))
    assert index['format']==1
    entry,=index['plugins']
    assert entry['name']==manifest['name']
    repo=manifest['repository']['url'].removesuffix('.git')
    assert entry['repository']['url']==repo
    assert repo.replace('github.com','raw.githubusercontent.com')+'/main/index.json' in readme
    versions=entry['versions']
    assert len({v['version'] for v in versions})==len(versions)>0
    for version in versions:
        source=version['source']
        assert source['type']=='git' and source['url']==repo
        assert re.fullmatch(r'[0-9a-f]{40}',source['commit'])


def check_overviews():
    package=base/'dist'
    previews=json.loads((base/'screenshots.json').read_text(encoding='utf8'))
    image_pattern=r'!\[[^\]]+\]\(([^)]+)\)'
    assert previews==re.findall(image_pattern,(base/'readme.md').read_text(encoding='utf8'))
    assert len(previews)==len(set(previews))==8
    for path in previews:
        assert re.fullmatch(r'src/preview/[a-z-]+\.png',path)
        image=(package/path).read_bytes()
        assert image==(base/path).read_bytes() and 0<len(image)<=5*1024*1024
    cursor_license=(package/'CURSORS-LICENSE.txt').read_text(encoding='utf8')
    assert 'Copyright (c) 2023 Maki' in cursor_license
    assert 'https://github.com/makipom/BlueArchive-Cursors/tree/b6ec4a1' in (base/'readme.md').read_text(encoding='utf8')
    client=(package/'client.js').read_text(encoding='utf8')
    assert r'data-sk-cursor-style=\"regular\"' in client and r'data-sk-cursor-style=\"millennium\"' in client
    assert all(rf'data-sk-cursor-size=\"{value}\"' in client for value in ('small','normal','large','extra'))
    manifest=json.loads((package/'package.json').read_text(encoding='utf8'))
    repo='https://github.com/2980325744/dsh-BlueArchive-Shittim-Chest'
    assert manifest['repository']['url'].removeprefix('git+').removesuffix('.git')==repo
    for lang in ('zh','en'):
        meta=json.loads((package/'locale'/f'{lang}.json').read_text(encoding='utf8'))['meta']
        detail=(package/meta['detail']).resolve()
        assert detail.is_relative_to(package) and detail.suffix=='.md'
        markdown=detail.read_text(encoding='utf8')
        assert meta['title'] in markdown and f']({repo})' in markdown
        assert f']({manifest["bugs"]["url"]})' in markdown
        assert ('韩国 NEXON 旗下游戏《碧蓝档案》' if lang=='zh' else 'South Korean company NEXON') in markdown
        assert 'https://github.com/makipom/BlueArchive-Cursors/tree/b6ec4a1' in markdown
        assert f']({repo}/blob/main/LICENSE)' in markdown and manifest['license'] in markdown
        assert ('版权归 NEXON 及相关权利人所有' if lang=='zh' else 'Copyright belongs to NEXON and the relevant rights holders') in markdown
        assert ('联系删除' if lang=='zh' else 'Request removal') in markdown
        assert ('## 界面预览' if lang=='zh' else '## Interface preview') in markdown
        assert sorted(re.findall(image_pattern,markdown))==sorted(previews)
        assert markdown==(base/meta['detail']).read_text(encoding='utf8')
        for path in previews:
            assert f']({path})]({repo}/blob/main/{path})' in markdown
        prose=re.sub(r'\[!\[[^\]]+\]\([^)]+\)\]\([^)]+\)','',markdown)
        assert all(term not in prose for term in ('src/', 'webserver/index-inject', 'meta.detail'))

def check_boot(page):
    rows=json.loads(check_output(['node','--input-type=module','-e',"""
        import {apply} from './dist/index.js'
        const rows=[]
        apply({on(event,register){if(event==='webserver/index-inject')register(rows)}})
        console.log(JSON.stringify(rows))
    """],cwd=base))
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
        page.evaluate("sky=>localStorage.setItem('shittim-v2',JSON.stringify({sky}))",period)
        inject()
        assert boot.locator(':scope > div > div:first-child').inner_text()=='什亭之匣'
        assert boot.locator('[data-dsh-boot-spinner]+div').inner_text()=='正在加载插件…'
        assert '144deg' in spinner.evaluate("e=>getComputedStyle(e,'::after').backgroundImage")
        assert boot.locator('> div').get_attribute('data-sk-boot')==period
        page.emulate_media(reduced_motion='reduce')
        assert spinner.evaluate("e=>getComputedStyle(e).animationName")=='none'
        page.screenshot(path=out/('sk-boot-'+period+'.png'))
        page.emulate_media(reduced_motion='no-preference')
    page.set_content(boot_html)
    page.evaluate("""document.querySelector('[data-dsh-boot]>div').innerHTML='<div>HARNESS</div><div><b>Failed to load plugins</b><div>Missing dependency</div></div>'""")
    inject()
    assert 'Missing dependency' in boot.inner_text()
    page.set_content(boot_html)
    page.evaluate("localStorage.setItem('shittim-v2',JSON.stringify({enabled:false}))")
    inject()
    assert 'HARNESS' in boot.inner_text() and 'Loading plugins' in boot.inner_text()
    page.evaluate("localStorage.clear()")

def check_login_exit(page):
    frames=page.locator('#sk-start').evaluate("""e=>{
        const animations=e.getAnimations({subtree:true})
        for(const animation of animations)animation.pause()
        const label=e.querySelector('.sk-load')
        return [2350,2580,2770,2940].map(ms=>{
            for(const animation of animations)animation.currentTime=ms
            const rect=e.getBoundingClientRect(),style=getComputedStyle(e)
            const centerX=rect.x+rect.width/2,centerY=rect.y+rect.height/2
            return {
                scale:rect.width/innerWidth,
                opacity:Number(style.opacity),
                label:Number(getComputedStyle(label).opacity),
                centered:Math.abs(centerX-innerWidth/2)<1&&Math.abs(centerY-innerHeight/2)<1,
                covers:style.clipPath==='none'&&e.contains(document.elementFromPoint(0,0))
                    &&e.contains(document.elementFromPoint(innerWidth-1,innerHeight-1))
            }
        })
    }""")
    hold,back,forward,end=frames
    assert .88<back['scale']<hold['scale']==1<forward['scale']<end['scale'],frames
    assert hold['opacity']==back['opacity']==1>forward['opacity']>end['opacity']>=0,frames
    assert hold['label']==1 and forward['label']==0,frames
    assert all(f['centered'] and f['covers'] for f in frames),frames

def check_plugin_controls(page):
    css=page.locator('style').evaluate_all("es=>es.find(e=>e.textContent.includes('#sk-start{')).textContent")
    probe=page.context.browser.new_page()
    probe.set_content('''<style>
        body{--dsw-alias-button-primary-fill:#006ca4;--dsw-alias-button-primary-hover:#43454a;--dsw-alias-label-primary-foreground:#fff;--dsw-menu-surface-fill:#fcfdfe;--dsw-alias-menu-icon:#353638}
        .mock_primary{background:var(--dsw-alias-button-primary-fill);color:var(--dsw-alias-label-primary-foreground)}
        .mock_primary:hover:not(:disabled){background:var(--dsw-alias-button-primary-hover)}
        .mock_material{background:var(--dsw-menu-surface-fill)}
        .mock_menuIcon{color:var(--dsw-alias-menu-icon)}
        </style><section data-plugin-panel class="mock_mainPanel"><div data-plugin-toolbar class="mock_toolbar mock_layout">
        <span class="mock_addGroup" role="group"><button class="mock_primary"><span class="mock_toolbarLabel">添加插件</span></button><button class="mock_primary" aria-haspopup="menu" aria-expanded="false">⌄</button></span>
        <button class="mock_primary" id="unrelated-action">其他操作</button></div></section>
        <div role="menu" class="mock_addMenu"><div class="mock_material"><button role="menuitem"><span class="mock_menuIcon">＋</span>安装第三方插件</button></div></div>''')
    probe.add_style_tag(content=css)
    buttons=probe.locator('[role=group] button')
    def color(element,property):
        return element.evaluate('''(e,p)=>{const c=document.createElement('canvas');c.width=c.height=1;const x=c.getContext('2d');x.fillStyle=getComputedStyle(e)[p];x.fillRect(0,0,1,1);return [...x.getImageData(0,0,1,1).data]}''',property)
    def contrast(first,second):
        def luminance(rgb):
            linear=[v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4 for v in rgb[:3]]
            return sum(a*b for a,b in zip(linear,(.2126,.7152,.0722)))
        a,b=sorted((luminance(first),luminance(second)))
        return (b+.05)/(a+.05)
    def check_label(palette,state):
        label=buttons.first.locator('.mock_toolbarLabel')
        assert color(label,'backgroundColor')[3]==0,(palette,state,'label background')
        assert color(label,'color')==color(buttons.first,'color'),(palette,state,'label color')
    for period,palettes in [('day',['ocean','mint','peach']),('night',['deep','violet','tide'])]:
        for palette in palettes:
            probe.locator('html').evaluate('(e,p)=>{e.dataset.sky=p[0];e.dataset.skPalette=p[1]}',[period,palette])
            assert color(probe.locator('[data-plugin-toolbar]'),'backgroundColor')==color(probe.locator('section'),'backgroundColor'),palette
            for button in buttons.all():
                probe.mouse.move(1000,500)
                assert contrast(color(button,'color'),color(button,'backgroundColor'))>=4.5,(palette,'normal')
                check_label(palette,'normal')
                button.hover()
                assert color(button,'backgroundColor')[:3]!=[67,69,74],(palette,'hover')
                assert contrast(color(button,'color'),color(button,'backgroundColor'))>=4.5,(palette,'hover')
                check_label(palette,'hover')
                probe.mouse.down()
                assert contrast(color(button,'color'),color(button,'backgroundColor'))>=4.5,(palette,'pressed')
                check_label(palette,'pressed')
                probe.mouse.up()
            assert probe.locator('#unrelated-action').evaluate("e=>getComputedStyle(e).getPropertyValue('--dsw-alias-button-primary-hover')")=='#43454a'
            menu=probe.locator('[role=menu]')
            assert menu.evaluate("e=>getComputedStyle(e).getPropertyValue('--dsw-menu-surface-fill').trim()===getComputedStyle(e).getPropertyValue('--paper').trim()"),palette
            assert menu.locator('.mock_menuIcon').evaluate("e=>getComputedStyle(e).getPropertyValue('--dsw-alias-menu-icon').trim()===getComputedStyle(e).getPropertyValue('--ink').trim()"),palette
    probe.locator('html').evaluate('e=>{delete e.dataset.sky;delete e.dataset.skPalette}')
    buttons.first.hover()
    assert color(buttons.first,'backgroundColor')[:3]==[67,69,74]
    assert color(buttons.first,'color')[:3]==[255,255,255]
    probe.close()

check_discovery_metadata()
check_overviews()
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader'])
    page=browser.new_page(viewport={'width':1152,'height':648},reduced_motion='no-preference')
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((base/'dist').as_uri()+'/')
    check_boot(page)
    page.set_content("""<style>body{margin:0}.a_root{height:100vh;width:1200px;display:flex}</style><div data-dsh-boot><div><div>HARNESS</div><div data-dsh-boot-spinner></div><div>Loading plugins…</div></div></div><div class="a_mainPanel"><div class="a_root" data-phase="hero"><div class="a_composerHero"></div></div></div><script>
    const panel=document.createElement('div')
    panel.className='sk-integrated'
    panel.style.display='none'
    document.body.append(panel)
    const react={useRef:()=>({current:panel}),useLayoutEffect:f=>window.cleanup=f(),createElement(){}}
    window.__ModuleLoader__={load({factory}){window.mount=()=>factory(()=>react).apply({slots:{inject(k,f){f()},register(config,render){render()}},effect(f){const stop=f();window.dispose=()=>{cleanup();stop()}}});mount()}}
    </script>""")
    page.clock.set_fixed_time('2026-12-28T21:05:00')
    page.evaluate("""localStorage.setItem('shittim-v2',JSON.stringify({nightPose:'01',dayPose:'00'}))
        window.originalRandom=Math.random
        Math.random=()=>.999""")
    page.add_script_tag(path=base/'dist/client.js')
    page.wait_for_selector('#sk-start',timeout=5000)
    assert page.evaluate("sessionStorage.getItem('shittim-intro-played-v1')")=='1'
    page.keyboard.press('Escape')
    assert page.locator('#sk-start').count()==0
    page.evaluate("Math.random=window.originalRandom")
    page.locator('.sk-integrated').evaluate("e=>e.style.display='block'")
    assert page.locator('.sk-integrated').evaluate("e=>getComputedStyle(e).color")=='rgb(225, 246, 255)'
    assert page.locator('.sk-integrated').evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(10, 33, 60)'
    page.evaluate("""()=>{
      const style=document.createElement('style')
      style.id='mock-settings-style'
      style.textContent='body{--dsw-alias-label-primary:rgb(17,17,17);--dsw-alias-bg-layer-2:rgb(255,255,255)}.mock_settingsDialog{color:rgb(17,17,17);background:rgb(255,255,255)}'
      document.head.append(style)
      const dialog=document.createElement('div')
      dialog.setAttribute('role','dialog')
      dialog.dataset.shortcutModal='settings'
      dialog.className='mock_settingsDialog'
      dialog.textContent='原生设置'
      document.body.append(dialog)
    }""")
    assert page.locator('.mock_settingsDialog').evaluate("e=>getComputedStyle(e).color")=='rgb(17, 17, 17)'
    assert page.locator('.mock_settingsDialog').evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(255, 255, 255)'
    page.locator('.mock_settingsDialog').evaluate('e=>e.remove()')
    page.locator('#mock-settings-style').evaluate('e=>e.remove()')
    page.add_style_tag(content='body{--dsw-alias-label-primary:#0f1115;--dsw-alias-label-secondary:#61666b;--dsw-alias-bg-base:#fff;color:var(--dsw-alias-label-primary)}body[data-ds-dark-theme]{--dsw-alias-label-primary:#eee;--dsw-alias-label-secondary:#aaa;--dsw-alias-bg-base:#111}')
    page.locator('html').evaluate("e=>e.style.colorScheme='light'")
    assert page.locator('.sk-integrated').evaluate('e=>getComputedStyle(e).color')=='rgb(225, 246, 255)'
    assert page.locator('[data-dsh-boot] [data-dsh-boot-spinner]').count()==1
    assert page.locator('[data-dsh-boot]>:first-child>:first-child').inner_text()=='什亭之匣'
    assert page.locator('[data-dsh-boot]>:first-child>:last-child').inner_text()=='正在加载插件…'
    assert page.locator('[data-dsh-boot]>div').get_attribute('data-sk-boot')=='night'
    page.locator('[data-dsh-boot]').evaluate('e=>e.remove()')
    def snap(name):
        page.screenshot(path=out/('sk-'+name+'.png'))
    def set_option(name,value):
        page.evaluate("""([name,value])=>{const el=document.querySelector('.sk-integrated [name='+name+']');el[el.type==='checkbox'?'checked':'value']=value;el.dispatchEvent(new Event('change',{bubbles:true}))}""",[name,value])
    def ready():
        page.wait_for_selector('#sk-scene[data-ready]',timeout=7000)
    def check_pose(period,pose,tracks):
        ready()
        still=base/'src/assets/stills'/f'{period}-{pose}.webp'
        assert page.locator('#sk-still').evaluate('e=>e.src.split(",")[1]')==base64.b64encode(still.read_bytes()).decode(),(period,pose)
        assert page.locator('#sk-scene').get_attribute('data-idle')==tracks,(period,pose)
        assert page.locator(f'[data-period={period}] img').evaluate('e=>e.src===document.querySelector("#sk-still").src')
    assert page.locator('[name=nightPose]').input_value()=='random'
    set_option('nightPose','01-11')
    check_pose('night','01-11','Idle_01 Idle_11')
    set_option('nightPose','random')
    for style_name in ('regular','millennium'):
        for size_name in ('small','normal','large','extra'):
            set_option('cursorStyle',style_name)
            set_option('cursorSize',size_name)
            assert page.locator('html').get_attribute('data-sk-cursor-style')==style_name
            assert page.locator('html').get_attribute('data-sk-cursor-size')==size_name
            cursor_value=page.locator('html').evaluate("e=>getComputedStyle(e).getPropertyValue('--sk-cursor-default')")
            assert 'data:image/png;base64,' in cursor_value and ',auto' in cursor_value,repr(cursor_value[:100])
    page.evaluate("()=>{const e=document.createElement('div');e.id='cursor-override-probe';e.style.cursor='wait';document.body.append(e)}")
    assert 'data:image/png;base64,' in page.locator('#cursor-override-probe').evaluate("e=>getComputedStyle(e).cursor")
    set_option('cursorEnabled',False)
    assert page.locator('html').get_attribute('data-sk-cursor-enabled') is None
    assert page.locator('#cursor-override-probe').evaluate("e=>getComputedStyle(e).cursor")=='wait'
    page.locator('#cursor-override-probe').evaluate('e=>e.remove()')
    set_option('cursorEnabled',True)
    loading_select=page.locator('[data-sk-select=loading]')
    loading_select.locator('[data-sk-select-trigger]').click()
    assert loading_select.locator('.sk-select-menu').is_visible()
    assert loading_select.evaluate("e=>getComputedStyle(e.closest('label')).zIndex")=='10'
    loading_select.locator('[data-sk-select-trigger]').click()
    if os.environ.get('UPDATE_PREVIEW')=='1':
        page.locator('#sk-start').evaluate('e=>e.remove()')
        settings=page.locator('.sk-integrated')
        settings.evaluate("e=>{e.style.width='640px';e.style.padding='20px';e.style.margin='24px auto';e.style.borderRadius='14px';e.style.boxShadow='0 10px 36px #00244624'}")
        set_option('sky','day')
        set_option('cursorStyle','regular')
        set_option('cursorSize','normal')
        settings.screenshot(path=base/'src/preview/settings-day.png')
        set_option('sky','night')
        set_option('cursorStyle','millennium')
        set_option('cursorSize','large')
        settings.screenshot(path=base/'src/preview/settings.png')
        settings.evaluate("e=>{e.style.width='';e.style.padding='';e.style.margin='';e.style.borderRadius='';e.style.boxShadow=''}")
        set_option('sky','auto')
        set_option('cursorStyle','regular')
        set_option('cursorSize','normal')
        page.wait_for_timeout(500)
    page.keyboard.press('Alt+Shift+s')
    page.wait_for_selector('#sk-start')
    assert page.locator('#sk-start button').count()==0
    assert page.evaluate("sessionStorage.getItem('shittim-intro-played-v1')")=='1'
    page.wait_for_timeout(1250)
    snap('intro')
    page.keyboard.press('Escape')
    assert page.locator('#sk-start').count()==0
    ready()
    assert page.locator('#sk-water').count()==1
    assert page.locator('#sk-water').evaluate("e=>getComputedStyle(e).zIndex")=='1'
    set_option('motion',False)
    assert page.locator('#sk-water').count()==0
    set_option('motion',True)
    assert page.locator('#sk-water').count()==1
    set_option('nightPose','01-11')
    check_pose('night','01-11','Idle_01 Idle_11')
    check_plugin_controls(page)
    assert page.locator('#sk-clock b').inner_text()=='21:05'
    assert page.locator('html').get_attribute('data-sky')=='night'
    assert page.locator('.a_composerHero').evaluate("e=>getComputedStyle(e).alignSelf")=='center'
    assert page.locator('.a_composerHero').evaluate("e=>getComputedStyle(e).marginLeft")==page.locator('.a_composerHero').evaluate("e=>getComputedStyle(e).marginRight")
    page.evaluate("""()=>{
      const frame=document.createElement('div')
      frame.className='mock_frame'
      frame.innerHTML='<div class="mock_sidebarCol"></div><div class="mock_centerCol"><div class="mock_pluginItem">插件项</div></div><div class="mock_mainPanel"><article class="mock_pluginCard"><h3 class="mock_title">Browser</h3><p class="mock_description">Browse pages</p></article></div>'
      document.body.append(frame)
      frame.querySelector('.mock_centerCol').append(document.querySelector('.sk-integrated'))
    }""")
    assert page.locator('.mock_frame>.mock_sidebarCol').evaluate("e=>getComputedStyle(e).borderRightWidth")=='1px'
    assert page.locator('.mock_frame>.mock_centerCol').evaluate("e=>getComputedStyle(e).borderRightWidth")=='1px'
    assert page.locator('.mock_pluginItem').evaluate("e=>getComputedStyle(e).color")=='rgb(225, 246, 255)'
    assert page.locator('.mock_pluginCard').evaluate("e=>getComputedStyle(e).borderTopWidth")=='1px'
    sidebar=page.locator('.mock_sidebarCol')
    sidebar.evaluate("""e=>{
      e.innerHTML=`<style>
        .mock_scrollFade{background:linear-gradient(transparent,#151517);position:absolute;inset:auto 8px 0;height:24px}
        .mock_scrollRegion{height:120px;position:relative}
        .mock_scrollArea{height:100%;overflow:auto}
      </style><div class="mock_root"><div class="mock_logoRow"></div>
      <div class="mock_scrollRegion"><div class="mock_scrollArea" data-sidebar-scrollport></div><span class="mock_scrollFade"></span></div>
      <div>账户</div></div>`
      e.style.width='280px'
    }""")
    fade=sidebar.locator('.mock_scrollFade')
    scrollport=sidebar.locator('.mock_scrollArea')
    assert fade.evaluate("e=>getComputedStyle(e).backgroundImage")=='none'
    assert 'linear-gradient' in scrollport.evaluate("e=>getComputedStyle(e).maskImage")
    for period,palettes in [('day',['mint','peach','ocean']),('night',['violet','tide','deep'])]:
        set_option('sky',period)
        for palette in palettes:
            set_option(period+'Style',palette)
            assert fade.evaluate("e=>getComputedStyle(e).backgroundImage")=='none'
            assert page.locator('body').evaluate("e=>getComputedStyle(e).getPropertyValue('--dsw-alias-label-primary').trim()===getComputedStyle(e).getPropertyValue('--ink').trim()")
            assert page.locator('.sk-integrated [data-preview=day]').evaluate('e=>getComputedStyle(e).color')=='rgb(18, 74, 115)'
            assert page.locator('.sk-integrated [data-preview=night]').evaluate('e=>getComputedStyle(e).color')=='rgb(255, 255, 255)'
            assert page.locator('body').evaluate("e=>getComputedStyle(e).getPropertyValue('--dsw-alias-markdown-inline-code').trim()===getComputedStyle(e).getPropertyValue('--paper').trim()")
        sidebar.screenshot(path=out/('sk-sidebar-'+period+'.png'))
    set_option('sky','auto')
    page.evaluate('window.scrollTo(0,0)')
    scrollport.evaluate("e=>e.removeAttribute('data-sidebar-scrollport')")
    assert scrollport.evaluate("e=>getComputedStyle(e).maskImage")=='none'
    set_option('enabled',False)
    assert page.locator('html').get_attribute('data-sk-cursor-style') is None
    assert page.locator('html').get_attribute('data-sk-cursor-size') is None
    assert 'linear-gradient' in fade.evaluate("e=>getComputedStyle(e).backgroundImage")
    set_option('enabled',True)
    ready()
    page.evaluate("document.body.append(document.querySelector('.sk-integrated'))")
    page.locator('.mock_frame').evaluate('e=>e.remove()')
    assert page.locator('.sk-integrated [name=voice]').count()==1
    assert page.locator('.sk-integrated [name=subtitles]').count()==1
    set_option('nightPose','00')
    set_option('dayPose','00')
    check_pose('night','00','Idle_00')
    set_option('subtitles',True)
    page.wait_for_selector('#sk-previous',state='detached')
    page.locator('.a_composerHero').evaluate("""e=>{
        e.style.cssText='width:640px;position:relative;z-index:2;padding-top:92px'
        e.innerHTML='<div class="a_card" style="height:96px"><textarea aria-label="输入"></textarea></div>'
    }""")
    def check_side():
        card=page.locator('.a_card').bounding_box()
        front=page.locator('#sk-foreground').bounding_box()
        edge=card['x']+card['width']
        width=page.viewport_size['width']
        assert front['x']>=edge and front['x']+front['width']<=width+1,(card,front)
        assert abs(front['x']+front['width']/2-(edge+width)/2)<10,front
        assert abs(front['y']+front['height']/2-card['y']-card['height']/2)<55,front
        assert front['height']>page.viewport_size['height']*.46,front
        assert page.locator('#sk-foreground').evaluate("e=>getComputedStyle(e).pointerEvents")=='none'
    def check_foreground(role):
        page.wait_for_selector(f'#sk-foreground[data-role="{role}"][data-ready]',timeout=7000)
        assert page.locator('#sk-foreground').count()==1
        assert page.locator('.a_root').get_attribute('data-sk-interaction')=='idle'
        assert page.locator('#sk-foreground').get_attribute('data-animation')=='Idle_01'
        assert page.locator('#sk-scene[data-action]').count()==0
    def check_stays(role,delay):
        check_foreground(role)
        front=page.locator('#sk-foreground').element_handle()
        page.wait_for_timeout(delay)
        assert front.evaluate("e=>e.isConnected && e===document.querySelector('#sk-foreground')"),role
        assert page.locator('#sk-subtitle').count()==0
        check_foreground(role)
        check_side()
    set_option('motion',False)
    def window_frame():
        return page.screenshot(clip={'x':280,'y':45,'width':72,'height':107})
    before=window_frame()
    snap('night')
    page.mouse.click(460,320)
    assert page.locator('#sk-foreground').count()==0
    page.mouse.click(153,183)
    assert page.locator('#sk-scene').get_attribute('data-action')=='Idle_00_Touch_M'
    assert page.locator('#sk-scene').is_visible(), 'The classroom disappeared on selection'
    assert page.locator('#sk-still').get_attribute('data-scene')=='night00'
    assert page.locator('#sk-foreground[data-ready]').count()==0
    page.wait_for_selector('[data-sk-interaction="leaving"]',timeout=3500)
    snap('night-select')
    page.wait_for_selector('[data-sk-interaction="entering"]',timeout=4500)
    snap('night-enter')
    page.wait_for_selector('#sk-foreground[data-role="plana"][data-ready]',timeout=6000)
    assert page.locator('#sk-still').get_attribute('data-scene')=='night00'
    assert page.locator('#sk-still').get_attribute('data-room')=='1'
    assert page.locator('#sk-scene').evaluate("e=>getComputedStyle(e).opacity")=='1'
    assert window_frame()==before, 'The window frame shifted while showing the character'
    check_side()
    assert '普拉纳' in page.locator('#sk-subtitle').inner_text()
    snap('night-touch')
    page.locator('.a_card textarea').fill('保持前景')
    page.mouse.click(460,320)
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    check_stays('plana',7200)
    assert page.locator('.a_card textarea').input_value()=='保持前景'
    page.locator('.a_card textarea').fill('')
    page.locator('.a_composerHero').evaluate("e=>e.style.width='470px'")
    page.wait_for_function("document.querySelector('#sk-foreground').getBoundingClientRect().x<915")
    check_side()
    page.locator('.a_composerHero').evaluate("e=>e.style.width='640px'")
    set_option('motion',True)
    set_option('nightPose','01-11')
    check_pose('night','01-11','Idle_01 Idle_11')
    assert page.locator('#sk-foreground,[data-sk-interaction],#sk-subtitle').count()==0
    page.mouse.click(585,213)
    assert page.locator('#sk-scene').get_attribute('data-action')=='Idle_11_Touch_M'
    page.wait_for_selector('#sk-foreground[data-role="arona"][data-ready]',timeout=6000)
    check_side()
    assert '阿罗娜' in page.locator('#sk-subtitle').inner_text()
    assert page.locator('#sk-still').get_attribute('data-room')=='2'
    assert page.locator('#sk-previous:visible').count()==0
    check_stays('arona',5500)
    page.mouse.click(420,220)
    assert page.locator('#sk-scene').get_attribute('data-action')=='Idle_01_Touch_M'
    check_foreground('plana')
    assert page.locator('#sk-subtitle').inner_text()=='普拉纳'
    page.keyboard.press('Escape')
    page.wait_for_selector('#sk-foreground',state='detached',timeout=3000)
    assert page.locator('[data-sk-interaction],#sk-subtitle,#sk-scene[data-action]').count()==0
    check_pose('night','01-11','Idle_01 Idle_11')
    page.emulate_media(reduced_motion='reduce')
    page.mouse.click(585,213)
    page.wait_for_selector('#sk-foreground[data-role="arona"][data-ready]',timeout=4000)
    assert page.locator('#sk-foreground').evaluate("e=>getComputedStyle(e).animationName")=='none'
    assert page.locator('#sk-scene[data-action]').count()==0
    page.keyboard.press('Escape')
    for pose,arona,plana in [('03',(608,196),(552,198)),('extra',(218,169),(302,158))]:
        set_option('nightPose',pose)
        ready()
        page.wait_for_selector('#sk-previous',state='detached')
        for role,point in [('arona',arona),('plana',plana),('arona',arona)]:
            page.mouse.click(*point)
            check_foreground(role)
            assert page.locator('#sk-still').get_attribute('data-scene')=='night'+pose
        page.keyboard.press('Escape')
        assert page.locator('#sk-foreground,[data-sk-interaction],#sk-subtitle').count()==0
    page.emulate_media(reduced_motion='no-preference')
    set_option('voice',False)
    set_option('subtitles',False)
    page.keyboard.press('Alt+Shift+d')
    check_pose('day','00','Idle_00')
    page.wait_for_selector('#sk-previous',state='detached')
    snap('day')
    page.mouse.click(180,314)
    assert page.locator('#sk-scene').get_attribute('data-action')=='Idle_00_Touch_M'
    page.wait_for_selector('[data-sk-interaction="leaving"]',timeout=3500)
    snap('day-select')
    page.wait_for_selector('#sk-foreground[data-role="arona"][data-ready]',timeout=6000)
    check_side()
    assert page.locator('#sk-still').get_attribute('data-room')=='2'
    assert page.locator('#sk-subtitle').count()==0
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
    check_foreground('arona')
    set_option('home','static')
    assert page.locator('#sk-foreground,[data-sk-interaction]').count()==0
    assert page.locator('#sk-still').get_attribute('data-scene')=='day00'
    assert page.locator('#sk-scene').count()==0
    assert page.locator('#sk-water').count()==1
    assert page.locator('#sk-still').count()==1
    set_option('home','dynamic')
    set_option('dayStyle','peach')
    set_option('nightStyle','violet')
    assert page.locator('html').get_attribute('data-sk-palette')=='peach'
    set_option('sky','day')
    assert page.locator('html').evaluate("e=>getComputedStyle(e).colorScheme")=='light'
    set_option('sky','night')
    assert page.locator('html').evaluate("e=>getComputedStyle(e).colorScheme")=='dark'
    set_option('sky','auto')
    for sky in ['day','night']:
        set_option('sky',sky)
        combos=['00-11','00-12'] if sky=='day' else ['01-11']
        for pose in ['01','02','03','11','extra',*combos,'00']:
            set_option(sky+'Pose',pose)
            tracks=pose if pose!='extra' else ('12' if sky=='day' else '04')
            check_pose(sky,pose,' '.join('Idle_'+n for n in tracks.split('-')))
        set_option(sky+'Pose','off')
        ready()
        assert page.locator('#sk-scene').get_attribute('data-idle')=='Idle_background_00'
        assert page.locator('#sk-still').get_attribute('data-scene')=='empty-'+sky
        page.mouse.click(160,185)
        assert page.locator('#sk-foreground').count()==0
        set_option(sky+'Pose','random')
        ready()
    set_option('sky','auto')
    for hour,sky in [(5,'night'),(6,'day'),(19,'day'),(21,'night')]:
        page.clock.set_fixed_time(f'2026-12-28T{hour:02d}:30:00')
        page.wait_for_function("s=>document.documentElement.dataset.sky===s",arg=sky)
        ready()
        if hour==19:
            page.wait_for_timeout(900)
            snap('dusk')
    chosen=page.locator('#sk-still').get_attribute('data-scene')
    page.evaluate("document.querySelector('.a_root').dataset.phase='active'")
    page.wait_for_selector('#sk-scene',state='detached')
    assert page.locator('#sk-still').get_attribute('data-scene')==chosen
    assert page.locator('#sk-water,#sk-clock').count()==1
    assert page.locator('#sk-still').count()==1
    set_option('workspace','dynamic')
    ready()
    assert page.locator('#sk-clock').count()==0
    set_option('workspace','native')
    assert page.locator('#sk-still,#sk-water,#sk-scene').count()==0
    page.evaluate("document.querySelector('.a_root').dataset.phase='hero'")
    ready()
    assert page.locator('#sk-still').get_attribute('data-scene')!=chosen
    set_option('nightPose','extra')
    page.evaluate("dispose();mount()")
    check_pose('night','extra','Idle_04')
    assert page.locator('#sk-start').count()==0
    page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
    assert page.locator('#sk-start').count()==0
    page.keyboard.press('Alt+Shift+s')
    page.wait_for_selector('#sk-start')
    assert page.locator('#sk-start button').count()==0
    page.mouse.click(350,250)
    assert page.locator('#sk-start').count()==0
    for loading in ['classic','quick']:
        set_option('loading',loading)
        for period in ['day','night']:
            page.locator('[data-preview='+period+']').evaluate('e=>e.click()')
            page.wait_for_selector('#sk-start')
            assert page.locator('#sk-start').get_attribute('data-loading')==loading
            assert page.locator('#sk-start button').count()==0
            assert '跳过' not in page.locator('#sk-start').inner_text()
            if loading=='classic':
                check_login_exit(page)
            page.keyboard.press('Escape')
            assert page.locator('#sk-start').count()==0
        page.keyboard.press('Alt+Shift+s')
        page.wait_for_selector('#sk-start')
        page.wait_for_selector('#sk-start',state='detached',timeout=5000)
    set_option('enabled',False)
    assert page.locator('#sk-water,#sk-clock,#sk-scene').count()==0
    assert page.locator('body').evaluate("e=>getComputedStyle(e).color")=='rgb(15, 17, 21)'
    assert page.locator('html').evaluate("e=>getComputedStyle(e).colorScheme")=='light'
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
