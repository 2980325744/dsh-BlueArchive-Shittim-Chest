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

def check_project_assets():
    assets=base/'src/assets'
    build=(base/'build.mjs').read_text(encoding='utf8')
    installer=(base/'install.ps1').read_text(encoding='utf8')
    assert "assets=join(source,'assets')" in build
    assert 'SHITTIM_' not in build+installer
    assert not re.search(r'\b[A-Za-z]:[/\\]',build+installer)
    for name in ('FX_TEX_Triangle_02_1.png','Tran_Shitim_Icon.png','voice.pak'):
        assert (assets/name).is_file(),name
    for name in ('arona_spr','NP0035_spr','arona_workpage_daytime_2','arona_workpage_nighttime_2'):
        atlas=assets/'spine'/f'{name}.atlas'
        assert atlas.is_file() and atlas.with_suffix('.skel').is_file()
        pages=re.findall(r'(?m)^([^\s].*\.png)\s*$',atlas.read_text(encoding='utf8'))
        assert pages
        for page in pages:
            assert (atlas.parent/page.strip()).is_file(),page

def check_discovery_metadata():
    package=base/'dist'
    manifest=json.loads((package/'package.json').read_text(encoding='utf8'))
    published=json.loads((base/'package.json').read_text(encoding='utf8'))
    lock=json.loads((base/'package-lock.json').read_text(encoding='utf8'))
    package_name='dsh-bluearchive-shittim-chest'
    assert published['name']==package_name
    assert lock['name']==lock['packages']['']['name']==package_name
    assert published['version']=='0.6.3'
    assert manifest['version']==published['version']==lock['version']==lock['packages']['']['version']
    expected_keywords={'dsh-plugin','deepseek-harness','碧蓝档案','Blue Archive','BlueArchive','什亭之匣','Shittim Chest','阿罗娜','Arona','普拉纳','Plana','主题','动态壁纸','昼夜切换','theme'}
    assert expected_keywords.issubset(set(manifest.get('keywords',[]))), 'Plugin search keywords are incomplete'
    assert manifest['name']==package_name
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
    assert package_name in readme and 'dsh-shittim-local' in readme
    assert (package/'README.md').read_text(encoding='utf8')==readme
    assert f'id: {package_name}' in (package/'cordis.patch.yml').read_text(encoding='utf8')
    assert f'name: {package_name}' in (package/'cordis.patch.yml').read_text(encoding='utf8')
    assert f'load({{id:"{package_name}"' in (package/'client.js').read_text(encoding='utf8')
    assert f"key:'{package_name}'" in (package/'client.js').read_text(encoding='utf8')
    assert f"key:'{package_name}'" in (base/'client.js').read_text(encoding='utf8')
    index=json.loads((base/'index.json').read_text(encoding='utf8'))
    assert index['format']==1
    entry,=index['plugins']
    assert entry['name']==manifest['name']
    assert [v['version'] for v in entry['versions']]==[manifest['version']]
    repo=manifest['repository']['url'].removeprefix('git+').removesuffix('.git')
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
    assert len(previews)==len(set(previews))==9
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

