param(
    [Parameter(Mandatory = $true)]
    [string]$Latitude,

    [Parameter(Mandatory = $true)]
    [string]$Longitude,

    [string]$Language = 'en-US',

    [string]$Units = 'e',

    [Parameter(Mandatory = $true)]
    [string]$ApiKey,

    [int]$DayIndex = 0,

    [int]$HourPage = 0,

    [int]$PageDelta = 0,

    [Parameter(Mandatory = $true)]
    [string]$OutputFile
)

$ErrorActionPreference = 'Stop'
$Invariant = [System.Globalization.CultureInfo]::InvariantCulture
$UserAgent = 'X2ui-Weather/4.0 (Rainmeter forecast detail)'
$Utf16LeBom = New-Object System.Text.UnicodeEncoding($false, $true)

function Convert-IniText {
    param([AllowNull()][object]$Value)

    if ($null -eq $Value) { return '' }
    [string]$text = [string]$Value
    $text = $text -replace "`r`n", ' '
    $text = $text -replace "`r", ' '
    $text = $text -replace "`n", ' '
    $text = $text -replace "`t", ' '
    $text = $text -replace '#', ''
    $text = $text -replace '\s+', ' '
    return $text.Trim()
}

function Get-At {
    param(
        [AllowNull()][object]$Object,
        [Parameter(Mandatory = $true)][string]$Name,
        [int]$Index = 0
    )

    if ($null -eq $Object) { return $null }
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property -or $null -eq $property.Value) { return $null }
    $items = @($property.Value)
    if ($Index -lt 0 -or $Index -ge $items.Count) { return $null }
    return $items[$Index]
}

function Text-OrDash {
    param([AllowNull()][object]$Value)
    $text = Convert-IniText $Value
    if ([string]::IsNullOrWhiteSpace($text)) { return '--' }
    return $text
}

function Number-OrDash {
    param(
        [AllowNull()][object]$Value,
        [string]$Format = '0'
    )
    if ($null -eq $Value -or [string]::IsNullOrWhiteSpace([string]$Value)) { return '--' }
    try { return ([Convert]::ToDouble($Value, $Invariant)).ToString($Format, $Invariant) }
    catch { return Text-OrDash $Value }
}

function Format-LocalTime {
    param(
        [AllowNull()][object]$Value,
        [string]$Format = 'h:mm tt'
    )
    if ($null -eq $Value -or [string]::IsNullOrWhiteSpace([string]$Value)) { return '--' }
    try { return ([DateTimeOffset]::Parse([string]$Value, $Invariant)).ToString($Format, $Culture) }
    catch { return '--' }
}

function Write-State {
    param([Parameter(Mandatory = $true)][System.Collections.IDictionary]$State)

    $lines = New-Object System.Collections.Generic.List[string]
    [void]$lines.Add('[Variables]')
    foreach ($entry in $State.GetEnumerator()) {
        [void]$lines.Add(('{0}={1}' -f $entry.Key, (Convert-IniText $entry.Value)))
    }

    [string]$newText = ($lines -join "`r`n") + "`r`n"
    $directory = Split-Path -Parent $OutputFile
    if ($directory -and -not (Test-Path -LiteralPath $directory)) {
        [void](New-Item -ItemType Directory -Path $directory -Force)
    }
    [System.IO.File]::WriteAllText($OutputFile, $newText, $Utf16LeBom)
}

function Read-Cache {
    param(
        [string]$Path,
        [string]$Key,
        [int]$MaxAgeSeconds
    )
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    try {
        $wrapper = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($null -eq $wrapper -or [string]$wrapper.Key -ne $Key) { return $null }
        $fetched = [DateTimeOffset]::Parse([string]$wrapper.FetchedUtc, $Invariant)
        if (([DateTimeOffset]::UtcNow - $fetched).TotalSeconds -gt $MaxAgeSeconds) { return $null }
        return $wrapper.Data
    }
    catch { return $null }
}

function Write-Cache {
    param(
        [string]$Path,
        [string]$Key,
        [Parameter(Mandatory = $true)][object]$Data
    )
    try {
        $dir = Split-Path -Parent $Path
        if ($dir -and -not (Test-Path -LiteralPath $dir)) {
            [void](New-Item -ItemType Directory -Path $dir -Force)
        }
        $wrapper = [ordered]@{
            Key = $Key
            FetchedUtc = [DateTimeOffset]::UtcNow.ToString('o', $Invariant)
            Data = $Data
        }
        $wrapper | ConvertTo-Json -Depth 16 | Set-Content -LiteralPath $Path -Encoding UTF8
    }
    catch { }
}

