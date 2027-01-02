import base64
import os
from .shared import base,check_character_drag,errors,out
from .loading import check_boot,check_loading_rings,check_login_exit,dsh_corners


def check_plugin_controls(page):
    css=page.locator('style').evaluate_all("es=>es.find(e=>e.textContent.includes('#sk-start{')).textContent")
    probe=page.context.browser.new_page(reduced_motion='reduce')
    probe.set_content('''<style>
        body{--dsw-alias-button-primary-fill:#006ca4;--dsw-alias-button-primary-hover:#43454a;--dsw-alias-label-primary-foreground:#fff;--dsw-menu-surface-fill:#fcfdfe;--dsw-alias-menu-icon:#353638}
        .mock_primary{background:var(--dsw-alias-button-primary-fill);color:var(--dsw-alias-label-primary-foreground)}
        .mock_primary:hover:not(:disabled){background:var(--dsw-alias-button-primary-hover)}
        .mock_material{background:var(--dsw-menu-surface-fill)}
        .mock_menuIcon{color:var(--dsw-alias-menu-icon)}
        body[data-ds-dark-theme]{--dsw-alias-label-primary:#eee;--dsw-specific-sidebar-fill:#1b1b1b;--dsw-alias-bg-layer-2:#2b2b2b;--dsw-alias-bg-mask-1:#0008}
        .mock_frame::before{content:'';background:var(--dsw-specific-sidebar-fill)}
        .mock_mask{background:var(--dsw-alias-bg-mask-1);backdrop-filter:var(--dsw-mask-blur)}
        .mock_settingsDialog{color:var(--dsw-alias-label-primary);background:var(--dsw-alias-bg-layer-2)}
        .mock_navCell{color:var(--dsw-alias-label-primary);background:var(--dsw-specific-sidebar-nav-item-active)}
        .mock_card{background:var(--dsw-alias-settings-card-fill);border:1px solid var(--dsw-alias-settings-card-stroke)}
        .mock_desc{color:var(--dsw-alias-label-tertiary)}
        body{--dsw-alias-appearance-selected-fill:#ebeef2;--dsw-alias-appearance-selected-border:#61666b}
        .mock_themeCube{color:var(--dsw-alias-label-primary);background:var(--dsw-alias-bg-module-platform);border:1px solid transparent}
        .mock_themeCube[aria-pressed=true]{background:var(--dsw-alias-appearance-selected-fill);border-color:var(--dsw-alias-appearance-selected-border)}
        </style><section data-plugin-panel class="mock_mainPanel"><div data-plugin-toolbar class="mock_toolbar mock_layout">
        <span class="mock_addGroup" role="group"><button class="mock_primary"><span class="mock_toolbarLabel">添加插件</span></button><button class="mock_primary" aria-haspopup="menu" aria-expanded="false">⌄</button></span>
        <button class="mock_primary" id="unrelated-action">其他操作</button></div></section>
        <div role="menu" class="mock_addMenu"><div class="mock_material"><button role="menuitem"><span class="mock_menuIcon">＋</span>安装第三方插件</button></div></div>
        <div class="mock_frame"></div>
        <div role="presentation"><div class="mock_mask"></div>
          <div role="dialog" data-shortcut-modal="settings" class="mock_settingsDialog">
            <button class="mock_navCell" aria-current="true">账户与余额</button>
            <div data-plugin="@deepseek-ai/dsh-client-ui-theme">
              <button class="mock_themeCube" aria-pressed="true">浅色</button>
              <button class="mock_themeCube" aria-pressed="false">深色</button>
            </div>
            <div class="mock_card"><span class="mock_desc">仅影响会话内容的字号</span><input placeholder="搜索"><a class="mock_primary">充值</a></div>
          </div>
        </div>''')
    probe.locator('body').evaluate("e=>e.setAttribute('data-ds-dark-theme','')")
    probe.add_style_tag(content=css)
    buttons=probe.locator('[role=group] button')
    dialog=probe.get_by_role('dialog')
    selected=dialog.locator('button[aria-pressed=true]')
    other=dialog.locator('button[aria-pressed=false]')
    frame=probe.locator('.mock_frame')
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
            caption=frame.evaluate("e=>getComputedStyle(e,'::before').backgroundColor")
            assert caption==dialog.locator('input').evaluate("e=>getComputedStyle(e).backgroundColor"),palette
            assert dialog.evaluate("e=>getComputedStyle(e).colorScheme")==('dark' if period=='night' else 'light')
            assert color(dialog,'color')==color(dialog.locator('.mock_navCell'),'color')==color(probe.locator('section'),'color')
            assert contrast(color(dialog,'color'),color(dialog,'backgroundColor'))>=4.5,palette
            fill=color(selected,'backgroundColor')
            assert fill[3]==255 and contrast(color(selected,'color'),fill)>=4.5,(palette,fill)
            assert contrast(color(selected,'borderTopColor'),color(other,'backgroundColor'))>=3,palette
            assert fill!=color(other,'backgroundColor'),palette
            primary=dialog.locator('.mock_primary')
            assert contrast(color(primary,'color'),color(primary,'backgroundColor'))>=4.5,palette
            assert color(dialog.locator('.mock_card'),'backgroundColor')[3]>230
            assert contrast(color(dialog.locator('.mock_desc'),'color'),color(dialog.locator('.mock_card'),'backgroundColor'))>=4.5,palette
            assert color(dialog.locator('.mock_navCell'),'backgroundColor')[3]>0
            assert probe.locator('.mock_mask').evaluate('e=>getComputedStyle(e).backdropFilter')=='blur(5px)'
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
    assert frame.evaluate("e=>getComputedStyle(e,'::before').backgroundColor")=='rgb(27, 27, 27)'
    assert color(dialog,'backgroundColor')==[43,43,43,255]
    assert color(selected,'backgroundColor')==[235,238,242,255]
    assert probe.locator('.mock_mask').evaluate('e=>getComputedStyle(e).backdropFilter')=='none'
    buttons.first.hover()
    assert color(buttons.first,'backgroundColor')[:3]==[67,69,74]
    assert color(buttons.first,'color')[:3]==[255,255,255]
    probe.close()


