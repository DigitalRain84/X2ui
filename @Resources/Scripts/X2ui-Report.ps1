# X2ui-Report.ps1 (X2UI 4): REPORT ISSUE in X2ui Settings. Opens a new GitHub issue in your browser with your setup filled in.
# Nothing is sent until you submit the issue on GitHub, and everything collected is in its text, to check or remove first.
#   Collected: the versions of X2UI, Rainmeter, HWiNFO and Windows; CPU and GPU; screens; X2UI's theme and layout settings; the
#              open X2UI panels with their size and position; the names of the sensors the panels use
#   Left out:  location, keys, feeds, calendar, apps, file paths, the names of the PC and the user
# Prints OPENED or FAILED.
param([Parameter(Mandatory = $true)][string]$Root, [string]$Settings = '', [string]$Rainmeter = '', [string]$Screens = '')
$ErrorActionPreference = 'SilentlyContinue'
# the skin passes folders as "...\.": a path ending in \ just before the closing quote would escape the quote
$Root = [IO.Path]::GetFullPath($Root.Trim().Trim('"')).TrimEnd('\', '/')
if ($Settings) { $Settings = [IO.Path]::GetFullPath($Settings.Trim().Trim('"')) }

function Read-Inc([string]$rel) {
    $h = @{}
    foreach ($l in Get-Content -LiteralPath (Join-Path $Root $rel)) { if ($l -match '^\s*([^;=\s\[][^=]*?)\s*=\s*(.*?)\s*$') { $h[$Matches[1]] = $Matches[2] } }
    $h
}
$v = Read-Inc '@Resources\Variables.inc'
$pick = Read-Inc '@Resources\UserSensorInput.inc'
$x2 = (Read-Inc '@Resources\Version.inc')['Version']; if (-not $x2) { $x2 = $v['Version'] }

# ---------- X2UI, programs, hardware
$theme = @{ '1' = 'Patina'; '2' = 'Legacy'; '3' = 'Graphite'; '4' = 'Phosphor' }["$($v['Theme'])"]
$x2 = "$x2, theme $theme, effect $($v['Effect']), scale $($v['Scale'])"
if ($v['LayoutName']) { $x2 += ", layout $($v['LayoutName']) on screen $($v['LayoutMonitor'])" }
$x2 += ", Game Mode $(if ($v['GM'] -eq '1') { 'on' } else { 'off' }) ($($v['GameModeLayout']))"
$rm = "$((Get-Item -LiteralPath $Rainmeter).VersionInfo.FileVersion)".Trim()
$os = Get-CimInstance Win32_OperatingSystem
$nt = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$win = "$("$($os.Caption)" -replace '^Microsoft ', '') $($nt.DisplayVersion) (build $($os.BuildNumber).$($nt.UBR))"
$dpi = (Get-ItemProperty 'HKCU:\Control Panel\Desktop\WindowMetrics').AppliedDPI
if ($dpi) { $win += ", display scaling $([math]::Round($dpi / 96 * 100))%" }
$cpu = "$((Get-CimInstance Win32_Processor | Select-Object -First 1).Name)".Trim()
$gpu = @(Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name } | Select-Object -Unique) -join ' + '
$vsb = Get-ItemProperty 'HKCU:\Software\HWiNFO64\VSB'
$readings = @($vsb.PSObject.Properties | Where-Object { $_.Name -match '^Label\d+$' }).Count
$hw = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' | Where-Object { $_.DisplayName -like 'HWiNFO*' } | Select-Object -First 1
$hw = "$($hw.DisplayVersion) $(if (Get-Process HWiNFO64) { 'running' } else { 'not running' }), $readings readings in its Gadget list".Trim()