def check_voices(browser):
    client=(base/'dist/client.js').read_text(encoding='utf8')
    data,_=json.JSONDecoder().raw_decode(client,client.rindex('{"ja":{'))
    ids=set(data['ja'])
    assert len(ids)==84 and ids==set(data['subtitles'])
    for role,groups in data['foreground'].items():
        for pool in groups.values():
            for entry in pool:
                for key in entry if isinstance(entry,list) else [entry]:
                    code=data['expressions'][key]
                    assert code.isdigit() and len(code)==2
                    if role=='arona':
                        assert 1<=int(code)<=32 and code not in ('17','29','30'),(key,code)
                    else:
                        assert 0<=int(code)<=20 and code!='13',(key,code)
    assert data['expressions']['NP0035_Work_Talk_4']=='11'
    assert all(text.strip() for text in data['subtitles'].values())
    assert [len(data['rooms'][key]) for key in ('day','night')]==[8,7]
    used=set()
    for group in [*data['foreground'].values(),*data['rooms']['day'].values(),*data['rooms']['night'].values()]:
        for pool in group.values():
            for entry in pool:
                used.update(entry if isinstance(entry,list) else [entry])
    assert used==ids,used^ids
    probe=browser.new_page()
    durations=probe.evaluate("""async clips=>{
      const context=new OfflineAudioContext(1,1,44100)
      return Promise.all(Object.values(clips).map(async src=>{
        const bytes=Uint8Array.from(atob(src.split(',')[1]),c=>c.charCodeAt(0))
        return (await context.decodeAudioData(bytes.buffer)).duration
      }))
    }""",data['ja'])
    assert min(durations)>0
    probe.clock.install()
    probe.set_content('<canvas></canvas>')
    probe.add_script_tag(path=base/'src/voice.js')
    data['ja']={key:key for key in ids}
    probe.evaluate("""data=>{
      window.historyIds=[]
      window.Audio=class {
        constructor(id){this.id=id;this.currentTime=2}
        play(){
          if(window.current)throw Error('Overlapping audio')
          window.current=this
          historyIds.push(this.id)
          this.onplaying()
          return Promise.resolve()
        }
        pause(){window.current=null}
      }
      window.finish=()=>{const clip=window.current;window.current=null;clip.onended()}
      window.settings={enabled:true,voice:true,sceneVoice:true,voiceIdle:'15',subtitles:true}
      window.voice=classroomVoice(data,settings)
      window.room={sky:'night',pose:{id:'03'},canvas:document.querySelector('canvas'),host:document.body}
      voice.enter(room)
      finish()
      finish()
      finish()
    }""",data)
    assert probe.evaluate('historyIds')==['Arona_Work_PlanaWatchSky_In_1_1','NP0035_Work_PlanaWatchSky_In_1_2','Arona_Work_PlanaWatchSky_In_1_3']
    probe.clock.fast_forward(14000)
    assert probe.locator('#sk-subtitle').count()==0
    probe.clock.fast_forward(1100)
    assert probe.locator('#sk-subtitle span').inner_text()=='那边怎么样？'
    probe.evaluate('finish()')
    assert probe.locator('#sk-subtitle b').inner_text()=='普拉纳'
    probe.evaluate("settings.voiceIdle='0';voice.refresh();finish()")
    probe.clock.fast_forward(60000)
    assert probe.evaluate('historyIds.length')==5
    probe.evaluate("settings.voiceIdle='15';voice.refresh();window.speech=[];room.front={role:'plana',reactions:{speech:(...event)=>speech.push(event)}};voice.wake('plana')")
    assert probe.evaluate('current.id')=='NP0035_Work_PlanaWatchSky_Exit_1'
    probe.evaluate("voice.greet('plana')")
    assert probe.evaluate('current.id')=='NP0035_Work_PlanaWatchSky_Exit_1'
    probe.evaluate('finish()')
    assert probe.evaluate('current.id').startswith('NP0035_Work_In_')
    probe.evaluate("voice.reply('plana');voice.reply('plana')")
    a,b=probe.evaluate('historyIds.slice(-2)')
    assert a!=b and all(key.startswith('NP0035_Work_Talk_') for key in (a,b))
    assert probe.evaluate('speech.at(-1)')==['playing',data['expressions'][b]]
    probe.evaluate('current.onpause()')
    assert probe.evaluate('speech.at(-1)[0]')=='pause'
    probe.evaluate('current.onplaying();finish()')
    assert probe.evaluate('speech.at(-1)[0]')=='end'
    probe.evaluate('room.front=null;voice.back()')
    probe.clock.fast_forward(15500)
    assert probe.evaluate('current.id')=='Arona_Work_PlanaWatchSky_Talk_1_1'
    probe.evaluate('settings.sceneVoice=false;voice.refresh()')
    assert probe.evaluate('current') is None
    probe.evaluate('settings.sceneVoice=true;voice.refresh();voice.leave()')
    probe.clock.fast_forward(60000)
    assert probe.evaluate('current') is None and probe.locator('#sk-subtitle').count()==0
    probe.evaluate("""()=>{
      const play=Audio.prototype.play
      Audio.prototype.play=function(){
        Audio.prototype.play=play
        return Promise.reject(new DOMException('Blocked','NotAllowedError'))
      }
      voice.enter(room)
    }""")
    assert probe.evaluate('current') is None
    probe.mouse.click(10,10)
    assert probe.evaluate('current.id')=='Arona_Work_PlanaWatchSky_In_1_1'
    probe.evaluate("""()=>{
      Object.defineProperty(document,'hidden',{value:true,configurable:true})
      voice.refresh()
    }""")
    assert probe.evaluate('current') is None and probe.locator('#sk-subtitle').count()==0
    probe.evaluate('delete document.hidden;voice.refresh()')
    probe.clock.fast_forward(16000)
    assert probe.evaluate('current.id')=='Arona_Work_PlanaWatchSky_Talk_1_1'
    probe.evaluate('voice.leave()')
    probe.close()

