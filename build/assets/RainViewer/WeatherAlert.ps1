param(
    [Parameter(Mandatory = $true)]
    [string]$Latitude,

    [Parameter(Mandatory = $true)]
    [string]$Longitude,

    [string]$Language = 'en-US',

    [Parameter(Mandatory = $true)]
    [string]$ApiKey,

    [Parameter(Mandatory = $true)]
    [string]$OutputFile
)

$ErrorActionPreference = 'Stop'
$Invariant = [System.Globalization.CultureInfo]::InvariantCulture
$UserAgent = 'X2ui-Weather/4.0 (Rainmeter severe weather alerts)'
$Utf16LeBom = New-Object System.Text.UnicodeEncoding($false, $true)

function Convert-IniText {
    param([AllowNull()][object]$Value)

    if ($null -eq $Value) { return '' }

    [string]$text = [string]$Value
    # X2ui patch: strip # like ForecastDetail.ps1 does, so alert text cannot form a Rainmeter #Variable#.
    # (#CRLF# below is added after this step on purpose.)
    $text = $text -replace '#', ''
    $text = $text -replace "`r`n", "`n"
    $text = $text -replace "`r", "`n"
    $text = $text -replace "`n", '#CRLF#'
    $text = $text -replace "`t", ' '
    return $text.Trim()
}

function Get-StringProperty {
    param(
        [AllowNull()][object]$Object,
        [Parameter(Mandatory = $true)][string]$Name
    )

    if ($null -eq $Object) { return '' }
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property -or $null -eq $property.Value) { return '' }
    return [string]$property.Value
}

function New-AlertState {
    param(
        [int]$Active = 0,
        [int]$Count = 0,
        [string]$DetailKey = '',
        [string]$Event = '',
        [string]$Headline = '',
        [string]$Area = '',
        [string]$Severity = '',
        [string]$Urgency = '',
        [string]$Certainty = '',
        [string]$Expires = '',
        [string]$Source = '',
        [string]$Office = '',
        [string]$Body = '',
        [string]$Attribution = ''
    )

    [ordered]@{
        AlertActive      = $Active
        AlertHidden      = $(if ($Active -eq 1) { 0 } else { 1 })
        AlertCount       = $Count
        AlertDetailKey   = Convert-IniText $DetailKey
        AlertEvent       = Convert-IniText $Event
        AlertHeadline    = Convert-IniText $Headline
        AlertArea        = Convert-IniText $Area
        AlertSeverity    = Convert-IniText $Severity
        AlertUrgency     = Convert-IniText $Urgency
        AlertCertainty   = Convert-IniText $Certainty
        AlertExpires     = Convert-IniText $Expires
        AlertSource      = Convert-IniText $Source
        AlertOffice      = Convert-IniText $Office
        AlertBody        = Convert-IniText $Body
        AlertAttribution = Convert-IniText $Attribution
    }
}

function Write-AlertState {
    param([Parameter(Mandatory = $true)][System.Collections.IDictionary]$State)

    $lines = New-Object System.Collections.Generic.List[string]
    [void]$lines.Add('[Variables]')
    foreach ($entry in $State.GetEnumerator()) {
        [void]$lines.Add(('{0}={1}' -f $entry.Key, $entry.Value))
    }

    [string]$newText = ($lines -join "`r`n") + "`r`n"
    [string]$oldText = ''

    if (Test-Path -LiteralPath $OutputFile) {
        try {
            $oldText = [System.IO.File]::ReadAllText($OutputFile, $Utf16LeBom)
        }
        catch {
            $oldText = [System.IO.File]::ReadAllText($OutputFile)
        }
    }

    if ($oldText -ne $newText) {
        $directory = Split-Path -Parent $OutputFile
        if ($directory -and -not (Test-Path -LiteralPath $directory)) {
            [void](New-Item -ItemType Directory -Path $directory -Force)
        }
        [System.IO.File]::WriteAllText($OutputFile, $newText, $Utf16LeBom)
        return $true
    }

    return $false
}

