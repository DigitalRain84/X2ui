# WeatherFetch.ps1 (X2UI 4): Open-Meteo forecast (no API key) -> a small text file for WeatherView.lua.
#   Temp, Code, IsDay  then  Day=date|code|max|min|rain%  for today and the next six days.  On failure: Error=<reason>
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
           '&current=temperature_2m,weather_code,is_day&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max' +
           '&temperature_unit=' + $Units + '&timezone=auto&forecast_days=7'
    $r = Invoke-RestMethod -Uri $url -Headers @{ 'User-Agent' = 'X2UI-Weather/4.0' } -TimeoutSec 25
    $lines.Add('Temp=' + ([double]$r.current.temperature_2m).ToString('0.0', $inv))
    $lines.Add('Code=' + $r.current.weather_code)
    $lines.Add('IsDay=' + $r.current.is_day)
    for ($i = 0; $i -lt $r.daily.time.Count; $i++) {
        $p = $r.daily.precipitation_probability_max[$i]; if ($null -eq $p) { $p = '' }
        $lines.Add('Day=' + $r.daily.time[$i] + '|' + $r.daily.weather_code[$i] + '|' + ([double]$r.daily.temperature_2m_max[$i]).ToString('0.0', $inv) + '|' +
                   ([double]$r.daily.temperature_2m_min[$i]).ToString('0.0', $inv) + '|' + $p)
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