# ---------- open panels: name, size (panels with a size of their own), position
$sizes = @{
    'CPU' = 'CPUW', 'CPUH'
    'Calendar' = 'CalW', 'CalH'
    'Clock' = 'ClockW', 'ClockH'
    'Critical Monitoring' = 'CritW', 'CritH'
    'Drives' = 'DrivesW', 'DrivesH'
    'Fan Monitoring' = 'FansW', 'FansH'
    'Frames' = 'FramesW', 'FramesH'
    'GPU' = 'GPUW', 'GPUH'
    'History' = 'HistW', 'HistH'
    'Local AI' = 'FramesW', 'FramesH'
    'Master Control' = 'MCW', 'MCH'
    'Music' = 'MusicW', 'MusicH'
    'Network Monitoring' = 'NetW', 'NetH'
    'News' = 'NewsW', 'NewsH'
    'Process Monitoring' = 'ProcW', 'ProcH'
    'Quick Launch' = 'QLW', 'QLH'
    'System Info' = 'InfoW', 'InfoH'
    'Voltage Monitoring' = 'VoltW', 'VoltH'
    'Weather' = 'WxW', 'WxH'
}
$panels = @(); $cfg = $null; $on = $false; $x = ''; $y = ''
$own = (Split-Path -Leaf $Root) + '\Skins\'
function Add-Panel {
    if (-not $script:cfg -or -not $script:on) { return }
    $t = $script:cfg; $s = $script:sizes[$t]
    if ($s) { $t += " $($script:v[$s[0]])x$($script:v[$s[1]])" }
    if ("$($script:x)$($script:y)") { $t += " at $($script:x),$($script:y)" }
    $script:panels += $t
}
if ($Settings) {
    foreach ($l in Get-Content -LiteralPath (Join-Path $Settings 'Rainmeter.ini')) {
        if ($l -match '^\s*\[(.+)\]\s*$') {
            Add-Panel
            $s = $Matches[1]; $on = $false; $x = ''; $y = ''
            $cfg = if ($s.StartsWith($own, [StringComparison]::OrdinalIgnoreCase)) { $s.Substring($own.Length) } else { $null }
        }
        elseif ($cfg) {
            if ($l -match '^\s*Active\s*=\s*(\d+)') { $on = [int]$Matches[1] -gt 0 }
            elseif ($l -match '^\s*WindowX\s*=\s*(\S+)') { $x = $Matches[1] }
            elseif ($l -match '^\s*WindowY\s*=\s*(\S+)') { $y = $Matches[1] }
        }
    }
    Add-Panel
}

# ---------- sensor names, as HWiNFO lists them now; one it no longer lists gets the name X2UI noted (SensorSources.txt)
$was = @{}
foreach ($l in Get-Content -LiteralPath (Join-Path $Root '@Resources\SensorSources.txt') -Encoding UTF8) {
    $p = $l -split "`t"; if ($p.Count -ge 3) { $was[$p[0]] = ($p[2] -split '\|')[1] }
}
function Get-Names([string[]]$keys) {
    $o = New-Object System.Collections.Generic.List[string]
    foreach ($k in $keys) {
        $i = "$($pick[$k])"; if ($i -notmatch '^\d+$') { continue }
        $n = "$($vsb."Label$i")".Trim()
        if (-not $n) { $n = "$(if ($was[$k]) { $was[$k] } else { "reading $i" }) (not listed now)" }
        if (-not $o.Contains($n)) { $o.Add($n) }
    }
    $o -join ', '
}
$sensors = New-Object System.Collections.Generic.List[string]
foreach ($g in @(
    , @('Critical Monitoring', @('CritTemp1', 'CritTemp2', 'CritTemp3', 'CritTemp4', 'CritTemp5', 'CritTemp6', 'CritTemp7', 'CritTemp8', 'CritTemp9', 'CritTemp10', 'CritTemp11', 'CritTemp12', 'CritTemp13'))
    , @('Fans', @('FanSlot1', 'FanSlot2', 'FanSlot3', 'FanSlot4', 'FanSlot5', 'FanSlot6', 'FanSlot7', 'FanSlot8', 'FanSlot9', 'FanSlot10', 'FanSlot11', 'FanSlot12', 'FanSlot13', 'FanSlot14', 'FanSlot15', 'FanSlot16', 'FanSlot17', 'FanSlot18', 'FanSlot19', 'FanSlot20', 'FanSlot21', 'FanSlot22', 'FanSlot23', 'FanSlot24', 'FanSlot25', 'FanSlot26', 'FanSlot27', 'FanSlot28', 'FanSlot29', 'FanSlot30', 'FanSlot31', 'FanSlot32', 'FanSlot33', 'FanSlot34', 'FanSlot35', 'FanSlot36', 'FanSlot37', 'FanSlot38', 'FanSlot39', 'FanSlot40'))
    , @('CPU', @('CPUTempID', 'CPUTemp2ID', 'CPUTemp3ID', 'CPUStat1ID', 'CPUStat2ID', 'CPUStat3ID', 'CPUMultID', 'CPUClockID', 'CPUiGPUID'))
    , @('GPU', @('GPUTempID', 'GPUTemp2ID', 'GPUTemp3ID', 'GPUStat1ID', 'GPUStat2ID', 'GPUStat3ID', 'GPUStat4ID', 'GPUStat5ID', 'GPUStat6ID', 'GPUStat7ID', 'GPUStat8ID', 'GPUStat9ID', 'GPUStat10ID', 'GPUStat11ID', 'GPUStat12ID', 'GPUStat13ID', 'GPUStat14ID', 'GPUStat15ID', 'GPUStat16ID', 'GPUStat17ID', 'GPUStat18ID', 'GPUStat19ID', 'GPUStat20ID', 'GPUFpsPresID', 'GPUFpsDispID'))
    , @('Frames', @('FrFpsID', 'FrLowID', 'FrFtID', 'FrPresID', 'FrDispID', 'FrCpuBusyID', 'FrGpuBusyID'))
    , @('Voltages', @('VoltSlot1', 'VoltSlot2', 'VoltSlot3', 'VoltSlot4', 'VoltSlot5', 'VoltSlot6', 'VoltSlot7', 'VoltSlot8', 'VoltSlot9', 'VoltSlot10', 'VoltSlot11', 'VoltSlot12', 'VoltSlot13', 'VoltSlot14', 'VoltSlot15', 'VoltSlot16', 'VoltSlot17', 'VoltSlot18', 'VoltSlot19', 'VoltSlot20', 'VoltSlot21', 'VoltSlot22', 'VoltSlot23', 'VoltSlot24', 'VoltSlot25', 'VoltSlot26', 'VoltSlot27', 'VoltSlot28', 'VoltSlot29', 'VoltSlot30', 'VoltSlot31', 'VoltSlot32', 'VoltSlot33', 'VoltSlot34', 'VoltSlot35', 'VoltSlot36', 'VoltSlot37', 'VoltSlot38', 'VoltSlot39', 'VoltSlot40'))
)) { $n = Get-Names $g[1]; if ($n) { $sensors.Add("- **$($g[0]):** $n") } }

