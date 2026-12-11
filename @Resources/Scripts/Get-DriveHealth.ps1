# Get-DriveHealth.ps1 (X2UI 4): remaining life, drive warning and drive failure for the disks behind drive letters.
# Prints  <slot>|<life % or blank>|<YES|NO|blank warning>|<YES|NO|blank failure>|<HWINFO|WINDOWS|NONE>
# HWiNFO first: its S.M.A.R.T. readings "Drive Remaining Life", "Drive Warning" and "Drive Failure" (each needs
# "Report value in Gadget" ticked in HWiNFO), matched to the drive by the letter in HWiNFO's sensor name, else by model. Otherwise Windows' own disk health:
# life = 100 - wear, warning = health "Warning", failure = health "Unhealthy".
param([string]$Drives = '')   # slot order: "C:|D:||..." (blank slots kept, so line numbers match the slots)
$ErrorActionPreference = 'SilentlyContinue'
function Norm([string]$s) { ($s -replace '[^A-Za-z0-9]', '').ToLower() }

# HWiNFO gadget readings, grouped by sensor
$smart = @{}
$vsb = Get-ItemProperty -Path 'HKCU:\Software\HWiNFO64\VSB' -ErrorAction SilentlyContinue
if ($vsb) {
    for ($i = 0; $i -lt 2000; $i++) {
        $sn = $vsb."Sensor$i"; if ($null -eq $sn) { if ($i -gt 0 -and $null -eq $vsb."Label$i") { break } else { continue } }
        if ($sn -notmatch 'S\.M\.A\.R\.T') { continue }
        $lab = [string]$vsb."Label$i"; $val = [string]$vsb."Value$i"
        if (-not $smart.ContainsKey($sn)) { $smart[$sn] = @{} }
        if ($lab -match '(?i)remaining life') { $smart[$sn].Life = ($val -replace '[^0-9.]', '') }
        elseif ($lab -match '(?i)drive warning') { $smart[$sn].Warn = $val }
        elseif ($lab -match '(?i)drive failure') { $smart[$sn].Fail = $val }
    }
}
function YesNo([string]$v) { if ($v -match '(?i)^\s*(yes|1)') { 'YES' } elseif ($v -match '(?i)^\s*(no|0)') { 'NO' } else { '' } }

$letters = @($Drives -split '\|')
for ($i = 0; $i -lt $letters.Count; $i++) {
    $l = ([string]$letters[$i]) -replace '[:\\\s]', ''
    if (-not $l) { continue }
    $life = ''; $warn = ''; $fail = ''; $src = 'NONE'
    $part = Get-Partition -DriveLetter $l -ErrorAction SilentlyContinue | Select-Object -First 1
    $disk = if ($part) { Get-Disk -Number $part.DiskNumber -ErrorAction SilentlyContinue } else { $null }
    $pd = if ($part) { Get-PhysicalDisk | Where-Object { $_.DeviceId -eq [string]$part.DiskNumber } | Select-Object -First 1 } else { $null }
    # HWiNFO: the S.M.A.R.T. sensor that names this drive letter ("... [C:]" or "[D:, E:]"), else the one holding
    # this disk's model (and its serial, when two disks share a model)
    $hits = @($smart.Keys | Where-Object { $_ -match ('\[([A-Z]:,\s*)*' + $l + ':') })
    if (-not $hits.Count -and $disk -and $smart.Count) {
        $model = Norm $disk.FriendlyName; $serial = Norm $disk.SerialNumber
        $hits = @($smart.Keys | Where-Object { $model -and (Norm $_).Contains($model) })
        if ($hits.Count -gt 1 -and $serial) { $s2 = @($hits | Where-Object { (Norm $_).Contains($serial) }); if ($s2.Count) { $hits = $s2 } }
    }
    if ($hits.Count) {
        $h = $smart[$hits[0]]
        if ($h.Life) { $life = [string][math]::Round([double]$h.Life) }
        $warn = YesNo $h.Warn; $fail = YesNo $h.Fail; $src = 'HWINFO'
    }
    # Windows fills whatever HWiNFO did not report
    if ($pd) {
        if (-not $life) { $rc = $pd | Get-StorageReliabilityCounter -ErrorAction SilentlyContinue; if ($rc -and $null -ne $rc.Wear) { $life = [string](100 - [int]$rc.Wear) } }
        $hs = [string]$pd.HealthStatus
        if (-not $warn -and $hs) { $warn = if ($hs -eq 'Warning') { 'YES' } else { 'NO' } }
        if (-not $fail -and $hs) { $fail = if ($hs -eq 'Unhealthy') { 'YES' } else { 'NO' } }
        if ($src -eq 'NONE') { $src = 'WINDOWS' }
    }
    "$($i + 1)|$life|$warn|$fail|$src"
}
