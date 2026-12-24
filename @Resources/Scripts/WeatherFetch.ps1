# WeatherFetch.ps1 (X2UI 4): Open-Meteo forecast (no API key) -> a small text file for WeatherView.lua.
#   Temp, Code, IsDay, Units=<rain>|<wind>, Now=<current details>, VisUnit  then  Day=date|code|max|min|rain%|rain amount|wind|gusts|uv|sunrise|sunset
#   for today and the next six days.  On failure: Error=<reason>
param([string]$Lat, [string]$Long, [string]$Units = 'fahrenheit', [Parameter(Mandatory = $true)][string]$Out)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$inv = [Globalization.CultureInfo]::InvariantCulture
$lines = New-Object System.Collections.Generic.List[string]
try {
    $la = [double]::Parse($Lat.Trim(), $inv); $lo = [double]::Parse($Long.Trim(), $inv)
    if ($Units -notin @('fahrenheit', 'celsius')) { $Units = 'fahrenheit' }
    $url = 'https://api.open-meteo.com/v1/forecast?latitude=' + $la.ToString('0.####', $inv) + '&longitude=' + $lo.ToString('0.####', $inv) +
           '&current=temperature_2m,weather_code,is_day,apparent_temperature,relative_humidity_2m,dew_point_2m,precipitation,cloud_cover' +
           ',pressure_msl,wind_speed_10m,wind_direction_10m,wind_gusts_10m,visibility,uv_index&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max' +
           ',precipitation_sum,wind_speed_10m_max,wind_gusts_10m_max,uv_index_max,sunrise,sunset' +
           ',apparent_temperature_max,apparent_temperature_min,precipitation_hours,wind_direction_10m_dominant,daylight_duration' +
           '&temperature_unit=' + $Units + $(if ($Units -eq 'fahrenheit') { '&wind_speed_unit=mph&precipitation_unit=inch' } else { '&wind_speed_unit=kmh' }) +
           '&timezone=auto&forecast_days=7'
    $r = Invoke-RestMethod -Uri $url -Headers @{ 'User-Agent' = 'X2UI-Weather/4.0' } -TimeoutSec 25
    $lines.Add('Temp=' + ([double]$r.current.temperature_2m).ToString('0.0', $inv))
    $lines.Add('Code=' + $r.current.weather_code)
    $lines.Add('IsDay=' + $r.current.is_day)
    $lines.Add('Units=' + $(if ($Units -eq 'fahrenheit') { 'in|mph' } else { 'mm|km/h' }))
    # current details for the current-conditions card: feels|humidity|dew point|precip|cloud|pressure hPa|wind|dir|gusts|visibility|uv|time|interval
    # (interval: how many seconds the precipitation covers, 900 from Open-Meteo)
    $c = $r.current
    function C($v, $fmt) { if ($null -eq $v) { return '' }; return ([double]$v).ToString($fmt, $inv) }
    $lines.Add('Now=' + (@((C $c.apparent_temperature '0.0'), (C $c.relative_humidity_2m '0'), (C $c.dew_point_2m '0.0'), (C $c.precipitation '0.00'),
                           (C $c.cloud_cover '0'), (C $c.pressure_msl '0.0'), (C $c.wind_speed_10m '0'), (C $c.wind_direction_10m '0'),
                           (C $c.wind_gusts_10m '0'), (C $c.visibility '0'), (C $c.uv_index '0.0'), [string]$c.time, (C $c.interval '0')) -join '|'))
    $lines.Add('VisUnit=' + [string]$r.current_units.visibility)
    # a reading the service leaves out stays blank
    function D($arr, $i, $fmt) { if ($null -eq $arr -or $i -ge @($arr).Count -or $null -eq $arr[$i]) { return '' }; if ($fmt) { return ([double]$arr[$i]).ToString($fmt, $inv) }; return [string]$arr[$i] }
    $dl = $r.daily
    for ($i = 0; $i -lt $dl.time.Count; $i++) {
        $lines.Add('Day=' + (@($dl.time[$i], $dl.weather_code[$i], (D $dl.temperature_2m_max $i '0.0'), (D $dl.temperature_2m_min $i '0.0'),
                               (D $dl.precipitation_probability_max $i ''), (D $dl.precipitation_sum $i '0.00'), (D $dl.wind_speed_10m_max $i '0'),
                               (D $dl.wind_gusts_10m_max $i '0'), (D $dl.uv_index_max $i '0.0'), (D $dl.sunrise $i ''), (D $dl.sunset $i ''),
                               (D $dl.apparent_temperature_max $i '0.0'), (D $dl.apparent_temperature_min $i '0.0'), (D $dl.precipitation_hours $i '0'),
                               (D $dl.wind_direction_10m_dominant $i '0'), (D $dl.daylight_duration $i '0')) -join '|'))
    }
    # the place name for the card: reverse geocoding (BigDataCloud, free, no key)
    try {
        $g = Invoke-RestMethod -Uri ('https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=' + $la.ToString('0.####', $inv) +
                                     '&longitude=' + $lo.ToString('0.####', $inv) + '&localityLanguage=en') -TimeoutSec 15
        $c = [string]$g.city; if (-not $c) { $c = [string]$g.locality }
        if ($c) { $lines.Add('City=' + ($c -replace '[\r\n#]', '')) }
    } catch { }
    'OK'
} catch {
    $lines.Clear(); $lines.Add('Error=' + ($_.Exception.Message -replace '[\r\n]+', ' '))
    'ERROR'
}
[IO.File]::WriteAllLines($Out, [string[]]$lines, (New-Object Text.UTF8Encoding($false)))
