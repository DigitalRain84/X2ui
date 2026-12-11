param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('IP', 'Manual', 'SetLat', 'SetLong')]
    [string]$Action,

    [Parameter(Mandatory = $true)]
    [string]$VariablesFile,

    [Parameter(Mandatory = $true)]
    [string]$StateFile,

    [string]$Value = ''
)

$ErrorActionPreference = 'Stop'
$Invariant = [System.Globalization.CultureInfo]::InvariantCulture
$UserAgent = 'X2ui-RainViewer/2.4 (Rainmeter location selector)'

function Get-FileEncoding {
    param([Parameter(Mandatory = $true)][string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        return New-Object -TypeName System.Text.UTF8Encoding -ArgumentList $true
    }

    [byte[]]$bytes = [System.IO.File]::ReadAllBytes($Path)
    if ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) {
        return [System.Text.Encoding]::Unicode
    }
    if ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFE -and $bytes[1] -eq 0xFF) {
        return [System.Text.Encoding]::BigEndianUnicode
    }
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
        return New-Object -TypeName System.Text.UTF8Encoding -ArgumentList $true
    }
    return New-Object -TypeName System.Text.UTF8Encoding -ArgumentList $false
}

function Read-TextFile {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][System.Text.Encoding]$Encoding
    )

    if (-not (Test-Path -LiteralPath $Path)) {
        return "[Variables]`r`n"
    }
    return [System.IO.File]::ReadAllText($Path, $Encoding)
}

function Write-TextFile {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][string]$Text,
        [Parameter(Mandatory = $true)][System.Text.Encoding]$Encoding
    )

    [string]$directory = Split-Path -Parent $Path
    if ($directory -and -not (Test-Path -LiteralPath $directory)) {
        [void](New-Item -ItemType Directory -Path $directory -Force)
    }

    [string]$tempPath = "$Path.tmp"
    [System.IO.File]::WriteAllText($tempPath, $Text, $Encoding)
    [System.IO.File]::Copy($tempPath, $Path, $true)
    Remove-Item -LiteralPath $tempPath -Force -ErrorAction SilentlyContinue
}

function Get-IniValue {
    param(
        [Parameter(Mandatory = $true)][string]$Text,
        [Parameter(Mandatory = $true)][string]$Key
    )

    [string]$pattern = '(?mi)^\s*' + [System.Text.RegularExpressions.Regex]::Escape($Key) + '\s*=\s*(.*?)\s*$'
    $match = [System.Text.RegularExpressions.Regex]::Match($Text, $pattern)
    if ($match.Success) {
        return [string]$match.Groups[1].Value
    }
    return ''
}

function Set-IniValue {
    param(
        [Parameter(Mandatory = $true)][string]$Text,
        [Parameter(Mandatory = $true)][string]$Key,
        [AllowEmptyString()][string]$Value
    )

    [string]$safeValue = ($Value -replace '[\r\n]+', ' ').Trim()
    [string]$pattern = '(?mi)^\s*' + [System.Text.RegularExpressions.Regex]::Escape($Key) + '\s*=[^\r\n]*'
    $keyRegex = New-Object -TypeName System.Text.RegularExpressions.Regex -ArgumentList $pattern

    if ($keyRegex.IsMatch($Text)) {
        $keyEvaluator = [System.Text.RegularExpressions.MatchEvaluator]{
            param($match)
            return "$Key=$safeValue"
        }
        return $keyRegex.Replace($Text, $keyEvaluator, 1)
    }

    [string]$sectionPattern = '(?mi)^\s*\[Variables\]\s*$'
    $sectionRegex = New-Object -TypeName System.Text.RegularExpressions.Regex -ArgumentList $sectionPattern
    if ($sectionRegex.IsMatch($Text)) {
        $sectionEvaluator = [System.Text.RegularExpressions.MatchEvaluator]{
            param($match)
            return $match.Value + "`r`n$Key=$safeValue"
        }
        return $sectionRegex.Replace($Text, $sectionEvaluator, 1)
    }

    return "[Variables]`r`n$Key=$safeValue`r`n" + $Text
}

function Read-IniFile {
    param([Parameter(Mandatory = $true)][string]$Path)

    [System.Text.Encoding]$encoding = Get-FileEncoding -Path $Path
    return @{
        Encoding = $encoding
        Text = Read-TextFile -Path $Path -Encoding $encoding
    }
}

