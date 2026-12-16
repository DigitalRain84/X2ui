# Get-DriveInfo.ps1 (X2UI 4): the kind and model of the disk behind each drive letter, for the Drives panel.
#   -Drives "C:|D:||..."  slot order, blanks kept     -OutputFile  Drives\DriveTypes.inc (written only when it changes)
# Kinds: NVME, SATA SSD, SSD, HDD, USB, SD CARD, NETWORK, OPTICAL, VIRTUAL, ARRAY, DISK (a local disk Windows will not
# describe). Each drive is read on its own, so one that cannot be read never stops the rest. Prints CHANGED or OK.
param([string]$Drives = '', [Parameter(Mandatory = $true)][string]$OutputFile)
$ErrorActionPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'

# every disk, read once: Get-Disk (bus, model) and Get-PhysicalDisk (media, spindle speed), by disk number
$disk = @{}; $phys = @{}
try { foreach ($x in @(Get-Disk -ErrorAction Stop)) { $disk[[string]$x.Number] = $x } } catch { }
try { foreach ($x in @(Get-PhysicalDisk -ErrorAction Stop)) { $phys[[string]$x.DeviceId] = $x } } catch { }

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
    $bus   = ([string]$(if ($d) { $d.BusType } elseif ($p) { $p.BusType })).ToUpper()
    $media = ([string]$(if ($p) { $p.MediaType })).ToUpper()
    # the Storage module names these; a bare CIM read gives the numbers instead
    $BUS = @{ '3' = 'ATA'; '7' = 'USB'; '8' = 'RAID'; '11' = 'SATA'; '12' = 'SD'; '13' = 'MMC'; '14' = 'VIRTUAL'; '15' = 'FILE BACKED VIRTUAL'; '16' = 'SPACES'; '17' = 'NVME' }
    if ($BUS.ContainsKey($bus)) { $bus = $BUS[$bus] }
    if ($media -eq '3') { $media = 'HDD' } elseif ($media -eq '4') { $media = 'SSD' }
    $model = [string]$(if ($d -and $d.FriendlyName) { $d.FriendlyName } elseif ($p) { $p.FriendlyName } else { '' })
    if (-not $model -and $null -ne $n) { $model = [string](Get-CimInstance Win32_DiskDrive -Filter "Index=$n").Model }
    $m = $model.ToUpper()
    $spin = if ($p) { [int64]$p.SpindleSpeed } else { -1 }
    if ($bus -eq 'NVME' -or $m -match 'NVME') { return @('NVME', $model) }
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

$lines = New-Object System.Collections.Generic.List[string]
[void]$lines.Add('[Variables]')
$list = @($Drives -split '\|')
for ($i = 0; $i -lt $list.Count; $i++) {
    $k = @('', '')
    try { $k = Kind $list[$i] } catch { if ($list[$i] -match '[A-Za-z]') { $k = @('DISK', '') } }
    [void]$lines.Add(('Drive{0}Type={1}' -f ($i + 1), (Clean $k[0])))
    [void]$lines.Add(('Drive{0}Model={1}' -f ($i + 1), (Clean $k[1])))
}
$new = ($lines -join "`r`n") + "`r`n"
$old = ''
try { if (Test-Path -LiteralPath $OutputFile) { $old = ([IO.File]::ReadAllText($OutputFile)) -replace "`r?`n", "`r`n" } } catch { }
if ($old -ceq $new) { Write-Output 'OK'; exit 0 }
[IO.File]::WriteAllText($OutputFile, $new, [Text.Encoding]::ASCII)
Write-Output 'CHANGED'
