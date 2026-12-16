# Install-X2ui.ps1 (X2UI 4): installs or upgrades X2UI from this folder into your Rainmeter Skins folder.
#   Right-click > Run with PowerShell, or:  powershell -ExecutionPolicy Bypass -File .\Install-X2ui.ps1
# Files you edit are never replaced once they exist (sensor list, weather location, alarms, events, feeds, Quick Launch,
# game list, your colours). Variables.inc keeps all your values and only gains new keys. Rainmeter must be installed.
param([string]$SkinsPath = '', [switch]$NoLaunch)
$ErrorActionPreference = 'Stop'
$src = $PSScriptRoot
if (-not (Test-Path (Join-Path $src '@Resources'))) { Write-Host 'Run this from the X2ui folder (the one with Skins and @Resources).' -ForegroundColor Red; exit 1 }

# ---- where Rainmeter keeps skins: Rainmeter.ini SkinPath, else Documents\Rainmeter\Skins
if (-not $SkinsPath) {
    $ini = Join-Path $env:APPDATA 'Rainmeter\Rainmeter.ini'
    if (Test-Path $ini) { foreach ($l in Get-Content $ini) { if ($l -match '^\s*SkinPath\s*=\s*(.+)$') { $SkinsPath = $Matches[1].Trim(); break } } }
    if (-not $SkinsPath) { $SkinsPath = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Rainmeter\Skins' }
}
$dst = Join-Path $SkinsPath 'X2ui'
if ((Resolve-Path $src).Path.TrimEnd('\') -eq $dst.TrimEnd('\')) { Write-Host 'Already in place.'; exit 0 }
Write-Host "Installing X2UI to $dst"

$Keep = @('@Resources\UserSensorInput.inc', '@Resources\WeatherVariables.inc', '@Resources\Alarms.inc', '@Resources\PopupState.inc',
          '@Resources\Calendar\Events.txt', '@Resources\Calendar\Subscriptions.txt', '@Resources\GameList.txt', '@Resources\Themes\User1.inc', '@Resources\Themes\Custom1.inc', '@Resources\Themes\Custom2.inc', '@Resources\Themes\Custom3.inc', '@Resources\Themes\Custom4.inc',
          'Skins\News\Feeds.inc', 'Skins\News\Cache\News.inc', 'Skins\Quick Launch\Apps.inc', 'Skins\Music\Data\Now.txt', 'Skins\Drives\DriveTypes.inc',
          'Skins\Weather\RainViewer\IPLocation.inc', 'Skins\Weather\RainViewer\RainViewerSettings.inc', '@Resources\AlertTrigger.inc',
          'Skins\Process Monitoring\Data\Procs.txt')

function Merge-Variables([string]$newFile, [string]$liveFile) {
    $live = Get-Content $liveFile
    $have = @{}
    foreach ($l in $live) { if ($l -match '^\s*([^;=\s][^=]*?)\s*=') { $have[$Matches[1]] = 1 } }
    $add = New-Object System.Collections.Generic.List[string]; $newVersion = $null
    foreach ($l in Get-Content $newFile) {
        if ($l -match '^\s*Version\s*=') { $newVersion = $l.Trim() }
        elseif ($l -match '^\s*([^;=\s][^=]*?)\s*=' -and -not $have.ContainsKey($Matches[1])) { $add.Add($l) }
    }
    $out = foreach ($l in $live) { if ($newVersion -and $l -match '^\s*Version\s*=') { $newVersion } else { $l } }
    if ($add.Count) { $out = @($out) + '' + '; ---------- added by the installer ----------' + $add }
    [IO.File]::WriteAllLines($liveFile, [string[]]$out, [Text.Encoding]::Unicode)
}

# a file is only replaced when it differs; a file Windows reports as busy (a font Rainmeter has open, a sound playing)
# is retried and then left for next time instead of stopping the whole install
function Copy-IfChanged([string]$from, [string]$to) {
    if (Test-Path -LiteralPath $to) {
        try {
            if ((Get-Item -LiteralPath $from).Length -eq (Get-Item -LiteralPath $to).Length -and
                (Get-FileHash -LiteralPath $from).Hash -eq (Get-FileHash -LiteralPath $to).Hash) { return $true }
        } catch { }
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $to) | Out-Null
    for ($i = 0; $i -lt 3; $i++) {
        try { Copy-Item -LiteralPath $from -Destination $to -Force -ErrorAction Stop; return $true } catch { Start-Sleep -Milliseconds 400 }
    }
    return $false
}

$n = 0; $kept = 0; $busy = New-Object System.Collections.Generic.List[string]; $varsNew = $null
# release zips carry the fonts as @Resources\FontPack (older updaters stop on a font Rainmeter has open); they go to @Resources\Fonts
Get-ChildItem -Path $src -Recurse -File | Where-Object { $_.FullName -notmatch '\\\.git(\\|$)' -and $_.Name -ne 'Install-X2ui.ps1' } | Sort-Object FullName | ForEach-Object {
    $rel = $_.FullName.Substring($src.Length + 1) -replace '^@Resources\\FontPack\\', '@Resources\Fonts\'
    $to = Join-Path $dst $rel
    if ($rel -eq '@Resources\Variables.inc' -and (Test-Path $to)) { $varsNew = $_.FullName; $kept++; return }
    if (($Keep -contains $rel) -and (Test-Path $to)) { $kept++; return }
    if (Copy-IfChanged $_.FullName $to) { $n++ } else { $busy.Add($rel) }
}
if ($busy.Count) {
    # the version number only moves once every file is in, so running this again finishes the job
    Write-Host "$($busy.Count) file(s) are in use and were not replaced:" -ForegroundColor Yellow
    $busy | ForEach-Object { Write-Host "  $_" }
    Write-Host 'Close Rainmeter (right-click its tray icon > Exit) and run this again.' -ForegroundColor Yellow
    exit 1
}
if ($varsNew) { Merge-Variables $varsNew (Join-Path $dst '@Resources\Variables.inc') }
$pack = Join-Path $dst '@Resources\FontPack'; if (Test-Path $pack) { Remove-Item -Recurse -Force $pack -ErrorAction SilentlyContinue }
Write-Host "$n files copied or already current, $kept of your files kept."

# ---- the two plugins X2UI needs that are not part of Rainmeter, in the build (64-bit or 32-bit) that matches Rainmeter.exe
$rm = @("$env:ProgramFiles\Rainmeter\Rainmeter.exe", "${env:ProgramFiles(x86)}\Rainmeter\Rainmeter.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
$arch = if ([Environment]::Is64BitOperatingSystem) { 'x64' } else { 'x86' }
if ($rm) {
    try {
        $fs = [IO.File]::OpenRead($rm); $h = New-Object byte[] 4096; [void]$fs.Read($h, 0, 4096); $fs.Close()
        $pe = [BitConverter]::ToInt32($h, 60)
        switch ([BitConverter]::ToUInt16($h, $pe + 4)) { 0x8664 { $arch = 'x64' } 0x14c { $arch = 'x86' } }
    } catch { }
}
$plug = Join-Path $env:APPDATA 'Rainmeter\Plugins'
New-Item -ItemType Directory -Force -Path $plug | Out-Null
foreach ($n in @('FrostedGlass', 'AppVolume')) {
    $f = Join-Path $dst "@Resources\SkinPlugins\$n\$arch\$n.dll"
    $t = Join-Path $plug "$n.dll"
    if ((Test-Path $f) -and -not (Test-Path $t)) { try { Copy-Item $f $t; Write-Host "Plugin added: $n ($arch; restart Rainmeter to load it)" } catch { Write-Host "Could not add $n while Rainmeter is running; close Rainmeter and run again." } }
}

if (-not $NoLaunch) {
    if ($rm) {
        & $rm '!RefreshApp'
        Start-Sleep -Seconds 2
        & $rm '!ActivateConfig' 'X2ui\Skins\Setup' 'Setup.ini'
        Write-Host 'Setup is open on your screen.'
    } else { Write-Host 'Rainmeter was not found; install it from https://www.rainmeter.net and load X2ui\Skins\Setup.' }
}