def check_duty_gaze(probe,role):
    canvas=probe.locator('#sk-duty')
    box=canvas.bounding_box()
    probe.evaluate("""()=>{
      duty.state.timeScale=0
      const head=duty.skeleton.findBone('Head_Rot')
      const tip=duty.skeleton.findBone('B_Hair_02e')
      window.face=()=>{
        const [l,r]=['L_Eye_01','R_Eye_01'].map(name=>duty.skeleton.findSlot(name).bone)
        return [head.worldX,head.worldY,(l.worldX+r.worldX)/2-head.worldX,(l.worldY+r.worldY)/2-head.worldY,
          head.getWorldRotationX(),tip?.worldX??0]
      }
      const hair=duty.role==='arona'?['F_Hair_02','Head_Hair_03','B_R_Hair_01']:['F_Hair_02','B_L_Hair_04','R_Hair_044']
      const hairPose=()=>hair.flatMap(name=>{
        const slot=duty.skeleton.findSlot(name),mesh=slot.attachment
        const points=new Float32Array(mesh.worldVerticesLength)
        mesh.computeWorldVertices(slot,0,points.length,points,0,2)
        const local=[]
        for(let i=0;i<points.length;i+=2){
          const p=head.worldToLocal({x:points[i],y:points[i+1]})
          local.push(p.x,p.y)
        }
        return local
      })
      const initial=hairPose()
      window.hairError=()=>Math.max(...hairPose().map((n,i)=>Math.abs(n-initial[i])))
      window.rest=face()
    }""")
    x=box['x']+box['width']*.5
    y=box['y']+box['height']*.24
    for name,px,py,axis,sign in [('left',x-180,y,0,-1),('right',995,y,0,1),('up',x,y-240,1,1),('down',x,695,1,-1)]:
        probe.mouse.move(px,py)
        probe.wait_for_function("""([axis,sign])=>{
          const v=face()
          return (v[axis]-rest[axis])*sign>4&&(v[axis+2]-rest[axis+2])*sign>2
        }""",arg=[axis,sign],timeout=2000)
        if name=='left':
            probe.wait_for_timeout(650)
            assert probe.evaluate("Math.abs(face()[0]-rest[0])<12"), f'{role} head drifted'
            assert probe.evaluate("face()[4]-rest[4]>2"), f'{role} head did not tilt'
            if role=='plana':
                assert probe.evaluate("Math.abs(face()[5]-rest[5])<15"), 'Long hair swung rigidly with the head'
        slip=probe.evaluate('hairError()')
        assert slip<.1, f'{role} hair slipped {slip:.2f} units relative to the head looking {name}'
        assert canvas.bounding_box()==box
    centered='face().every((n,i)=>Math.abs(n-rest[i])<.1)&&hairError()<.1'
    probe.evaluate("window.dispatchEvent(new Event('blur'))")
    probe.wait_for_function(centered,timeout=2000)
    probe.mouse.move(25,25)
    probe.wait_for_function("face()[0]<rest[0]-3",timeout=2000)
    probe.emulate_media(reduced_motion='reduce')
    probe.wait_for_function(centered,timeout=1500)
    probe.mouse.move(995,10)
    probe.emulate_media(reduced_motion='no-preference')
    probe.wait_for_timeout(180)
    assert probe.evaluate(centered)
    probe.mouse.move(30,30)
    probe.wait_for_function("face()[0]<rest[0]-3",timeout=2000)
    probe.evaluate("sync(host,'day',null,false,false,duty.role,false)")
    probe.mouse.move(995,690)
    probe.wait_for_timeout(180)
    assert probe.evaluate(centered)
    probe.evaluate("duty.state.timeScale=1;sync(host,'day',null,false,false,duty.role,true)")
    probe.mouse.move(30,30)
    probe.wait_for_function("face()[0]<rest[0]-3&&hairError()>1",timeout=2500)


