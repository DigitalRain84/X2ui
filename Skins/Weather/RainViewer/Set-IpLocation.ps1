param(
    [Parameter(Mandatory = $true)]
    [string]$VariablesFile,

    [Parameter(Mandatory = $true)]
    [string]$StatusFile
)

$ErrorActionPreference = 'Stop'
$Invariant = [System.Globalization.CultureInfo]::InvariantCulture
$UserAgent = 'X2ui-RainViewer/2.1 (Rainmeter IP geolocation)'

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

function Set-IniValue {
    param(
        [Parameter(Mandatory = $true)][string]$Text,
        [Parameter(Mandatory = $true)][string]$Key,
        [AllowEmptyString()][string]$Value
    )

    $safeValue = ($Value -replace '[\r\n]+', ' ').Trim()
    $pattern = '(?mi)^\s*' + [System.Text.RegularExpressions.Regex]::Escape($Key) + '\s*=[^\r\n]*'
    $keyRegex = New-Object -TypeName System.Text.RegularExpressions.Regex -ArgumentList $pattern
    if ($keyRegex.IsMatch($Text)) {
        $keyEvaluator = [System.Text.RegularExpressions.MatchEvaluator]{ param($match) return "$Key=$safeValue" }
        return $keyRegex.Replace($Text, $keyEvaluator, 1)
    }

    $sectionPattern = '(?mi)^\s*\[Variables\]\s*$'
    $sectionRegex = New-Object -TypeName System.Text.RegularExpressions.Regex -ArgumentList $sectionPattern
    if ($sectionRegex.IsMatch($Text)) {
        $sectionEvaluator = [System.Text.RegularExpressions.MatchEvaluator]{ param($match) return $match.Value + "`r`n$Key=$safeValue" }
        return $sectionRegex.Replace($Text, $sectionEvaluator, 1)
    }

    return "[Variables]`r`n$Key=$safeValue`r`n" + $Text
}

function Save-Values {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][hashtable]$Values
    )

    [System.Text.Encoding]$encoding = Get-FileEncoding -Path $Path
    [string]$text = Read-TextFile -Path $Path -Encoding $encoding
    foreach ($key in $Values.Keys) {
        $text = Set-IniValue -Text $text -Key ([string]$key) -Value ([string]$Values[$key])
    }
    Write-TextFile -Path $Path -Text $text -Encoding $encoding
}

try {
    $response = Invoke-RestMethod -Uri 'https://ipwho.is/' -Headers @{ 'User-Agent' = $UserAgent } -TimeoutSec 15
    $reply = @($response)[-1]

    if ($null -eq $reply) {
        throw 'The IP location service returned an empty response.'
    }
    if (($reply.PSObject.Properties.Name -contains 'success') -and $reply.success -ne $true) {
        throw ("The IP location service reported: {0}" -f $reply.message)
    }

    [double]$latitude = [Convert]::ToDouble($reply.latitude, $Invariant)
    [double]$longitude = [Convert]::ToDouble($reply.longitude, $Invariant)
    if ($latitude -lt -85.05112878 -or $latitude -gt 85.05112878 -or $longitude -lt -180.0 -or $longitude -gt 180.0) {
        throw 'The IP location service returned coordinates outside the supported map range.'
    }

    [string]$latText = $latitude.ToString('0.000000', $Invariant)
    [string]$lonText = $longitude.ToString('0.000000', $Invariant)

    [System.Collections.Generic.List[string]]$locationParts = New-Object 'System.Collections.Generic.List[string]'
    foreach ($part in @($reply.city, $reply.region, $reply.country)) {
        if ($null -ne $part) {
            [string]$cleanPart = ([string]$part -replace '[\r\n|]+', ' ').Trim()
            if ($cleanPart.Length -gt 0 -and -not $locationParts.Contains($cleanPart)) {
                [void]$locationParts.Add($cleanPart)
            }
        }
    }
    [string]$locationName = if ($locationParts.Count -gt 0) { $locationParts -join ', ' } else { 'UNKNOWN AREA' }
    [string]$updated = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')

    Save-Values -Path $VariablesFile -Values @{
        Lat = $latText
        Long = $lonText
    }

    Save-Values -Path $StatusFile -Values @{
        IPLocationStatus = "IP LOCATION SET: $locationName"
        IPLocationDetail = "$latText, $lonText  |  $updated  |  VPN/PROXY USERS: VERIFY OR USE MANUAL VALUES."
    }

    Write-Output "OK|$latText|$lonText|$locationName"
    exit 0
}
catch {
    [string]$message = ($_.Exception.Message -replace '[\r\n|]+', ' ').Trim()
    if ([string]::IsNullOrWhiteSpace($message)) {
        $message = 'Unknown IP location error.'
    }

    try {
        Save-Values -Path $StatusFile -Values @{
            IPLocationStatus = "IP LOCATION ERROR: $message"
            IPLocationDetail = 'THE EXISTING MANUAL LAT/LONG VALUES WERE NOT CHANGED.'
        }
    }
    catch {
        # Rainmeter will still receive the command output if the status file cannot be written.
    }

    Write-Output "ERROR|$message"
    exit 0
}
