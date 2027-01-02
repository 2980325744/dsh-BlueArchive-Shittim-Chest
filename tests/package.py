import json
import os
import re
from pathlib import Path
from shutil import copyfile
from subprocess import run
from tempfile import TemporaryDirectory
from .shared import base


def check_installer():
    if os.name!='nt':
        return
    with TemporaryDirectory(prefix='sk installer ') as temp:
        root=Path(temp)
        home=root/'dsh'
        package=root/'dist'
        name='dsh-test-theme'
        target=home/'local-plugins'/name
        link=home/'profiles/desktop/node_modules'/name
        target.mkdir(parents=True)
        link.parent.mkdir(parents=True)
        package.mkdir()
        copyfile(base/'install.ps1',root/'install.ps1')
        for folder in (root,package):
            (folder/'package.json').write_text(json.dumps({'name':name}))
            (folder/'README.md').write_text('test plugin')
            (folder/'LICENSE').write_text('test license')
        (package/'client.js').touch()
        cli=root/'dsh.ps1'
        cli.write_text("""[IO.File]::WriteAllLines("$env:DSH_HOME/args.txt",[string[]]$args)
if($args[3] -eq 'add'){
    $target=$args[4].Substring(5)
    New-Item -ItemType Junction -Path "$env:DSH_HOME/profiles/desktop/node_modules/$(Split-Path $target -Leaf)" -Target $target | Out-Null
}
exit 0""")
        def run_installer(*args,allow_running=True):
            options=['-AllowRunningDsh'] if allow_running else []
            return run(['powershell.exe','-NoProfile','-File',root/'install.ps1','-DshPath',cli,*options,*args],
                       env=dict(os.environ,DSH_HOME=str(home)),capture_output=True,timeout=30)
        def installer(*args,success=True):
            result=run_installer(*args)
            assert (result.returncode==0)==success,(result.stdout,result.stderr)
        blocked=run_installer('-DshProcessName','powershell',allow_running=False)
        assert blocked.returncode!=0 and b'DeepSeek Harness is running' in blocked.stderr,(blocked.stdout,blocked.stderr)
        assert not (home/'args.txt').exists() and not os.path.lexists(link) and not any(target.iterdir()),(
            blocked.stdout,blocked.stderr)
        for leftovers in (False,True):
            if leftovers:
                target.mkdir()
                for file in ('README.md','LICENSE'):
                    copyfile(root/file,target/file)
            installer()
            assert (home/'args.txt').read_text(encoding='utf8').splitlines()==['plugin','--profile','desktop','add','link:'+str(target)]
            assert link.resolve()==target and (target/'client.js').is_file()
            installer('-Remove')
            assert (home/'args.txt').read_text(encoding='utf8').splitlines()==['plugin','--profile','desktop','remove',name]
            assert not target.exists() and not os.path.lexists(link)
        target.mkdir()
        for file,content in [('custom.txt','keep'),('README.md','user notes'),('package.json','{"name":"other"}')]:
            (target/file).write_text(content)
            installer(success=False)
            assert (target/file).read_text()==content and not (target/'client.js').exists()
            (target/file).unlink()


def check_project_assets():
    assets=base/'src/assets'
    build=(base/'build.mjs').read_text(encoding='utf8')
    installer=(base/'install.ps1').read_text(encoding='utf8')
    assert "assets=join(source,'assets')" in build
    assert 'SHITTIM_' not in build+installer
    assert not re.search(r'\b[A-Za-z]:[/\\]',build+installer)
    assert r"'src\assets'" in installer
    assert '$version -notmatch' not in installer
    assert 'Requires DSH ' not in installer
    assert (assets/'FX_TEX_Triangle_02_1.png').is_file()
    assert (assets/'voice.pak').read_bytes()[:4]==b'SLVP'
    assert (assets/'midnight-trip.mp3').read_bytes()[:3]==b'ID3'
    for name in ('arona_spr','NP0035_spr','arona_workpage_daytime_2','arona_workpage_nighttime_2'):
        atlas=assets/'spine'/f'{name}.atlas'
        assert atlas.is_file()
        assert atlas.with_suffix('.skel').is_file()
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
    assert manifest['version']==published['version']==lock['version']==lock['packages']['']['version']
    assert 'engines' not in manifest and 'engines' not in published and 'engines' not in lock['packages']['']
    assert 'peerDependencies' not in manifest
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
    assert 'engines' not in versions[0]
    for version in versions:
        source=version['source']
        assert source['type']=='git' and source['url']==repo
        assert re.fullmatch(r'[0-9a-f]{40}',source['commit'])


def check_overviews():
    package=base/'dist'
    previews=json.loads((base/'screenshots.json').read_text(encoding='utf8'))
    image_pattern=r'!\[[^\]]+\]\(([^)]+)\)'
    assert previews==re.findall(image_pattern,(base/'readme.md').read_text(encoding='utf8'))
    assert len(previews)==len(set(previews))==5
    preview_files=sorted('src/preview/'+path.relative_to(base/'src/preview').as_posix() for path in (base/'src/preview').rglob('*') if path.is_file())
    assert sorted(previews)==preview_files
    output_files=sorted('src/preview/'+path.relative_to(package/'src'/'preview').as_posix() for path in (package/'src'/'preview').rglob('*') if path.is_file())
    assert sorted(previews)==output_files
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