def check_duty_models(browser):
    client=(base/'dist/client.js').read_text(encoding='utf8')
    models,_=json.JSONDecoder().raw_decode(client,client.index('{"triangle":'))
    runtime=client[client.index('var spine='):client.index('function customizeBoot(')]
    probe=browser.new_page(viewport={'width':1000,'height':700},reduced_motion='no-preference')
    probe.on('pageerror',lambda error:errors.append(str(error)))
    probe.set_content('<style>body{margin:0}#host{position:relative;height:700px}canvas{position:absolute}</style><div id="host"></div>')
    probe.add_script_tag(content=runtime)
    probe.add_script_tag(path=base/'src/expressions.js')
    probe.add_script_tag(path=base/'src/scene.js')
    probe.evaluate("""models=>{
      window.levels={arona:null,plana:null}
      window.settings={expressionMode:'natural',expressionAuto:true}
      window.sync=classroom(models,{setDuty(item){window.duty=item},mouth(role){return levels[role]}},settings)
      window.host=document.querySelector('#host')
      window.mouthSlot=()=>duty.skeleton.findSlot(duty.role==='arona'?'Mouse_01':'Mouth_01')
      window.mouthScale=()=>[mouthSlot().bone.scaleX,mouthSlot().bone.scaleY]
      window.mouthSize=()=>{
        const slot=mouthSlot(),attachment=slot.attachment
        const points=new Float32Array(attachment.worldVerticesLength)
        attachment.computeWorldVertices(slot,0,points.length,points,0,2)
        const xs=[],ys=[]
        for(let i=0;i<points.length;i+=2){xs.push(points[i]);ys.push(points[i+1])}
        return {width:Math.max(...xs)-Math.min(...xs),height:Math.max(...ys)-Math.min(...ys)}
      }
    }""",models)
    for role,closed in (('arona','Mouse_01'),('plana','Mouth_01')):
        probe.evaluate("role=>sync(host,'day',null,false,false,role,true)",role)
        probe.wait_for_selector(f'#sk-duty[data-role={role}][data-ready]',timeout=6000)
        assert probe.evaluate('Number.isFinite(duty.gaze.head.worldX)&&Number.isFinite(duty.gaze.head.worldY)'), f'{role} head has invalid coordinates on entry'
        check_duty_gaze(probe,role)
        probe.evaluate("duty.state.timeScale=0;sync(host,'day',null,false,false,duty.role,false)")
        assert probe.evaluate('mouthSlot().attachment.name')==closed
        closed_scale=probe.evaluate('mouthScale()')
        probe.evaluate('role=>{levels[role]=.25;duty.resize()}',role)
        probe.wait_for_timeout(150)
        assert probe.evaluate('mouthSlot().attachment.name')!=closed, f'{role} keeps its mouth closed while speaking'
        small=probe.evaluate('mouthSize()')
        probe.evaluate('role=>levels[role]=.9',role)
        probe.wait_for_timeout(180)
        large=probe.evaluate('mouthSize()')
        assert large['height']>small['height']*1.6, f'{role} mouth does not open vertically: {small} -> {large}'
        assert abs(large['width']-small['width'])<(large['height']-small['height'])*.4, f'{role} mouth stretches sideways: {small} -> {large}'
        probe.screenshot(path=out/f'sk-lipsync-{role}-open.png')
        probe.evaluate('role=>levels[role]=0',role)
        probe.wait_for_timeout(220)
        assert probe.evaluate('mouthSlot().attachment.name')==closed
        assert probe.evaluate('mouthScale()')==closed_scale
        probe.evaluate('role=>levels[role]=.9',role)
        probe.wait_for_timeout(150)
        probe.emulate_media(reduced_motion='reduce')
        probe.wait_for_timeout(150)
        assert probe.evaluate('mouthSlot().attachment.name')==closed
        assert probe.evaluate('mouthScale()')==closed_scale
        probe.emulate_media(reduced_motion='no-preference')
        probe.wait_for_timeout(150)
        assert probe.evaluate('mouthSlot().attachment.name')!=closed
        probe.evaluate('role=>levels[role]=null',role)
        probe.wait_for_timeout(120)
        assert probe.evaluate('mouthSlot().attachment.name')==closed
        assert probe.evaluate('mouthScale()')==closed_scale
        probe.screenshot(path=out/f'sk-lipsync-{role}-closed.png')
        check_expression_transitions(probe,role)
        check_expression_models(probe,role)
    probe.evaluate('sync(null)')
    assert probe.locator('canvas').count()==0
    probe.close()


