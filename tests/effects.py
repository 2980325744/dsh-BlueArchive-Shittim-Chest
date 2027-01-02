import base64
from .shared import interaction_page,out


def check_effects(browser):
    page=interaction_page(browser)
    page.set_viewport_size({'width':1152,'height':648})
    page.evaluate("""()=>{
        option('workspaceDuty','off')
        option('sky','night')
        option('nightPose','01-11')
        option('dayPose','00-11')
        option('home','dynamic')
        option('date',false)
        option('clock',false)
        option('lightClouds',false)
        document.querySelector('.a_composerStack').remove()
        document.querySelector('.a_root').dataset.phase='hero'
    }""")
    def ready():
        page.wait_for_selector('#sk-scene[data-ready]',timeout=7000)
        page.wait_for_selector('#sk-previous',state='detached')
        page.wait_for_function("getComputedStyle(document.querySelector('#sk-scene')).opacity==='1'")
    def frame():
        return base64.b64encode(page.screenshot()).decode()
    def compare(end=None):
        before=frame()
        if end is None:
            page.wait_for_timeout(745)
        else:
            at(end)
        return page.evaluate("""async frames=>{
            const canvas=document.createElement('canvas')
            canvas.width=innerWidth;canvas.height=innerHeight
            const ctx=canvas.getContext('2d',{willReadFrequently:true})
            const [a,b]=await Promise.all(frames.map(async data=>{
                const image=new Image()
                image.src='data:image/png;base64,'+data
                await image.decode()
                ctx.drawImage(image,0,0)
                return ctx.getImageData(0,0,innerWidth,innerHeight).data
            }))
            function changed(x,y,w,h){
                let count=0
                for(let row=y;row<y+h;row++)for(let col=x;col<x+w;col++){
                    const i=(row*innerWidth+col)*4
                    if(Math.max(...[0,1,2].map(c=>Math.abs(a[i+c]-b[i+c])))>7)count++
                }
                return count
            }
            return {sky:changed(567,0,456,110),clouds:changed(663,142,244,53),pool:changed(570,464,500,180),wall:changed(15,8,205,72)}
        }""",[before,frame()])
    ready()
    strength=page.locator('[name=effectStrength]')
    assert strength.count()==1 and strength.input_value()=='45'
    assert not page.locator('[name=waterStyle],[data-sk-select=waterStyle]').count()
    assert 'waterStyle' not in page.evaluate('saved()')
    page.evaluate("()=>{window.realNow=performance.now}")
    def at(seconds):
        page.evaluate("t=>{performance.now=()=>t}",seconds*1000)
        page.wait_for_timeout(150)
    def star_peaks(seconds):
        at(seconds)
        return page.locator('#sk-stars').evaluate("""el=>{
            const w=el.width,h=el.height
            const pixels=el.getContext('2d').getImageData(0,0,w,h).data
            const points=[[998,25],[1330,124],[974,105],[1318,18],[1008,74]]
            const peaks=[0,0,0,0,0,0]
            for(let i=3;i<pixels.length;i+=4){
                if(!pixels[i])continue
                const x=((i-3)/4%w+.5)*1600/w,y=(Math.floor(i/4/w)+.5)*1600/w
                const n=points.findIndex(([a,b])=>Math.hypot(a-x,b-y)<20)
                peaks[n+1]=Math.max(peaks[n+1],pixels[i])
            }
            return peaks
        }""")
    def sparse_stars():
        for i,second in enumerate([1.7,5.75,10.5,14.9,19.95]):
            peaks=star_peaks(second)
            assert peaks[0]==0 and peaks[i+1]>80 and sum(p>40 for p in peaks)==1,peaks
        quiet=star_peaks(22)
        assert quiet[0]==0 and all(0<p<40 for p in quiet[1:]),quiet
        assert star_peaks(22.7)==quiet
        page.evaluate("()=>{performance.now=realNow}")
    def check_water(legacy_style):
        page.evaluate("""style=>{
            dispose()
            localStorage.setItem('shittim-v2',JSON.stringify({...saved(),waterStyle:style}))
            mount()
        }""",legacy_style)
        ready()
        assert page.locator('#sk-water').count()==1
        hide=page.add_style_tag(content='#sk-water,#sk-stars{visibility:hidden!important}')
        base=compare()
        hide.evaluate('el=>el.remove()')
        assert not base['wall'] and not base['sky'] and base['pool']>400,base
        page.evaluate("option('effectStrength',45)")
        assert 'waterStyle' not in page.evaluate('saved()')
    check_water('original')
    sparse_stars()
    page.evaluate("option('lightClouds',true)")
    hide=page.add_style_tag(content='#sk-stars{visibility:hidden!important}')
    at(0)
    moving=compare(25)
    page.evaluate("()=>{performance.now=realNow}")
    assert not moving['sky'] and moving['clouds']>500 and not moving['wall'],moving
    hide.evaluate('el=>el.remove()')
    page.screenshot(path=out/'sk-effects-night.png')
    def layer(selector):
        return page.locator(selector).evaluate("""el=>{
            const {width:w,height:h}=el
            const data=el.getContext('2d').getImageData(0,0,w,h).data
            let visible=0,peak=0,total=0
            for(let i=3;i<data.length;i+=4){
                if(data[i]>32)visible++
                peak=Math.max(peak,data[i])
                total+=data[i]
            }
            return {visible,peak,total,pointer:getComputedStyle(el).pointerEvents}
        }""")
    at(1.7)
    soft=[layer(selector) for selector in ['#sk-stars','#sk-water']]
    assert 80<soft[0]['peak']<120 and 30<soft[1]['peak']<90,soft
    page.evaluate("option('effectStrength',100)")
    page.wait_for_timeout(180)
    for i,selector in enumerate(['#sk-stars','#sk-water']):
        full=layer(selector)
        assert .40<soft[i]['total']/full['total']<.50,(soft,full)
        assert full['pointer']=='none' and full['visible']>(5 if i==0 else 80),full
    for selector in ['#sk-stars','#sk-water']:
        at(1.7)
        before=page.locator(selector).evaluate('el=>el.toDataURL()')
        at(3.9)
        assert before!=page.locator(selector).evaluate('el=>el.toDataURL()')
    page.evaluate("()=>{performance.now=realNow}")
    page.evaluate("option('effectStrength',0)")
    assert not page.locator('#sk-water,#sk-stars').count()
    page.evaluate("option('effectStrength',45)")
    assert page.evaluate("saved().effectStrength===45")
    page.evaluate("window.oldRoom=document.querySelector('#sk-scene');option('motion',false)")
    assert page.locator('#sk-water,#sk-stars').count()==0
    page.wait_for_timeout(180)
    paused=compare()
    assert not any(paused.values()),paused
    page.evaluate("option('motion',true)")
    assert page.evaluate("oldRoom===document.querySelector('#sk-scene')")
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_selector('#sk-stars,#sk-water',state='detached')
    page.wait_for_timeout(180)
    paused=compare()
    assert not any(paused.values()),paused
    page.emulate_media(reduced_motion='no-preference')
    page.wait_for_selector('#sk-stars')
    page.evaluate("option('sky','day')")
    ready()
    assert not page.locator('#sk-stars').count()
    page.screenshot(path=out/'sk-effects-day.png')
    page.evaluate("option('lightClouds',false)")
    check_water('before')
    page.evaluate("option('sky','dusk');option('duskTime',1170)")
    assert not page.locator('#sk-stars').count()
    page.evaluate("option('duskTime',1259)")
    page.wait_for_selector('#sk-stars')
    page.evaluate("option('sky','night');option('home','static')")
    page.wait_for_selector('#sk-stars')
    assert not page.locator('#sk-scene').count()
    page.evaluate("document.querySelector('.a_root').dataset.phase='active'")
    page.wait_for_selector('#sk-stars,#sk-water',state='detached')
    page.evaluate("option('workspaceWater',true)")
    page.wait_for_selector('#sk-stars')
    page.evaluate("option('workspace','native')")
    assert not page.locator('#sk-stars,#sk-water').count()
    page.evaluate("option('workspace','static');option('enabled',false)")
    assert not page.locator('#sk-stars,#sk-water').count()
    page.evaluate("option('enabled',true);dispose()")
    assert not page.locator('#sk-stars,#sk-water').count()
    page.close()
