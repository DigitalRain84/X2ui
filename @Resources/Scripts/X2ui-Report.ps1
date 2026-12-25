# X2ui-Report.ps1 (X2UI 4): REPORT ISSUE in X2ui Settings. Opens a new GitHub issue in your browser with your setup filled in.
# Nothing is sent until you submit the issue on GitHub, and everything collected is in its text, to check or remove first.
#   Collected: the versions of X2UI, Rainmeter, HWiNFO and Windows; CPU and GPU; screens; X2UI's theme and layout settings; the
#              open X2UI panels with their size and position; the names of the sensors the panels use; X2UI's errors and
#              warnings from Rainmeter's log (its log window opens for a moment if Log to file is off)
#   Left out:  location, keys, feeds, calendar, apps, web addresses, file paths, the names of the PC and the user. The files that
#              hold them are read here only to take them out of the log lines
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
$rini = @(); if ($Settings) { $rini = @(Get-Content -LiteralPath (Join-Path $Settings 'Rainmeter.ini')) }
if ($rini.Count) {
    foreach ($l in $rini) {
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

# ---------- Rainmeter's log, newest line first: @(level, time, source, message)
$from = ''; $seen = 0
function Read-LogFile([string]$path) {
    try {
        # Rainmeter keeps writing to it; the last 2 MB are plenty
        $f = New-Object IO.FileStream($path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]'ReadWrite, Delete')
        if ($f.Length -gt 2MB) { [void]$f.Seek(-2MB, [IO.SeekOrigin]::End) }
        $r = New-Object IO.StreamReader($f, [Text.Encoding]::UTF8)
        $text = $r.ReadToEnd(); $r.Dispose()
    } catch { return }
    $script:from = 'file'
    $m = [regex]::Matches($text, '(?m)^(ERRO|WARN) \((\d\d:\d\d:\d\d)[^)]*\) (.*?): ([^\r\n]*)')
    for ($i = $m.Count - 1; $i -ge [math]::Max(0, $m.Count - 3000); $i--) { $g = $m[$i].Groups; , @($g[1].Value, $g[2].Value, $g[3].Value, $g[4].Value) }
}
# Rainmeter's log window, through the interface Windows has for screen readers: the first $max rows of its list, each as level,
# time, source, message. As a grid, or, if Windows does not offer it as one, from the texts inside each row.
$clock = '^\d\d:\d\d:\d\d'
function Get-ListRows($list, [int]$max) {
    $p = $null
    if ($list.TryGetCurrentPattern([Windows.Automation.GridPattern]::Pattern, [ref]$p) -and $p.Current.ColumnCount -ge 4) {
        $n = [math]::Min($p.Current.RowCount, $max)
        for ($r = 0; $r -lt $n; $r++) { , @(foreach ($k in 0..3) { "$($p.GetItem($r, $k).Current.Name)" }) }
        return
    }
    $any = [Windows.Automation.Condition]::TrueCondition; $children = [Windows.Automation.TreeScope]::Children; $n = 0
    foreach ($e in $list.FindAll($children, $any)) {
        $c = @(foreach ($k in $e.FindAll($children, $any)) { "$($k.Current.Name)" })
        for ($i = 1; $i -lt $c.Count - 2; $i++) { if ($c[$i] -match $clock) { , @($c[($i - 1)..($i + 2)]); $n++; break } }
        if ($n -ge $max) { break }
    }
}
# The window is closed again unless it was open before; if it cannot be read it stays, to copy from.
function Read-LogWindow {
    $window = $null; $open = @()
    try {
        Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes -ErrorAction Stop
        $A = [Windows.Automation.AutomationElement]; $children = [Windows.Automation.TreeScope]::Children
        $session = (Get-Process -Id $PID).SessionId
        $id = [int](Get-Process -Name Rainmeter | Where-Object { $_.SessionId -eq $session } | Select-Object -First 1).Id
        $mine = New-Object Windows.Automation.PropertyCondition($A::ProcessIdProperty, $id)
        $dialog = New-Object Windows.Automation.PropertyCondition($A::ClassNameProperty, '#32770')
        $dialog = New-Object Windows.Automation.AndCondition($mine, $dialog)
        $list = New-Object Windows.Automation.PropertyCondition($A::ClassNameProperty, 'SysListView32')
        $open = @(foreach ($w in $A::RootElement.FindAll($children, $dialog)) { $w.Current.NativeWindowHandle })
        & $Rainmeter '!About' 'Log'
        for ($i = 0; $i -lt 30 -and -not $window; $i++) {
            Start-Sleep -Milliseconds 100
            foreach ($w in $A::RootElement.FindAll($children, $dialog)) {
                $l = $w.FindFirst([Windows.Automation.TreeScope]::Descendants, $list); if (-not $l) { continue }
                # other Rainmeter windows have lists too: the log's second column is a time
                $first = @(Get-ListRows $l 1)
                if ($first.Count -and $first[0][1] -match $clock) { $window = $w; break }
            }
        }
        if (-not $window) { return }
        foreach ($c in @(Get-ListRows $l 200)) {
            $script:seen++; $script:from = 'window'
            , @($c[0], ($c[1] -replace '\..*$', ''), $c[2], $c[3])
        }
    } catch { } finally {
        if ($window) { try { if ($open -notcontains $window.Current.NativeWindowHandle) { $window.GetCurrentPattern([Windows.Automation.WindowPattern]::Pattern).Close() } } catch { } }
    }
}
$rows = @(); if ($rini -match '^\s*Logging\s*=\s*1\s*$') { $rows = @(Read-LogFile (Join-Path $Settings 'Rainmeter.log')) }
if (-not $from) { $rows = @(Read-LogWindow) }

# what a log line may not carry: the user's own entries, and everything that looks like an address, a path or a place
$name = Split-Path -Leaf $Root
$names = @($env:USERNAME, $env:COMPUTERNAME, $env:USERDOMAIN)
$hide = $names + $v['PingHost'], $v['BrowserPath']
foreach ($f in '@Resources\WeatherVariables.inc', 'Skins\Weather\RainViewer\IPLocation.inc', 'Skins\News\Feeds.inc') { $hide += (Read-Inc $f).Values }
$apps = Read-Inc 'Skins\Quick Launch\Apps.inc'
$hide += foreach ($k in $apps.Keys) { if ($k -match '^QL\d+(Name|Path)$') { $apps[$k] } }
$hide += foreach ($l in Get-Content -LiteralPath (Join-Path $Root '@Resources\Calendar\Events.txt') -Encoding UTF8) { ($l -split '\|', 2)[1] }
$hide = @($hide | ForEach-Object { "$_".Trim() } | Where-Object { $_.Length -ge 4 -or ($_.Length -ge 2 -and $names -contains $_) } | Select-Object -Unique | Sort-Object -Property Length -Descending)
function Hide-Private([string]$s) {
    $s = [regex]::Replace($s, '(?i)[a-z]:[\\/][^"<>|*?]*?[\\/]' + [regex]::Escape($name) + '[\\/]', '')     # X2UI's own files: from its folder on
    $s = [regex]::Replace($s, '(?i)\b[a-z][a-z0-9+.-]*://[^\s"<>|]*|[\w.+-]+@[\w-]+\.[\w.-]+', '(address)')
    $s = [regex]::Replace($s, '(?i)(?<![a-z])[a-z]:[\\/][^"<>|*?]*|\\\\[\w.$-]+\\[^"<>|*?]*', '(path)')
    $s = [regex]::Replace($s, '(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])', '(IP)')
    $s = [regex]::Replace($s, '-?\d{1,3}\.\d{4,}', '(number)')
    foreach ($w in $hide) { $s = [regex]::Replace($s, '(?i)(?<!\w)' + [regex]::Escape($w) + '(?!\w)', '***') }
    $s = ($s -replace '[\x00-\x1f]+', ' ').Replace('`', "'").Trim()
    if ($s.Length -gt 200) { $s = $s.Substring(0, 197) + '...' }
    $s
}
$scripts = @(Get-ChildItem -LiteralPath $Root -Recurse -Filter *.lua | ForEach-Object { $_.Name })
$found = New-Object System.Collections.Generic.List[string]; $times = @{}
foreach ($r in $rows) {
    $level, $time, $src, $msg = $r
    if ($level -match '^(Notice|Debug)' -or $msg -match '^(Refreshing|Deactivating) skin') { continue }
    # a line without a source: one of our scripts, a line that names X2UI, or an error of Rainmeter's own that names no other skin
    $ours = if ($src) { $src.StartsWith("$name\", [StringComparison]::OrdinalIgnoreCase) }
            elseif ($msg -match '([^\\/:]+\.lua):\d+') { $scripts -contains $Matches[1].Trim() }
            else { $msg -match ('(?<!\w)' + [regex]::Escape($name) + '\\') -or ($msg -notmatch '\\' -and $level -match '^(Err|Warn)') }
    if (-not $ours) { continue }
    $where = $src -replace '^.*\\', '' -replace '\s+-\s+\[', ' ['
    $key = "$where $(Hide-Private $msg)".Trim()
    if ($times.ContainsKey($key)) { $times[$key][1]++; continue }
    if ($found.Count -ge 15) { continue }
    $times[$key] = @("$(switch -Wildcard ($level) { 'Err*' { 'ERRO' } 'Warn*' { 'WARN' } default { $level } }) $time", 1); $found.Add($key)
}
$log = New-Object System.Collections.Generic.List[string]
for ($i = $found.Count - 1; $i -ge 0; $i--) { $t = $times[$found[$i]]; $log.Add("$($t[0]) $($found[$i])$(if ($t[1] -gt 1) { " (x$($t[1]))" })") }
$span = if ($from -eq 'file') { 'since Rainmeter started' } else { "among the last $seen lines of Rainmeter's log" }
$about = if (-not $from) { "It could not be read here. Copy the lines that name $name from Rainmeter's log window into this section." }
         elseif ($log.Count) { "X2UI's errors and warnings $span, newest last. Report made at $(Get-Date -Format 'HH:mm:ss')." }
         elseif ($from -eq 'file') { "No errors or warnings from X2UI $span." }
         else { "No errors or warnings from X2UI $span. To keep them all, turn on Log to file in Rainmeter's settings, make the problem happen and use REPORT ISSUE again." }

# ---------- the issue
$head = @(
    '## What happened?', '', '', '',
    '## What did you expect to happen?', '', '', '',
    '## Steps to reproduce', '', '1. ', '',
    'Does it happen every time? ', '',
    '## Screenshots', '',
    'Drop screenshots here.', '', '',
    '## Rainmeter log', '')
$setup = @('',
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
$cut = 0; $gone = 0
while ($true) {
    $lines = @($about); if ($gone) { $lines += "$gone older left out to keep the link short." }
    if ($log.Count) { $lines += @('```') + $log.ToArray() + @('```') }
    $body = ($head + $lines + $setup + $sensors.ToArray() + @(if ($cut) { "- ($cut more left out to keep the link short)" })) -join "`n"
    $url = "https://github.com/$repo/issues/new?title=$(Encode '[BUG] ')&body=$(Encode $body)"
    # signed out, GitHub carries the link through its sign-in page, encoded once more: that fails from about 6200 characters
    if ([uri]::EscapeDataString($url).Length -le 5600) { break }
    # eight log lines and the first two sensor lists (temperatures, fans) go last
    if ($log.Count -gt 8 -or ($log.Count -and $sensors.Count -le 2)) { $log.RemoveAt(0); $gone++ }
    elseif ($sensors.Count) { $sensors.RemoveAt($sensors.Count - 1); $cut++ }
    else { break }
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