def check_expression_transitions(probe,role):
    samples=probe.evaluate("""role=>{
      const key=role==='arona'?'fixedArona':'fixedPlana'
      const draw=duty.renderer.drawSkeleton
      const idle=duty.state.getCurrent(0)
      let now=performance.now(),cover
      performance.now=()=>now
      duty.state.timeScale=1
      settings.expressionMode='fixed'
      duty.renderer.drawSkeleton=function(model,...args){
        const layers=model.drawOrder.filter(s=>s.data.name==='R_Eye_Cover_01'&&s.attachment)
        cover=layers.reduce((sum,s)=>sum+s.color.a,0)
        if(model.drawOrder.filter(s=>s.data.name==='Head_01').length!==1)throw Error('Head duplicated')
        return draw.call(this,model,...args)
      }
      function frame(id,ms=32){
        settings[key]=id
        now+=ms
        duty.resize()
        if(duty.state.getCurrent(0)!==idle)throw Error('Idle restarted')
        return cover
      }
      try{
        const frames=id=>Array.from({length:11},()=>frame(id))
        frames('01')
        const close=frames('99'),open=frames('01')
        frame('99')
        frame('99')
        const before=frame('99'),after=frame('01',0)
        const back=frames('01')
        return {close,open,before,after,back}
      }finally{
        delete performance.now
        duty.renderer.drawSkeleton=draw
        duty.resize()
      }
    }""",role)
    for values in (samples['close'],samples['open'][::-1]):
        assert min(values)<.15 and max(values)>.99 and values==sorted(values),(role,values)
        assert len([v for v in values if .01<v<.99])>=3,(role,values)
    assert 0<samples['before']<1 and abs(samples['before']-samples['after'])<.02,(role,samples)
    assert samples['back'][-1]==0,(role,samples)
    probe.emulate_media(reduced_motion='reduce')
    probe.wait_for_function('duty.paused')
    assert probe.evaluate("""role=>{
        settings[role==='arona'?'fixedArona':'fixedPlana']='99'
        duty.resize()
        return !!duty.skeleton.findSlot('R_Eye_Cover_01').attachment&&!duty.frame
    }""",role)
    probe.emulate_media(reduced_motion='no-preference')
    probe.wait_for_function('!duty.paused')


