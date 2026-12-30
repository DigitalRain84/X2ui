# Get-DriveInfo.ps1 (X2UI 4): the kind and model of the disk behind each drive letter, for the Drives panel.
#   -Drives "C:|D:||..."  slot order, blanks kept     -OutputFile  Drives\DriveTypes.inc (written only when it changes)
# Kinds: NVME, SATA SSD, SSD, HDD, USB, SD CARD, NETWORK, OPTICAL, VIRTUAL, ARRAY, DISK (a local disk Windows will not
# describe). Each drive is read on its own, so one that cannot be read never stops the rest. Prints CHANGED, OK or FAILED.
# A reading without details (SSD, DISK) never replaces a precise one of the same drive.
param([string]$Drives = '', [Parameter(Mandatory = $true)][string]$OutputFile)
$ErrorActionPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'

# every disk, read once: Get-Disk (bus, model) and Get-PhysicalDisk (media, spindle speed), by disk number
$disk = @{}; $phys = @{}
try { foreach ($x in @(Get-Disk -ErrorAction Stop)) { $disk[[string]$x.Number] = $x } } catch { }
try { foreach ($x in @(Get-PhysicalDisk -ErrorAction Stop)) { $phys[[string]$x.DeviceId] = $x } } catch { }
# Win32_DiskDrive: the hardware ID names NVMe where the bus is hidden (RAID mode, some drivers)
$wmi = @{}
try { foreach ($x in @(Get-CimInstance Win32_DiskDrive -ErrorAction Stop)) { $wmi[[string]$x.Index] = $x } } catch { }
# HWiNFO's S.M.A.R.T. sensors, by drive letter: "S.M.A.R.T.: MODEL (SERIAL) [D:, E:]". Only NVMe drives report available spare.
$hw = @{}
$vsb = Get-ItemProperty -Path 'HKCU:\Software\HWiNFO64\VSB' -ErrorAction SilentlyContinue
if ($vsb) {
    for ($i = 0; $i -lt 2000; $i++) {
        $sn = $vsb."Sensor$i"; if ($null -eq $sn) { if ($i -gt 0 -and $null -eq $vsb."Label$i") { break } else { continue } }
        if ($sn -notmatch 'S\.M\.A\.R\.T\.?:?\s*(.*?)\s*(\([^()]*\))?\s*\[([A-Z]:[^\]]*)\]') { continue }
        $hm = $Matches[1]; $hl = $Matches[3]
        foreach ($c in [regex]::Matches($hl, '([A-Z]):')) {
            $k = $c.Groups[1].Value
            if (-not $hw.ContainsKey($k)) { $hw[$k] = @{ Model = ($hm -replace '\s{2,}', ' '); Spare = $false } }
            if ([string]$vsb."Label$i" -match '(?i)available spare') { $hw[$k].Spare = $true }
        }
    }
}
function Norm([string]$v) { return ($v -replace '[^A-Za-z0-9]', '').ToUpper() }

function Clean([string]$v) {
    if (-not $v) { return '' }
    $v = ($v -replace '[\r\n\t#;\[\]=]+', ' ' -replace '\s{2,}', ' ').Trim()
    return (-join ($v.ToCharArray() | ForEach-Object { if ([int]$_ -ge 32 -and [int]$_ -le 126) { $_ } else { '?' } }))
}

function DiskNumber([string]$l) {
    try { $p = Get-Partition -DriveLetter $l -ErrorAction Stop | Select-Object -First 1; if ($p) { return [string]$p.DiskNumber } } catch { }
    try {   # older Windows / no Storage module: logical disk -> partition -> disk drive
        $ld = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($l):'" -ErrorAction Stop
        foreach ($pt in @(Get-CimAssociatedInstance -InputObject $ld -ResultClassName Win32_DiskPartition -ErrorAction Stop)) {
            foreach ($dd in @(Get-CimAssociatedInstance -InputObject $pt -ResultClassName Win32_DiskDrive -ErrorAction Stop)) { return [string]$dd.Index }
        }
    } catch { }
    if ($hw.ContainsKey($l)) {   # Windows can't say (a dynamic disk): the one disk with the model HWiNFO names for this letter
        $want = Norm $hw[$l].Model
        $hit = @(@($disk.Keys) + @($phys.Keys) + @($wmi.Keys) | Select-Object -Unique | Where-Object {
            $k = $_; $want -and @($disk[$k].FriendlyName, $phys[$k].FriendlyName, $wmi[$k].Model | Where-Object { $_ -and (Norm $_) -eq $want }).Count })
        if ($hit.Count -eq 1) { return [string]$hit[0] }
    }
    return $null
}