function Invoke-WeatherJson {
    param([Parameter(Mandatory = $true)][string]$Url)
    return Invoke-RestMethod -Uri $Url -Headers @{ 'User-Agent' = $UserAgent } -TimeoutSec 20
}

function Get-SavedHourPage {
    param([Parameter(Mandatory = $true)][string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    try {
        # ReadAllText honors the BOM on ForecastDetail.inc, so this remains
        # independent of PowerShell's version-specific Get-Content defaults.
        $existing = [System.IO.File]::ReadAllText($Path)
        $match = [regex]::Match($existing, '(?mi)^FDHourPage\s*=\s*(-?\d+)\s*$')
        if (-not $match.Success) { return $null }
        return [int]$match.Groups[1].Value
    }
    catch { return $null }
}

function New-BaseState {
    $state = [ordered]@{
        ForecastDetailOpen = 1
        FDLaunchPending = 1
        FDModeCode = 0
        FDSelectedDay = $DayIndex
        FDHourPage = 0
        FDHourPageCount = 1
        FDHourPageLabel = ''
        FDTitle = 'FORECAST DETAIL'
        FDSummaryIcon = ''
        FDSummaryCondition = ''
        FDHigh = '--'
        FDLow = '--'
        FDNarrative = ''
        FDStatus = ''
        FDError = ''
        FDSunrise = '--'
        FDSunset = '--'
        FDMoonPhase = '--'
        FDMoonrise = '--'
        FDMoonset = '--'
        FDDayIcon = ''
        FDDayTemp = '--'
        FDDayPhrase = '--'
        FDDayPrecip = '--'
        FDDayHumidity = '--'
        FDDayWind = '--'
        FDDayUV = '--'
        FDDayCloud = '--'
        FDDayQPF = '--'
        FDDayThunder = '--'
        FDDayHeatIndex = '--'
        FDDayWindChill = '--'
        FDDayNarrative = ''
        FDNightIcon = ''
        FDNightTemp = '--'
        FDNightPhrase = '--'
        FDNightPrecip = '--'
        FDNightHumidity = '--'
        FDNightWind = '--'
        FDNightUV = '--'
        FDNightCloud = '--'
        FDNightQPF = '--'
        FDNightThunder = '--'
        FDNightHeatIndex = '--'
        FDNightWindChill = '--'
        FDNightNarrative = ''
    }
    for ($i = 1; $i -le 4; $i++) {
        $state["FDH${i}Time"] = '--'
        $state["FDH${i}Icon"] = ''
        $state["FDH${i}Temp"] = '--'
        $state["FDH${i}Feels"] = '--'
        $state["FDH${i}Phrase"] = '--'
        $state["FDH${i}Precip"] = '--'
        $state["FDH${i}Humidity"] = '--'
        $state["FDH${i}Dew"] = '--'
        $state["FDH${i}Wind"] = '--'
        $state["FDH${i}Gust"] = '--'
        $state["FDH${i}Pressure"] = '--'
        $state["FDH${i}Visibility"] = '--'
        $state["FDH${i}UV"] = '--'
        $state["FDH${i}Cloud"] = '--'
        $state["FDH${i}QPF"] = '--'
        $state["FDH${i}PrecipType"] = '--'
    }
    return $state
}

try {
    [double]$lat = [Convert]::ToDouble($Latitude, $Invariant)
    [double]$lon = [Convert]::ToDouble($Longitude, $Invariant)
    if ($lat -lt -90.0 -or $lat -gt 90.0 -or $lon -lt -180.0 -or $lon -gt 180.0) {
        throw 'Forecast location coordinates are outside the valid range.'
    }
    if ([string]::IsNullOrWhiteSpace($ApiKey)) { throw 'Weather API key is missing.' }
    if ($DayIndex -lt 0) { $DayIndex = 0 }
    if ($DayIndex -gt 6) { $DayIndex = 6 }

    # Paging commands are deltas, not absolute page requests. Read the page
    # that was actually written by the previous resolver run so Rainmeter
    # cannot strand the overlay on a stale #FDHourPage# expansion.
    if ($PageDelta -ne 0) {
        $savedHourPage = Get-SavedHourPage -Path $OutputFile
        if ($null -ne $savedHourPage) { $HourPage = $savedHourPage }
    }
    $HourPage = $HourPage + $PageDelta
    if ($HourPage -lt 0) { $HourPage = 0 }

    try { $Culture = New-Object System.Globalization.CultureInfo($Language) }
    catch { $Culture = [System.Globalization.CultureInfo]::GetCultureInfo('en-US') }

    $unitKey = $Units.ToLowerInvariant()
    switch ($unitKey) {
        'm' { $TempUnit='C'; $SpeedUnit='KM/H'; $PressureUnit='HPA'; $DistanceUnit='KM'; $PrecipUnit='MM' }
        'h' { $TempUnit='C'; $SpeedUnit='MPH';  $PressureUnit='HPA'; $DistanceUnit='MI'; $PrecipUnit='MM' }
        's' { $TempUnit='C'; $SpeedUnit='M/S';  $PressureUnit='HPA'; $DistanceUnit='KM'; $PrecipUnit='MM' }
        default { $TempUnit='F'; $SpeedUnit='MPH'; $PressureUnit='IN'; $DistanceUnit='MI'; $PrecipUnit='IN' }
    }

    [string]$latText = $lat.ToString('0.######', $Invariant)
    [string]$lonText = $lon.ToString('0.######', $Invariant)
    [string]$encodedLanguage = [Uri]::EscapeDataString($Language)
    [string]$encodedUnits = [Uri]::EscapeDataString($Units)
    [string]$encodedApiKey = [Uri]::EscapeDataString($ApiKey)
    [string]$geocode = [Uri]::EscapeDataString("$latText,$lonText")

    $cacheRoot = Join-Path (Split-Path -Parent $OutputFile) 'Cache\ForecastDetail'
    $dailyCache = Join-Path $cacheRoot 'daily15.json'
    $dailyKey = "$latText,$lonText|$Units|$Language|daily15"
    $daily = Read-Cache -Path $dailyCache -Key $dailyKey -MaxAgeSeconds 600
    if ($null -eq $daily) {
        $dailyUrl = "https://api.weather.com/v3/wx/forecast/daily/15day?geocode=$geocode&units=$encodedUnits&language=$encodedLanguage&format=json&apiKey=$encodedApiKey"
        $daily = Invoke-WeatherJson -Url $dailyUrl
        Write-Cache -Path $dailyCache -Key $dailyKey -Data $daily
    }

    $dates = @($daily.validTimeLocal)
    if ($dates.Count -eq 0 -or $DayIndex -ge $dates.Count) { throw 'The requested forecast day is not available.' }

    $state = New-BaseState
    $state.FDSelectedDay = $DayIndex

    $validLocal = Get-At -Object $daily -Name 'validTimeLocal' -Index $DayIndex
    $targetDate = [DateTimeOffset]::Parse([string]$validLocal, $Invariant)
    $dow = Text-OrDash (Get-At -Object $daily -Name 'dayOfWeek' -Index $DayIndex)
    $state.FDTitle = ($dow+', ' + $targetDate.ToString('MMMM d', $Culture)).ToUpper($Culture)

    $high = Get-At -Object $daily -Name 'temperatureMax' -Index $DayIndex
    if ($null -eq $high) { $high = Get-At -Object $daily -Name 'calendarDayTemperatureMax' -Index $DayIndex }
    $low = Get-At -Object $daily -Name 'temperatureMin' -Index $DayIndex
    if ($null -eq $low) { $low = Get-At -Object $daily -Name 'calendarDayTemperatureMin' -Index $DayIndex }
    $state.FDHigh = Number-OrDash $high
    $state.FDLow = Number-OrDash $low
    $state.FDNarrative = Text-OrDash (Get-At -Object $daily -Name 'narrative' -Index $DayIndex)
    $state.FDSunrise = Format-LocalTime (Get-At -Object $daily -Name 'sunriseTimeLocal' -Index $DayIndex)
    $state.FDSunset = Format-LocalTime (Get-At -Object $daily -Name 'sunsetTimeLocal' -Index $DayIndex)
    $state.FDMoonPhase = Text-OrDash (Get-At -Object $daily -Name 'moonPhase' -Index $DayIndex)
    $state.FDMoonrise = Format-LocalTime (Get-At -Object $daily -Name 'moonriseTimeLocal' -Index $DayIndex)
    $state.FDMoonset = Format-LocalTime (Get-At -Object $daily -Name 'moonsetTimeLocal' -Index $DayIndex)

    $daypart = @($daily.daypart)[0]
    $dayPartIndex = $DayIndex * 2
    $nightPartIndex = $dayPartIndex + 1

    $dayIcon = Get-At -Object $daypart -Name 'iconCode' -Index $dayPartIndex
    $nightIcon = Get-At -Object $daypart -Name 'iconCode' -Index $nightPartIndex
    $dayPhrase = Get-At -Object $daypart -Name 'wxPhraseLong' -Index $dayPartIndex
    $nightPhrase = Get-At -Object $daypart -Name 'wxPhraseLong' -Index $nightPartIndex

    if ($null -ne $dayIcon) { $state.FDSummaryIcon = $dayIcon } elseif ($null -ne $nightIcon) { $state.FDSummaryIcon = $nightIcon }
    if (-not [string]::IsNullOrWhiteSpace([string]$dayPhrase)) { $state.FDSummaryCondition = $dayPhrase } else { $state.FDSummaryCondition = Text-OrDash $nightPhrase }

    $state.FDDayIcon = Text-OrDash $dayIcon
    if ($state.FDDayIcon -eq '--') { $state.FDDayIcon = '' }
    $state.FDDayTemp = Number-OrDash (Get-At -Object $daypart -Name 'temperature' -Index $dayPartIndex)
    $state.FDDayPhrase = Text-OrDash $dayPhrase
    $state.FDDayPrecip = (Number-OrDash (Get-At -Object $daypart -Name 'precipChance' -Index $dayPartIndex)) + '% ' + (Text-OrDash (Get-At -Object $daypart -Name 'precipType' -Index $dayPartIndex)).ToUpperInvariant()
    $state.FDDayHumidity = (Number-OrDash (Get-At -Object $daypart -Name 'relativeHumidity' -Index $dayPartIndex)) + '%'
    $dayWindCardinal = Text-OrDash (Get-At -Object $daypart -Name 'windDirectionCardinal' -Index $dayPartIndex)
    $dayWindSpeed = Number-OrDash (Get-At -Object $daypart -Name 'windSpeed' -Index $dayPartIndex)
    $state.FDDayWind = "$dayWindCardinal $dayWindSpeed $SpeedUnit"
    $state.FDDayUV = (Number-OrDash (Get-At -Object $daypart -Name 'uvIndex' -Index $dayPartIndex)) + ' ' + (Text-OrDash (Get-At -Object $daypart -Name 'uvDescription' -Index $dayPartIndex))
    $state.FDDayCloud = (Number-OrDash (Get-At -Object $daypart -Name 'cloudCover' -Index $dayPartIndex)) + '%'
    $state.FDDayQPF = (Number-OrDash (Get-At -Object $daypart -Name 'qpf' -Index $dayPartIndex) '0.00') + ' ' + $PrecipUnit
    $state.FDDayThunder = Text-OrDash (Get-At -Object $daypart -Name 'thunderCategory' -Index $dayPartIndex)
    $state.FDDayHeatIndex = Number-OrDash (Get-At -Object $daypart -Name 'temperatureHeatIndex' -Index $dayPartIndex)
    $state.FDDayWindChill = Number-OrDash (Get-At -Object $daypart -Name 'temperatureWindChill' -Index $dayPartIndex)
    $state.FDDayNarrative = Text-OrDash (Get-At -Object $daypart -Name 'narrative' -Index $dayPartIndex)

    $state.FDNightIcon = Text-OrDash $nightIcon
    if ($state.FDNightIcon -eq '--') { $state.FDNightIcon = '' }
    $state.FDNightTemp = Number-OrDash (Get-At -Object $daypart -Name 'temperature' -Index $nightPartIndex)
    $state.FDNightPhrase = Text-OrDash $nightPhrase
    $state.FDNightPrecip = (Number-OrDash (Get-At -Object $daypart -Name 'precipChance' -Index $nightPartIndex)) + '% ' + (Text-OrDash (Get-At -Object $daypart -Name 'precipType' -Index $nightPartIndex)).ToUpperInvariant()
    $state.FDNightHumidity = (Number-OrDash (Get-At -Object $daypart -Name 'relativeHumidity' -Index $nightPartIndex)) + '%'
    $nightWindCardinal = Text-OrDash (Get-At -Object $daypart -Name 'windDirectionCardinal' -Index $nightPartIndex)
    $nightWindSpeed = Number-OrDash (Get-At -Object $daypart -Name 'windSpeed' -Index $nightPartIndex)
    $state.FDNightWind = "$nightWindCardinal $nightWindSpeed $SpeedUnit"
    $state.FDNightUV = (Number-OrDash (Get-At -Object $daypart -Name 'uvIndex' -Index $nightPartIndex)) + ' ' + (Text-OrDash (Get-At -Object $daypart -Name 'uvDescription' -Index $nightPartIndex))
    $state.FDNightCloud = (Number-OrDash (Get-At -Object $daypart -Name 'cloudCover' -Index $nightPartIndex)) + '%'
    $state.FDNightQPF = (Number-OrDash (Get-At -Object $daypart -Name 'qpf' -Index $nightPartIndex) '0.00') + ' ' + $PrecipUnit
    $state.FDNightThunder = Text-OrDash (Get-At -Object $daypart -Name 'thunderCategory' -Index $nightPartIndex)
    $state.FDNightHeatIndex = Number-OrDash (Get-At -Object $daypart -Name 'temperatureHeatIndex' -Index $nightPartIndex)
    $state.FDNightWindChill = Number-OrDash (Get-At -Object $daypart -Name 'temperatureWindChill' -Index $nightPartIndex)
    $state.FDNightNarrative = Text-OrDash (Get-At -Object $daypart -Name 'narrative' -Index $nightPartIndex)

    if ($DayIndex -eq 0) {
        $state.FDModeCode = 1
        $hourly = $null
        $hourlyDuration = '1day'
        $hourlyKey = "$latText,$lonText|$Units|$Language|hourly1day"
        $hourlyCache = Join-Path $cacheRoot 'hourly1day.json'
        $hourly = Read-Cache -Path $hourlyCache -Key $hourlyKey -MaxAgeSeconds 300
        if ($null -eq $hourly) {
            try {
                $hourlyUrl = "https://api.weather.com/v3/wx/forecast/hourly/1day?geocode=$geocode&units=$encodedUnits&language=$encodedLanguage&format=json&apiKey=$encodedApiKey"
                $hourly = Invoke-WeatherJson -Url $hourlyUrl
                Write-Cache -Path $hourlyCache -Key $hourlyKey -Data $hourly
            }
            catch {
                $hourlyDuration = '12hour'
                $hourlyKey = "$latText,$lonText|$Units|$Language|hourly12hour"
                $hourlyCache = Join-Path $cacheRoot 'hourly12hour.json'
                $hourly = Read-Cache -Path $hourlyCache -Key $hourlyKey -MaxAgeSeconds 300
                if ($null -eq $hourly) {
                    $hourlyUrl = "https://api.weather.com/v3/wx/forecast/hourly/12hour?geocode=$geocode&units=$encodedUnits&language=$encodedLanguage&format=json&apiKey=$encodedApiKey"
                    $hourly = Invoke-WeatherJson -Url $hourlyUrl
                    Write-Cache -Path $hourlyCache -Key $hourlyKey -Data $hourly
                }
            }
        }

        $validTimes = @($hourly.validTimeLocal)
        $indices = New-Object System.Collections.Generic.List[int]
        for ($i = 0; $i -lt $validTimes.Count; $i++) {
            try {
                $dt = [DateTimeOffset]::Parse([string]$validTimes[$i], $Invariant)
                if ($dt.Date -eq $targetDate.Date) { [void]$indices.Add($i) }
            }
            catch { }
        }
        if ($indices.Count -eq 0) {
            for ($i = 0; $i -lt [Math]::Min(24, $validTimes.Count); $i++) { [void]$indices.Add($i) }
        }

        $pageSize = 4
        $pageCount = [Math]::Max(1, [int][Math]::Ceiling($indices.Count / [double]$pageSize))
        if ($HourPage -ge $pageCount) { $HourPage = $pageCount - 1 }
        if ($HourPage -lt 0) { $HourPage = 0 }
        $state.FDHourPage = $HourPage
        $state.FDHourPageCount = $pageCount
        $pageStart = $HourPage * $pageSize
        $pageEnd = [Math]::Min($pageStart + $pageSize, $indices.Count)
        if ($indices.Count -gt 0) {
            $state.FDHourPageLabel = ('HOURLY  {0}-{1} OF {2}' -f ($pageStart + 1), $pageEnd, $indices.Count)
        } else {
            $state.FDHourPageLabel = 'HOURLY FORECAST UNAVAILABLE'
        }
        $state.FDStatus = ''

        for ($slot = 1; $slot -le 4; $slot++) {
            $listPos = $pageStart + ($slot - 1)
            if ($listPos -ge $indices.Count) { continue }
            $idx = $indices[$listPos]
            $p = "FDH${slot}"
            $state["${p}Time"] = Format-LocalTime (Get-At -Object $hourly -Name 'validTimeLocal' -Index $idx) 'h tt'
            $icon = Get-At -Object $hourly -Name 'iconCode' -Index $idx
            $state["${p}Icon"] = if ($null -eq $icon) { '' } else { [string]$icon }
            $state["${p}Temp"] = Number-OrDash (Get-At -Object $hourly -Name 'temperature' -Index $idx)
            $state["${p}Feels"] = Number-OrDash (Get-At -Object $hourly -Name 'temperatureFeelsLike' -Index $idx)
            $state["${p}Phrase"] = Text-OrDash (Get-At -Object $hourly -Name 'wxPhraseLong' -Index $idx)
            $precipChance = Number-OrDash (Get-At -Object $hourly -Name 'precipChance' -Index $idx)
            $state["${p}Precip"] = $precipChance + '%'
            $state["${p}Humidity"] = (Number-OrDash (Get-At -Object $hourly -Name 'relativeHumidity' -Index $idx)) + '%'
            $state["${p}Dew"] = Number-OrDash (Get-At -Object $hourly -Name 'temperatureDewPoint' -Index $idx)
            $windCardinal = Text-OrDash (Get-At -Object $hourly -Name 'windDirectionCardinal' -Index $idx)
            $windSpeed = Number-OrDash (Get-At -Object $hourly -Name 'windSpeed' -Index $idx)
            $state["${p}Wind"] = "$windCardinal $windSpeed $SpeedUnit"
            $gust = Get-At -Object $hourly -Name 'windGust' -Index $idx
            $state["${p}Gust"] = if ($null -eq $gust) { '--' } else { (Number-OrDash $gust) + ' ' + $SpeedUnit }
            $pressure = Get-At -Object $hourly -Name 'pressureMeanSeaLevel' -Index $idx
            if ($PressureUnit -eq 'IN') { $state["${p}Pressure"] = (Number-OrDash $pressure '0.00') + ' ' + $PressureUnit }
            else { $state["${p}Pressure"] = (Number-OrDash $pressure '0') + ' ' + $PressureUnit }
            $state["${p}Visibility"] = (Number-OrDash (Get-At -Object $hourly -Name 'visibility' -Index $idx) '0.#') + ' ' + $DistanceUnit
            $uv = Number-OrDash (Get-At -Object $hourly -Name 'uvIndex' -Index $idx)
            $uvDesc = Text-OrDash (Get-At -Object $hourly -Name 'uvDescription' -Index $idx)
            $state["${p}UV"] = "$uv $uvDesc"
            $state["${p}Cloud"] = (Number-OrDash (Get-At -Object $hourly -Name 'cloudCover' -Index $idx)) + '%'
            $state["${p}QPF"] = (Number-OrDash (Get-At -Object $hourly -Name 'qpf' -Index $idx) '0.00') + ' ' + $PrecipUnit
            $state["${p}PrecipType"] = (Text-OrDash (Get-At -Object $hourly -Name 'precipType' -Index $idx)).ToUpperInvariant()
        }
    }
    else {
        $state.FDModeCode = 2
        $state.FDStatus = ''
    }

    Write-State -State $state
    Write-Output ('OK|DAY={0}|MODE={1}|PAGE={2}' -f $DayIndex, $state.FDModeCode, $state.FDHourPage)
    exit 0
}
catch {
    $state = New-BaseState
    $state.ForecastDetailOpen = 1
    $state.FDModeCode = 0
    $state.FDTitle = 'FORECAST DETAIL'
    $state.FDSummaryCondition = 'UNAVAILABLE'
    $state.FDError = 'FORECAST DETAIL COULD NOT BE LOADED. ' + (Convert-IniText $_.Exception.Message)
    $state.FDStatus = 'THE WEATHER COMPANY | REQUEST FAILED'
    Write-State -State $state
    Write-Output 'ERROR'
    exit 0
}
