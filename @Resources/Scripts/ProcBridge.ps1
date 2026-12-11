# ProcBridge.ps1 (X2UI 4): per-process CPU, private memory, disk IO and GPU from the Windows performance counters.
# Writes Data\Procs.txt every 2 s:  Total=procs|threads|handles  then  name|cpu%|privateBytes|ioBytesPerSec|gpu%  per process name.
# Exits when the skin stops touching Data\Alive.txt (skin closed / Rainmeter quit). One copy at a time (named mutex).
param([Parameter(Mandatory = $true)][string]$Folder)
$ErrorActionPreference = 'SilentlyContinue'
$created = $false
$mutex = New-Object System.Threading.Mutex($true, 'X2UI_ProcBridge', [ref]$created)
if (-not $created) { exit 0 }
New-Item -ItemType Directory -Force -Path $Folder | Out-Null
$out = Join-Path $Folder 'Procs.txt'; $tmp = $out + '.tmp'; $alive = Join-Path $Folder 'Alive.txt'
$cores = [Environment]::ProcessorCount
$procCat = New-Object Diagnostics.PerformanceCounterCategory 'Process'
$gpuCat = $null
try { if ([Diagnostics.PerformanceCounterCategory]::Exists('GPU Engine')) { $gpuCat = New-Object Diagnostics.PerformanceCounterCategory 'GPU Engine' } } catch { }
$skip = @{ '_Total' = 1; 'Idle' = 1; 'Memory Compression' = 1 }
$prevP = $null; $prevG = $null
while ($true) {
    if ((Test-Path $alive) -and ((Get-Date) - (Get-Item $alive).LastWriteTime).TotalSeconds -gt 20) { break }
    $p = $procCat.ReadCategory()
    $g = $null; if ($gpuCat) { try { $g = $gpuCat.ReadCategory() } catch { } }
    if ($prevP) {
        $cpuNow = $p['% Processor Time']; $cpuOld = $prevP['% Processor Time']
        $ioNow = $p['IO Data Bytes/sec']; $ioOld = $prevP['IO Data Bytes/sec']
        $mem = $p['Working Set - Private']; $ids = $p['ID Process']; $thr = $p['Thread Count']; $hnd = $p['Handle Count']
        # GPU: busiest engine per process id (what Task Manager shows)
        $gpuPid = @{}
        if ($g -and $prevG) {
            $un = $g['Utilization Percentage']; $uo = $prevG['Utilization Percentage']
            $eng = @{}
            foreach ($k in $un.Keys) {
                $o = $uo[$k]; if ($null -eq $o) { continue }
                if ($k -match '^pid_(\d+)_.*engtype_(.+)$') {
                    $v = [Diagnostics.CounterSample]::Calculate($o.Sample, $un[$k].Sample)
                    $key = $Matches[1] + '|' + $Matches[2]
                    if ($eng.ContainsKey($key)) { $eng[$key] += $v } else { $eng[$key] = $v }
                }
            }
            foreach ($k in $eng.Keys) { $id = $k.Split('|')[0]; if (-not $gpuPid.ContainsKey($id) -or $eng[$k] -gt $gpuPid[$id]) { $gpuPid[$id] = $eng[$k] } }
        }
        $agg = @{}; $nP = 0; $nT = 0; $nH = 0
        foreach ($k in $cpuNow.Keys) {
            if ($skip.ContainsKey($k)) { continue }
            $nP++
            $nT += [int64]$thr[$k].RawValue; $nH += [int64]$hnd[$k].RawValue
            $name = $k -replace '#\d+$', ''
            $c = 0; $io = 0
            $o = $cpuOld[$k]; if ($o) { $c = [Diagnostics.CounterSample]::Calculate($o.Sample, $cpuNow[$k].Sample) / $cores }
            $o = $ioOld[$k]; if ($o -and $ioNow[$k]) { $io = [Diagnostics.CounterSample]::Calculate($o.Sample, $ioNow[$k].Sample) }
            $m = 0; if ($mem[$k]) { $m = [int64]$mem[$k].RawValue }
            $gp = 0; if ($ids[$k]) { $id = [string]$ids[$k].RawValue; if ($gpuPid.ContainsKey($id)) { $gp = $gpuPid[$id] } }
            if (-not $agg.ContainsKey($name)) { $agg[$name] = @(0.0, [int64]0, 0.0, 0.0) }
            $a = $agg[$name]; $a[0] += $c; $a[1] += $m; $a[2] += $io; $a[3] += $gp
        }
        $sb = New-Object Text.StringBuilder
        [void]$sb.AppendLine("Total=$nP|$nT|$nH")
        $inv = [Globalization.CultureInfo]::InvariantCulture
        foreach ($k in $agg.Keys) {
            $a = $agg[$k]
            [void]$sb.AppendLine(($k -replace '\|', '/') + '|' + $a[0].ToString('0.0', $inv) + '|' + $a[1] + '|' + ([int64]$a[2]) + '|' + ([math]::Min(100, $a[3])).ToString('0', $inv))
        }
        [IO.File]::WriteAllText($tmp, $sb.ToString(), [Text.Encoding]::UTF8)
        Move-Item -Force $tmp $out
    }
    $prevP = $p; $prevG = $g
    Start-Sleep -Milliseconds 2000
}
