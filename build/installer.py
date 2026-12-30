r"""Installing and updating: the files that are yours, and the PowerShell the installers share.

Three ways put a new version in place, and all of them have to leave the same files alone:
  Install-X2ui.ps1   the zip, run by hand
  X2ui-Update.ps1    CHECK NOW and Auto Update (-Check, -Apply, -Auto)
  the .rmskin        Rainmeter's installer moves the old folder to Skins\@Backup, and keeps only the values of keys the new
                     .inc files have (VariableFiles, release.py); X2ui-Update.ps1 -Restore, run once by Setup, brings the
                     rest back from there
The lists and the shared code are here and written into the scripts from here; release.py checks the lists against the package."""
from rm import write_text

VARIABLES = '@Resources\\Variables.inc'      # merged: your values stay, new keys are added

# shipped as a default, yours once they exist: never replaced
KEEP = [
    '@Resources\\UserSensorInput.inc',
    '@Resources\\WeatherVariables.inc',
    '@Resources\\Alarms.inc',
    '@Resources\\PopupState.inc',
    '@Resources\\AlertTrigger.inc',
    '@Resources\\GameList.txt',
    '@Resources\\Calendar\\Events.txt',
    '@Resources\\Calendar\\Subscriptions.txt',
    '@Resources\\Themes\\User1.inc',
    '@Resources\\Themes\\Custom1.inc',
    '@Resources\\Themes\\Custom2.inc',
    '@Resources\\Themes\\Custom3.inc',
    '@Resources\\Themes\\Custom4.inc',
    'Skins\\Drives\\DriveTypes.inc',
    'Skins\\Music\\Data\\Now.txt',
    'Skins\\News\\Cache\\News.inc',
    'Skins\\News\\Feeds.inc',
    'Skins\\Process Monitoring\\Data\\Procs.txt',
    'Skins\\Quick Launch\\Apps.inc',
    'Skins\\Weather\\RainViewer\\IPLocation.inc',
    'Skins\\Weather\\RainViewer\\RainViewerSettings.inc',
]

# written while X2UI runs and filled again by themselves: not worth bringing back from a backup
CACHE = ['@Resources\\AlertTrigger.inc', 'Skins\\Music\\Data\\Now.txt', 'Skins\\News\\Cache\\News.inc', 'Skins\\Process Monitoring\\Data\\Procs.txt']

# made on your PC, never part of a package
MADE = [
    '@Resources\\UserLayout.inc',            # the panels you moved or resized
    '@Resources\\SensorSources.txt',         # which HWiNFO reading every setting points at
    '@Resources\\History\\*.csv',            # sensor history
    'Skins\\CPU\\Bindings.txt',
    'Skins\\GPU\\Bindings.txt',
    'Skins\\News\\Cache\\Read.txt',          # headlines already read
]

# kept files a release does not hold (made by a skin, or left over from an older version)
NOT_SHIPPED = ['@Resources\\Themes\\User1.inc', 'Skins\\Music\\Data\\Now.txt', 'Skins\\News\\Cache\\News.inc']

# VariableFiles in the .rmskin: Rainmeter keeps the values of the keys the new file also has
RMSKIN_VARS = [VARIABLES, '@Resources\\WeatherVariables.inc', '@Resources\\UserSensorInput.inc', '@Resources\\Alarms.inc',
               'Skins\\Quick Launch\\Apps.inc', 'Skins\\Weather\\RainViewer\\IPLocation.inc', 'Skins\\Drives\\DriveTypes.inc', 'Skins\\News\\Feeds.inc']

# only in the .rmskin: tells Setup that Rainmeter's installer put this copy here
RMSKIN_MARK = '@Resources\\Rmskin.txt'
RMSKIN_NOTE = ('Written by the .rmskin package. The first time Setup opens after the install, it brings your own files back from\r\n'
               'Skins\\@Backup\\X2ui (events, colours, sensor picks, history, the user layout) and deletes this file.\r\n')


def ps_list(items):
    return "@(\n    '" + "',\n    '".join(items) + "'\n)"


SHARED = r'''# ---------- shared by Install-X2ui.ps1 and X2ui-Update.ps1 (installer.py in the build writes it into both)
# Files that are yours once they exist: never replaced.
$Keep = --KEEP--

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
# ---------- end of the shared part'''