try {
    [double]$lat = [Convert]::ToDouble($Latitude, $Invariant)
    [double]$lon = [Convert]::ToDouble($Longitude, $Invariant)

    if ($lat -lt -90.0 -or $lat -gt 90.0 -or $lon -lt -180.0 -or $lon -gt 180.0) {
        throw 'Alert location coordinates are outside the valid range.'
    }

    if ([string]::IsNullOrWhiteSpace($ApiKey)) {
        throw 'Weather API key is missing.'
    }

    [string]$latText = $lat.ToString('0.######', $Invariant)
    [string]$lonText = $lon.ToString('0.######', $Invariant)
    [string]$encodedLanguage = [Uri]::EscapeDataString($Language)
    [string]$encodedApiKey = [Uri]::EscapeDataString($ApiKey)
    [string]$geocode = [Uri]::EscapeDataString("$latText,$lonText")

    $allAlerts = New-Object System.Collections.Generic.List[object]
    $nextToken = $null

    # Follow headline pagination. A hard ceiling prevents a malformed response from looping forever.
    for ($page = 0; $page -lt 8; $page++) {
        [string]$headlineUrl = "https://api.weather.com/v3/alerts/headlines?geocode=$geocode&language=$encodedLanguage&format=json&apiKey=$encodedApiKey"
        if ($null -ne $nextToken -and -not [string]::IsNullOrWhiteSpace([string]$nextToken)) {
            $headlineUrl += '&next=' + [Uri]::EscapeDataString([string]$nextToken)
        }

        $headlineResponse = Invoke-RestMethod -Uri $headlineUrl -Headers @{ 'User-Agent' = $UserAgent } -TimeoutSec 20
        if ($null -eq $headlineResponse) { break }

        if ($null -ne $headlineResponse.alerts) {
            foreach ($item in @($headlineResponse.alerts)) {
                if ($null -ne $item) { [void]$allAlerts.Add($item) }
            }
        }

        $nextToken = $null
        if ($null -ne $headlineResponse.metadata) {
            $nextProperty = $headlineResponse.metadata.PSObject.Properties['next']
            if ($null -ne $nextProperty) { $nextToken = $nextProperty.Value }
        }

        if ($null -eq $nextToken -or [string]::IsNullOrWhiteSpace([string]$nextToken)) { break }
    }

    if ($allAlerts.Count -eq 0) {
        $state = New-AlertState
        $changed = Write-AlertState -State $state
        Write-Output ($(if ($changed) { 'CHANGED|0|0' } else { 'OK|0|0' }))
        exit 0
    }

    # Weather Company's displayRank is its suggested display order for multiple active alerts.
    $orderedAlerts = @($allAlerts | Sort-Object @{ Expression = { if ($null -eq $_.displayRank) { [int]::MaxValue } else { [int]$_.displayRank } } }, @{ Expression = { if ($null -eq $_.severityCode) { [int]::MaxValue } else { [int]$_.severityCode } } })

    $headline = $orderedAlerts[0]
    $detailKey = Get-StringProperty -Object $headline -Name 'detailKey'
    $detail = $null

    if (-not [string]::IsNullOrWhiteSpace($detailKey)) {
        [string]$detailUrl = 'https://api.weather.com/v3/alerts/detail?alertId=' + [Uri]::EscapeDataString($detailKey) + '&language=' + $encodedLanguage + '&format=json&apiKey=' + $encodedApiKey
        try {
            $detailResponse = Invoke-RestMethod -Uri $detailUrl -Headers @{ 'User-Agent' = $UserAgent } -TimeoutSec 20
            if ($null -ne $detailResponse) { $detail = $detailResponse.alertDetail }
        }
        catch {
            # Keep the headline-level alert alive even if the detail endpoint has a transient failure.
            $detail = $null
        }
    }

    $record = if ($null -ne $detail) { $detail } else { $headline }

    $event = Get-StringProperty -Object $record -Name 'eventDescription'
    $headlineText = Get-StringProperty -Object $record -Name 'headlineText'
    $area = Get-StringProperty -Object $record -Name 'areaName'
    $severity = Get-StringProperty -Object $record -Name 'severity'
    $urgency = Get-StringProperty -Object $record -Name 'urgency'
    $certainty = Get-StringProperty -Object $record -Name 'certainty'
    $expires = Get-StringProperty -Object $record -Name 'expireTimeLocal'
    $source = Get-StringProperty -Object $record -Name 'source'
    $officeName = Get-StringProperty -Object $record -Name 'officeName'
    $officeAdminCode = Get-StringProperty -Object $record -Name 'officeAdminDistrictCode'
    $officeCountryCode = Get-StringProperty -Object $record -Name 'officeCountryCode'
    $disclaimer = Get-StringProperty -Object $record -Name 'disclaimer'

    $description = ''
    $instruction = ''
    $overview = ''

    if ($null -ne $detail -and $null -ne $detail.texts) {
        $texts = @($detail.texts)
        $selectedText = $texts | Where-Object { (Get-StringProperty -Object $_ -Name 'languageCode') -eq $Language } | Select-Object -First 1
        if ($null -eq $selectedText) { $selectedText = $texts | Select-Object -First 1 }

        if ($null -ne $selectedText) {
            $description = Get-StringProperty -Object $selectedText -Name 'description'
            $instruction = Get-StringProperty -Object $selectedText -Name 'instruction'
            $overview = Get-StringProperty -Object $selectedText -Name 'overview'
        }
    }

    if ([string]::IsNullOrWhiteSpace($description)) {
        $description = Get-StringProperty -Object $record -Name 'summaryHeadline'
    }
    if ([string]::IsNullOrWhiteSpace($description)) {
        $description = Get-StringProperty -Object $record -Name 'headlineSummary'
    }
    if ([string]::IsNullOrWhiteSpace($description)) {
        $description = $headlineText
    }

    $bodyParts = New-Object System.Collections.Generic.List[string]
    if (-not [string]::IsNullOrWhiteSpace($overview)) { [void]$bodyParts.Add($overview.Trim()) }
    if (-not [string]::IsNullOrWhiteSpace($description)) { [void]$bodyParts.Add($description.Trim()) }
    if (-not [string]::IsNullOrWhiteSpace($instruction)) {
        [void]$bodyParts.Add(('PRECAUTIONARY / PREPAREDNESS ACTIONS:' + "`r`n" + $instruction.Trim()))
    }
    [string]$body = $bodyParts -join "`r`n`r`n"

    [string]$office = $officeName
    if (-not [string]::IsNullOrWhiteSpace($officeAdminCode)) {
        if (-not [string]::IsNullOrWhiteSpace($office)) { $office += ' - ' }
        $office += $officeAdminCode
        if (-not [string]::IsNullOrWhiteSpace($officeCountryCode)) { $office += ', ' + $officeCountryCode }
    }
    elseif (-not [string]::IsNullOrWhiteSpace($officeCountryCode)) {
        if (-not [string]::IsNullOrWhiteSpace($office)) { $office += ' - ' }
        $office += $officeCountryCode
    }

    [string]$attribution = 'Issued by '
    if (-not [string]::IsNullOrWhiteSpace($office)) { $attribution += $office }
    elseif (-not [string]::IsNullOrWhiteSpace($source)) { $attribution += $source }
    else { $attribution += 'weather authority' }

    if (-not [string]::IsNullOrWhiteSpace($source) -and $attribution -notlike ('*' + $source + '*')) {
        $attribution += ', ' + $source
    }
    if (-not [string]::IsNullOrWhiteSpace($disclaimer)) {
        $attribution += ', ' + $disclaimer
    }

    $stateArgs = @{
        Active = 1
        Count = $allAlerts.Count
        DetailKey = $detailKey
        Event = $event
        Headline = $headlineText
        Area = $area
        Severity = $severity
        Urgency = $urgency
        Certainty = $certainty
        Expires = $expires
        Source = $source
        Office = $office
        Body = $body
        Attribution = $attribution
    }
    $state = New-AlertState @stateArgs

    $changed = Write-AlertState -State $state
    Write-Output ($(if ($changed) { "CHANGED|1|$($allAlerts.Count)" } else { "OK|1|$($allAlerts.Count)" }))
}
catch {
    # Do not erase a previously valid active alert because of a transient network/API failure...
    [string]$message = $_.Exception.Message -replace '[\r\n\|]+', ' '

    # ...unless that alert has already expired (X2ui patch: an expired alert used to stay up
    # for as long as the network/API kept failing).
    try {
        if (Test-Path -LiteralPath $OutputFile) {
            $existing = [System.IO.File]::ReadAllText($OutputFile)
            $active = [regex]::Match($existing, '(?mi)^AlertActive\s*=\s*1\s*$').Success
            $expiresMatch = [regex]::Match($existing, '(?mi)^AlertExpires\s*=\s*(.+?)\s*$')
            if ($active -and $expiresMatch.Success) {
                $expires = [DateTimeOffset]::MinValue
                if ([DateTimeOffset]::TryParse($expiresMatch.Groups[1].Value, $Invariant, [System.Globalization.DateTimeStyles]::None, [ref]$expires) -and
                    $expires -lt [DateTimeOffset]::Now) {
                    [void](Write-AlertState -State (New-AlertState))
                    Write-Output "CHANGED|0|0"
                    exit 0
                }
            }
        }
    }
    catch { }

    Write-Output "ERROR|$message"
    exit 0
}
