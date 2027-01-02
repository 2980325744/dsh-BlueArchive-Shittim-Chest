from .shared import base,errors


def check_appearance(browser):
    page=browser.new_page(locale='zh-CN',timezone_id='Asia/Shanghai',color_scheme='light',reduced_motion='reduce')
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((base/'dist').as_uri()+'/')
    page.clock.set_fixed_time('2027-01-02T12:28:00Z')
    page.set_content('''<html data-windows-titlebar><style>
    .app_frame::before{content:'';background:var(--dsw-specific-sidebar-fill)}
    .app_send{background:var(--dsw-alias-button-info-fill);color:var(--dsw-alias-label-on-color)}
    </style><div class="app_frame">
        <aside class="app_sidebarCol"><button class="app_newSession">新会话</button></aside>
        <main class="app_mainPanel"><div class="app_composerHero"><div class="app_card">
            <button class="app_send">发送</button>
        </div></div></main>
    </div><div class="sk-integrated"></div><script>
    const panel=document.querySelector('.sk-integrated')
    let caption
    new MutationObserver(()=>{
        caption=getComputedStyle(document.querySelector('.app_frame'),'::before').backgroundColor
    }).observe(document.body,{attributes:true,attributeFilter:['style']})
    const react={useRef:()=>({current:panel}),useLayoutEffect:f=>window.cleanup=f(),createElement(){}}
    const listeners=new Set()
    let preference='light'
    function publish(){
      for(const fn of listeners)fn({preference})
    }
    const theme={
      getTheme:()=>({preference}),
      setTheme(id){
        if(preference===id)return
        preference=id
        publish()
      }
    }
    const ctx={
      theme,inject(keys,bind){bind(this)},
      on(event,fn){
        if(event==='theme/change')listeners.add(fn)
        return ()=>listeners.delete(fn)
      },
      slots:{inject(k,f){f()},register(config,render){render()}},
      effect(f){const stop=f();window.dispose=()=>{cleanup();stop()}}
    }
    localStorage.setItem('shittim-v2',JSON.stringify({sky:'auto',intro:false,voice:false}))
    window.__ModuleLoader__={load({factory}){factory(()=>react).apply(ctx)}}
    </script>''')
    page.add_script_tag(path=base/'dist/client.js')
    def current():
        return page.evaluate("""()=>[preference,document.documentElement.dataset.sky,
            panel.querySelector('[name=sky]').value,getComputedStyle(document.documentElement).colorScheme]""")
    def select(name,value):
        group=page.locator(f'[data-sk-select={name}]')
        group.locator('[data-sk-select-trigger]').click()
        group.locator(f'[data-sk-select-option="{value}"]').click()
    def choose(value):
        select('sky',value)
    def location(value):
        select('solarCity',value)
    def slide(minute):
        page.locator('[name=duskTime]').evaluate("""(e,n)=>{
            e.value=n
            e.dispatchEvent(new Event('input',{bubbles:true}))
        }""",minute)
    def frame():
        return page.evaluate("""()=>{
            const style=(part,pseudo)=>getComputedStyle(document.querySelector('.app_'+part),pseudo)
            const ctx=document.createElement('canvas').getContext('2d',{willReadFrequently:true})
            const color=value=>{
                ctx.clearRect(0,0,1,1)
                ctx.fillStyle=value
                ctx.fillRect(0,0,1,1)
                return [...ctx.getImageData(0,0,1,1).data].slice(0,3)
            }
            return {title:color(style('frame','::before').backgroundColor),caption:color(caption),side:color(style('sidebarCol').backgroundColor),
                paper:color(style('card').backgroundColor),ink:color(style('card').color),
                button:color(style('newSession').backgroundColor),edge:color(style('card').borderTopColor),
                send:color(style('send').backgroundColor),symbol:color(style('send').color)}
        }""")
    assert current()==['light','day','auto','light'],current()
    assert page.locator('[data-sk-solar]').is_visible()
    assert not page.locator('[data-sk-select=sky] [data-sk-select-option=solar]').count()
    location('shanghai')
    assert current()==['dark','night','auto','dark'],current()
    choose('day')
    assert current()==['light','day','day','light']
    day=frame()
    choose('dusk')
    dusk=frame()
    assert dusk['caption']==dusk['title']==dusk['side'] and max(dusk['side'])<145,dusk
    assert dusk['button']==dusk['paper'] and max(dusk['paper'])<155,dusk
    assert min(dusk['ink'])>220 and dusk['edge'][0]>dusk['edge'][2]+35,dusk
    assert dusk['send'][0]>dusk['send'][2]+25 and max(dusk['symbol'])<145,dusk
    assert current()==['dark','day','dusk','dark'],current()
    assert page.locator('.app_card').evaluate("e=>getComputedStyle(e).transitionDuration")=='0s'
    slide(1080)
    early=frame()
    assert early['caption']==early['title']==early['side'] and max(early['side'])<145,early
    assert sum(early['side'])>sum(dusk['side'])+40 and sum(early['paper'])>sum(dusk['paper'])+40,(early,dusk)
    assert page.evaluate("JSON.parse(localStorage.getItem('shittim-v2')).duskTime")==1170
    slide(1170)
    assert frame()==dusk
    select('dayStyle','peach')
    assert frame()['side'][0]>dusk['side'][0]
    select('dayStyle','ocean')
    select('nightStyle','violet')
    assert frame()['edge']!=dusk['edge']
    slide(1259)
    late=frame()
    assert late['caption']==late['title']==late['side']
    choose('night')
    assert frame()==late
    select('nightStyle','deep')
    choose('dusk')
    slide(1170)
    assert frame()==dusk
    choose('day')
    assert frame()==day
    choose('auto')
    assert current()==['dark','night','auto','dark']
    assert page.locator('[name=solarCity]').input_value()=='shanghai'
    location('none')
    assert current()==['light','day','auto','light']
    assert max(frame()['title'])<max(dusk['title'])
    page.clock.set_fixed_time('2027-01-02T11:30:00Z')
    page.wait_for_function("c=>getComputedStyle(document.querySelector('.app_frame'),'::before').backgroundColor==='rgb('+c.join(', ')+')'",arg=dusk['title'],timeout=4000)
    assert frame()==dusk
    page.clock.set_fixed_time('2027-01-02T13:00:00Z')
    page.wait_for_function("preference==='dark'")
    assert current()==['dark','night','auto','dark'],current()
    page.evaluate('publish()')
    assert current()[2]=='auto'
    page.clock.set_fixed_time('2027-01-02T22:00:00Z')
    page.wait_for_function("document.documentElement.dataset.sky==='day'")
    assert current()==['light','day','auto','light']
    page.clock.set_fixed_time('2027-01-02T09:18:00Z')
    location('beijing')
    assert current()==['light','day','auto','light']
    assert max(frame()['side'])<145
    page.clock.set_fixed_time('2027-01-02T09:32:00Z')
    page.wait_for_function("preference==='dark'")
    assert current()==['dark','night','auto','dark']
    page.clock.set_fixed_time('2027-01-02T23:08:00Z')
    page.wait_for_function("preference==='light'")
    assert current()==['light','day','auto','light']
    assert frame()['side']!=dusk['side']
    choose('night')
    assert current()==['dark','night','night','dark']
    enabled=page.get_by_role('checkbox',name='启用主题',exact=True)
    enabled.uncheck()
    assert current()[:2]==['light',None]
    assert not page.locator('html[data-sk-palette],html[data-sk-time]').count()
    assert page.evaluate("document.body.style.getPropertyValue('--sk-caption-palette')")==''
    enabled.check()
    assert current()==['dark','night','night','dark']
    page.evaluate("theme.setTheme('light')")
    assert current()==['light','day','day','light']
    page.evaluate("theme.setTheme('system')")
    assert current()==['system','day','system','light']
    page.emulate_media(color_scheme='dark')
    page.wait_for_function("document.documentElement.dataset.sky==='night'")
    assert current()==['system','night','system','dark']
    assert page.evaluate("JSON.parse(localStorage.getItem('shittim-v2')).sky")=='system'
    page.keyboard.press('Alt+Shift+d')
    assert current()==['light','day','day','light']
    page.emulate_media(color_scheme='light')
    choose('system')
    assert current()==['system','day','system','light']
    choose('night')
    page.evaluate('dispose()')
    assert page.evaluate('preference')=='system'
    page.evaluate("theme.setTheme('light')")
    assert not page.locator('html[data-sky]').count()
    assert page.evaluate("JSON.parse(localStorage.getItem('shittim-v2')).sky")=='night'
    page.close()
