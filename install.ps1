param([switch]$Remove,[string]$DshPath,[switch]$AllowRunningDsh,[string]$DshProcessName='DeepSeek Harness')
$ErrorActionPreference='Stop'
$manifest=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'package.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$pluginName=$manifest.name
if(!$pluginName -or $pluginName -cnotmatch '^[a-z0-9][a-z0-9._-]*$'){throw 'Invalid plugin name in package.json'}
$dsh=$DshPath
if(!$dsh){
    $command=Get-Command dsh.cmd -ErrorAction SilentlyContinue
    if($command){$dsh=$command.Source}
}
if(!$dsh){
    $installation=Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue |
        Where-Object {$_.DisplayName -eq 'DeepSeek Harness' -and $_.InstallLocation} | Select-Object -First 1
    if($installation){$dsh=Join-Path $installation.InstallLocation 'resources\runtime\cli\bin\dsh.cmd'}
}
if(!$dsh -or !(Test-Path -LiteralPath $dsh -PathType Leaf)){throw 'DSH CLI not found. Add dsh.cmd to PATH or pass -DshPath.'}
$base=if($env:DSH_HOME){$env:DSH_HOME}else{Join-Path $HOME '.dsh'}
$dest=Join-Path $base "local-plugins\$pluginName"
if(!$AllowRunningDsh -and (Get-Process -Name $DshProcessName -ErrorAction SilentlyContinue)){
    throw 'DeepSeek Harness is running. Fully quit it from the system tray before installing or removing the plugin, then run this script again.'
}
if($Remove){
    & $dsh plugin --profile desktop remove $pluginName
    if($LASTEXITCODE){throw 'DSH remove failed'}
    $link=Get-Item -LiteralPath (Join-Path $base "profiles\desktop\node_modules\$pluginName") -Force -ErrorAction SilentlyContinue
    if($link.LinkType -eq 'Junction' -and $link.Target -contains $dest){
        [IO.Directory]::Delete($link.FullName,$false)
    }
    if((Test-Path -LiteralPath "$dest\package.json") -and !(Get-Item -LiteralPath $dest).LinkType -and (Get-Content -LiteralPath "$dest\package.json" -Raw -Encoding UTF8 | ConvertFrom-Json).name -eq $pluginName){
        foreach($file in 'client.js','index.js','cordis.patch.yml','icon.svg','overview.zh.md','overview.en.md','README.md','LICENSE','SPINE-LICENSE.txt','CURSORS-LICENSE.txt','package.json'){
            $path=Join-Path $dest $file
            if(Test-Path -LiteralPath $path -PathType Leaf){Remove-Item -LiteralPath $path -Force}
        }
        $locale=Join-Path $dest 'locale'
        if((Test-Path -LiteralPath $locale -PathType Container) -and !(Get-Item -LiteralPath $locale).LinkType){
            foreach($name in 'zh.json','en.json'){
                $path=Join-Path $locale $name
                if(Test-Path -LiteralPath $path -PathType Leaf){Remove-Item -LiteralPath $path -Force}
            }
            if(!(Get-ChildItem -LiteralPath $locale -Force)){Remove-Item -LiteralPath $locale}
        }
        $src=Join-Path $dest 'src'
        $preview=Join-Path $src 'preview'
        if((Test-Path -LiteralPath $src -PathType Container) -and !(Get-Item -LiteralPath $src).LinkType){
            if((Test-Path -LiteralPath $preview -PathType Container) -and !(Get-Item -LiteralPath $preview).LinkType){
                foreach($name in (Get-Content -LiteralPath "$PSScriptRoot\screenshots.json" -Raw -Encoding UTF8 | ConvertFrom-Json)){
                    if($name -cnotmatch '^src/preview/[a-z-]+\.png$'){continue}
                    $path=Join-Path $dest $name
                    if(Test-Path -LiteralPath $path -PathType Leaf){Remove-Item -LiteralPath $path -Force}
                }
                if(!(Get-ChildItem -LiteralPath $preview -Force)){Remove-Item -LiteralPath $preview}
            }
            if(!(Get-ChildItem -LiteralPath $src -Force)){Remove-Item -LiteralPath $src}
        }
        if(!(Get-ChildItem -LiteralPath $dest -Force)){Remove-Item -LiteralPath $dest}
    }
    Write-Output 'Shittim removed. Restart DeepSeek Harness.'
    exit
}
if(Test-Path -LiteralPath $dest){
    $target=Get-Item -LiteralPath $dest -Force
    if($target.LinkType -or !$target.PSIsContainer){throw "Unexpected plugin target: $dest"}
    $targetManifest=Join-Path $dest 'package.json'
    if(Test-Path -LiteralPath $targetManifest){
        if((Get-Content -LiteralPath $targetManifest -Raw -Encoding UTF8 | ConvertFrom-Json).name -ne $pluginName){throw "Unexpected plugin target: $dest"}
    }else{
        foreach($item in (Get-ChildItem -LiteralPath $dest -Force)){
            $source=Join-Path $PSScriptRoot $item.Name
            if($item.PSIsContainer -or $item.LinkType -or $item.Name -notin 'README.md','LICENSE' -or
               !(Test-Path -LiteralPath $source -PathType Leaf) -or
               $item.Length -ne (Get-Item -LiteralPath $source).Length -or
               [IO.File]::ReadAllText($item.FullName) -cne [IO.File]::ReadAllText($source)){
                throw "Target directory contains files but has no package.json: $dest"
            }
        }
    }
}
$package=Join-Path $PSScriptRoot 'dist'
$assets=Join-Path $PSScriptRoot 'src\assets'
if((Test-Path "$PSScriptRoot\node_modules\sharp") -and (Test-Path -LiteralPath $assets -PathType Container) -and (Get-Command node -ErrorAction SilentlyContinue)){
    & node "$PSScriptRoot\build.mjs" $dest
    if($LASTEXITCODE){throw 'Build failed'}
}else{
    if(!(Test-Path -LiteralPath "$package\client.js")){throw 'Run npm ci and node build.mjs first'}
    if((Get-Content -LiteralPath "$package\package.json" -Raw -Encoding UTF8 | ConvertFrom-Json).name -ne $pluginName){throw 'Built plugin package name does not match package.json'}
    New-Item -Path $dest -ItemType Directory -Force | Out-Null
    Copy-Item -Path "$package\*" -Destination $dest -Recurse -Force
}
if((Get-Content -LiteralPath "$dest\package.json" -Raw -Encoding UTF8 | ConvertFrom-Json).name -ne $pluginName){throw 'Installed plugin package name does not match package.json'}
& $dsh plugin --profile desktop add "link:$dest"
if($LASTEXITCODE){throw 'DSH installation failed'}
Write-Output 'Restart DeepSeek Harness to apply Shittim.'

