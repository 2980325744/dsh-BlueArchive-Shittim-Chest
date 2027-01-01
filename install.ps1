param([switch]$Remove,[string]$DshPath)
$ErrorActionPreference='Stop'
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
$dest=Join-Path $base 'local-plugins\dsh-bluearchive-shittim-chest'
if($Remove){
    & $dsh plugin --profile desktop remove dsh-bluearchive-shittim-chest
    if($LASTEXITCODE){throw 'DSH remove failed'}
    if((Test-Path -LiteralPath "$dest\package.json") -and !(Get-Item -LiteralPath $dest).LinkType -and (Get-Content -LiteralPath "$dest\package.json" -Raw -Encoding UTF8 | ConvertFrom-Json).name -eq 'dsh-bluearchive-shittim-chest'){
        foreach($file in 'client.js','index.js','cordis.patch.yml','icon.svg','overview.zh.md','overview.en.md','SPINE-LICENSE.txt','CURSORS-LICENSE.txt','package.json'){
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
$version=(& $dsh -V | Out-String).Trim()
if($version -notmatch '^0\.4\.(?:\d+|0-rc\.[1-9]\d*)$'){throw 'Requires DSH ^0.4.0-rc.1'}
if((Test-Path -LiteralPath $dest) -and !(Test-Path -LiteralPath "$dest\package.json")){throw 'Target directory already exists'}
$package=Join-Path $PSScriptRoot 'dist'
if(Test-Path -LiteralPath $dest){
    if((Get-Item -LiteralPath $dest).LinkType -or (Get-Content -LiteralPath "$dest\package.json" -Raw -Encoding UTF8 | ConvertFrom-Json).name -ne 'dsh-bluearchive-shittim-chest'){throw 'Unexpected plugin target'}
    $obsoleteCursorLicense=Join-Path $dest 'CURSORS-LICENSE.txt'
    if(Test-Path -LiteralPath $obsoleteCursorLicense -PathType Leaf){Remove-Item -LiteralPath $obsoleteCursorLicense -Force}
}
$assets=Join-Path $PSScriptRoot 'src\assets'
if((Test-Path "$PSScriptRoot\node_modules\sharp") -and (Test-Path -LiteralPath $assets -PathType Container) -and (Get-Command node -ErrorAction SilentlyContinue)){
    & node "$PSScriptRoot\build.mjs" $dest
    if($LASTEXITCODE){throw 'Build failed'}
}else{
    if(!(Test-Path -LiteralPath "$package\client.js")){throw 'Run npm ci and node build.mjs first'}
    New-Item -Path $dest -ItemType Directory -Force | Out-Null
    Copy-Item -Path "$package\*" -Destination $dest -Recurse -Force
}
& $dsh plugin --profile desktop add "link:$dest"
if($LASTEXITCODE){throw 'DSH installation failed'}
Write-Output 'Restart DeepSeek Harness to apply Shittim.'