def check_workspace(browser):
    page=browser.new_page(locale='zh-CN',viewport={'width':1152,'height':648},reduced_motion='no-preference')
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
    page.evaluate("""()=>{
      document.documentElement.setAttribute('data-windows-titlebar','')
      new MutationObserver(()=>{
        window.captionFill=getComputedStyle(document.body).getPropertyValue('--dsw-specific-sidebar-fill').trim()
      }).observe(document.body,{attributes:true,attributeFilter:['style']})
    }""")
    page.add_script_tag(path=base/'dist/client.js')
    page.wait_for_selector('#sk-start',timeout=5000)
    assert page.evaluate("sessionStorage.getItem('shittim-intro-played-v1')")=='1'
    page.keyboard.press('Escape')
    assert page.locator('#sk-start').count()==0
    page.evaluate("Math.random=window.originalRandom")
    page.locator('.sk-integrated').evaluate("e=>e.style.display='block'")
    assert page.locator('.sk-integrated').evaluate("e=>getComputedStyle(e).color")=='rgb(225, 246, 255)'
    assert page.locator('.sk-integrated').evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(10, 33, 60)'
    page.add_style_tag(content='body{--dsw-alias-label-primary:#0f1115;--dsw-alias-label-secondary:#61666b;--dsw-alias-bg-base:#fff;color:var(--dsw-alias-label-primary)}body[data-ds-dark-theme]{--dsw-alias-label-primary:#eee;--dsw-alias-label-secondary:#aaa;--dsw-alias-bg-base:#111}')
    page.locator('html').evaluate("e=>e.style.colorScheme='light'")
    assert page.locator('.sk-integrated').evaluate('e=>getComputedStyle(e).color')=='rgb(225, 246, 255)'
    assert page.locator('[data-dsh-boot] [data-dsh-boot-spinner]').count()==1
    assert page.locator('[data-dsh-boot]>:first-child>:first-child').inner_text()=='Shittim Chest'
    assert page.locator('[data-dsh-boot]>:first-child>:last-child').inner_text()=='Loading plugins…'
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
        assert page.locator('#sk-scene').get_attribute('data-idle')==tracks+' Idle_background_00',(period,pose)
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
    page.evaluate("()=>document.body.insertAdjacentHTML('beforeend','<div id=cursor-panel-probe data-panel-resize-handle aria-orientation=vertical></div><div id=cursor-separator-probe role=separator aria-orientation=vertical></div>')")
    default_cursor=page.locator('#cursor-override-probe').evaluate("e=>getComputedStyle(e).cursor")
    for probe in ('#cursor-panel-probe','#cursor-separator-probe'):
        cursor=page.locator(probe).evaluate("e=>getComputedStyle(e).cursor")
        assert 'data:image/png;base64,' in cursor and cursor!=default_cursor,probe
    page.locator('#cursor-panel-probe,#cursor-separator-probe').evaluate_all('items=>items.forEach(e=>e.remove())')
    set_option('cursorEnabled',False)
    assert page.locator('html').get_attribute('data-sk-cursor-enabled') is None
    assert page.locator('#cursor-override-probe').evaluate("e=>getComputedStyle(e).cursor")=='wait'
    page.locator('#cursor-override-probe').evaluate('e=>e.remove()')
    set_option('cursorEnabled',True)
    duty_select=page.locator('[data-sk-select=workspaceDuty]')
    duty_select.scroll_into_view_if_needed()
    below=page.locator('[name=workspaceGaze]')
    assert below.is_checked()
    before_open=below.bounding_box()
    duty_select.locator('[data-sk-select-trigger]').click()
    assert duty_select.locator('.sk-select-menu').is_visible() and below.bounding_box()==before_open
    assert duty_select.locator('[data-sk-select-option=daily]').inner_text()=='每日随机'
    duty_select.locator('[data-sk-select-option=plana]').click()
    assert page.locator('[name=workspaceDuty]').input_value()=='plana'
    assert not duty_select.locator('.sk-select-menu').is_visible()
    below.uncheck()
    assert page.evaluate("JSON.parse(localStorage.getItem('shittim-v2')).workspaceGaze===false")
    below.check()
    set_option('workspaceDuty','arona')
    loading_select=page.locator('[data-sk-select=loading]')
    loading_select.locator('[data-sk-select-trigger]').click()
    assert loading_select.locator('.sk-select-menu').is_visible()
    assert loading_select.evaluate("e=>getComputedStyle(e.closest('label')).zIndex")=='10'
    loading_select.locator('[data-sk-select-trigger]').click()
    if os.environ.get('UPDATE_PREVIEW')=='1':
        settings=page.locator('.sk-integrated')
        settings.evaluate("e=>{e.style.width='640px';e.style.padding='20px';e.style.margin='24px auto';e.style.borderRadius='14px';e.style.boxShadow='0 10px 36px #00244624'}")
        set_option('dayPose','02')
        set_option('nightPose','extra')
        set_option('sky','day')
        set_option('cursorStyle','regular')
        set_option('cursorSize','normal')
        settings.screenshot(path=base/'src/preview/settings-day.png')
        set_option('sky','night')
        set_option('cursorStyle','millennium')
        set_option('cursorSize','large')
        settings.screenshot(path=base/'src/preview/settings.png')
        settings.evaluate("e=>{e.style.width='';e.style.padding='';e.style.margin='';e.style.borderRadius='';e.style.boxShadow=''}")
        set_option('dayPose','random')
        set_option('nightPose','random')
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
    def check_water():
        bounds=page.locator('#sk-water').evaluate("""e=>{
            const w=e.width,h=e.height,room=e.parentElement
            const pixels=e.getContext('2d').getImageData(0,0,w,h).data
            const scale=Math.max(w/1600,h/450)
            const focus=parseFloat(room.querySelector('#sk-still').style.objectPosition)/100
            const left=(w-1600*scale)*focus
            let wet=0,spill=0
            for(let p=3;p<pixels.length;p+=4){
                if(!pixels[p])continue
                const x=(((p-3)/4)%w-left)/scale,y=Math.floor(p/4/w)/scale+450
                if(y<478||x<490||(x<580&&y<808)||(x<738&&y<684)||
                    (x<856&&y<635)||(x>1032&&y<550)||(x>1422&&y<587))spill++
                wet++
            }
            const index=node=>Number(getComputedStyle(node).zIndex)
            const bg=room.querySelector('#sk-scene')||room.querySelector('#sk-still')
            return {wet,spill,behind:index(bg)<index(e)&&index(e)<0,
                height:e.clientHeight/room.clientHeight,pointer:getComputedStyle(e).pointerEvents}
        }""")
        assert bounds['behind'] and bounds['pointer']=='none',bounds
        assert bounds['wet']>100 and bounds['spill']==0 and abs(bounds['height']-.5)<.01,bounds
    check_water()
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
            assert page.evaluate("window.captionFill===getComputedStyle(document.body).getPropertyValue('--side').trim()"),palette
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
    assert page.evaluate("window.captionFill")==''
    assert page.locator('html').get_attribute('data-sk-cursor-style') is None
    assert page.locator('html').get_attribute('data-sk-cursor-size') is None
    assert 'linear-gradient' in fade.evaluate("e=>getComputedStyle(e).backgroundImage")
    set_option('enabled',True)
    ready()
    page.evaluate("document.body.append(document.querySelector('.sk-integrated'))")
    page.locator('.mock_frame').evaluate('e=>e.remove()')
    assert page.locator('.sk-integrated [name=voice]').count()==1
    assert page.locator('.sk-integrated [name=voiceLipsync]').is_checked()
    set_option('voiceLipsync',False)
    assert page.evaluate("JSON.parse(localStorage.getItem('shittim-v2')).voiceLipsync===false")
    set_option('voiceLipsync',True)
    assert page.evaluate("JSON.parse(localStorage.getItem('shittim-v2')).voiceLipsync===true")
    assert page.locator('.sk-integrated [name=subtitles]').count()==1
    assert page.locator('.sk-integrated [name=subtitleStyle]').count()==1
    assert page.locator('.sk-integrated [name=subtitleStyle]').input_value()=='semi'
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
    def check_foreground_gaze(role):
        front=page.locator('#sk-foreground')
        box=front.bounding_box()
        head_y=box['y']+box['height']*.16
        page.mouse.move(12,head_y)
        page.wait_for_function("()=>Number(document.querySelector('#sk-foreground').dataset.gazeX)<-.08",timeout=2500)
        left=front.get_attribute('data-gaze-x')
        page.mouse.move(page.viewport_size['width']-12,head_y)
        page.wait_for_function("()=>Number(document.querySelector('#sk-foreground').dataset.gazeX)>.08",timeout=2500)
        right=front.get_attribute('data-gaze-x')
        assert left!=right and front.bounding_box()==box, (role,left,right,box,front.bounding_box())
        page.screenshot(path=out/f'sk-foreground-gaze-{role}.png')
        set_option('workspaceGaze',False)
        page.mouse.move(12,head_y)
        page.wait_for_function("()=>Math.abs(Number(document.querySelector('#sk-foreground').dataset.gazeX))<.03",timeout=2500)
        set_option('workspaceGaze',True)
    def check_caption(prefix):
        caption=page.locator(f'[data-sk-room] > #sk-subtitle[data-voice^="{prefix}"]')
        caption.wait_for(timeout=3000)
        assert caption.locator('b').inner_text()==('普拉纳' if prefix.startswith('NP0035') else '阿罗娜')
        assert caption.locator('span').inner_text().strip()
        assert caption.evaluate("e=>getComputedStyle(e).backgroundColor")=='rgba(7, 27, 53, 0.72)'
        return caption.get_attribute('data-voice')
    def check_stays(role,delay):
        check_foreground(role)
        front=page.locator('#sk-foreground').element_handle()
        page.wait_for_timeout(delay)
        assert front.evaluate("e=>e.isConnected && e===document.querySelector('#sk-foreground')"),role
        assert page.locator('#sk-subtitle').count()==0
        check_foreground(role)
        check_side()
    def head_point():
        box=page.locator('#sk-foreground').bounding_box()
        return box['x']+box['width']*.52,box['y']+box['height']*.16
    def start_pat():
        x,y=head_point()
        page.mouse.move(x,y)
        page.mouse.down()
        page.wait_for_selector('#sk-foreground[data-animation=Pat_01_M]',timeout=1500)
        return x,y
    def check_pat(role):
        check_foreground(role)
        front=page.locator('#sk-foreground')
        front.evaluate("""e=>{
            window.actions=[]
            const observer=new MutationObserver(()=>actions.push(e.dataset.animation))
            observer.observe(e,{attributes:true,attributeFilter:['data-animation']})
        }""")
        x,y=start_pat()
        for direction,dx in [('left',-20),('right',20)]:
            page.mouse.move(x+dx,y,steps=4)
            page.wait_for_timeout(220)
            assert front.get_attribute('data-animation')=='Pat_01_M'
            snap('pat-'+role+'-'+direction)
        page.mouse.move(420,220)
        page.mouse.up()
        page.wait_for_selector('#sk-foreground[data-animation=Idle_01]',timeout=2000)
        assert page.evaluate('actions')==['Pat_01_M','PatEnd_01_M','Idle_01']
        assert page.locator('#sk-subtitle').count()==0
        check_foreground(role)
        page.mouse.move(x,y)
        page.mouse.down()
        page.mouse.move(x-12,y)
        page.wait_for_selector('#sk-foreground[data-animation=Pat_01_M]',timeout=1500)
        page.evaluate("window.dispatchEvent(new Event('blur'))")
        page.mouse.up()
        page.wait_for_selector('#sk-foreground[data-animation=Idle_01]',timeout=2000)
        assert page.locator('#sk-subtitle').count()==0
        page.mouse.click(*head_point())
        check_caption('Arona_Work_Talk_' if role=='arona' else 'NP0035_Work_Talk_')
        set_option('subtitleStyle','transparent')
        assert page.locator('#sk-subtitle').evaluate("e=>getComputedStyle(e).backgroundColor")=='rgba(0, 0, 0, 0)'
        set_option('subtitleStyle','semi')
        assert page.locator('#sk-subtitle').evaluate("e=>getComputedStyle(e).backgroundColor")=='rgba(7, 27, 53, 0.72)'
    set_option('motion',False)
    assert not page.locator('#sk-water,#sk-stars').count()
    page.wait_for_timeout(180)
    def window_frame():
        return page.screenshot(clip={'x':280,'y':45,'width':72,'height':107})
    def wait_leaving():
        page.wait_for_function("""()=>document.querySelector('[data-sk-interaction="leaving"]')?.checkVisibility()""",timeout=3500)
    before=window_frame()
    snap('night')
    page.mouse.click(460,320)
    assert page.locator('#sk-foreground').count()==0
    page.mouse.click(153,183)
    assert page.locator('#sk-scene').get_attribute('data-action')=='Idle_00_Touch_M'
    assert page.locator('#sk-scene').is_visible(), 'The classroom disappeared on selection'
    assert page.locator('#sk-still').get_attribute('data-scene')=='night00'
    assert page.locator('#sk-foreground[data-ready]').count()==0
    wait_leaving()
    snap('night-select')
    page.wait_for_selector('[data-sk-interaction="entering"]',timeout=4500)
    snap('night-enter')
    page.wait_for_selector('#sk-foreground[data-role="plana"][data-ready]',timeout=6000)
    assert page.locator('#sk-still').get_attribute('data-scene')=='night00'
    assert page.locator('#sk-still').get_attribute('data-room')=='1'
    assert page.locator('#sk-scene').evaluate("e=>getComputedStyle(e).opacity")=='1'
    assert window_frame()==before, 'The window frame shifted while showing the character'
    check_side()
    check_caption('NP0035_Work_In_')
    snap('night-touch')
    page.locator('.a_card textarea').fill('保持前景')
    page.mouse.click(460,320)
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    check_stays('plana',7200)
    check_foreground_gaze('plana')
    check_pat('plana')
    front=page.locator('#sk-foreground')
    def click_front():
        box=front.bounding_box()
        page.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2)
    click_front()
    first=check_caption('NP0035_Work_Talk_')
    first_expression=front.get_attribute('data-expression')
    click_front()
    page.wait_for_timeout(120)
    assert page.locator('#sk-subtitle').get_attribute('data-voice')==first
    assert front.get_attribute('data-expression')==first_expression
    set_option('subtitles',False)
    assert page.locator('#sk-subtitle').count()==0
    set_option('subtitles',True)
    check_caption('NP0035_Work_Talk_')
    assert page.locator('.a_card textarea').input_value()=='保持前景'
    page.locator('.a_card textarea').fill('')
    page.locator('.a_composerHero').evaluate("e=>e.style.width='470px'")
    page.wait_for_function("document.querySelector('#sk-foreground').getBoundingClientRect().x<915")
    check_side()
    page.locator('.a_composerHero').evaluate("e=>e.style.width='640px'")
    set_option('motion',True)
    set_option('nightPose','01-11')
    check_pose('night','01-11','Idle_01 Idle_11')
    assert page.locator('#sk-foreground,[data-sk-interaction]').count()==0
    check_caption('Arona_Work_PlanaSitPeek_In_1_1')
    page.mouse.click(585,213)
    assert page.locator('#sk-scene').get_attribute('data-action')=='Idle_11_Touch_M'
    page.wait_for_selector('#sk-foreground[data-role="arona"][data-ready]',timeout=6000)
    check_side()
    check_caption('Arona_')
    assert page.locator('#sk-still').get_attribute('data-room')=='2'
    assert page.locator('#sk-previous:visible').count()==0
    check_stays('arona',5500)
    check_foreground_gaze('arona')
    check_pat('arona')
    click_front()
    check_caption('Arona_Work_Talk_')
    page.mouse.click(420,220)
    assert page.locator('#sk-scene').get_attribute('data-action')=='Idle_01_Touch_M'
    check_foreground('plana')
    check_caption('NP0035_Work_In_')
    start_pat()
    page.keyboard.press('Escape')
    page.mouse.up()
    page.wait_for_selector('#sk-foreground',state='detached',timeout=3000)
    assert page.locator('[data-sk-interaction],#sk-subtitle,#sk-scene[data-action]').count()==0
    check_pose('night','01-11','Idle_01 Idle_11')
    page.emulate_media(reduced_motion='reduce')
    page.mouse.click(585,213)
    page.wait_for_selector('#sk-foreground[data-role="arona"][data-ready]',timeout=4000)
    assert page.locator('#sk-foreground').evaluate("e=>getComputedStyle(e).animationName")=='none'
    assert page.locator('#sk-scene[data-action]').count()==0
    x,y=head_point()
    page.mouse.move(x,y)
    page.mouse.down()
    page.mouse.move(x+10,y)
    page.wait_for_timeout(280)
    check_foreground('arona')
    page.mouse.up()
    assert not page.locator('#sk-subtitle[data-voice^=Arona_Work_Talk_]').count()
    page.mouse.click(*head_point())
    check_caption('Arona_Work_Talk_')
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
    set_option('sky','day')
    set_option('dayPose','03')
    ready()
    check_caption('Arona_Work_Watering_In_1')
    page.wait_for_selector('#sk-previous',state='detached')
    snap('day-voice')
    set_option('sky','night')
    set_option('nightPose','03')
    ready()
    check_caption('Arona_Work_PlanaWatchSky_In_1_1')
    page.wait_for_selector('#sk-previous',state='detached')
    snap('night-voice')
    page.wait_for_selector('#sk-subtitle[data-voice="NP0035_Work_PlanaWatchSky_In_1_2"]',timeout=5500)
    check_caption('NP0035_Work_PlanaWatchSky_In_1_2')
    set_option('voice',False)
    assert page.locator('#sk-subtitle').count()==0
    set_option('dayPose','00')
    set_option('sky','auto')
    set_option('subtitles',False)
    page.keyboard.press('Alt+Shift+d')
    check_pose('day','00','Idle_00')
    page.wait_for_selector('#sk-previous',state='detached')
    snap('day')
    page.mouse.click(180,314)
    assert page.locator('#sk-scene').get_attribute('data-action')=='Idle_00_Touch_M'
    wait_leaving()
    snap('day-select')
    page.wait_for_selector('#sk-foreground[data-role="arona"][data-ready]',timeout=6000)
    check_side()
    assert page.locator('#sk-still').get_attribute('data-room')=='2'
    assert page.locator('#sk-subtitle').count()==0
    snap('touch')
    b=front.bounding_box()
    check_character_drag(page,front,'foregroundPosition',page.viewport_size['width']-2*b['x']-b['width'],-48)
    assert front.bounding_box()['x']<page.locator('.a_card').bounding_box()['x']
    page.screenshot(path=out/'sk-foreground-moved.png')
    page.evaluate("document.querySelector('[data-sk-reset-position]').click()")
    page.wait_for_timeout(120)
    check_side()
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
    start_pat()
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_selector('#sk-foreground[data-animation=Idle_01]',timeout=1500)
    page.mouse.up()
    page.emulate_media(reduced_motion='no-preference')
    start_pat()
    set_option('home','static')
    page.mouse.up()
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
    assert page.locator('#sk-water,#sk-clock,#sk-subtitle').count()==0
    assert page.locator('#sk-still').count()==1
    assert page.locator('[name=workspaceDuty]').input_value()=='arona'
    assert not page.locator('[name=workspaceWater]').is_checked()
    page.evaluate("""()=>{
        const root=document.querySelector('.a_root')
        root.style.cssText='margin-left:72px;width:1000px;position:relative'
        root.querySelector('.a_composerHero').hidden=true
        root.insertAdjacentHTML('beforeend','<div class="a_composerSeat" style="position:absolute;bottom:0;width:100%;z-index:9;display:flex;justify-content:center;padding-bottom:12px"><div class="a_composerStack" style="width:min(680px,94%)"><div class="a_card" style="height:106px;border-radius:14px;padding:12px;box-sizing:border-box"><div contenteditable="true">发送消息</div></div></div></div>')
    }""")
    duty=page.locator('#sk-duty')
    def check_duty(role,above=False):
        page.wait_for_selector(f'#sk-duty[data-role="{role}"][data-ready]')
        page.wait_for_function("""above=>{
            const d=document.querySelector('#sk-duty'),r=d.parentElement.getBoundingClientRect()
            const b=d.getBoundingClientRect(),c=document.querySelector('.a_composerStack').getBoundingClientRect()
            return b.left>=r.left&&b.right<r.right&&r.right-b.right<32&&b.top>r.top&&b.bottom<r.bottom&&
                (above?b.bottom<c.top:b.left>c.right&&r.bottom-b.bottom<32)&&
                document.elementFromPoint(b.left+b.width/2,b.bottom-20)===d
        }""",arg=above,timeout=2800)
        assert duty.count()==1 and duty.get_attribute('role')=='button'
        assert duty.get_attribute('data-animation')=='Idle_01'
    def duty_pat():
        b=duty.bounding_box()
        x,y=b['x']+b['width']*.52,b['y']+b['height']*.24
        page.mouse.move(x,y)
        page.mouse.down()
        page.mouse.move(x+14,y,steps=3)
        page.wait_for_selector('#sk-duty[data-animation=Pat_01_M]',timeout=1800)
    check_duty('arona')
    page.evaluate("""()=>{
        window.voiceStarts=[]
        const play=Audio.prototype.play
        Audio.prototype.play=function(){
            this.addEventListener('playing',()=>voiceStarts.push(this.src.startsWith('data:audio/ogg')), {once:true})
            return play.call(this)
        }
    }""")
    set_option('voice',True)
    set_option('subtitles',True)
    set_option('sceneVoice',False)
    duty.click()
    check_caption('Arona_Work_Talk_')
    assert page.locator('#sk-subtitle').evaluate("e=>e.getBoundingClientRect().bottom<document.querySelector('#sk-duty').getBoundingClientRect().top")
    snap('workspace-arona')
    page.wait_for_function('voiceStarts[0]',timeout=8000)
    duty_pat()
    page.mouse.up()
    page.wait_for_selector('#sk-duty[data-animation=Idle_01]',timeout=2500)
    set_option('motion',False)
    set_option('workspaceWater',True)
    check_water()
    set_option('workspaceDuty','plana')
    check_duty('plana')
    assert page.locator('#sk-subtitle').count()==0
    duty.click()
    check_caption('NP0035_Work_Talk_')
    snap('workspace-plana')
    page.wait_for_function('voiceStarts[1]',timeout=8000)
    assert page.evaluate("JSON.parse(localStorage.getItem('shittim-v2')).workspaceDuty==='plana' && JSON.parse(localStorage.getItem('shittim-v2')).workspaceWater")
    set_option('workspace','dynamic')
    ready()
    check_water()
    set_option('workspaceWater',False)
    assert page.locator('#sk-water,#sk-clock,#sk-foreground').count()==0
    set_option('workspaceWater',True)
    check_water()
    page.locator('.a_root').evaluate("e=>e.style.width='420px'")
    check_duty('plana',True)
    page.locator('.a_composerStack .a_card').evaluate("e=>e.style.height='184px'")
    check_duty('plana',True)
    snap('workspace-narrow')
    duty_pat()
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_selector('#sk-water',state='detached',timeout=5000)
    page.wait_for_selector('#sk-duty[data-animation=Idle_01]',timeout=2000)
    assert page.locator('[name=workspaceWater]').is_checked()
    page.mouse.up()
    duty.press('Enter')
    check_caption('NP0035_Work_Talk_')
    page.emulate_media(reduced_motion='no-preference')
    page.wait_for_selector('#sk-water',timeout=2000)
    duty_pat()
    set_option('workspaceDuty','off')
    page.mouse.up()
    assert page.locator('#sk-duty,#sk-subtitle').count()==0
    assert page.locator('#sk-water').count()==1
    set_option('workspace','native')
    assert page.locator('#sk-still,#sk-water,#sk-scene,#sk-duty').count()==0
    set_option('workspaceDuty','arona')
    check_duty('arona',True)
    set_option('enabled',False)
    assert page.locator('#sk-duty,#sk-water,#sk-subtitle').count()==0
    set_option('enabled',True)
    check_duty('arona',True)
    set_option('motion',True)
    set_option('workspaceWater',False)
    set_option('voice',False)
    page.evaluate("""()=>{
        const root=document.querySelector('.a_root')
        root.querySelector('.a_composerSeat').remove()
        root.querySelector('.a_composerHero').hidden=false
        root.removeAttribute('style')
        root.dataset.phase='hero'
    }""")
    assert page.locator('#sk-duty').count()==0
    assert page.locator('#sk-water').count()==1
    ready()
    assert page.locator('#sk-still').get_attribute('data-scene')!=chosen
    set_option('nightPose','extra')
    page.evaluate("dispose();mount()")
    check_pose('night','extra','Idle_04')
    assert page.locator('#sk-start').count()==0
    page.evaluate("document.querySelector('.a_root').dataset.phase='active';Math.random=()=>.1")
    page.clock.set_fixed_time('2026-12-28T23:59:59')
    set_option('workspaceDuty','daily')
    set_option('workspaceGaze',False)
    def check_daily(day,role):
        page.wait_for_selector(f'#sk-duty[data-role={role}][data-ready]',timeout=6000)
        saved=page.evaluate("JSON.parse(localStorage.getItem('shittim-v2'))")
        assert (saved['workspaceDuty'],saved['workspaceDutyDate'],saved['workspaceDutyRole'])==('daily',day,role)
        assert duty_select.locator('[data-sk-select-value]').inner_text()=='每日随机'
        assert not below.is_checked()
    check_daily('2026-12-28','arona')
    page.evaluate('Math.random=()=>.9;dispose();mount()')
    check_daily('2026-12-28','arona')
    page.clock.set_fixed_time('2026-12-29T00:00:01')
    check_daily('2026-12-29','plana')
    page.evaluate('Math.random=()=>.1;dispose();mount()')
    check_daily('2026-12-29','plana')
    set_option('workspaceDuty','arona')
    page.wait_for_selector('#sk-duty[data-role=arona][data-ready]')
    set_option('workspaceDuty','daily')
    check_daily('2026-12-29','plana')
    set_option('workspaceGaze',True)
    page.evaluate("Math.random=window.originalRandom;document.querySelector('.a_root').dataset.phase='hero'")
    check_pose('night','extra','Idle_04')
    assert duty.count()==0
    page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
    assert page.locator('#sk-start').count()==0
    page.keyboard.press('Alt+Shift+s')
    page.wait_for_selector('#sk-start')
    assert page.locator('#sk-start button').count()==0
    page.mouse.click(350,250)
    assert page.locator('#sk-start').count()==0
    page.add_style_tag(content=dsh_corners)
    for loading in ['classic','quick']:
        set_option('loading',loading)
        for period in ['day','night']:
            page.locator('[data-preview='+period+']').evaluate('e=>e.click()')
            page.wait_for_selector('#sk-start')
            assert page.locator('#sk-start').get_attribute('data-loading')==loading
            check_loading_rings(page)
            assert page.locator('#sk-start button').count()==0
            assert '跳过' not in page.locator('#sk-start').inner_text()
            check_login_exit(page)
            page.keyboard.press('Escape')
            assert page.locator('#sk-start').count()==0
        page.keyboard.press('Alt+Shift+s')
        page.wait_for_selector('#sk-start')
        check_loading_rings(page)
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
    page.close()
