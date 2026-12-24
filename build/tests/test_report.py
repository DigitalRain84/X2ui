"""REPORT ISSUE (X2ui-Report.ps1), run under PowerShell 7 with stand-ins for Windows' own answers: the issue text holds the
setup and the sensor names, nothing private, and the link stays short enough for GitHub, signed in or not.
Skipped where PowerShell (pwsh) is not installed."""
import html, os, re, sys, tempfile, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lua import OUT, lstr, run, script
from test_installer import P, PWSH, inc, ps, put, read

LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sensors', 'ryzen9950x3d-4080-b.txt')

MOCK = r'''
function Get-CimInstance { param($Class)
    switch ($Class) {
        'Win32_OperatingSystem' { [pscustomobject]@{ Caption = 'Microsoft Windows 11 Pro'; BuildNumber = '26100' } }
        'Win32_Processor' { [pscustomobject]@{ Name = 'AMD Ryzen 9 9950X3D 16-Core Processor   ' } }
        'Win32_VideoController' { [pscustomobject]@{ Name = 'NVIDIA GeForce RTX 4080' }; [pscustomobject]@{ Name = 'AMD Radeon(TM) Graphics' } } } }
function Get-ItemProperty { param($Path)
    if ($Path -like '*VSB') {
        $h = @{}; foreach ($l in [IO.File]::ReadAllLines('%s')) { $p = $l -split "`t"; if ($p[0] -match '^\d+$') { $h["Label$($p[0])"] = $p[2]; $h["Sensor$($p[0])"] = $p[1] } }
        return [pscustomobject]$h }
    if ($Path -like '*CurrentVersion') { return [pscustomobject]@{ DisplayVersion = '24H2'; UBR = 2605 } }
    if ($Path -like '*WindowMetrics') { return [pscustomobject]@{ AppliedDPI = 120 } }
    if ($Path -like '*Uninstall*') { return [pscustomobject]@{ DisplayName = 'Other' }, [pscustomobject]@{ DisplayName = 'HWiNFO64 Version 8.34'; DisplayVersion = '8.34' } } }
function Get-Process { [pscustomobject]@{ Name = 'HWiNFO64' } }
function Start-Process { param($FilePath, $ErrorAction) [IO.File]::WriteAllText('%s', $FilePath) }
'''


def issue(t, picks, sources='', sensors=LIST):
    root = P(t, 'Skins/X2ui')
    inc(P(root, '@Resources/Version.inc'), '[Variables]\nVersion=4.0.7\n')
    inc(P(root, '@Resources/Variables.inc'), '[Variables]\nVersion=4.0.4\nScale=1.001\nTheme=2\nEffect=Acrylic\nGameModeLayout=Row\nGM=0\nLayoutName=WIDE\nLayoutMonitor=5\n'
        'WxW=742\nWxH=508\nUpdateRepo=DigitalRain84/X2ui\n')
    inc(P(root, '@Resources/WeatherVariables.inc'), '[Variables]\nLat=41.12345\nLong=-81.54321\nCartoApiKey=SECRETKEY\nWeatherCity=Hometown\n')
    inc(P(root, '@Resources/UserSensorInput.inc'), '[Variables]\n' + ''.join(f'{k}={v}\n' for k, v in picks.items()))
    put(P(root, '@Resources/SensorSources.txt'), sources)
    inc(P(t, 'secretuser/Rainmeter.ini'), '[Rainmeter]\nSkinPath=C:\\Users\\secretuser\\Skins\\\n[X2ui\\Skins\\Weather]\nActive=1\nWindowX=2600\nWindowY=-1240\n'
        '[X2ui\\Skins\\News]\nActive=0\nWindowX=1\nWindowY=1\n[Other\\Clock]\nActive=1\nWindowX=5\nWindowY=5\n[X2ui\\Skins\\X2ui Settings]\nActive=1\nWindowX=10\nWindowY=20\n')
    opened = P(t, 'opened.txt')
    out = ps(t, f"& '{P(OUT, '@Resources/Scripts/X2ui-Report.ps1')}' -Root '{root}/.' -Settings '{P(t, 'secretuser')}/.' -Rainmeter '{t}/none.exe' -Screens '1: 5120x1440 at 0,0; 2: 2560x1440 at 5120,0'",
             MOCK % (sensors.replace('\\', '/'), opened))
    assert out == 'OPENED', out
    page = read(read(opened))
    links = {html.unescape(u) for u in re.findall(r'(?:url=|href=")([^"]+)"', page)}
    assert len(links) == 1, links
    url = links.pop()
    q = urllib.parse.urlparse(url)
    assert (q.scheme, q.netloc, q.path) == ('https', 'github.com', '/DigitalRain84/X2ui/issues/new'), url[:90]
    f = urllib.parse.parse_qs(q.query, keep_blank_values=True, strict_parsing=True)
    assert set(f) == {'title', 'body'} and f['title'] == ['[BUG] '], f.keys()
    signin = len('https://github.com/login?return_to=') + len(urllib.parse.quote(url, safe=''))
    assert signin < 5700, f'the link is too long for a signed-out visitor: {signin}'      # GitHub's sign-in page fails from about 6200
    return f['body'][0], url


