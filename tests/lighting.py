import base64
from .shared import interaction_page,out


def check_lighting(browser):
    page=interaction_page(browser)
    page.set_viewport_size({'width':960,'height':540})
    page.clock.set_fixed_time('2027-01-02T17:59:00')
    page.evaluate("""()=>{
        option('workspaceDuty','off')
        option('home','static')
        option('dayPose','off')
        option('nightPose','off')
        option('motion',false)
        option('date',false)
        option('clock',false)
        document.querySelector('.a_composerStack').remove()
        document.querySelector('.a_root').dataset.phase='hero'
        option('sky','auto')
    }""")
    def at(time):
        page.clock.set_fixed_time('2027-01-02T'+time+':00')
        page.wait_for_function("""t=>document.querySelector('#sk-light[data-ready]')?.dataset.time===t""",arg=time,timeout=5300)
    def sample(label):
        png=page.screenshot(path=out/('sk-light-'+label+'.png'))
        return page.evaluate("""async data=>{
            const image=new Image()
            image.src='data:image/png;base64,'+data
            await image.decode()
            const canvas=document.createElement('canvas')
            canvas.width=960;canvas.height=540
            const ctx=canvas.getContext('2d',{willReadFrequently:true})
            ctx.drawImage(image,0,0)
            return [[597,140],[515,133],[660,411],[165,307]].map(([x,y])=>[...ctx.getImageData(x,y,1,1).data].slice(0,3))
        }""",base64.b64encode(png).decode())
    at('18:00')
    early=sample('1800')
    at('19:30')
    sunset=sample('1930')
    assert sunset[0][0]>235 and sunset[0][1]>223,sunset
    assert sunset[1][0]>sunset[1][2]+35,sunset
    assert sunset[3][0]>sunset[3][2]+44,sunset
    disc={'x':570,'y':110,'width':54,'height':54}
    start=page.screenshot(clip=disc)
    page.evaluate("window.firstFrame=document.querySelector('#sk-light')")
    page.clock.set_fixed_time('2027-01-02T19:30:50')
    page.wait_for_timeout(1100)
    assert page.evaluate("firstFrame===document.querySelector('#sk-light[data-time=\"19:30\"]')")
    assert page.screenshot(clip=disc)!=start
    at('20:30')
    late=sample('2030')
    assert late[1][0]>late[1][1]+30 and late[1][0]<sunset[1][0],late
    assert sum(early[2])>sum(sunset[2])>sum(late[2]),(early,sunset,late)
    at('20:59')
    before=sample('2059')
    assert before[1][2]>before[1][0]+50,before
    page.clock.set_fixed_time('2027-01-02T21:00:00')
    page.wait_for_selector('html[data-sky=night] #sk-still[data-scene=empty-night]')
    page.wait_for_selector('#sk-light',state='detached')
    page.locator('#sk-still').evaluate('e=>e.decode()')
    night=sample('2100')
    assert max(abs(a-b) for a,b in zip(before[2],night[2]))<30,(before,night)
    at('06:45')
    dawn=sample('0645')
    assert dawn[1][2]>dawn[1][1] and dawn[1][0]>night[1][0],dawn
    page.evaluate("option('sky','dusk')")
    page.clock.set_fixed_time('2027-01-02T23:00:00')
    page.wait_for_selector('#sk-light[data-time="19:30"]')
    assert page.evaluate("saved().sky")=='dusk'
    dusk_ui=page.evaluate("()=>({phase:document.documentElement.dataset.skTime,side:getComputedStyle(document.documentElement).getPropertyValue('--side'),rule:getComputedStyle(document.documentElement).getPropertyValue('--rule')})")
    assert dusk_ui['phase']=='dusk'
    page.evaluate("panel.style.display='block'")
    page.wait_for_selector('[data-sk-dusk-view] canvas[data-time="19:30"]')
    slider=page.get_by_role('slider',name='黄昏时刻')
    slider.press('ArrowRight')
    page.wait_for_selector('[data-sk-dusk-view] canvas[data-time="19:31"]')
    assert slider.get_attribute('aria-valuetext')=='19:31'
    page.evaluate("option('duskTime',1230)")
    page.wait_for_selector('#sk-light[data-time="20:30"]')
    assert page.evaluate("saved().duskTime")==1230
    late_ui=page.evaluate("()=>({phase:document.documentElement.dataset.skTime,side:getComputedStyle(document.documentElement).getPropertyValue('--side'),rule:getComputedStyle(document.documentElement).getPropertyValue('--rule')})")
    assert late_ui['phase']=='dusk' and late_ui['side']!=dusk_ui['side'] and late_ui['rule']!=dusk_ui['rule'],(dusk_ui,late_ui)
    page.locator('[data-sk-light-options] summary').click()
    page.get_by_role('slider',name='黄昏色彩浓度').press('Home')
    assert page.evaluate('saved().lightChroma')==0
    page.evaluate("option('lightChroma',100)")
    page.screenshot(path=out/'sk-light-settings.png')
    page.evaluate("panel.style.display='none'")
    page.evaluate("option('duskTime',1170);option('lightSun',0)")
    shade=sample('sun-off')
    assert shade[0][1]<sunset[0][1]-25,(shade,sunset)
    page.evaluate("option('lightSun',100);option('home','dynamic')")
    page.wait_for_selector('#sk-scene[data-time="19:30"]')
    page.wait_for_selector('#sk-previous',state='detached')
    assert not page.locator('#sk-water').count()
    cloud={'x':548,'y':8,'width':210,'height':75}
    page.evaluate('window.realNow=performance.now')
    def cloud_frame(phase):
        page.evaluate("phase=>performance.now=()=>phase*24500",phase)
        page.wait_for_timeout(180)
        return page.screenshot(clip=cloud)
    assert cloud_frame(0)!=cloud_frame(1.57)
    page.evaluate("option('lightClouds',false)")
    page.wait_for_selector('#sk-light[data-time="19:30"]')
    assert cloud_frame(0)==cloud_frame(1.57)
    page.evaluate("performance.now=realNow;option('lightClouds',true)")
    page.wait_for_selector('#sk-scene[data-time="19:30"]')
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_selector('#sk-light[data-time="19:30"]')
    assert page.locator('#sk-water').count()==0
    page.evaluate("option('dayPose','00-11');option('duskTime',1230)")
    page.wait_for_selector('#sk-scene[data-ready][data-time="20:30"]')
    page.evaluate("window.oldScene=document.querySelector('#sk-scene');option('duskTime',1170)")
    page.wait_for_selector('#sk-scene[data-time="19:30"]')
    assert page.evaluate("oldScene===document.querySelector('#sk-scene')")
    page.screenshot(path=out/'sk-light-dynamic.png')
    page.evaluate("option('sky','day')")
    page.wait_for_selector('#sk-scene:not([data-time])')
    assert page.evaluate("document.documentElement.dataset.skTime")=='day'
    assert page.locator('[data-sk-dusk-view] canvas').count()==0
    page.evaluate("""()=>{
        const get=HTMLCanvasElement.prototype.getContext
        HTMLCanvasElement.prototype.getContext=function(type,...args){
            return type.startsWith('webgl')?null:get.call(this,type,...args)
        }
        option('home','native')
        option('sky','dusk')
    }""")
    assert page.locator('#sk-light,#sk-scene,#sk-still,[data-sk-room]').count()==0
    page.evaluate("option('home','static')")
    page.wait_for_selector('#sk-light,[data-sk-dusk-view] canvas',state='detached')
    def filters():
        return page.locator('#sk-still,[data-sk-dusk-view] img').evaluate_all('els=>els.map(e=>getComputedStyle(e).filter)')
    warm=filters()
    assert len(warm)==2 and warm[0]==warm[1]!='none',warm
    page.evaluate("option('duskTime',1259)")
    dark=filters()
    assert dark[0]==dark[1] and dark!=warm,dark
    page.evaluate("option('sky','day')")
    assert filters()==['none','none']
    page.evaluate("option('enabled',false);dispose()")
    assert page.locator('#sk-light,#sk-scene,#sk-still,[data-sk-room]').count()==0
    page.close()
