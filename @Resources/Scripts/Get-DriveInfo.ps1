param(
    [string]$Drives = '',
    [Parameter(Mandatory = $true)][string]$OutputFile
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

function Normalize-DriveLetter {
    param([string]$Value)
    if ([string]::IsNullOrWhiteSpace($Value)) { return '' }
    $m = [regex]::Match($Value, '(?i)[A-Z]')
    if (-not $m.Success) { return '' }
    return $m.Value.ToUpperInvariant()
}

function Sanitize-IniValue {
    param([string]$Value)
    if ($null -eq $Value) { return '' }

    $s = [string]$Value
    $s = $s -replace '[\r\n\t]+', ' '
    $s = $s -replace '[#;\[\]=]', ' '
    $s = $s -replace '\s{2,}', ' '
    $s = $s.Trim()

    $chars = foreach ($c in $s.ToCharArray()) {
        if ([int][char]$c -ge 32 -and [int][char]$c -le 126) { $c } else { '?' }
    }
    return (-join $chars)
}

function Get-PhysicalDisksSafe {
    try { return @(Get-PhysicalDisk -ErrorAction Stop) }
    catch { return @() }
}

function Match-PhysicalDisk {
    param(
        $DiskNumber,
        [string]$UniqueId,
        [string]$SerialNumber,
        [string]$FriendlyName,
        [string]$Model
    )

    $physical = Get-PhysicalDisksSafe
    if ($physical.Count -eq 0) { return $null }

    if ($null -ne $DiskNumber) {
        $hit = $physical | Where-Object {
            [string]$_.DeviceId -eq [string]$DiskNumber
        } | Select-Object -First 1
        if ($null -ne $hit) { return $hit }
    }

    if (-not [string]::IsNullOrWhiteSpace($UniqueId)) {
        $hit = $physical | Where-Object {
            -not [string]::IsNullOrWhiteSpace([string]$_.UniqueId) -and
            ([string]$_.UniqueId -eq $UniqueId)
        } | Select-Object -First 1
        if ($null -ne $hit) { return $hit }
    }

    if (-not [string]::IsNullOrWhiteSpace($SerialNumber)) {
        $serial = $SerialNumber.Trim()
        $hit = $physical | Where-Object {
            -not [string]::IsNullOrWhiteSpace([string]$_.SerialNumber) -and
            ([string]$_.SerialNumber).Trim() -eq $serial
        } | Select-Object -First 1
        if ($null -ne $hit) { return $hit }
    }

    foreach ($name in @($FriendlyName, $Model)) {
        if ([string]::IsNullOrWhiteSpace($name)) { continue }
        $nameMatches = @($physical | Where-Object {
            [string]$_.FriendlyName -eq $name
        })
        if ($nameMatches.Count -eq 1) { return $nameMatches[0] }
    }

    return $null
}

function Classify-Storage {
    param(
        [string]$BusType,
        [string]$MediaType,
        [string]$Model,
        [string]$PnpDeviceId,
        [string]$InterfaceType
    )

    $bus = if ($BusType) { $BusType.Trim().ToUpperInvariant() } else { '' }
    $media = if ($MediaType) { $MediaType.Trim().ToUpperInvariant() } else { '' }
    $modelUpper = if ($Model) { $Model.ToUpperInvariant() } else { '' }
    $pnp = if ($PnpDeviceId) { $PnpDeviceId.ToUpperInvariant() } else { '' }
    $iface = if ($InterfaceType) { $InterfaceType.ToUpperInvariant() } else { '' }

    if ($bus -eq 'NVME' -or $pnp -match 'NVME' -or $modelUpper -match '\bNVME\b') {
        return 'NVME'
    }

    if ($media -eq 'HDD') {
        return 'HDD'
    }

    if ($media -eq 'SSD') {
        switch ($bus) {
            'SATA' { return 'SATA SSD' }
            'SAS'  { return 'SAS SSD' }
            'USB'  { return 'USB SSD' }
            default { return 'SSD' }
        }
    }

    if ($modelUpper -match '(^|[^A-Z])SSD([^A-Z]|$)|SOLID STATE') {
        if ($bus -eq 'SATA' -or $iface -eq 'IDE') { return 'SATA SSD' }
        return 'SSD'
    }

    # If Windows gives us a rotational medium clue through Win32_DiskDrive.
    if ($modelUpper -match '\bHDD\b') {
        return 'HDD'
    }

    if ($bus -and $bus -ne 'UNKNOWN' -and $bus -ne 'UNSPECIFIED') {
        return $bus
    }

    if ($iface -eq 'USB') { return 'USB' }
    if ($iface -eq 'IDE') { return 'SATA' }
    if ($iface -eq 'SCSI') { return 'SCSI' }

    return 'UNKNOWN'
}

function Resolve-ViaStorageCmdlets {
    param([string]$Letter)

    try {
        $partition = Get-Partition -DriveLetter $Letter -ErrorAction Stop | Select-Object -First 1
        if ($null -eq $partition) { return $null }

        $disk = $partition | Get-Disk -ErrorAction Stop | Select-Object -First 1
        if ($null -eq $disk) { return $null }

        $physical = Match-PhysicalDisk `
            -DiskNumber $disk.Number `
            -UniqueId ([string]$disk.UniqueId) `
            -SerialNumber ([string]$disk.SerialNumber) `
            -FriendlyName ([string]$disk.FriendlyName) `
            -Model ([string]$disk.Model)

        $media = ''
        $bus = [string]$disk.BusType
        $model = [string]$disk.FriendlyName

        if ($null -ne $physical) {
            if (-not [string]::IsNullOrWhiteSpace([string]$physical.MediaType)) {
                $media = [string]$physical.MediaType
            }
            if ([string]::IsNullOrWhiteSpace($bus) -and
                -not [string]::IsNullOrWhiteSpace([string]$physical.BusType)) {
                $bus = [string]$physical.BusType
            }
            if ([string]::IsNullOrWhiteSpace($model)) {
                $model = [string]$physical.FriendlyName
            }
        }

        return [pscustomobject]@{
            Type = Classify-Storage `
                -BusType $bus `
                -MediaType $media `
                -Model $model `
                -PnpDeviceId '' `
                -InterfaceType ''
            Model = $model
        }
    }
    catch {
        return $null
    }
}

