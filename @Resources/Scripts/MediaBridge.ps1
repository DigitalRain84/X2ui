# MediaBridge.ps1 (X2UI 4): Windows media session (SMTC) <-> the Music skin.
# Writes Data\Now.txt every half second; runs commands from Data\Cmd.txt (play, next, prev, shuffle, repeat, seek <0-1>).
# Exits when the skin stops touching Data\Alive.txt (closed / Rainmeter quit). One copy at a time (named mutex).
# Album art: the cover Windows already has for the track (SMTC thumbnail; nothing is fetched from the internet) is saved as
# Data\art_<n>.jpg (a new name per track so Rainmeter shows the new picture). A replaced cover is deleted 3 s later, once the skin
# has read the new Now.txt (it reads it about once a second, but redraws up to every 50 ms with LIVE spectrum on, and a
# picture deleted under it logs 'Unable to open' on every redraw). All of them are deleted when the bridge exits and again
# when it next starts, each time after Now.txt has stopped naming them.
param([Parameter(Mandatory = $true)][string]$Folder)
$ErrorActionPreference = 'SilentlyContinue'
$created = $false
$mutex = New-Object System.Threading.Mutex($true, 'X2UI_MediaBridge', [ref]$created)
if (-not $created) { exit 0 }
New-Item -ItemType Directory -Force -Path $Folder | Out-Null
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, [Type]$type) { $t = $asTaskGeneric.MakeGenericMethod($type).Invoke($null, @($op)); $t.Wait(-1) | Out-Null; $t.Result }
[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.Streams.IRandomAccessStreamWithContentType, Windows.Storage.Streams, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.Streams.IInputStream, Windows.Storage.Streams, ContentType = WindowsRuntime] | Out-Null
$mgr = Await ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
$now = Join-Path $Folder 'Now.txt'; $cmd = Join-Path $Folder 'Cmd.txt'; $alive = Join-Path $Folder 'Alive.txt'; $art = ''; $artN = 0
function ClearArt { Get-ChildItem -LiteralPath $Folder -Filter 'art*.jpg' | Remove-Item -Force }
# covers that have been replaced, deleted once Now.txt has stopped naming them for 3 s
$retire = New-Object System.Collections.Generic.List[object]
function RetireArt { $cut = (Get-Date).AddSeconds(-3); foreach ($r in @($retire)) { if ($r.T -lt $cut) { Remove-Item -LiteralPath $r.F -Force; [void]$retire.Remove($r) } } }
# a cover left by an earlier bridge may still be named in Now.txt: stop naming it, give the skin time to read that, then clear
if (Get-ChildItem -LiteralPath $Folder -Filter 'art*.jpg') {
    [System.IO.File]::WriteAllLines($now, [string[]]@('Track=Nothing playing', ('Stamp=' + [DateTimeOffset]::UtcNow.ToUnixTimeSeconds())), (New-Object System.Text.UTF8Encoding($false)))
    Start-Sleep -Milliseconds 2500
}
ClearArt
$lastKey = ''; $artTries = 0
$log = Join-Path $Folder 'MediaBridge.log'
if ((Test-Path -LiteralPath $log) -and (Get-Item -LiteralPath $log).Length -gt 256KB) { Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue }
# the cover image: a stream from Windows, copied to Data\art_<n>.jpg. PowerShell 5 cannot call methods on WinRT stream
# objects directly, so the .NET helpers are called through reflection (as Await does); DataReader in chunks as a fallback.
$asStreamForRead = [System.IO.WindowsRuntimeStreamExtensions].GetMethod('AsStreamForRead', [Type[]]@([Windows.Storage.Streams.IInputStream]))
$lastErr = ''
function LogOnce([string]$m) { if ($m -ne $script:lastErr) { $script:lastErr = $m; Add-Content -LiteralPath $log -Value ((Get-Date -Format s) + ' cover: ' + $m) } }
function SaveArt($thumb) {
    $script:artN++; $file = Join-Path $Folder ('art_' + $script:artN + '.jpg')
    try { $st = Await ($thumb.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType]) } catch { LogOnce ('open: ' + $_.Exception.Message); return '' }
    if (-not $st) { return '' }
    $ok = $false
    try {
        $ns = $asStreamForRead.Invoke($null, @($st))
        $fs = [System.IO.File]::Create($file); $ns.CopyTo($fs); $fs.Close(); $ns.Close(); $ok = $true
    } catch { LogOnce ('stream copy: ' + $_.Exception.InnerException.Message + $_.Exception.Message) }
    if (-not $ok) {
        try {
            $dr = [Windows.Storage.Streams.DataReader]::new($st)
            $ms = New-Object System.IO.MemoryStream
            while ($true) {
                $n = [uint32](Await ($dr.LoadAsync([uint32]65536)) ([uint32]))
                if ($n -eq 0) { break }
                $buf = New-Object byte[] $n; $dr.ReadBytes($buf); $ms.Write($buf, 0, $n)
            }
            [System.IO.File]::WriteAllBytes($file, $ms.ToArray()); $ok = $ms.Length -gt 0
        } catch { LogOnce ('reader: ' + $_.Exception.Message) }
    }
    if ($ok -and (Test-Path -LiteralPath $file) -and (Get-Item -LiteralPath $file).Length -gt 0) { return $file }
    Remove-Item -LiteralPath $file -Force
    return ''
}
function Fmt([TimeSpan]$t) { if ($t.TotalHours -ge 1) { '{0}:{1:00}:{2:00}' -f [int][math]::Floor($t.TotalHours), $t.Minutes, $t.Seconds } else { '{0}:{1:00}' -f [int][math]::Floor($t.TotalMinutes), $t.Seconds } }
function Clean([string]$s) { if ($null -eq $s) { '' } else { ($s -replace '[\r\n]+', ' ' -replace '#', '').Trim() } }
$selfTime = (Get-Item -LiteralPath $PSCommandPath).LastWriteTime
while ($true) {
    if ((Test-Path $alive) -and ((Get-Date) - (Get-Item $alive).LastWriteTime).TotalSeconds -gt 20) { break }
    # updated script: exit so the skin starts the new one
    if ((Get-Item -LiteralPath $PSCommandPath).LastWriteTime -ne $selfTime) { break }
    $s = $mgr.GetCurrentSession()
    if (Test-Path $cmd) {
        $lines = Get-Content $cmd; Remove-Item $cmd -Force
        if ($s) {
            foreach ($c in $lines) {
                $c = $c.Trim()
                if ($c -eq 'play') { [void]$s.TryTogglePlayPauseAsync() }
                elseif ($c -eq 'next') { [void]$s.TrySkipNextAsync() }
                elseif ($c -eq 'prev') { [void]$s.TrySkipPreviousAsync() }
                elseif ($c -eq 'shuffle') { $pi = $s.GetPlaybackInfo(); [void]$s.TryChangeShuffleActiveAsync(-not [bool]$pi.IsShuffleActive) }
                elseif ($c -eq 'repeat') { $pi = $s.GetPlaybackInfo(); $m = [int]$pi.AutoRepeatMode; [void]$s.TryChangeAutoRepeatModeAsync([Windows.Media.MediaPlaybackAutoRepeatMode](($m + 1) % 3)) }
                elseif ($c -match '^seek ([\d.]+)') {
                    $tl = $s.GetTimelineProperties(); $pos = [TimeSpan]::FromTicks([int64]($tl.EndTime.Ticks * [double]$Matches[1]))
                    [void]$s.TryChangePlaybackPositionAsync($pos.Ticks)
                }
            }
        }
    }
    $o = New-Object System.Collections.Generic.List[string]
    if ($s) {
        $p = Await ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
        $tl = $s.GetTimelineProperties(); $pi = $s.GetPlaybackInfo()
        $key = "$($p.Title)|$($p.Artist)"
        if ($key -ne $lastKey) {
            $lastKey = $key
            if ($art) { $retire.Add([pscustomobject]@{ F = $art; T = (Get-Date) }) }
            $art = ''; $artTries = 0
        }
        # players such as Spotify hand Windows the cover a moment after the title, so keep trying (every half second,
        # up to 10 s) until it arrives
        if (-not $art -and $artTries -lt 20) {
            $artTries++
            if ($artTries -gt 1) { $p = Await ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties]) }
            if ($p.Thumbnail) { $art = SaveArt $p.Thumbnail }
        }
        $pos = $tl.Position
        if ($pi.PlaybackStatus -eq 'Playing' -and $tl.LastUpdatedTime) { $pos = $pos + ((Get-Date).ToUniversalTime() - $tl.LastUpdatedTime.UtcDateTime) }
        if ($tl.EndTime.Ticks -gt 0 -and $pos -gt $tl.EndTime) { $pos = $tl.EndTime }
        $f = 0; if ($tl.EndTime.Ticks -gt 0) { $f = $pos.Ticks / $tl.EndTime.Ticks }
        $album = Clean $p.AlbumTitle
        $o.Add('Track=' + (Clean $p.Title)); $o.Add('Artist=' + (Clean $p.Artist)); $o.Add('Album=' + $album)
        $o.Add('Pos=' + (Fmt $pos)); $o.Add('Dur=' + (Fmt $tl.EndTime)); $o.Add('PosF=' + ([string]([math]::Round($f, 4))).Replace(',', '.'))
        $o.Add('Playing=' + [int]($pi.PlaybackStatus -eq 'Playing')); $o.Add('Shuffle=' + [int][bool]$pi.IsShuffleActive); $o.Add('Repeat=' + [int]$pi.AutoRepeatMode)
        $o.Add('Art=' + $(if ($art -and (Test-Path -LiteralPath $art)) { $art } else { '' })); $o.Add('App=' + $s.SourceAppUserModelId)
    } else { $o.Add('Track=Nothing playing') }
    $o.Add('Stamp=' + [DateTimeOffset]::UtcNow.ToUnixTimeSeconds())
    [System.IO.File]::WriteAllLines($now, $o, (New-Object System.Text.UTF8Encoding($false)))
    RetireArt
    Start-Sleep -Milliseconds 500
}
# stop naming the cover first, then delete it once the skin has had time to read that
[System.IO.File]::WriteAllLines($now, [string[]]@('Track=Nothing playing', 'Stamp=0'), (New-Object System.Text.UTF8Encoding($false)))
Start-Sleep -Milliseconds 2500
ClearArt
$mutex.ReleaseMutex()