function Kind([string]$drive) {
    $l = ([regex]::Match($drive, '[A-Za-z]')).Value.ToUpper()
    if (-not $l) { return @('', '') }
    $ld = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($l):'"
    if ($ld) {
        switch ([int]$ld.DriveType) {
            4 { return @('NETWORK', [string]$ld.ProviderName) }
            5 { return @('OPTICAL', '') }
        }
    }
    $n = DiskNumber $l
    $d = if ($null -ne $n) { $disk[$n] } else { $null }
    $p = if ($null -ne $n) { $phys[$n] } else { $null }
    $w = if ($null -ne $n) { $wmi[$n] } else { $null }
    $h = $hw[$l]
    $media = "$(if ($p) { $p.MediaType })".ToUpper()   # (quoted: an empty $() has no ToUpper and would end the drive's reading)
    # the Storage module names these; a bare CIM read gives the numbers instead ($bus and $BUS would be one variable)
    $BUSNAME = @{ '3' = 'ATA'; '7' = 'USB'; '8' = 'RAID'; '11' = 'SATA'; '12' = 'SD'; '13' = 'MMC'; '14' = 'VIRTUAL'; '15' = 'FILE BACKED VIRTUAL'; '16' = 'SPACES'; '17' = 'NVME' }
    # Get-Disk's bus first, then Get-PhysicalDisk's; unknown (0) and unspecified say nothing
    $buses = @($(if ($d) { $d.BusType }), $(if ($p) { $p.BusType }) | ForEach-Object { ([string]$_).ToUpper() } |
               ForEach-Object { if ($BUSNAME.ContainsKey($_)) { $BUSNAME[$_] } else { $_ } } | Where-Object { $_ -and $_ -notmatch '^(0|UNKNOWN|UNSPECIFIED)$' })
    $bus = if ($buses.Count) { [string]$buses[0] } else { '' }
    if ($media -eq '3') { $media = 'HDD' } elseif ($media -eq '4') { $media = 'SSD' }
    $model = [string]$(if ($d -and $d.FriendlyName) { $d.FriendlyName } elseif ($p) { $p.FriendlyName } else { '' })
    if (-not $model -and $w) { $model = [string]$w.Model }
    if (-not $model -and $h) { $model = [string]$h.Model }
    $m = $model.ToUpper()
    # spindle speed: a number, or a word such as Unknown on some disks (it ended the drive's reading): -1 then, as for none
    $spin = -1; $sp = [int64]0
    if ($p -and [int64]::TryParse("$($p.SpindleSpeed)", [ref]$sp)) { $spin = $sp }
    if ($buses -contains 'NVME' -or $m -match 'NVME' -or ($w -and [string]$w.PNPDeviceID -match 'NVME')) { return @('NVME', $model) }
    if ($h -and $h.Spare -and $bus -ne 'USB') { return @('NVME', $model) }
    if ($bus -eq 'SD' -or $bus -eq 'MMC' -or $m -match '\b(SD|SDXC|SDHC|MICROSD|MMC)\b|CARD READER|SD/MMC') { return @('SD CARD', $model) }
    if ($bus -eq 'USB' -or ($ld -and [int]$ld.DriveType -eq 2)) { return @('USB', $model) }
    if ($bus -match 'FILE BACKED VIRTUAL|VIRTUAL') { return @('VIRTUAL', $model) }
    if ($bus -eq 'RAID' -or $bus -eq 'SPACES') { return @('ARRAY', $model) }
    $ssd = $media -eq 'SSD' -or $spin -eq 0 -or $m -match '\bSSD\b|SOLID STATE'
    $hdd = $media -eq 'HDD' -or ($spin -gt 0 -and $spin -lt 4294967295)
    if ($ssd) { if ($bus -eq 'SATA' -or $bus -eq 'ATA') { return @('SATA SSD', $model) } else { return @('SSD', $model) } }
    if ($hdd) { return @('HDD', $model) }
    return @('DISK', $model)
}

$old = ''
try { if (Test-Path -LiteralPath $OutputFile) { $old = ([IO.File]::ReadAllText($OutputFile)) -replace "`r?`n", "`r`n" } } catch { }
function Old([string]$key) { return ([regex]::Match($old, "(?m)^$key=([^`r`n]*)")).Groups[1].Value }

$lines = New-Object System.Collections.Generic.List[string]
[void]$lines.Add('[Variables]')
$list = @($Drives -split '\|')
for ($i = 0; $i -lt $list.Count; $i++) {
    $k = @('', '')
    try { $k = Kind $list[$i] } catch { if ($list[$i] -match '[A-Za-z]') { $k = @('DISK', '') } }
    $ot = Old "Drive$($i + 1)Type"; $om = Old "Drive$($i + 1)Model"
    if (@('SSD', 'DISK') -contains $k[0] -and $ot -and @('SSD', 'DISK') -notcontains $ot -and (-not $k[1] -or (Clean $k[1]) -ceq $om)) { $k = @($ot, $om) }
    [void]$lines.Add(('Drive{0}Type={1}' -f ($i + 1), (Clean $k[0])))
    [void]$lines.Add(('Drive{0}Model={1}' -f ($i + 1), (Clean $k[1])))
}
$new = ($lines -join "`r`n") + "`r`n"
if ($old -ceq $new) { Write-Output 'OK'; exit 0 }
# CHANGED makes the panel load again: only when the file really was written
try { [IO.File]::WriteAllText($OutputFile, $new, [Text.Encoding]::ASCII); Write-Output 'CHANGED' } catch { Write-Output 'FAILED' }
