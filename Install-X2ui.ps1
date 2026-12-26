# Install-X2ui.ps1 (X2ui 4): installs or upgrades X2ui from this folder into your Rainmeter Skins folder.
#   Right-click > Run with PowerShell, or:  powershell -ExecutionPolicy Bypass -File .\Install-X2ui.ps1
# Files you edit are never replaced once they exist (sensor list, weather location, alarms, events, feeds, Quick Launch,
# game list, your colours). Variables.inc keeps all your values and only gains new keys. Rainmeter must be installed.
param([string]$SkinsPath = '', [switch]$NoLaunch)
$ErrorActionPreference = 'Stop'
$src = $PSScriptRoot
if (-not (Test-Path (Join-Path $src '@Resources'))) { Write-Host 'Run this from the X2ui folder (the one with Skins and @Resources).' -ForegroundColor Red; exit 1 }

# ---------- shared by Install-X2ui.ps1 and X2ui-Update.ps1 (installer.py in the build writes it into both)
# Files that are yours once they exist: never replaced.
$Keep = @(
    '@Resources\UserSensorInput.inc',
    '@Resources\WeatherVariables.inc',
    '@Resources\Alarms.inc',
    '@Resources\PopupState.inc',
    '@Resources\AlertTrigger.inc',
    '@Resources\GameList.txt',
    '@Resources\Calendar\Events.txt',
    '@Resources\Calendar\Subscriptions.txt',
    '@Resources\Themes\User1.inc',
    '@Resources\Themes\Custom1.inc',
    '@Resources\Themes\Custom2.inc',
    '@Resources\Themes\Custom3.inc',
    '@Resources\Themes\Custom4.inc',
    'Skins\Drives\DriveTypes.inc',
    'Skins\Music\Data\Now.txt',
    'Skins\News\Cache\News.inc',
    'Skins\News\Feeds.inc',
    'Skins\Process Monitoring\Data\Procs.txt',
    'Skins\Quick Launch\Apps.inc',
    'Skins\Weather\RainViewer\IPLocation.inc',
    'Skins\Weather\RainViewer\RainViewerSettings.inc'
)

# Adds the keys $liveFile does not have yet; every value in it stays. -TakeVersion also moves Version to the new file's.
function Merge-Variables([string]$newFile, [string]$liveFile, [string]$note, [switch]$TakeVersion) {
    $live = @(Get-Content -LiteralPath $liveFile)
    $have = @{}
    foreach ($l in $live) { if ($l -match '^\s*([^;=\s][^=]*?)\s*=') { $have[$Matches[1]] = 1 } }
    $add = New-Object System.Collections.Generic.List[string]; $version = $null
    foreach ($l in Get-Content -LiteralPath $newFile) {
        if ($l -match '^\s*Version\s*=') { $version = $l.Trim() }
        elseif ($l -match '^\s*([^;=\s][^=]*?)\s*=' -and -not $have.ContainsKey($Matches[1])) { $add.Add($l); $have[$Matches[1]] = 1 }
    }
    $out = foreach ($l in $live) { if ($TakeVersion -and $version -and $l -match '^\s*Version\s*=') { $version } else { $l } }
    if ($add.Count) { $out = @($out) + '' + "; ---------- $note ----------" + $add }
    [IO.File]::WriteAllLines($liveFile, [string[]]$out, [Text.Encoding]::Unicode)
}

# A file is only replaced when it differs. One that Windows reports as busy (a font Rainmeter has open, a sound playing, a
# file a synced folder is uploading) is tried three times, then left for the next run instead of stopping the install.
function Copy-IfChanged([string]$from, [string]$to) {
    if (Test-Path -LiteralPath $to) {
        try {
            if ((Get-Item -LiteralPath $from).Length -eq (Get-Item -LiteralPath $to).Length -and
                (Get-FileHash -LiteralPath $from).Hash -eq (Get-FileHash -LiteralPath $to).Hash) { return $true }
        } catch { }
    }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $to) | Out-Null
    for ($i = 0; $i -lt 3; $i++) {
        try { Copy-Item -LiteralPath $from -Destination $to -Force -ErrorAction Stop; return $true } catch { Start-Sleep -Milliseconds 400 }
    }
    return $false
}

