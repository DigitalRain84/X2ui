# X2ui-Update.ps1 (X2UI 4): updates the suite from the GitHub releases of UpdateRepo (Variables.inc, e.g. DigitalRain84/X2ui).
#   -Check   prints one line for X2ui Settings: "V4.0.1 IS CURRENT", "V4.0.2 AVAILABLE", "NO UPDATE REPO SET" or "CHECK FAILED"
#   -Apply   downloads the newest release and installs it over the suite, keeping your settings
#   -Auto    -Check, then -Apply when a newer release exists (Master Control runs this when AutoUpdate=1)
# A release is a tag like v4.0.1 with an asset named X2ui*.zip (or, failing that, GitHub's source zip). The zip holds the X2ui folder
# (Skins, @Resources ...) or its contents. Files you edit are never replaced; Variables.inc only gains the new keys.
param([Parameter(Mandatory = $true)][string]$Root, [switch]$Check, [switch]$Apply, [switch]$Auto)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
# the skins pass "#ROOTCONFIGPATH#.": a path ending in \ just before the closing quote would escape the quote
$Root = [IO.Path]::GetFullPath($Root.Trim().Trim('"')).TrimEnd('\')
$varsFile = Join-Path $Root '@Resources\Variables.inc'

# files that belong to you once they exist (same list as the installer)
$Keep = @('@Resources\UserSensorInput.inc', '@Resources\WeatherVariables.inc', '@Resources\Alarms.inc', '@Resources\PopupState.inc',
          '@Resources\Calendar\Events.txt', '@Resources\Calendar\Subscriptions.txt', '@Resources\GameList.txt', '@Resources\Themes\User1.inc', '@Resources\Themes\Custom1.inc', '@Resources\Themes\Custom2.inc', '@Resources\Themes\Custom3.inc', '@Resources\Themes\Custom4.inc',
          'Skins\News\Feeds.inc', 'Skins\News\Cache\News.inc', 'Skins\Quick Launch\Apps.inc', 'Skins\Music\Data\Now.txt', 'Skins\Drives\DriveTypes.inc',
          'Skins\Weather\RainViewer\IPLocation.inc', 'Skins\Weather\RainViewer\RainViewerSettings.inc', '@Resources\AlertTrigger.inc',
          'Skins\Process Monitoring\Data\Procs.txt')

function Get-Var([string]$name) {
    if (-not (Test-Path $varsFile)) { return '' }
    foreach ($l in Get-Content $varsFile) { if ($l -match "^\s*$name\s*=\s*(.*)$") { return $Matches[1].Trim() } }
    return ''
}

function Merge-Variables([string]$newFile, [string]$liveFile) {
    # keep every value you have; add keys the new version introduces; always take the new Version
    $live = Get-Content $liveFile
    $have = @{}
    foreach ($l in $live) { if ($l -match '^\s*([^;=\s][^=]*?)\s*=') { $have[$Matches[1]] = 1 } }
    $add = New-Object System.Collections.Generic.List[string]
    $newVersion = $null
    foreach ($l in Get-Content $newFile) {
        if ($l -match '^\s*Version\s*=') { $newVersion = $l.Trim() }
        elseif ($l -match '^\s*([^;=\s][^=]*?)\s*=' -and -not $have.ContainsKey($Matches[1])) { $add.Add($l) }
    }
    $out = foreach ($l in $live) { if ($newVersion -and $l -match '^\s*Version\s*=') { $newVersion } else { $l } }
    if ($add.Count) { $out = @($out) + '' + '; ---------- added by the update ----------' + $add }
    [IO.File]::WriteAllLines($liveFile, [string[]]$out, [Text.Encoding]::Unicode)
}

$repo = Get-Var 'UpdateRepo'
$current = (Get-Var 'Version'); if (-not $current) { $current = '0.0.0' }
if (-not $repo) { 'NO UPDATE REPO SET'; exit 0 }
try {
    $rel = Invoke-RestMethod -Uri "https://api.github.com/repos/$repo/releases/latest" -Headers @{ 'User-Agent' = 'X2UI-Updater'; 'Accept' = 'application/vnd.github+json' } -TimeoutSec 20
} catch { 'CHECK FAILED'; exit 1 }
$latest = ($rel.tag_name -replace '^[vV]', '').Trim()
$newer = $false
try { $newer = [version]$latest -gt [version]$current } catch { $newer = $latest -ne $current }
if ($Check -or ($Auto -and -not $newer)) {
    if ($newer) { "V$latest AVAILABLE" } else { "V$current IS CURRENT" }
    if (-not $Auto) { exit 0 }
}
if (-not $newer -and -not $Apply) { exit 0 }
if (-not ($Apply -or $Auto)) { exit 0 }

# ---------- install
$asset = $rel.assets | Where-Object { $_.name -like 'X2ui*.zip' } | Select-Object -First 1
$url = if ($asset) { $asset.browser_download_url } else { $rel.zipball_url }
$tmp = Join-Path $env:TEMP ('X2ui-update-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
try {
    $zip = Join-Path $tmp 'x2ui.zip'
    Invoke-WebRequest -Uri $url -OutFile $zip -Headers @{ 'User-Agent' = 'X2UI-Updater' } -UseBasicParsing -TimeoutSec 120
    Expand-Archive -Path $zip -DestinationPath (Join-Path $tmp 'x') -Force
    # find the folder that holds Skins and @Resources
    $src = Get-ChildItem -Path (Join-Path $tmp 'x') -Recurse -Directory -Filter '@Resources' | Select-Object -First 1
    if (-not $src) { throw 'release zip has no @Resources folder' }
    $src = $src.Parent.FullName
    Get-ChildItem -Path $src -Recurse -File | ForEach-Object {
        $rel_ = $_.FullName.Substring($src.Length + 1)
        $dst = Join-Path $Root $rel_
        if ($rel_ -eq '@Resources\Variables.inc' -and (Test-Path $dst)) { Merge-Variables $_.FullName $dst; return }
        if (($Keep -contains $rel_) -and (Test-Path $dst)) { return }
        New-Item -ItemType Directory -Force -Path (Split-Path $dst) | Out-Null
        Copy-Item -Force $_.FullName $dst
    }
    "UPDATED TO V$latest"
    $rm = @("$env:ProgramFiles\Rainmeter\Rainmeter.exe", "${env:ProgramFiles(x86)}\Rainmeter\Rainmeter.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($rm) { & $rm '!RefreshApp' }
} catch { "UPDATE FAILED: $($_.Exception.Message)" }
finally { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }
