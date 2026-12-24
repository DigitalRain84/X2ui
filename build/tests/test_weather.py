"""Weather: WeatherFetch.ps1 (run under PowerShell 7 with a stand-in for Open-Meteo) writes what WeatherView.lua reads; the
current-conditions card shows it in both unit systems, and the wind dial points where the wind blows to and lights for its speed."""
import math, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lua import lstr, run, script, OUT
from test_installer import P, PWSH, ps, read

API = r'''
function Invoke-RestMethod { param($Uri, $Headers, $TimeoutSec)
    if ($Uri -like '*reverse-geocode*') { return [pscustomobject]@{ city = 'Test #City'; locality = '' } }
    $f = $Uri -like '*temperature_unit=fahrenheit*'
    $day = @(0..6 | ForEach-Object { '2026-12-' + (23 + $_) })
    [pscustomobject]@{
        current = [pscustomobject]@{ time = '2026-12-23T15:15'; interval = 900; temperature_2m = 23.1; weather_code = 71; is_day = 1; apparent_temperature = 13.3
            relative_humidity_2m = 73; dew_point_2m = 15.7; precipitation = 0.021; cloud_cover = 100; pressure_msl = 1012.1; wind_speed_10m = --SPEED--
            wind_direction_10m = 296; wind_gusts_10m = 27.4; visibility = $(if ($f) { 75131.234 } else { 22900 }); uv_index = $null }
        current_units = [pscustomobject]@{ visibility = $(if ($f) { 'ft' } else { 'm' }) }
        daily = [pscustomobject]@{ time = $day; weather_code = @(75, 1, 3, 71, 3, 3, 3); temperature_2m_max = @(40, 28.3, 46.8, 43.6, 44.6, 41.1, 42.1)
            temperature_2m_min = @(21.1, 19.5, 19.9, 30.8, 29, 34.3, 29.2); precipitation_probability_max = @(96, 0, 0, 5, 5, 5, 5); precipitation_sum = @(0.56, 0, 0, 0.01, 0, 0, 0)
            wind_speed_10m_max = @(18, 14, 15, 16, 14, 13, 7); wind_gusts_10m_max = @(40, 28, 44, 33, 40, 39, 13); uv_index_max = @(2.2, 2.8, 2.9, 2.8, 2.5, 2.3, 2.4)
            sunrise = @($day | ForEach-Object { $_ + 'T07:35' }); sunset = @($day | ForEach-Object { $_ + 'T17:00' }); apparent_temperature_max = @(35, 17, 41, 36, 34, 33, 37)
            apparent_temperature_min = @(10, 9, 12, 23, 22, 27, 22); precipitation_hours = @(13, 0, 0, 3, 0, 0, 0); wind_direction_10m_dominant = @(322, 272, 211, 337, 177, 251, 4)
            daylight_duration = @(33903, 33911, 33923, 33939, 33959, 33983, 34010) } } }
'''

VIEW = r'''
local ROOT = %s
local V, G, W = { WindVisible = '%s', Scale = '1', Deg = '\194\176', ForecastVisible = '1', Hour24 = '0', WindColor = '130, 209, 222', AccentColor = '1,2,3' }, {}, {}
SKIN = {
  ReplaceVariables = function(_, s) return (s:gsub('#CURRENTPATH#', ROOT):gsub('#@#', ROOT):gsub('\\', '/')) end,
  GetVariable = function(_, k, d) return V[k] or d end,
  Bang = function(_, b, k, v, x, f)
    if b == '!SetVariable' then V[k] = tostring(v) elseif b == '!ShowMeterGroup' then G[k] = true elseif b == '!HideMeterGroup' then G[k] = false
    elseif b == '!WriteKeyValue' then W[#W + 1] = v .. '=' .. tostring(x) .. ' in ' .. f:match('[^/\\]+$') end end,
}
for i = 0, 49 do V['WSec' .. i], V['WSecA' .. i] = '0,0 | LineTo 0,0', '0' end      -- the skin's own defaults
dofile(ROOT .. 'WeatherView.lua'); Parse(); ShowDay(-1)
local o = {}
for i = 0, 6 do o[#o + 1] = 'L' .. i .. '=' .. V['HCL' .. i] end
for _, k in ipairs({ 'HCTitle', 'HCTemp', 'HCCond', 'HCFeel', 'HCRain', 'HCWind', 'HCUV', 'HCRise', 'HCSet', 'HCDay', 'WWedge', 'WSx', 'WSy', 'WGx', 'WGy', 'WindTip', 'WxCity', 'D0Name' }) do o[#o + 1] = k .. '=' .. tostring(V[k]) end
for i = 0, 49 do o[#o + 1] = 'S' .. i .. '=' .. V['WSec' .. i] .. ';' .. V['WSecA' .. i] end
o[#o + 1] = 'dial=' .. tostring(G.WindDial); o[#o + 1] = 'card=' .. tostring(G.DayCard); o[#o + 1] = 'icon=' .. tostring(G.HDaysnow)
ShowDay(0); o[#o + 1] = 'dayL1=' .. V.HCL1; o[#o + 1] = 'dayTitle=' .. V.HCTitle
ToggleWind(); o[#o + 1] = 'after=' .. tostring(G.WindDial); o[#o + 1] = 'wrote=' .. table.concat(W, ',')
error(table.concat(o, '\n'), 0)
'''


def look(t, units, speed, visible='1'):
    out = ps(t, f"& '{P(OUT, '@Resources/Scripts/WeatherFetch.ps1')}' -Lat '41.1' -Long '-81.5' -Units {units} -Out '{t}/Forecast.txt'", API.replace('--SPEED--', speed))
    assert out == 'OK', out
    script('WeatherView.lua', t)
    res = run(VIEW % (lstr(t + '/'), visible))
    assert res and '\n' in res, res
    return dict(l.split('=', 1) for l in res.split('\n'))


def bearing(x, y):
    return math.degrees(math.atan2(float(x) - 73, 73 - float(y))) % 360


def main():
    if not PWSH:
        print('skip weather: PowerShell (pwsh) is not installed'); return 0
    dot, up, down = '  ·  ', '▲', '▼'
    with tempfile.TemporaryDirectory() as t:
        t = t.replace('\\', '/')
        v = look(t, 'fahrenheit', '10.2')
        want = {'L0': 'FEELS LIKE', 'L2': 'PRECIP', 'L6': 'UV INDEX', 'HCTemp': '23°', 'HCCond': 'LIGHT SNOW' + dot + '100% CLOUD', 'HCFeel': '13°', 'HCRain': '73%' + dot + 'DEW 16°',
                'HCWind': '0.02 in LAST 15 MIN', 'HCUV': 'NW 10 mph' + dot + 'GUSTS 27', 'HCRise': '29.89 INHG', 'HCSet': '14.2 MI', 'HCDay': '--', 'dial': 'true', 'card': 'true', 'icon': 'true',
                'WindTip': 'Wind from the NW (296°) at 10 mph, gusts 27 mph', 'WxCity': 'TEST CITY', 'D0Name': 'THU', 'dayL1': 'PRECIP', 'after': 'false', 'wrote': 'WindVisible=0 in WeatherVariables.inc'}
        for k, w in want.items():
            assert v[k] == w, (k, v[k], w)
        assert v['HCTitle'].startswith('NOW  UPDATED 3:15'), v['HCTitle']
        # the pointer: from 296 degrees, so it blows to 116; its base is an arc of the ring's inner edge
        x, y = re.search(r'LineTo ([-\d.]+),([-\d.]+) \| LineTo', v['WWedge']).groups()
        assert abs(bearing(x, y) - 116) < 1, (bearing(x, y), v['WWedge'])
        assert 'ArcTo' in v['WWedge']
        # the lit arc: 10 of 60 mph is 60 degrees, from 30 before the pointer; sections cover the ring once, brightest part inside the lit arc
        a, b = bearing(v['WSx'], v['WSy']), bearing(v['WGx'], v['WGy'])
        assert abs(a - 86) < 2 and abs((b - a) % 360 - 60) < 2, (a, b)
        secs = [s.split(';') for k, s in v.items() if re.fullmatch(r'S\d+', k) and not s.startswith('0,0 | LineTo 0,0')]
        cover = 0
        for s, _ in secs:
            p0 = bearing(*re.match(r'([-\d.]+),([-\d.]+)', s).groups()); p1 = bearing(*re.search(r'ArcTo ([-\d.]+),([-\d.]+)', s).groups())
            cover += (p1 - p0) % 360
        assert 356 < cover < 366 and len(secs) <= 50, (cover, len(secs))
        lit = [int(al) for _, al in secs[:4]]; dark = [int(al) for _, al in secs[4:]]
        assert max(lit) > 200 and max(dark) < 75, (lit, dark)
        # metric: a full ring at 100 km/h; a stronger wind than the scale never goes round twice; calm has no pointer
        v = look(t, 'celsius', '100')
        assert v['HCRise'] == '1012 HPA' and v['HCSet'] == '22.9 KM' and v['HCWind'] == '0.0 mm LAST 15 MIN' and v['HCUV'].startswith('NW 100 km/h'), v
        assert bearing(v['WSx'], v['WSy']) - bearing(v['WGx'], v['WGy']) < 1
        assert look(t, 'celsius', '180')['WSx'] == v['WSx']
        v = look(t, 'celsius', '0')
        assert v['WindTip'] == 'Calm' and v['WWedge'] == '0,0 | LineTo 0,0' and v['HCUV'].startswith('0 km/h') and v['dial'] == 'true', v
        # no wind reading: no dial. Hidden by its button: stays hidden, and the button brings it back
        assert look(t, 'celsius', '$null')['dial'] == 'false'
        v = look(t, 'celsius', '20', visible='0')
        assert v['dial'] == 'false' and v['after'] == 'true' and v['wrote'] == 'WindVisible=1 in WeatherVariables.inc', v
    # the dial's dots are never the dial's own colour, in any theme
    for n in range(1, 5):
        c = dict(re.findall(r'^(\w+)=(\d+,\d+,\d+)', read(P(OUT, f'@Resources/Themes/Theme{n}.inc')), re.M))
        pick = next(c.get(k) for k in ('AccentColor', 'TitleColor', 'ValueColor') if c.get(k) != c['WindColor'])
        assert pick and pick != c['WindColor'], (n, c['WindColor'])
    print('ok   weather: fetch to card in both unit systems, wind dial direction, speed, calm, hidden')
    return 0


if __name__ == '__main__':
    sys.exit(main())