def check_expression_models(probe,role):
    results=probe.evaluate("""role=>{
      const slot=mouthSlot(),key=role==='arona'?'fixedArona':'fixedPlana'
      const count=role==='arona'?32:20
      const ids=Array.from({length:count+(role==='arona'?0:1)},(_,i)=>String(i+(role==='arona'?1:0)).padStart(2,'0')).concat('99')
      const bounds=duty.canvas.getBoundingClientRect()
      const signature=()=>[slot.attachment.name,...mouthScale(),duty.skeleton.findSlot('R_Eye_01').attachment?.name]
      const errors=[]
      let now=performance.now()
      performance.now=()=>now
      function advance(count=1){
        for(let i=0;i<count;i++){now+=80;duty.resize()}
      }
      settings.expressionMode='fixed'
      duty.state.timeScale=1
      for(const id of ids){
        settings[key]=id
        advance(4)
        duty.state.timeScale=0
        const actual=duty.state.getCurrent(3)?.animation.name
        if(actual!==id||duty.canvas.dataset.expression!==id)errors.push([id,'expression',actual])
        const rest=signature()
        levels[role]=.23
        advance()
        const small=mouthSize()
        levels[role]=.96
        advance()
        const large=mouthSize()
        const vertical=large.height-small.height
        if(!(vertical>1&&Math.abs(large.width-small.width)<vertical*.45))errors.push([id,'mouth',small,large])
        levels[role]=0
        advance(3)
        const closed=role==='arona'?[1,6,7,8,10]:[1,2,3,5,6,9,10,11]
        if(!closed.includes(Number(slot.attachment.name.slice(-2))))errors.push([id,'silence',slot.attachment.name])
        levels[role]=null
        advance()
        if(String(signature())!==String(rest))errors.push([id,'restore',rest,signature()])
        const box=duty.canvas.getBoundingClientRect()
        if(box.width!==bounds.width||box.height!==bounds.height||box.x!==bounds.x||box.y!==bounds.y)errors.push([id,'box'])
        duty.state.timeScale=1
      }
      settings.expressionMode='off'
      advance(5)
      if(duty.state.getCurrent(3)||duty.canvas.dataset.expression)errors.push(['track not cleared'])
      settings.expressionMode='natural'
      delete performance.now
      duty.resize()
      return errors
    }""",role)
    assert not results,(role,results)
    probe.evaluate("""role=>{
      settings.expressionMode='fixed'
      settings[role==='arona'?'fixedArona':'fixedPlana']='01'
      duty.resize()
      window.faceSlots=()=>duty.skeleton.slots.filter(s=>/Eye_Cover|Eyebrows|Mouth|Mouse|Flush|halo_normal/i.test(s.data.name)).map(s=>s.attachment?.name)
    }""",role)
    probe.wait_for_function('!duty.blend')
    rest=probe.evaluate('faceSlots()')
    box=probe.locator('#sk-duty').bounding_box()
    probe.mouse.move(box['x']+box['width']*.52,box['y']+box['height']*.23)
    probe.mouse.down()
    probe.wait_for_selector('#sk-duty[data-animation=Pat_01_M]')
    assert rest==probe.evaluate('faceSlots()'),f'{role} head pat overrides the fixed face'
    probe.mouse.up()
    probe.wait_for_selector('#sk-duty[data-animation=Idle_01]')
    probe.evaluate("settings.expressionMode='natural'")


