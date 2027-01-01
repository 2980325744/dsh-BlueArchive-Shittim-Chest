import json
import re
from .shared import base,locales,out,interaction_page


def check_locales():
    package=base/'dist'
    opening=json.loads((base/'src/data/loading.json').read_text(encoding='utf8'))
    assert opening['loading']=='Now Loading'
    assert not re.search(r'[\u4e00-\u9fff]',json.dumps(opening,ensure_ascii=False))
    assert all('boot' not in locale for locale in locales.values())
    for lang,locale in locales.items():
        assert locale==json.loads((package/'locale'/f'{lang}.json').read_text(encoding='utf8'))
        assert [len(locale['expressions'][role]) for role in ('arona','plana')]==[33,22]
        assert [len(locale['sceneTitles'][sky]) for sky in ('day','night')]==[8,7]
        assert len(locale['subtitles'])==84 and all(t.strip() for t in locale['subtitles'].values())
    assert locales['en']['ui']['loading']=='Loading animation'
    assert locales['zh']['ui']['loading']=='载入动画'
    assert locales['en']['expressions']['arona']['01']=={'name':'Smile','category':'Everyday'}
    assert locales['en']['sceneTitles']['day']['00']=='Napping at the desk'
    assert locales['en']['subtitles']['Arona_Default_TTS']=='Sensei!'
    assert not re.search(r'[\u4e00-\u9fff]',json.dumps(locales['en'],ensure_ascii=False))
    def keys(obj,path=()):
        if isinstance(obj,dict):
            for k,v in obj.items():
                yield from keys(v,(*path,k))
        else:
            assert isinstance(obj,str) and obj.strip(),path
            yield path
    assert set(keys(locales['en']))==set(keys(locales['zh']))


def check_language_switch(browser):
    page=interaction_page(browser,'en-US')
    page.evaluate("panel.style.display='block'")
    settings=page.locator('.sk-integrated')
    assert 'Enable theme' in settings.inner_text()
    assert 'undefined' not in settings.inner_text()
    assert not re.search(r'[\u4e00-\u9fff]',settings.inner_text())
    assert page.locator('[name=dayPose] option[value="00"]').inner_text()=='Napping at the desk'
    assert page.locator('[name=nightPose] option[value="03"]').inner_text()=='Stargazing together'
    assert page.locator('.sk-thumb small').first.inner_text()=='Dec 28'
    assert page.locator('#sk-duty').get_attribute('aria-label').startswith('Arona is on duty')
    page.evaluate("option('dayPose','00-12');option('nightPose','01-11')")
    assert settings.locator('footer span').inner_text()=='Saved automatically'
    for width in (320,400,460,640):
        settings.evaluate('(el,w)=>el.style.width=w+"px"',width)
        assert settings.evaluate('''root=>root.scrollWidth<=root.clientWidth&&[...root.querySelectorAll("[data-sk-select-value]")].every(el=>{
            const label=el.closest("label").getBoundingClientRect(),rect=el.getBoundingClientRect()
            return rect.left>=label.left&&rect.right<=label.right&&el.scrollWidth<=el.clientWidth+1
        })'''),width
    settings.evaluate("el=>el.style.width='460px'")
    page.screenshot(path=out/'sk-settings-en.png')
    trigger=page.locator('[data-sk-open-expressions]')
    assert trigger.inner_text()=='Preview and pin'
    trigger.click()
    dialog=page.locator('#sk-expressions')
    assert dialog.get_by_role('heading',name='Character expressions').is_visible()
    assert dialog.locator('[data-expression-id]').first.get_attribute('data-expression-id')=='01'
    assert dialog.locator('canvas').get_attribute('aria-label')=='Expression preview for Arona'
    for width in (390,1100):
        page.set_viewport_size({'width':width,'height':750})
        assert dialog.evaluate('''root=>root.scrollWidth<=root.clientWidth&&[...root.querySelectorAll(".sk-tiles span")].every(el=>el.scrollWidth<=el.clientWidth+1)'''),width
    page.wait_for_selector('#sk-expressions canvas[data-ready]')
    page.screenshot(path=out/'sk-expressions-en.png')
    search=dialog.get_by_role('searchbox')
    search.fill('sMiLe')
    assert dialog.locator('[data-expression-id="01"]').count()==1
    search.fill('zzz')
    assert dialog.locator('.sk-no-match').inner_text()=='No matching expressions'
    dialog.locator('[data-expression-role=plana]').click()
    assert dialog.locator('[data-expression-id]').count()==22
    dialog.locator('select').select_option(label='Happy')
    dialog.locator('[data-expression-id="03"]').click()
    dialog.get_by_role('button',name='Pin expression').click()
    assert page.evaluate('saved().fixedPlana')=='03'
    page.locator('[data-preview=night]').click()
    assert page.locator('#sk-start').get_attribute('aria-label')=='Shittim Chest · Loading plugins'
    assert page.locator('.sk-load').inner_text()=='Now Loading'
    page.keyboard.press('Escape')
    page.evaluate("option('voice',true); window.dutyBefore=document.querySelector('#sk-duty');panel.style.display='none'")
    page.locator('#sk-duty').press('Enter')
    caption=page.locator('#sk-subtitle')
    caption.wait_for(timeout=4000)
    voice=caption.get_attribute('data-voice')
    assert caption.locator('b').inner_text()=='Arona'
    assert caption.locator('span').inner_text()==locales['en']['subtitles'][voice]
    before=page.evaluate('saved()')
    page.evaluate("document.documentElement.lang='zh-CN'")
    assert caption.locator('b').inner_text()=='阿罗娜'
    assert caption.locator('span').inner_text()==locales['zh']['subtitles'][voice]
    assert page.evaluate('saved()')==before and page.evaluate('dutyBefore.isConnected')
    page.evaluate("panel.style.display='block'")
    assert trigger.inner_text()=='预览与固定表情'
    assert '普拉纳 · 微笑' in settings.inner_text()
    assert page.locator('[name=dayPose]').input_value()=='00-12'
    assert page.locator('#sk-duty').get_attribute('aria-label').startswith('阿罗娜值日生')
    page.evaluate("document.documentElement.lang='en-GB'")
    assert trigger.inner_text()=='Preview and pin'
    page.evaluate("document.documentElement.lang='fr'")
    assert trigger.inner_text()=='预览与固定表情'
    page.evaluate("document.documentElement.removeAttribute('lang')")
    assert trigger.inner_text()=='Preview and pin'
    page.evaluate("option('home','static');document.querySelector('.a_root').dataset.phase='hero'")
    page.wait_for_selector('#sk-clock')
    assert page.evaluate("document.querySelector('#sk-clock span').textContent===new Date().toLocaleDateString('en',{dateStyle:'long'})")
    page.evaluate('dispose()')
    page.evaluate("document.documentElement.lang='zh'")
    assert not page.locator('[id^=sk-]').count() and not settings.inner_text()
    page.close()