# Puts the X2UI in folder $src into the suite at $dst: your files stay, Variables.inc gains the new keys, everything else is
# replaced when it differs. Returns Copied, Kept and Busy (the files that could not be replaced).
function Install-Files([string]$src, [string]$dst, [string]$note) {
    $src = (Get-Item -LiteralPath $src).FullName.TrimEnd('\', '/')
    $copied = 0; $kept = 0; $vars = $null; $version = $null
    $busy = New-Object System.Collections.Generic.List[string]
    foreach ($f in @(Get-ChildItem -LiteralPath $src -Recurse -File | Sort-Object FullName)) {
        $rel = $f.FullName.Substring($src.Length + 1).Replace('/', '\')
        # the suite is @Resources, Skins and the files beside them; a clone or GitHub's source zip holds more (the build, pictures)
        if ($rel.Contains('\') -and $rel -notmatch '^(@Resources|Skins)\\') { continue }
        # release zips carry the fonts as @Resources\FontPack (updaters before 4.0.2 stop on a font Rainmeter has open)
        $rel = $rel -replace '^@Resources\\FontPack\\', '@Resources\Fonts\'
        if ($rel -eq '@Resources\Version.inc') { $version = $f.FullName; continue }
        $to = Join-Path $dst $rel
        if (Test-Path -LiteralPath $to) {
            if ($rel -eq '@Resources\Variables.inc') { $vars = $f.FullName; $kept++; continue }
            if ($Keep -contains $rel) { $kept++; continue }
        }
        if (Copy-IfChanged $f.FullName $to) { $copied++ } else { $busy.Add($rel) }
    }
    # the version moves last, once every other file is in: until then the next check (or another run) finishes the job
    if (-not $busy.Count) {
        if ($vars) { Merge-Variables $vars (Join-Path $dst '@Resources\Variables.inc') $note -TakeVersion }
        if ($version) {
            if (Copy-IfChanged $version (Join-Path $dst '@Resources\Version.inc')) { $copied++ } else { $busy.Add('@Resources\Version.inc') }
        }
        $pack = Join-Path $dst '@Resources\FontPack'
        if (Test-Path -LiteralPath $pack) { Remove-Item -LiteralPath $pack -Recurse -Force -ErrorAction SilentlyContinue }
    }
    New-Object psobject -Property @{ Copied = $copied; Kept = $kept; Busy = $busy }
}
# ---------- end of the shared part

# ---- where Rainmeter keeps skins: Rainmeter.ini SkinPath, else Documents\Rainmeter\Skins
if (-not $SkinsPath) {
    $ini = Join-Path $env:APPDATA 'Rainmeter\Rainmeter.ini'
    if (Test-Path $ini) { foreach ($l in Get-Content $ini) { if ($l -match '^\s*SkinPath\s*=\s*(.+)$') { $SkinsPath = $Matches[1].Trim(); break } } }
    if (-not $SkinsPath) { $SkinsPath = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Rainmeter\Skins' }
}
$dst = Join-Path $SkinsPath 'X2ui'
if ((Resolve-Path $src).Path.TrimEnd('\') -eq $dst.TrimEnd('\')) { Write-Host 'Already in place.'; exit 0 }
Write-Host "Installing X2ui to $dst"

$r = Install-Files $src $dst 'added by the installer'
if ($r.Busy.Count) {
    Write-Host "$($r.Busy.Count) file(s) are in use and were not replaced:" -ForegroundColor Yellow
    $r.Busy | ForEach-Object { Write-Host "  $_" }
    Write-Host 'Close Rainmeter (right-click its tray icon > Exit) and run this again.' -ForegroundColor Yellow
    exit 1
}
Write-Host "$($r.Copied) files copied or already current, $($r.Kept) of your files kept."

# ---- the two plugins X2ui needs that are not part of Rainmeter (Setup adds them too, if this cannot)
$rm = @("$env:ProgramFiles\Rainmeter\Rainmeter.exe", "${env:ProgramFiles(x86)}\Rainmeter\Rainmeter.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
try {
    $added = & (Join-Path $dst '@Resources\Scripts\Add-Plugins.ps1') -Source (Join-Path $dst '@Resources\SkinPlugins') -Dest (Join-Path $env:APPDATA 'Rainmeter\Plugins') -Rainmeter "$rm"
    if ($added -eq 'ADDED') { Write-Host 'Plugins added: FrostedGlass, AppVolume' }
} catch { Write-Host 'The plugins could not be added now; Setup adds them when it opens.' }

if (-not $NoLaunch) {
    if ($rm) {
        & $rm '!RefreshApp'
        Start-Sleep -Seconds 2
        & $rm '!ActivateConfig' 'X2ui\Skins\Setup' 'Setup.ini'
        Write-Host 'Setup is open on your screen.'
    } else { Write-Host 'Rainmeter was not found; install it from https://www.rainmeter.net and load X2ui\Skins\Setup.' }
}