def check_speech_rendering(browser):
    client=(base/'dist/client.js').read_text(encoding='utf8')
    models,_=json.JSONDecoder().raw_decode(client,client.index('{"triangle":'))
    voices,_=json.JSONDecoder().raw_decode(client,client.rindex('{"ja":{'))
    runtime=client[client.index('var spine='):client.index('function customizeBoot(')]
    probe=browser.new_page(viewport={'width':1000,'height':700},reduced_motion='no-preference')
    failures=[]
    probe.on('pageerror',lambda error:failures.append(str(error)))
    probe.set_content('<style>body{margin:0}#host{position:relative;height:700px}canvas{position:absolute}button{position:absolute;z-index:2}</style><div id="host"><button>播放语音</button></div>')
    probe.add_script_tag(content=runtime)
    probe.add_script_tag(path=base/'src/expressions.js')
    probe.add_script_tag(path=base/'src/voice.js')
    probe.add_script_tag(path=base/'src/scene.js')
    probe.evaluate("""({models,voices})=>{
      window.settings={enabled:true,voice:true,voiceLipsync:true,subtitles:false,sceneVoice:false,voiceIdle:'0'}
      const OriginalAudio=Audio
      window.Audio=class extends OriginalAudio {
        constructor(src){super(src);window.clip=this}
      }
      window.voice=classroomVoice(voices,settings)
      const setDuty=voice.setDuty
      voice.setDuty=item=>{window.duty=item;setDuty(item)}
      window.sync=classroom(models,voice)
      window.host=document.querySelector('#host')
      document.querySelector('button').onclick=()=>voice.reply(duty.role)
      window.mouthSlot=()=>duty.skeleton.findSlot(duty.role==='arona'?'Mouse_01':'Mouth_01')
      window.speaking=()=>!!duty.mouth.base&&mouthSlot().bone.scaleX<duty.mouth.base.scaleX
      window.restMouth=()=>duty.state.getCurrent(3).animation.timelines.find(t=>t.slotIndex===mouthSlot().data.index&&t.attachmentNames).attachmentNames[0]
    }""",{'models':models,'voices':voices})
    for role,closed in (('arona','Mouse_01'),('plana','Mouth_01')):
        probe.evaluate("role=>sync(host,'day',null,false,false,role,false)",role)
        probe.wait_for_selector(f'#sk-duty[data-role={role}][data-ready]',timeout=6000)
        assert probe.evaluate('mouthSlot().attachment.name')==closed
        probe.locator('button').click()
        probe.wait_for_function('speaking()',timeout=4000)
        probe.wait_for_selector('#sk-duty[data-reaction=voice]',timeout=1500)
        assert probe.locator('#sk-subtitle').count()==0
        probe.evaluate('settings.voiceLipsync=false;voice.refresh()')
        probe.wait_for_function('!duty.mouth.base&&mouthSlot().attachment.name===restMouth()',timeout=1000)
        assert probe.evaluate('!clip.paused')
        probe.evaluate('settings.voiceLipsync=true;voice.refresh()')
        probe.wait_for_function('speaking()',timeout=3000)
        probe.evaluate('clip.pause()')
        probe.wait_for_selector('#sk-duty[data-reaction=voice]',state='detached',timeout=1500)
        probe.wait_for_function('closed=>mouthSlot().attachment.name===closed',arg=closed,timeout=1000)
        probe.evaluate('clip.play()')
        probe.wait_for_selector('#sk-duty[data-reaction=voice]',timeout=1500)
        probe.wait_for_function('speaking()',timeout=3000)
        probe.evaluate('clip.currentTime=clip.duration-.03')
        probe.wait_for_function('clip.ended',timeout=2000)
        probe.wait_for_function('closed=>mouthSlot().attachment.name===closed',arg=closed,timeout=1000)
        probe.locator('button').click()
        probe.wait_for_function('speaking()',timeout=4000)
        probe.evaluate('settings.voice=false;voice.refresh()')
        probe.wait_for_function('closed=>mouthSlot().attachment.name===closed',arg=closed,timeout=1000)
        assert probe.evaluate('clip.paused')
        probe.evaluate('settings.voice=true')
    probe.evaluate("""()=>{
      window.foregroundEvents=[]
      window.foreground={role:'arona',reactions:{speech:(event,id)=>foregroundEvents.push([event,id])}}
      voice.enter({canvas:{getAnimations:()=>[]},host,sky:'day',pose:{id:'00'},front:foreground})
      voice.greet('arona')
    }""")
    probe.wait_for_function("()=>foregroundEvents.some(([event])=>event==='playing')",timeout=4000)
    assert probe.evaluate("foregroundEvents.some(([event,id])=>event==='playing'&&['02','03','20','31','32'].includes(id))"),probe.evaluate('foregroundEvents')
    probe.evaluate('voice.leave()')
    probe.evaluate('sync(null)')
    assert probe.locator('canvas,#sk-subtitle').count()==0
    assert failures==[],failures
    probe.close()


