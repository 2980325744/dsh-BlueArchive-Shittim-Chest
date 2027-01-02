import json
from .shared import base,locales,interaction_page,out


def check_sound(browser):
    page=interaction_page(browser)
    page.evaluate("""()=>{
        window.played=[]
        const play=HTMLMediaElement.prototype.play
        HTMLMediaElement.prototype.play=function(){
            played.push(this)
            return play.call(this)
        }
        panel.style.display='block'
    }""")
    master=page.locator('input[name=soundEnabled]')
    music=page.locator('input[name=bgm]')
    assert master.count()==1 and master.is_checked()
    assert not music.is_checked() and not page.locator('input[name=voice]').is_checked()
    assert page.evaluate('played.length')==0
    music.check()
    page.wait_for_function('played.length===1&&played[0].currentTime>0')
    assert page.evaluate("""()=>{
        window.track=played[0]
        return track.loop&&track.src.startsWith('data:audio/mpeg;base64,')&&track.duration>90&&track.duration<100
    }""")
    page.wait_for_function('Math.abs(track.volume-.4)<.01')
    page.evaluate("option('bgmVolume',65);option('voice',true)")
    page.wait_for_function("Math.abs(track.volume-.65)<.01")
    page.screenshot(path=out/'sk-sound.png')
    page.locator('#sk-duty').press('Enter')
    page.wait_for_selector('#sk-subtitle')
    page.wait_for_function("!track.paused&&track.volume<.27")
    page.evaluate("window.line=played.at(-1)")
    assert page.evaluate("!line.paused&&line!==track")
    master.uncheck()
    assert page.evaluate("track.paused&&line.paused&&!saved().soundEnabled&&saved().bgm&&saved().voice&&saved().bgmVolume===65")
    assert not page.locator('#sk-subtitle').count()
    page.locator('#sk-duty').press('Enter')
    page.evaluate("option('sceneVoice',true);option('nightPose','01-11');option('sky','night');document.querySelector('.a_root').dataset.phase='hero'")
    page.wait_for_selector('#sk-scene[data-ready]')
    page.wait_for_timeout(1200)
    assert page.evaluate('played.length')==2
    page.evaluate("dispose();mount()")
    page.wait_for_selector('#sk-scene[data-ready]')
    assert not master.is_checked() and music.is_checked()
    page.evaluate("document.documentElement.lang='en'")
    page.wait_for_function("panel.innerText.includes('Background music')")
    assert not master.is_checked() and page.evaluate("played.length") == 2
    page.evaluate("option('sceneVoice',false)")
    master.check()
    page.wait_for_function("played.length===3&&played.at(-1).loop&&!played.at(-1).paused")
    page.evaluate("window.resumed=played.at(-1);option('voice',false);option('sky','day')")
    assert page.evaluate("!resumed.paused&&played.length===3")
    page.evaluate("""()=>{
        Object.defineProperty(document,'hidden',{configurable:true,value:true})
        document.dispatchEvent(new Event('visibilitychange'))
    }""")
    assert page.evaluate('resumed.paused')
    page.evaluate("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_function("!resumed.paused&&played.at(-1)===resumed")
    music.uncheck()
    assert page.evaluate('resumed.paused&&saved().soundEnabled&&!saved().bgm')
    page.evaluate("option('bgm',true)")
    page.wait_for_function("!played.at(-1).paused")
    page.evaluate("option('enabled',false)")
    assert page.evaluate("played.every(clip=>clip.paused)")
    page.evaluate("option('enabled',true)")
    page.wait_for_function("!played.at(-1).paused")
    page.evaluate("dispose()")
    assert page.evaluate("played.every(clip=>clip.paused)")
    page.evaluate("""()=>{
        window.attempts=0
        const play=HTMLMediaElement.prototype.play
        HTMLMediaElement.prototype.play=function(){
            attempts++
            if(attempts<=2)return Promise.reject(new DOMException('Blocked','NotAllowedError'))
            return play.call(this)
        }
        mount()
    }""")
    page.wait_for_function("attempts===1")
    page.evaluate("option('soundEnabled',false)")
    page.mouse.click(940,60)
    assert page.evaluate('attempts===1&&played.every(clip=>clip.paused)')
    page.evaluate("option('soundEnabled',true)")
    page.wait_for_function("attempts===2")
    page.mouse.click(940,60)
    page.wait_for_function("attempts===3&&!played.at(-1).paused")
    page.evaluate("option('bgmVolume',0)")
    page.wait_for_function("played.at(-1).volume===0")
    page.evaluate("dispose()")
    assert page.evaluate("played.every(clip=>clip.paused)")
    page.close()


def check_voices(browser):
    client=(base/'dist/client.js').read_text(encoding='utf8')
    data,_=json.JSONDecoder().raw_decode(client,client.rindex('{"ja":{'))
    ids=set(data['ja'])
    assert len(ids)==84 and all(ids==set(locale['subtitles']) for locale in locales.values())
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
    probe.add_script_tag(path=base/'src/runtime/voice.js')
    probe.evaluate('locale=>window.locale=locale',locales['zh'])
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
      window.voice=classroomVoice(data,settings,locale)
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
    probe.add_script_tag(path=base/'src/runtime/expressions.js')
    probe.add_script_tag(path=base/'src/runtime/voice.js')
    probe.evaluate('locale=>window.locale=locale',locales['zh'])
    probe.add_script_tag(path=base/'src/runtime/scene.js')
    probe.evaluate("""({models,voices})=>{
      window.settings={enabled:true,voice:true,voiceLipsync:true,subtitles:false,sceneVoice:false,voiceIdle:'0'}
      const OriginalAudio=Audio
      window.Audio=class extends OriginalAudio {
        constructor(src){super(src);window.clip=this}
      }
      window.voice=classroomVoice(voices,settings,locale)
      const setDuty=voice.setDuty
      voice.setDuty=item=>{window.duty=item;setDuty(item)}
      window.sync=classroom(models,locale,voice)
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
    probe.add_script_tag(path=base/'src/runtime/voice.js')
    probe.evaluate('locale=>window.locale=locale',locales['zh'])
    probe.evaluate("""data=>{
      window.voiceData=data
      window.settings={enabled:true,voice:true,voiceLipsync:true,sceneVoice:false,voiceIdle:'0',subtitles:false}
      const OriginalAudio=Audio
      window.Audio=class extends OriginalAudio {
        constructor(src){super(src);window.clip=this}
      }
      window.voice=classroomVoice(data,settings,locale)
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