function Save-IniValues {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][hashtable]$Values
    )

    $file = Read-IniFile -Path $Path
    [string]$text = [string]$file.Text
    foreach ($key in $Values.Keys) {
        $text = Set-IniValue -Text $text -Key ([string]$key) -Value ([string]$Values[$key])
    }
    Write-TextFile -Path $Path -Text $text -Encoding $file.Encoding
}

function Convert-Coordinate {
    param(
        [Parameter(Mandatory = $true)][string]$Text,
        [Parameter(Mandatory = $true)][double]$Minimum,
        [Parameter(Mandatory = $true)][double]$Maximum,
        [Parameter(Mandatory = $true)][string]$Name
    )

    [double]$number = 0.0
    if ([string]::IsNullOrWhiteSpace($Text)) {
        throw "no $Name yet: type latitude and longitude, or choose IP location."
    }
    if (-not [double]::TryParse($Text.Trim(), [System.Globalization.NumberStyles]::Float, $Invariant, [ref]$number)) {
        throw "$Name must be a number."
    }
    if ($number -lt $Minimum -or $number -gt $Maximum) {
        throw "$Name must be between $Minimum and $Maximum."
    }
    return $number.ToString('0.000000', $Invariant)
}

function Resolve-SavedCoordinate {
    param(
        [string]$Saved,
        [Parameter(Mandatory = $true)][string]$Current,
        [Parameter(Mandatory = $true)][double]$Minimum,
        [Parameter(Mandatory = $true)][double]$Maximum,
        [Parameter(Mandatory = $true)][string]$Name
    )

    if ([string]::IsNullOrWhiteSpace($Saved) -or $Saved.Trim() -match '^#.+#$') {
        return Convert-Coordinate -Text $Current -Minimum $Minimum -Maximum $Maximum -Name $Name
    }

    try {
        return Convert-Coordinate -Text $Saved -Minimum $Minimum -Maximum $Maximum -Name $Name
    }
    catch {
        return Convert-Coordinate -Text $Current -Minimum $Minimum -Maximum $Maximum -Name $Name
    }
}

$variables = Read-IniFile -Path $VariablesFile
$state = Read-IniFile -Path $StateFile

[string]$currentLat = Get-IniValue -Text $variables.Text -Key 'Lat'
[string]$currentLong = Get-IniValue -Text $variables.Text -Key 'Long'
[string]$mode = Get-IniValue -Text $state.Text -Key 'LocationMode'
[string]$manualLat = Get-IniValue -Text $state.Text -Key 'ManualLat'
[string]$manualLong = Get-IniValue -Text $state.Text -Key 'ManualLong'

if ($mode -notin @('IP', 'Manual')) {
    $mode = 'Manual'
}