def check_lipsync(browser):
    client=(base/'dist/client.js').read_text(encoding='utf8')
    data,_=json.JSONDecoder().raw_decode(client,client.rindex('{"ja":{'))
    probe=browser.new_page(reduced_motion='no-preference')
    probe.set_content('<button>播放</button><canvas></canvas>')
    probe.add_script_tag(path=base/'src/voice.js')
    probe.evaluate("""data=>{
      window.voiceData=data
      window.settings={enabled:true,voice:true,voiceLipsync:true,sceneVoice:false,voiceIdle:'0',subtitles:false}
      const OriginalAudio=Audio
      window.Audio=class extends OriginalAudio {
        constructor(src){super(src);window.clip=this}
      }
      window.voice=classroomVoice(data,settings)
      Math.random=()=>0
      window.role='arona'
      window.duty={canvas:document.querySelector('canvas'),host:document.body,role}
      voice.setDuty(duty)
      document.querySelector('button').onclick=()=>voice.reply(role)
    }""",data)
    assert probe.evaluate("typeof voice.mouth==='function'"), 'Voice playback has no audio-driven mouth levels'
    for role in ('arona','plana'):
        probe.evaluate("role=>{window.role=role;voice.setDuty({...duty,role})}",role)
        probe.locator('button').click()
        probe.wait_for_function('role=>voice.mouth(role)>.2',arg=role,timeout=5000)
        assert probe.evaluate('role=>voice.mouth(role)', 'plana' if role=='arona' else 'arona') is None
        levels=probe.evaluate("""async role=>{
          const levels=[]
          for(let i=0;i<20;i++){
            levels.push(voice.mouth(role))
            await new Promise(resolve=>setTimeout(resolve,30))
          }
          return levels
        }""",role)
        assert max(level for level in levels if level is not None)>.2,levels
        assert len({round(level,2) for level in levels if level is not None})>=3,levels
        points=probe.evaluate("""async()=>{
          const bytes=Uint8Array.from(atob(clip.src.split(',')[1]),c=>c.charCodeAt(0))
          const decoded=await new OfflineAudioContext(1,1,24000).decodeAudioData(bytes.buffer)
          const samples=decoded.getChannelData(0),step=Math.round(decoded.sampleRate/60)
          const frames=[]
          for(let i=0;i+step<=samples.length;i+=step){
            let energy=0
            for(let j=i;j<i+step;j++)energy+=samples[j]*samples[j]
            frames.push(Math.sqrt(energy/step))
          }
          const loud=Math.max(...frames),quiet=Math.min(...frames)
          return {loud:(frames.indexOf(loud)+.1)/60,quiet:(frames.indexOf(quiet)+.1)/60}
        }""")
        assert probe.evaluate('({role,time})=>{clip.currentTime=time;return voice.mouth(role)}',{'role':role,'time':points['loud']})>.2
        assert probe.evaluate('({role,time})=>{clip.currentTime=time;return voice.mouth(role)}',{'role':role,'time':points['quiet']})<.1
        probe.evaluate('settings.voiceLipsync=false;voice.refresh()')
        assert probe.evaluate('role=>voice.mouth(role)',role) is None
        assert probe.evaluate('!clip.paused')
        probe.evaluate('settings.voiceLipsync=true;clip.muted=true')
        assert probe.evaluate('role=>voice.mouth(role)',role) is None
        probe.evaluate('clip.muted=false;clip.volume=0')
        assert probe.evaluate('role=>voice.mouth(role)',role) is None
        probe.evaluate('clip.volume=1')
        probe.emulate_media(reduced_motion='reduce')
        assert probe.evaluate('role=>voice.mouth(role)',role) is None
        probe.emulate_media(reduced_motion='no-preference')
        probe.locator('button').click()
        probe.wait_for_function('clip.readyState>=2&&!clip.paused',timeout=3000)
        probe.evaluate('()=>{clip.currentTime=clip.duration-.03;return clip.play()}')
        probe.wait_for_function('clip.ended',timeout=2000)
        assert probe.evaluate('role=>voice.mouth(role)',role) is None
        probe.locator('button').click()
        probe.wait_for_function('role=>voice.mouth(role)>.1',arg=role,timeout=5000)
        probe.evaluate('settings.voice=false;voice.refresh()')
        assert probe.evaluate('clip.paused')
        assert probe.evaluate('role=>voice.mouth(role)',role) is None
        probe.evaluate('settings.voice=true')
    probe.evaluate('voice.setDuty(null)')
    assert probe.locator('#sk-subtitle').count()==0
    probe.close()


def interaction_page(browser):
    page=browser.new_page(viewport={'width':1100,'height':750},reduced_motion='no-preference')
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((base/'dist').as_uri()+'/')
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
    page.add_script_tag(path=base/'src/expressions.js')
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


check_project_assets()
check_discovery_metadata()
check_overviews()
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader','--disable-audio-output'])
    check_drag_and_size(browser)
    check_expression_rules(browser)
    check_expression_interactions(browser)
    check_expression_gallery(browser)
    check_lipsync(browser)
    check_duty_models(browser)
    check_speech_rendering(browser)
    check_voices(browser)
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
    page.wait_for_selector('[data-sk-interaction="leaving"]',timeout=3500)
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