function Resolve-ViaCimAssociations {
    param([string]$Letter)

    try {
        $logical = Get-CimInstance Win32_LogicalDisk -Filter ("DeviceID='{0}:'" -f $Letter) -ErrorAction Stop |
            Select-Object -First 1
        if ($null -eq $logical) { return $null }

        switch ([int]$logical.DriveType) {
            2 { return [pscustomobject]@{ Type='REMOVABLE'; Model='' } }
            4 { return [pscustomobject]@{ Type='NETWORK';   Model='' } }
            5 { return [pscustomobject]@{ Type='OPTICAL';   Model='' } }
        }

        $partitionLinks = @(Get-CimAssociatedInstance -InputObject $logical -Association Win32_LogicalDiskToPartition -ErrorAction Stop)
        if ($partitionLinks.Count -eq 0) { return $null }

        foreach ($partition in $partitionLinks) {
            $diskDrives = @(Get-CimAssociatedInstance -InputObject $partition -Association Win32_DiskDriveToDiskPartition -ErrorAction Stop)

            foreach ($diskDrive in $diskDrives) {
                $physical = Match-PhysicalDisk `
                    -DiskNumber $diskDrive.Index `
                    -UniqueId '' `
                    -SerialNumber ([string]$diskDrive.SerialNumber) `
                    -FriendlyName ([string]$diskDrive.Model) `
                    -Model ([string]$diskDrive.Model)

                $media = ''
                $bus = ''
                if ($null -ne $physical) {
                    $media = [string]$physical.MediaType
                    $bus = [string]$physical.BusType
                }

                $model = [string]$diskDrive.Model

                return [pscustomobject]@{
                    Type = Classify-Storage `
                        -BusType $bus `
                        -MediaType $media `
                        -Model $model `
                        -PnpDeviceId ([string]$diskDrive.PNPDeviceID) `
                        -InterfaceType ([string]$diskDrive.InterfaceType)
                    Model = $model
                }
            }
        }

        return $null
    }
    catch {
        return $null
    }
}

function Get-DriveIdentity {
    param([string]$Drive)

    $letter = Normalize-DriveLetter $Drive
    if (-not $letter) {
        return [pscustomobject]@{ Type='UNKNOWN'; Model='' }
    }

    # First attempt: modern Storage cmdlets.
    $result = Resolve-ViaStorageCmdlets $letter
    if ($null -ne $result -and $result.Type -ne 'UNKNOWN') {
        return $result
    }

    # Second attempt: Win32 logical-disk -> partition -> physical-disk associations.
    $fallback = Resolve-ViaCimAssociations $letter
    if ($null -ne $fallback) {
        return $fallback
    }

    if ($null -ne $result) {
        return $result
    }

    return [pscustomobject]@{ Type='UNKNOWN'; Model='' }
}

$drives = @($Drives -split '\|')
$lines = New-Object System.Collections.Generic.List[string]
[void]$lines.Add('[Variables]')

for ($i = 0; $i -lt $drives.Count; $i++) {
    $n = $i + 1
    $info = Get-DriveIdentity $drives[$i]

    $type = Sanitize-IniValue $info.Type
    $model = Sanitize-IniValue $info.Model

    if ([string]::IsNullOrWhiteSpace($type)) { $type = 'UNKNOWN' }

    [void]$lines.Add(("Drive{0}Type={1}" -f $n, $type))
    [void]$lines.Add(("Drive{0}Model={1}" -f $n, $model))
}

$newText = ($lines -join "`r`n") + "`r`n"
$oldText = ''

if (Test-Path -LiteralPath $OutputFile) {
    try {
        $oldText = [System.IO.File]::ReadAllText($OutputFile)
        $oldText = $oldText -replace "`r?`n", "`r`n"
    }
    catch { $oldText = '' }
}

if ($oldText -ceq $newText) {
    Write-Output 'OK'
    exit 0
}

$dir = [System.IO.Path]::GetDirectoryName($OutputFile)
if (-not [string]::IsNullOrWhiteSpace($dir) -and -not (Test-Path -LiteralPath $dir)) {
    [void][System.IO.Directory]::CreateDirectory($dir)
}

[System.IO.File]::WriteAllText($OutputFile, $newText, [System.Text.Encoding]::ASCII)

Write-Output 'CHANGED'
exit 0
