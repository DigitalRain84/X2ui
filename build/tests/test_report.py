"""REPORT ISSUE (X2ui-Report.ps1), run under PowerShell 7 with stand-ins for Windows' own answers: the issue text holds the
setup, the sensor names and X2UI's lines from Rainmeter's log (its file, or the list in its log window), nothing private, and the
link stays short enough for GitHub, signed in or not. And the button's side: X2ui Settings closes, but not before the script ends.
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
function Get-Process { param($Name, $Id) if ($Id) { return [pscustomobject]@{ SessionId = 2 } }
    [pscustomobject]@{ Name = $Name; Id = 99; SessionId = 1 }, [pscustomobject]@{ Name = $Name; Id = 4242; SessionId = 2 } }
function Start-Process { param($FilePath, $ErrorAction) [IO.File]::WriteAllText('%s', $FilePath) }
'''

# Rainmeter's log window for the script to find: the parts of Windows' UI Automation it uses, with the same names. The window is
# there while the file shown.txt exists: the stand-in for Rainmeter.exe makes it, closing the window removes it.
WINDOW = r'''
Microsoft.PowerShell.Utility\Add-Type -TypeDefinition @"
using System; using System.Collections.Generic; using System.IO; using System.Linq;
namespace System.Windows.Automation {
  [Flags] public enum TreeScope { Element = 1, Children = 2, Descendants = 4 }
  public class AutomationProperty { }
  public class AutomationPattern { }
  public abstract class Condition { public static readonly Condition TrueCondition = new AndCondition(); public abstract bool Fits(AutomationElement e); }
  public class PropertyCondition : Condition {
    AutomationProperty p; object v;
    public PropertyCondition(AutomationProperty property, object value) {
      if (property == AutomationElement.ProcessIdProperty && !(value is int)) throw new ArgumentException("ProcessId takes an int");
      p = property; v = value; }
    public override bool Fits(AutomationElement e) { return p == AutomationElement.ProcessIdProperty ? e.Pid == (int)v : e.Class == (string)v; }
  }
  public class AndCondition : Condition {
    Condition[] c; public AndCondition(params Condition[] conditions) { c = conditions; }
    public override bool Fits(AutomationElement e) { return c.All(x => x.Fits(e)); }
  }
  public class Info { public string Name { get; set; } public int NativeWindowHandle { get; set; } }
  public class AutomationElement {
    public static readonly AutomationProperty ProcessIdProperty = new AutomationProperty(), ClassNameProperty = new AutomationProperty();
    public int Pid; public string Class; public List<AutomationElement> Kids = new List<AutomationElement>(); public object Grid, Win;
    public Info Current { get; set; }
    static AutomationElement Dialog(int pid, int hwnd, params string[][] rows) {
      var list = new AutomationElement { Pid = pid, Class = "SysListView32", Current = new Info(), Grid = File.Exists("DIR/nogrid.txt") ? null : new GridPattern(rows) };
      list.Kids.Add(new AutomationElement { Pid = pid, Class = "SysHeader32", Current = new Info() });
      foreach (var r in rows) list.Kids.Add(new AutomationElement { Pid = pid, Current = new Info { Name = r[0] }, Kids = r.Select(c => new AutomationElement { Current = new Info { Name = c } }).ToList() });
      return new AutomationElement { Pid = pid, Class = "#32770", Current = new Info { NativeWindowHandle = hwnd }, Win = new WindowPattern(), Kids = { list } };
    }
    public static AutomationElement RootElement { get {
      var root = new AutomationElement { Current = new Info() };
      root.Kids.Add(new AutomationElement { Pid = 4242, Class = "RainmeterMeterWindow", Current = new Info { NativeWindowHandle = 1 } });
      root.Kids.Add(Dialog(4242, 2, new[] { "Skins", "a", "b", "c" }));                              // Rainmeter's Manage window
      root.Kids.Add(Dialog(77, 3, new[] { "Error", "01:02:03.004", "", "another program" }));
      if (File.Exists("DIR/shown.txt")) root.Kids.Add(Dialog(4242, 4, File.ReadAllLines("DIR/rows.txt").Select(l => l.Split('\t')).ToArray()));
      return root; } }
    IEnumerable<AutomationElement> Below(TreeScope s) { return Kids.SelectMany(k => new[] { k }.Concat(s == TreeScope.Descendants ? k.Below(s) : new AutomationElement[0])); }
    public List<AutomationElement> FindAll(TreeScope s, Condition c) { return Below(s).Where(c.Fits).ToList(); }
    public AutomationElement FindFirst(TreeScope s, Condition c) { return Below(s).FirstOrDefault(c.Fits); }
    public bool TryGetCurrentPattern(AutomationPattern p, out object o) { o = p == GridPattern.Pattern ? Grid : Win; return o != null; }
    public object GetCurrentPattern(AutomationPattern p) { object o; if (!TryGetCurrentPattern(p, out o)) throw new InvalidOperationException(); return o; }
  }
  public class GridInfo { public int RowCount { get; set; } public int ColumnCount { get; set; } }
  public class GridPattern {
    public static readonly AutomationPattern Pattern = new AutomationPattern();
    string[][] r; public GridPattern(string[][] rows) { r = rows; }
    public GridInfo Current { get { return new GridInfo { RowCount = r.Length, ColumnCount = 4 }; } }
    public AutomationElement GetItem(int row, int column) { return new AutomationElement { Current = new Info { Name = r[row][column] } }; }
  }
  public class WindowPattern { public static readonly AutomationPattern Pattern = new AutomationPattern(); public void Close() { File.Delete("DIR/shown.txt"); } }
}
"@
function Add-Type { param($AssemblyName) }
'''
NO_WINDOW = "function Add-Type { throw 'not here' }\n"


def issue(t, picks, sources='', sensors=LIST, log=None, rows=None, logging=0, shown=False):
    """log: Rainmeter.log's text; rows: the log window's lines, newest first (None: it cannot be read); shown: it was open before"""
    root = P(t, 'Skins/X2ui')
    inc(P(root, '@Resources/Version.inc'), '[Variables]\nVersion=4.0.7\n')
    inc(P(root, '@Resources/Variables.inc'), '[Variables]\nVersion=4.0.4\nScale=1.001\nTheme=2\nEffect=Acrylic\nGameModeLayout=Row\nGM=0\nLayoutName=WIDE\nLayoutMonitor=5\n'
        'WxW=742\nWxH=508\nUpdateRepo=DigitalRain84/X2ui\n')
    inc(P(root, '@Resources/WeatherVariables.inc'), '[Variables]\nLat=41.12345\nLong=-81.54321\nCartoApiKey=SECRETKEY\nWeatherCity=Hometown\n')
    inc(P(root, 'Skins/Quick Launch/Apps.inc'), '[Variables]\nQL1Icon=games\nQL1Name=My Secret Game\nQL1Path=D:\\Games\\Secret Game.exe\n')
    put(P(root, '@Resources/Calendar/Events.txt'), '; events\n2026-12-28 15:00|Dentist Smith\n')
    put(P(root, '@Resources/Scripts/NetFormat.lua'), '')
    inc(P(root, '@Resources/UserSensorInput.inc'), '[Variables]\n' + ''.join(f'{k}={v}\n' for k, v in picks.items()))
    put(P(root, '@Resources/SensorSources.txt'), sources)
    inc(P(t, 'secretuser/Rainmeter.ini'), f'[Rainmeter]\nLogging={logging}\n' 'SkinPath=C:\\Users\\secretuser\\Skins\\\n[X2ui\\Skins\\Weather]\nActive=1\nWindowX=2600\nWindowY=-1240\n'
        '[X2ui\\Skins\\News]\nActive=0\nWindowX=1\nWindowY=1\n[Other\\Clock]\nActive=1\nWindowX=5\nWindowY=5\n[X2ui\\Skins\\X2ui Settings]\nActive=1\nWindowX=10\nWindowY=20\n')
    if log is not None:
        put(P(t, 'secretuser/Rainmeter.log'), '\ufeff' + log)
    put(P(t, 'rows.txt'), '\n'.join('\t'.join(r) for r in rows or []))
    for f in ('shown.txt', 'bang.txt'):
        if os.path.exists(P(t, f)):
            os.remove(P(t, f))
    if shown:
        put(P(t, 'shown.txt'), '')
    rainmeter = P(t, 'Rainmeter.exe')
    put(rainmeter, f'#!/bin/sh\necho "$@" >> "{t}/bang.txt"\ntouch "{t}/shown.txt"\n')
    os.chmod(rainmeter, 0o755)
    opened = P(t, 'opened.txt')
    out = ps(t, f"& '{P(OUT, '@Resources/Scripts/X2ui-Report.ps1')}' -Root '{root}/.' -Settings '{P(t, 'secretuser')}/.' -Rainmeter '{rainmeter}' -Screens '1: 5120x1440 at 0,0; 2: 2560x1440 at 5120,0'",
             MOCK % (sensors.replace('\\', '/'), opened) + (NO_WINDOW if rows is None else WINDOW.replace('DIR', t)), env={'USERNAME': 'secretuser', 'COMPUTERNAME': 'SECRETPC', 'USERDOMAIN': 'WG'})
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


# the button's side (SettingsView.lua): the screens go along, a second click while it runs does nothing, X2ui Settings goes away
# with the click but is only closed when the script is done (closing it stops the script), and comes back if nothing opened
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
assert(count('!Hide ') == 1 and count('!DeactivateConfig ') == 0, 'out of sight with the click, closed only later')
STR = 'FAILED\n'; Reported()
assert(count('!Show ') == 1 and count('!DeactivateConfig ') == 0 and V.ResetText == 'COULD NOT OPEN IT', 'back with a note: ' .. tostring(V.ResetText))
STR = 'OPENED\n'; Report(); Reported()
assert(count('!CommandMeasure MeasureReport Run') == 2, 'works again after the first report')
assert(count('!Hide ') == 2 and count('!Show ') == 1 and LOG[#LOG] == '!DeactivateConfig ', 'closed at the end: ' .. LOG[#LOG])
error('OK', 0)
'''


LOG = '''NOTE (08:00:00.001) : Rainmeter 4.5.26.3899 (64-bit)
NOTE (08:00:00.002) : Path: C:\\Program Files\\Rainmeter\\
ERRO (08:00:01.100) X2ui\\Skins\\Weather\\Weather.ini - [MeasureForecast]: Download failed: https://api.open-meteo.com/v1/forecast?latitude=41.12345&longitude=-81.54321
WARN (08:00:02.000) X2ui\\Skins\\News\\News.ini: !DeactivateConfig: "X2ui\\Skins\\Music" is not active
ERRO (08:00:03.000) : Script: NetFormat.lua:123: attempt to index local 'm' (a nil value)
ERRO (08:00:03.500) : Script: OtherSuite.lua:9: not ours
ERRO (08:00:04.000) Other\\Clock\\Clock.ini - [MeasureX]: not ours either
ERRO (08:00:05.000) : Script: NetFormat.lua:123: attempt to index local 'm' (a nil value)
ERRO (08:00:06.000) X2ui\\Skins\\Quick Launch\\Quick Launch.ini - [Meter1]: Unable to open "D:\\Games\\Secret Game.exe" for My Secret Game
ERRO (08:00:07.000) : Script: Unable to open the file: C:\\Users\\secretuser\\My Documents\\Rainmeter\\Skins\\X2ui\\@Resources\\Scripts\\Gone.lua
ERRO (08:00:08.000) X2ui\\Skins\\Calendar\\Calendar.ini - [MeasureCal]: Formula: Dentist Smith (3 pm
more of the same message
ERRO (08:00:09.000) X2ui\\Skins\\News\\News.ini - [MeasureFeed]: \\\\SECRETPC\\share\\a b.txt
WARN (08:00:10.000) X2ui\\Skins\\Network Monitoring\\Network Monitoring.ini - [MeasurePing]: secretuser at 203.0.113.77, 41.123456, me@example.com, Hometown on SECRETPC, key SECRETKEY, WG
NOTE (08:00:11.000) X2ui\\Skins\\Weather\\Weather.ini: Refreshing skin
'''
SHOWN = '''ERRO 08:00:01 Weather.ini [MeasureForecast] Download failed: (address)
WARN 08:00:02 News.ini !DeactivateConfig: "X2ui\\Skins\\Music" is not active
ERRO 08:00:05 Script: NetFormat.lua:123: attempt to index local 'm' (a nil value) (x2)
ERRO 08:00:06 Quick Launch.ini [Meter1] Unable to open "(path)" for ***
ERRO 08:00:07 Script: Unable to open the file: @Resources\\Scripts\\Gone.lua
ERRO 08:00:08 Calendar.ini [MeasureCal] Formula: *** (3 pm
ERRO 08:00:09 News.ini [MeasureFeed] (path)
WARN 08:00:10 Network Monitoring.ini [MeasurePing] *** at (IP), (number), (address), *** on ***, key ***, ***
'''


def logged(body):
    """the log section: its sentence and its lines"""
    m = re.search(r'\n## Rainmeter log\n\n(.*?)\n(?:```\n(.*?)```\n)?\n## Setup\n', body, re.S)
    assert m, body
    return m.group(1), m.group(2) or ''


def log_checks(t):
    """the file while Log to file is on; else the window, which is closed again unless it was open; X2UI's lines only, cleaned"""
    open_now = lambda: os.path.exists(P(t, 'shown.txt'))
    rows = [['Error', '08:00:%02d.123' % i, *r] for i, r in ((9, ['X2ui\\Skins\\Weather\\Weather.ini - [MeasureForecast]', 'no answer']), (8, ['Other\\a.ini', 'x']),
            (7, ['X2ui\\Skins\\Weather\\Weather.ini - [MeasureForecast]', 'no answer']))] + [['Notice', '08:00:01.000', 'X2ui\\Skins\\Weather\\Weather.ini', 'Refreshing skin'],
            ['Warning', '08:00:00.500', '', 'Rainmeter says something']]
    says, lines = logged(issue(t, {}, log=LOG, rows=rows, logging=1)[0])
    assert lines == SHOWN and re.fullmatch(r"X2UI's errors and warnings since Rainmeter started, newest last\. Report made at \d\d:\d\d:\d\d\.", says), (says, lines)
    assert not open_now() and not os.path.exists(P(t, 'bang.txt')), 'the log window is not needed'
    # Log to file is off: the file, if any, is an old one
    says, lines = logged(issue(t, {}, log=LOG, rows=rows)[0])
    assert lines == 'WARN 08:00:00 Rainmeter says something\nERRO 08:00:09 Weather.ini [MeasureForecast] no answer (x2)\n', lines
    assert says.startswith("X2UI's errors and warnings among the last 5 lines of Rainmeter's log, newest last."), says
    assert read(P(t, 'bang.txt')) == '!About Log\n' and not open_now(), 'opened, read and closed again'
    logged(issue(t, {}, rows=rows, shown=True)[0]); assert open_now(), 'a window that was open stays open'
    put(P(t, 'nogrid.txt'), '')
    assert logged(issue(t, {}, rows=rows)[0])[1] == lines and not open_now(), 'read from the texts in each row'
    os.remove(P(t, 'nogrid.txt'))
    # Rainmeter in another language: the level is not known, so its start-up lines go by having no source and naming nothing of ours
    says, lines = logged(issue(t, {}, rows=[['Fehler', '08:00:09.123', 'X2ui\\Skins\\CPU\\CPU.ini', 'kaputt'], ['Hinweis', '08:00:02.000', 'X2ui\\Skins\\CPU\\CPU.ini', 'Refreshing skin'],
                                            ['Hinweis', '08:00:01.000', '', 'Language: German (1031)'], ['Fehler', '08:00:00.000', '', 'Script: NetFormat.lua:7: x']])[0])
    assert lines == 'Fehler 08:00:00 Script: NetFormat.lua:7: x\nFehler 08:00:09 CPU.ini kaputt\n', lines
    # one line, no lines, a file that is not there (deleted by hand)
    assert logged(issue(t, {}, log='ERRO (01:02:03.004) X2ui\\Skins\\CPU\\CPU.ini: one\n', logging=1)[0])[1] == 'ERRO 01:02:03 CPU.ini one\n'
    assert logged(issue(t, {}, log='NOTE (01:02:03.004) : one\n', logging=1)[0]) == ('No errors or warnings from X2UI since Rainmeter started.', '')
    says, lines = logged(issue(t, {}, rows=rows[3:4])[0])
    assert says.startswith("No errors or warnings from X2UI among the last 1 lines of Rainmeter's log. To keep them all") and not lines, says
    os.remove(P(t, 'secretuser/Rainmeter.log'))
    assert logged(issue(t, {}, rows=rows, logging=1)[0])[1].startswith('WARN 08:00:00 Rainmeter'), 'no file: the window'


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
        assert "\n## Rainmeter log\n\nIt could not be read here. Copy the lines that name X2ui from Rainmeter's log window into this section.\n" in body, body
        log_checks(t)
        # every slot filled
        full = {f'CritTemp{i}': 565 + i for i in range(1, 5)}
        full.update({f'CritTemp{i}': 220 + i for i in range(5, 14)}); full.update({f'FanSlot{i}': 580 + i for i in range(1, 19)})
        full.update({f'VoltSlot{i}': 300 + i for i in range(1, 41)}); full.update({f'GPUStat{i}ID': 465 + 3 * i for i in range(1, 21)})
        body, url = issue(t, full)
        assert '- **Voltages:**' in body and 'left out' not in body, body
        assert '- **Voltages:**' in issue(t, full, log=LOG, logging=1)[0], 'an ordinary log fits beside every sensor name'
        # longer and longer names: the link stays short enough; the lists at the end go first, the temperatures stay, and it says so
        for name in ('Sensor name (board) no. %d', 'Longer sensor name (on the board) no. %d', 'A sensor with a very long name, number %d (measured somewhere on the board)'):
            put(P(t, 'long.txt'), ''.join(f'{i}\tboard\t{name % i}\t1\n' for i in range(630)))
            long = issue(t, full, sensors=P(t, 'long.txt'))[0]
        assert '- **Critical Monitoring:**' in long and '- **Voltages:**' not in long and 'more left out to keep the link short)' in long, long
        # a long log beside them: the newest lines stay, at least eight of an ordinary length, and with them temperatures and fans
        for words, least in ((3, 8), (9, 4)):
            many = ''.join(f'ERRO (09:{i:02d}:00.000) X2ui\\Skins\\Weather\\Weather.ini - [Measure{i}]: ' + f'({i}) something failed ["{i}"] ' * words + '\n' for i in range(40))
            long = issue(t, full, log=many, logging=1)[0]
            got = re.findall(r'^ERRO 09:(\d\d)', long, re.M)
            assert least <= len(got) <= 15 and got == [f'{i:02d}' for i in range(40 - len(got), 40)], got
            assert '- **Critical Monitoring:**' in long and '- **Fans:**' in long and 'older left out to keep the link short.' in long, long
    print(f'ok   report: setup, sensor names and log lines in, nothing private, link fits (every slot filled: {len(url)} characters); X2ui Settings closes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