# ---------- the issue
$head = @(
    '## What happened?', '', '', '',
    '## What did you expect to happen?', '', '', '',
    '## Steps to reproduce', '', '1. ', '',
    'Does it happen every time? ', '',
    '## Screenshots and log', '',
    'Drop screenshots here. For errors, also the Rainmeter log: tray icon, About, Log.', '', '',
    '## Setup', '',
    'Filled in by X2ui Settings > REPORT ISSUE. Remove anything you would rather not share.', '',
    "- **X2UI:** $x2", "- **Rainmeter:** $rm", "- **HWiNFO64:** $hw", "- **Windows:** $win", "- **CPU:** $cpu", "- **GPU:** $gpu", "- **Screens:** $Screens",
    "- **Open panels:** $($panels -join '; ')", '',
    '**Sensors**', '')
$repo = $v['UpdateRepo']; if ($repo -notmatch '^[\w.-]+/[\w.-]+$') { $repo = 'DigitalRain84/X2ui' }
function Encode([string]$s) {
    # Windows PowerShell leaves ( ) * ' ! as they are; GitHub encodes them, so they count
    $s = [uri]::EscapeDataString($s).Replace('(', '%28').Replace(')', '%29').Replace('*', '%2A').Replace("'", '%27').Replace('!', '%21')
    $s.Replace('%20', '+').Replace('%2C', ',').Replace('%3A', ':').Replace('%2F', '/').Replace('%3B', ';')
}
$cut = 0
while ($true) {
    $body = ($head + $sensors.ToArray() + @(if ($cut) { "- ($cut more left out to keep the link short)" })) -join "`n"
    $url = "https://github.com/$repo/issues/new?title=$(Encode '[BUG] ')&body=$(Encode $body)"
    # signed out, GitHub carries the link through its sign-in page, encoded once more: that fails from about 6200 characters
    if ([uri]::EscapeDataString($url).Length -le 5600 -or -not $sensors.Count) { break }
    $sensors.RemoveAt($sensors.Count - 1); $cut++
}

# a small local page that goes straight on to GitHub: Windows refuses to open links this long itself
$link = $url.Replace('&', '&amp;').Replace('"', '%22')
$html = @"
<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="referrer" content="no-referrer"><title>X2UI: report an issue</title>
<meta http-equiv="refresh" content="0;url=$link"></head>
<body style="background:#0b0f12;color:#c9d6dc;font:16px sans-serif;padding:48px"><p>Opening a new GitHub issue with your setup filled in.</p>
<p><a style="color:#e8a33d" href="$link">Open it now</a> if nothing happens.</p></body></html>
"@
$page = Join-Path ([IO.Path]::GetTempPath()) 'X2ui-report.html'
try {
    [IO.File]::WriteAllText($page, $html, (New-Object Text.UTF8Encoding($false)))
    Start-Process -FilePath $page -ErrorAction Stop
    'OPENED'
} catch { 'FAILED' }