# the button's side (SettingsView.lua): the screens go along, a second click while it runs does nothing, the note says how it went
BUTTON = r'''
local V, LOG, STR = {}, {}, 'OPENED\n'
local MON = { [1] = { 0, 0, 5120, 1440 }, [3] = { 5120, 200, 2560, 1440 } }   -- 2 does not exist: Rainmeter answers with the primary's
SKIN = {
  ReplaceVariables = function(_, s)
    s = s:gsub('#(%%u-)@(%%d+)#', function(k, n) local m = MON[tonumber(n)] or MON[1]
      return tostring(k == 'SCREENAREAX' and m[1] or k == 'SCREENAREAY' and m[2] or k == 'SCREENAREAWIDTH' and m[3] or k == 'SCREENAREAHEIGHT' and m[4] or 0) end)
    return (s:gsub('#@#Scripts\\', %s))
  end,
  MakePathAbsolute = function(_, p) return p end,
  GetVariable = function(_, k, d) return V[k] or d end,
  GetMeasure = function(_, m) return { GetStringValue = function() return m == 'MeasureReport' and STR or '' end, GetValue = function() return 0 end } end,
  Bang = function(_, b, ...) local a = { ... }; if b == '!SetVariable' then V[a[1]] = a[2] else LOG[#LOG + 1] = b .. ' ' .. table.concat(a, ' ') end end,
}
dofile(%s)
local function count(s) local n = 0; for _, l in ipairs(LOG) do if l == s then n = n + 1 end end return n end
Report(); Report()
assert(V.RepScreens == '1: 5120x1440 at 0,0; 3: 2560x1440 at 5120,200', 'screens: ' .. tostring(V.RepScreens))
assert(count('!CommandMeasure MeasureReport Run') == 1, 'one run for two clicks')
local up, go; for i, l in ipairs(LOG) do if l == '!UpdateMeasure MeasureReport' then up = i elseif l == '!CommandMeasure MeasureReport Run' then go = i end end
assert(up and up < go, 'the measure reads the screens before it runs')
assert(V.ResetText == 'COLLECTING YOUR SETUP', V.ResetText)
Reported(); assert(V.ResetText == 'OPENED IN YOUR BROWSER', V.ResetText)
STR = 'FAILED\n'; Report(); Reported(); assert(V.ResetText == 'COULD NOT OPEN IT', V.ResetText)
assert(count('!CommandMeasure MeasureReport Run') == 2, 'works again after the first report')
error('OK', 0)
'''


def button():
    with tempfile.TemporaryDirectory() as t:
        script('X2uiScreen.lua', t)
        res = run(BUTTON % (lstr(t.replace('\\', '/') + '/'), lstr(script('SettingsView.lua', t))))
    assert res == 'OK', res


def main():
    button()
    if not PWSH:
        print('skip report: PowerShell (pwsh) is not installed'); return 0
    names = {l.split('\t')[0]: l.rstrip('\n').split('\t')[2] for l in open(LIST, encoding='utf-8') if l[:1].isdigit()}
    with tempfile.TemporaryDirectory() as t:
        t = t.replace('\\', '/')
        body, url = issue(t, {'CritTemp1': 225, 'CritTemp2': 9999, 'CritTemp3': '', 'FanSlot1': 483, 'VoltSlot1': 311}, 'CritTemp2\t9999\tboard|chipset temp|C|1\n')
        for want in ('- **X2UI:** 4.0.7, theme Legacy, effect Acrylic, scale 1.001, layout WIDE on screen 5, Game Mode off (Row)',
                     '- **HWiNFO64:** 8.34 running, %d readings in its Gadget list' % len(names),
                     '- **Windows:** Windows 11 Pro 24H2 (build 26100.2605), display scaling 125%', '- **CPU:** AMD Ryzen 9 9950X3D 16-Core Processor\n',
                     '- **GPU:** NVIDIA GeForce RTX 4080 + AMD Radeon(TM) Graphics', '- **Screens:** 1: 5120x1440 at 0,0; 2: 2560x1440 at 5120,0',
                     '- **Open panels:** Weather 742x508 at 2600,-1240; X2ui Settings at 10,20\n',
                     '- **Critical Monitoring:** %s, chipset temp (not listed now)' % names['225'], '- **Fans:** ' + names['483'], '- **Voltages:** ' + names['311'],
                     '## What happened?', '## Steps to reproduce'):
            assert want in body, (want, body)
        for never in ('SECRETKEY', 'Hometown', '41.12345', 'secretuser', t):
            assert never not in body and never not in url, never
        # every slot filled
        full = {f'CritTemp{i}': 565 + i for i in range(1, 5)}
        full.update({f'CritTemp{i}': 220 + i for i in range(5, 14)}); full.update({f'FanSlot{i}': 580 + i for i in range(1, 19)})
        full.update({f'VoltSlot{i}': 300 + i for i in range(1, 41)}); full.update({f'GPUStat{i}ID': 465 + 3 * i for i in range(1, 21)})
        body, url = issue(t, full)
        assert '- **Voltages:**' in body and 'left out' not in body, body
        # longer and longer names: the link stays short enough; the lists at the end go first, the temperatures stay, and it says so
        for name in ('Sensor name (board) no. %d', 'Longer sensor name (on the board) no. %d', 'A sensor with a very long name, number %d (measured somewhere on the board)'):
            put(P(t, 'long.txt'), ''.join(f'{i}\tboard\t{name % i}\t1\n' for i in range(630)))
            long = issue(t, full, sensors=P(t, 'long.txt'))[0]
        assert '- **Critical Monitoring:**' in long and '- **Voltages:**' not in long and 'more left out to keep the link short)' in long, long
    print(f'ok   report: setup and sensor names in, nothing private, link fits (every slot filled: {len(url)} characters)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