INSTALL_PS1 = r'''# Install-X2ui.ps1 (X2ui 4): installs or upgrades X2ui from this folder into your Rainmeter Skins folder.
#   Right-click > Run with PowerShell, or:  powershell -ExecutionPolicy Bypass -File .\Install-X2ui.ps1
# Files you edit are never replaced once they exist (sensor list, weather location, alarms, events, feeds, Quick Launch,
# game list, your colours). Variables.inc keeps all your values and only gains new keys. Rainmeter must be installed.
param([string]$SkinsPath = '', [switch]$NoLaunch)
$ErrorActionPreference = 'Stop'
$src = $PSScriptRoot
if (-not (Test-Path (Join-Path $src '@Resources'))) { Write-Host 'Run this from the X2ui folder (the one with Skins and @Resources).' -ForegroundColor Red; exit 1 }

--SHARED--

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
'''


UPDATE_PS1 = r'''# X2ui-Update.ps1 (X2UI 4): updates the suite from the GitHub releases of UpdateRepo (Variables.inc, e.g. DigitalRain84/X2ui).
#   -Check    prints one line for X2ui Settings: "V4.0.2 IS CURRENT", "V4.0.3 AVAILABLE", "NO UPDATE REPO SET" or "CHECK FAILED"
#   -Apply    downloads the newest release and installs it over the suite, keeping your settings
#   -Auto     -Check, then -Apply when a newer release exists (Master Control runs this when AutoUpdate=1)
#   -Restore  no download: after a .rmskin install over an older X2UI, brings your files back from Skins\@Backup (Setup runs it)
#   A tag that is not a version number prints "VERSION NOT COMPARABLE" and changes nothing.
# A release is a tag like v4.0.1 with an asset named X2ui*.zip whose SHA-256 digest GitHub publishes; a download that does not
# match it is never installed. The zip holds the X2ui folder (Skins, @Resources ...) or its contents. Files you edit are never
# replaced; Variables.inc only gains the new keys.
param([Parameter(Mandatory = $true)][string]$Root, [switch]$Check, [switch]$Apply, [switch]$Auto, [switch]$Restore)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
# the skins pass "#ROOTCONFIGPATH#.": a path ending in \ just before the closing quote would escape the quote
$Root = [IO.Path]::GetFullPath($Root.Trim().Trim('"')).TrimEnd('\')
$varsFile = Join-Path $Root '@Resources\Variables.inc'

--SHARED--

function Get-Var([string]$name) {
    if (-not (Test-Path -LiteralPath $varsFile)) { return '' }
    foreach ($l in Get-Content -LiteralPath $varsFile) { if ($l -match "^\s*$name\s*=\s*(.*)$") { return $Matches[1].Trim() } }
    return ''
}

# the version of the X2UI in a folder: Version.inc (replaced by every install), else Variables.inc (before 4.0.5)
function Get-Version([string]$suite) {
    foreach ($f in @('@Resources\Version.inc', '@Resources\Variables.inc')) {
        $p = Join-Path $suite $f
        if (Test-Path -LiteralPath $p) { foreach ($l in Get-Content -LiteralPath $p) { if ($l -match '^\s*Version\s*=\s*(\S+)') { return $Matches[1] } } }
    }
    return ''
}

if ($Restore) {
    # Rainmeter's installer moved the old folder to Skins\@Backup and kept only the values of keys the new .inc files have.
    # Your own files come back whole, so the result is the same as an update from X2ui Settings.
    $Bring = --BRING--
    $backups = Join-Path (Split-Path -Parent $Root) '@Backup'
    $old = Join-Path $backups (Split-Path -Leaf $Root)
    # only an X2UI 4 that this install replaced: the installer renews @Backup a moment before, a backup from another day is left alone
    if ((Get-Version $old) -notmatch '^4\.' -or ((Get-Date) - (Get-Item -LiteralPath $backups).LastWriteTime).TotalHours -gt 1) { $n = -1 }
    else {
        $n = 0
        foreach ($rel in $Bring) {
            $dir = Join-Path $old (Split-Path -Parent $rel)
            if (-not (Test-Path -LiteralPath $dir)) { continue }
            foreach ($f in @(Get-ChildItem -LiteralPath $dir -Filter (Split-Path -Leaf $rel) -File)) {
                if (Copy-IfChanged $f.FullName (Join-Path (Join-Path $Root (Split-Path -Parent $rel)) $f.Name)) { $n++ }
            }
        }
        # sounds you added yourself
        $dir = Join-Path $old '@Resources\Sounds'
        if (Test-Path -LiteralPath $dir) {
            $dir = (Get-Item -LiteralPath $dir).FullName
            foreach ($f in @(Get-ChildItem -LiteralPath $dir -Recurse -File)) {
                $to = Join-Path (Join-Path $Root '@Resources\Sounds') $f.FullName.Substring($dir.Length + 1)
                if (-not (Test-Path -LiteralPath $to)) { if (Copy-IfChanged $f.FullName $to) { $n++ } }
            }
        }
        try { Merge-Variables (Join-Path $old '@Resources\Variables.inc') $varsFile 'kept from before the install' } catch { }
    }
    # done: Setup looks for this file, so it goes last (a synced folder can hold it for a moment)
    $mark = Join-Path $Root '--MARK--'
    for ($i = 0; $i -lt 10 -and (Test-Path -LiteralPath $mark); $i++) {
        try { Remove-Item -LiteralPath $mark -Force -ErrorAction Stop } catch { Start-Sleep -Milliseconds 300 }
    }
    if ($n -lt 0) { 'NOTHING TO RESTORE' } else { "RESTORED $n FILES" }
    exit 0
}

$repo = Get-Var 'UpdateRepo'
$current = Get-Version $Root; if (-not $current) { $current = '0.0.0' }
if (-not $repo) { 'NO UPDATE REPO SET'; exit 0 }
try {
    $rel = Invoke-RestMethod -Uri "https://api.github.com/repos/$repo/releases/latest" -Headers @{ 'User-Agent' = 'X2UI-Updater'; 'Accept' = 'application/vnd.github+json' } -TimeoutSec 20
} catch { 'CHECK FAILED'; exit 1 }
$latest = ($rel.tag_name -replace '^[vV]', '').Trim()
# a tag such as "latest" or "4.1-beta" cannot be ordered against the installed version: say so and change nothing
$lv = $null; $cv = $null
if (-not [version]::TryParse($latest, [ref]$lv) -or -not [version]::TryParse($current, [ref]$cv)) { 'VERSION NOT COMPARABLE'; exit 1 }
$newer = $lv -gt $cv
if ($Check -or ($Auto -and -not $newer)) {
    if ($newer) { "V$latest AVAILABLE" } else { "V$current IS CURRENT" }
    if (-not $Auto) { exit 0 }
}
if (-not $newer -and -not $Apply) { exit 0 }
if (-not ($Apply -or $Auto)) { exit 0 }

# ---------- install
$tmp = Join-Path $env:TEMP ('X2ui-update-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
try {
    # only the release asset: GitHub publishes its SHA-256 digest ("sha256:<hex>"); its source zip has none
    $asset = $rel.assets | Where-Object { $_.name -like 'X2ui*.zip' } | Select-Object -First 1
    if (-not $asset) { throw 'release has no X2ui zip asset' }
    if ("$($asset.digest)" -notmatch '^sha256:([0-9a-fA-F]{64})$') { throw 'release asset has no sha-256 digest' }
    $want = $Matches[1]
    $zip = Join-Path $tmp 'x2ui.zip'
    Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zip -Headers @{ 'User-Agent' = 'X2UI-Updater' } -UseBasicParsing -TimeoutSec 120
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $want) { throw 'download does not match the published sha-256 digest' }
    Expand-Archive -Path $zip -DestinationPath (Join-Path $tmp 'x') -Force
    # find the folder that holds Skins and @Resources
    $src = Get-ChildItem -Path (Join-Path $tmp 'x') -Recurse -Directory -Filter '@Resources' | Select-Object -First 1
    if (-not $src) { throw 'release zip has no @Resources folder' }
    $r = Install-Files $src.Parent.FullName $Root 'added by the update'
    # anything left busy is tried again at the next check. The skin that ran this reloads Rainmeter when it reads UPDATED TO
    # (IfMatch -> !RefreshApp), wherever Rainmeter is installed
    if ($r.Busy.Count) { "UPDATE PAUSED: $($r.Busy.Count) FILE(S) IN USE" } else { "UPDATED TO V$latest" }
} catch { "UPDATE FAILED: $(($_.Exception.Message -split '[\r\n]')[0].TrimEnd('.').ToUpper())" }
finally { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }
'''


def build():
    shared = SHARED.replace('--KEEP--', ps_list(KEEP))
    bring = [k for k in KEEP if k not in CACHE] + MADE
    write_text('Install-X2ui.ps1', INSTALL_PS1.replace('--SHARED--', shared))
    write_text('@Resources/Scripts/X2ui-Update.ps1', UPDATE_PS1.replace('--SHARED--', shared)
               .replace('--BRING--', ps_list(bring).replace('\n', '\n    ')).replace('--MARK--', RMSKIN_MARK))
