from subprocess import run
from .shared import base,interaction_page,out


def check_solar(browser):
    run(['node','tests/solar.mjs'],cwd=base,check=True)
    page=interaction_page(browser,fixed_time='2027-01-02T08:50:00Z')
    page.set_default_timeout(6500)
    page.context.set_offline(True)
    page.evaluate("""()=>{
        window.requests=[]
        Object.defineProperty(navigator,'geolocation',{configurable:true,value:{
            getCurrentPosition(ok,fail,opts){requests.push({ok,fail,opts})}
        }})
        option('workspaceDuty','off')
        option('home','static')
        option('dayPose','off')
        option('nightPose','off')
        option('motion',false)
        option('clock',false)
        option('date',false)
        document.querySelector('.a_root').dataset.phase='hero'
        document.querySelector('.a_composerStack').remove()
        panel.style.display='block'
        option('sky','auto')
    }""")
    assert page.locator('[data-sk-solar]').is_visible()
    assert page.locator('.sk-solar-day').is_hidden()
    assert '06:00' in page.locator('[data-sk-solar-help]').inner_text()
    assert page.evaluate("document.documentElement.dataset.sky===(new Date().getHours()<6||new Date().getHours()>=21?'night':'day')")
    city=page.locator('[data-sk-select=solarCity]')
    menu=city.locator('.sk-select-menu')
    locate=page.locator('[data-sk-locate]')
    status=page.locator('[data-sk-location-status]')
    def events():
        return page.locator('[data-sk-event]').all_text_contents()
    def choose(value):
        city.locator('[data-sk-select-trigger]').click()
        menu.locator(f'[data-sk-select-option={value}]').click()
    top=locate.bounding_box()
    city.locator('[data-sk-select-trigger]').click()
    assert menu.is_visible() and locate.bounding_box()==top
    assert menu.evaluate('e=>e.scrollHeight>e.clientHeight')
    page.keyboard.press('End')
    assert page.evaluate('document.activeElement.dataset.skSelectOption')=='toronto'
    page.keyboard.press('Home')
    menu.locator('[data-sk-select-option=beijing]').click()
    assert page.evaluate('requests.length')==0
    assert events()==['07:06','07:36','17:00','17:31'],events()
    assert page.locator('[name=duskTime]').is_hidden()
    for target in ('#sk-light','[data-sk-dusk-view] canvas'):
        page.wait_for_selector(target+'[data-ready][data-time="16:50"]')
    page.screenshot(path=out/'sk-solar-day.png')
    page.clock.set_fixed_time('2027-01-02T09:18:00Z')
    page.wait_for_selector('html[data-sky=day] #sk-light[data-time="17:18"]')
    page.clock.set_fixed_time('2027-01-02T09:31:00Z')
    page.wait_for_selector('html[data-sky=night] #sk-still[data-scene=empty-night]')
    assert page.locator('#sk-light,[data-sk-dusk-view] canvas').count()==0
    page.locator('[data-sk-dusk-view] img').evaluate('e=>e.decode()')
    page.screenshot(path=out/'sk-solar-night.png')
    page.clock.set_fixed_time('2027-01-02T16:01:00Z')
    page.wait_for_function("document.querySelector('.sk-solar-day time').textContent==='2027-01-03'")
    assert events()[2]=='17:01'
    page.clock.set_fixed_time('2027-01-02T23:15:00Z')
    page.wait_for_selector('html[data-sky=day] #sk-light[data-time="07:15"]')
    page.clock.set_fixed_time('2027-06-21T11:37:00Z')
    page.wait_for_selector('#sk-light[data-time="19:37"]')
    page.wait_for_function("document.querySelector('[data-sk-event=sunset]').textContent==='19:46'")
    assert events()==['04:13','04:46','19:46','20:19']
    page.evaluate("""()=>{
        dispose()
        localStorage.setItem('shittim-v2',JSON.stringify({...saved(),sky:'solar'}))
        mount()
    }""")
    page.wait_for_selector('html[data-sky=day] #sk-light[data-time="19:37"]')
    assert page.locator('[name=sky]').input_value()=='auto'
    assert city.locator('select').input_value()=='beijing' and page.evaluate('requests.length')==0
    page.clock.set_fixed_time('2027-03-14T06:30:00Z')
    choose('newyork')
    assert events()==['06:42','07:10','19:02','19:29'],events()
    page.wait_for_timeout(1050)
    assert page.locator('html').get_attribute('data-sky')=='night'
    page.clock.set_fixed_time('2027-03-14T11:14:00Z')
    page.wait_for_selector('html[data-sky=day] #sk-light[data-time="07:14"]')
    assert events()[1]=='07:10'
    locate.click()
    assert locate.is_disabled() and page.evaluate('requests.length')==1
    page.evaluate('requests[0].fail({code:1})')
    assert '无法定位' in status.inner_text() and locate.is_enabled()
    assert page.evaluate('saved().solarCity')=='newyork'
    locate.click()
    choose('sydney')
    page.evaluate('requests[1].ok({coords:{latitude:0,longitude:0}})')
    assert page.evaluate('saved().solarCity')=='sydney'
    assert not status.inner_text()
    locate.click()
    page.evaluate('requests[2].ok({coords:{latitude:31.23456,longitude:121.46876}})')
    assert page.evaluate('saved().solarCoords')==[31.23,121.47]
    assert page.evaluate('saved().solarCity')=='custom'
    assert page.evaluate('saved().sky')=='auto'
    assert '设备时间' in page.locator('.sk-solar-date').inner_text()
    lat=page.locator('[data-sk-lat]')
    lng=page.locator('[data-sk-lng]')
    assert lat.input_value()=='31.23' and lng.input_value()=='121.47'
    for latitude,longitude in (('','0'),('91','0'),('0','-181')):
        lat.fill(latitude)
        lng.fill(longitude)
        page.locator('[data-sk-apply-location]').click()
        assert '有效坐标' in status.inner_text()
        assert page.evaluate('saved().solarCoords')==[31.23,121.47]
    lat.fill('0')
    lng.fill('0')
    lng.press('Enter')
    assert page.evaluate('saved().solarCoords')==[0,0]
    lat.fill('85')
    page.clock.set_fixed_time('2027-06-21T02:00:00Z')
    page.wait_for_timeout(940)
    assert lat.input_value()=='85'
    lat.press('Enter')
    assert events()==['—']*4 and '不会落下' in page.locator('[data-sk-solar-help]').inner_text()
    page.clock.set_fixed_time('2027-12-21T12:00:00Z')
    page.wait_for_selector('html[data-sky=night]')
    assert '不会升起' in page.locator('[data-sk-solar-help]').inner_text()
    page.evaluate("document.documentElement.lang='en-US';panel.style.width='320px'")
    page.get_by_role('button',name='Locate once').wait_for()
    assert 'Device time' in page.locator('.sk-solar-date').inner_text()
    assert lat.input_value()=='85'
    assert page.evaluate('panel.scrollWidth<=panel.clientWidth')
    page.screenshot(path=out/'sk-solar-narrow.png')
    lat.fill('65')
    page.evaluate("document.documentElement.lang='zh-CN'")
    page.get_by_role('button',name='定位一次').wait_for()
    assert lat.input_value()=='65' and page.evaluate('saved().solarCoords')==[85,0]
    choose('none')
    assert page.evaluate('saved().solarCoords') is None and lat.input_value()==''
    locate.click()
    page.evaluate("option('sky','day');requests[3].ok({coords:{latitude:1,longitude:2}})")
    assert page.evaluate('saved().solarCity')=='none' and page.locator('[data-sk-solar]').is_hidden()
    page.evaluate("option('sky','auto');option('solarCity','beijing')")
    locate.click()
    page.evaluate("option('enabled',false);requests[4].ok({coords:{latitude:1,longitude:2}})")
    assert page.evaluate('saved().solarCity')=='beijing'
    assert not page.locator('html[data-sky],#sk-light,[data-sk-dusk-view] canvas').count()
    page.evaluate("option('enabled',true)")
    locate.click()
    page.evaluate("dispose();requests[5].ok({coords:{latitude:1,longitude:2}})")
    assert page.evaluate('saved().solarCity')=='beijing'
    assert not page.locator('[data-sk-solar],#sk-light,#sk-scene').count()
    page.close()