try {
    switch ($Action) {
        'IP' {
            # Preserve the existing manual fallback before replacing active Lat / Long.
            try { $manualLat = Resolve-SavedCoordinate -Saved $manualLat -Current $currentLat -Minimum -85.05112878 -Maximum 85.05112878 -Name 'Latitude' } catch { $manualLat = '' }

            try { $manualLong = Resolve-SavedCoordinate -Saved $manualLong -Current $currentLong -Minimum -180.0 -Maximum 180.0 -Name 'Longitude' } catch { $manualLong = '' }

            $response = Invoke-RestMethod -Uri 'https://ipwho.is/' -Headers @{ 'User-Agent' = $UserAgent } -TimeoutSec 15
            $reply = @($response)[-1]
            if ($null -eq $reply) {
                throw 'The IP location service returned an empty response.'
            }
            if (($reply.PSObject.Properties.Name -contains 'success') -and $reply.success -ne $true) {
                throw ("The IP location service reported: {0}" -f $reply.message)
            }

            [string]$ipLat = Convert-Coordinate -Text ([string]$reply.latitude) -Minimum -85.05112878 -Maximum 85.05112878 -Name 'Latitude'
            [string]$ipLong = Convert-Coordinate -Text ([string]$reply.longitude) -Minimum -180.0 -Maximum 180.0 -Name 'Longitude'

            [System.Collections.Generic.List[string]]$parts = New-Object 'System.Collections.Generic.List[string]'
            foreach ($part in @($reply.city, $reply.region, $reply.country)) {
                if ($null -ne $part) {
                    [string]$clean = ([string]$part -replace '[\r\n|]+', ' ').Trim()
                    if ($clean.Length -gt 0 -and -not $parts.Contains($clean)) {
                        [void]$parts.Add($clean)
                    }
                }
            }
            [string]$locationName = if ($parts.Count -gt 0) { $parts -join ', ' } else { 'UNKNOWN AREA' }

            Save-IniValues -Path $VariablesFile -Values @{
                Lat = $ipLat
                Long = $ipLong
            }

            Save-IniValues -Path $StateFile -Values @{
                LocationMode = 'IP'
                IPLat = $ipLat
                IPLong = $ipLong
                ManualLat = $manualLat
                ManualLong = $manualLong
                LocationStatus = "IP LOCATION ACTIVE: $locationName"
            }

            Write-Output "OK|IP|$ipLat|$ipLong|$locationName"
        }

        'Manual' {
            $manualLat = Resolve-SavedCoordinate -Saved $manualLat -Current $currentLat -Minimum -85.05112878 -Maximum 85.05112878 -Name 'Latitude'

            $manualLong = Resolve-SavedCoordinate -Saved $manualLong -Current $currentLong -Minimum -180.0 -Maximum 180.0 -Name 'Longitude'

            Save-IniValues -Path $VariablesFile -Values @{
                Lat = $manualLat
                Long = $manualLong
            }

            Save-IniValues -Path $StateFile -Values @{
                LocationMode = 'Manual'
                ManualLat = $manualLat
                ManualLong = $manualLong
                LocationStatus = 'MANUAL LOCATION ACTIVE.'
            }

            Write-Output "OK|MANUAL|$manualLat|$manualLong"
        }

        'SetLat' {
            [string]$newLat = Convert-Coordinate -Text $Value -Minimum -85.05112878 -Maximum 85.05112878 -Name 'Latitude'

            try { $manualLong = Resolve-SavedCoordinate -Saved $manualLong -Current $currentLong -Minimum -180.0 -Maximum 180.0 -Name 'Longitude' } catch { $manualLong = '' }

            Save-IniValues -Path $StateFile -Values @{
                ManualLat = $newLat
                ManualLong = $manualLong
                LocationStatus = 'MANUAL COORDINATES SAVED.'
            }

            # Editing coordinates does not switch modes. If Manual is already
            # selected, however, the active weather/radar coordinates update now.
            if ($mode -eq 'Manual') {
                Save-IniValues -Path $VariablesFile -Values @{
                    Lat = $newLat
                    Long = $manualLong
                }
            }

            Write-Output "OK|SAVED|$newLat|$manualLong|$mode"
        }

        'SetLong' {
            [string]$newLong = Convert-Coordinate -Text $Value -Minimum -180.0 -Maximum 180.0 -Name 'Longitude'

            try { $manualLat = Resolve-SavedCoordinate -Saved $manualLat -Current $currentLat -Minimum -85.05112878 -Maximum 85.05112878 -Name 'Latitude' } catch { $manualLat = '' }

            Save-IniValues -Path $StateFile -Values @{
                ManualLat = $manualLat
                ManualLong = $newLong
                LocationStatus = 'MANUAL COORDINATES SAVED.'
            }

            # Editing coordinates does not switch modes. If Manual is already
            # selected, however, the active weather/radar coordinates update now.
            if ($mode -eq 'Manual') {
                Save-IniValues -Path $VariablesFile -Values @{
                    Lat = $manualLat
                    Long = $newLong
                }
            }

            Write-Output "OK|SAVED|$manualLat|$newLong|$mode"
        }
    }
}
catch {
    [string]$message = ($_.Exception.Message -replace '[\r\n|]+', ' ').Trim()
    if ([string]::IsNullOrWhiteSpace($message)) {
        $message = 'Unknown location error.'
    }

    try {
        Save-IniValues -Path $StateFile -Values @{
            LocationStatus = "LOCATION ERROR: $message"
        }
    }
    catch {
        # Rainmeter still receives the ERROR line below if the status file cannot be written.
    }

    Write-Output "ERROR|$message"
    exit 0
}
