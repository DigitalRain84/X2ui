"""Network: what LATENCY and the PING cell show for an answered, a lost, a sub-millisecond and a still pending ping, that TIMEOUT
is drawn with the size, weight and place of the MS unit (the .ini's inline patterns, applied the way Rainmeter does), and what
the panel shows without a connection and once it is back."""
import os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lua import run, script, OUT

STUB = r'''
local PING, V, NAMES, LINK = { %s }, { NetUnitIdx = '0', NetGraphDiv = '1' }, { %s }, ''
local now, name, runs = nil, '', 0
local function measure(m)
  return { GetValue = function() return m == 'MeasurePing' and now or 0 end,
           GetStringValue = function() return m == 'MeasureAdapter' and name or m == 'MeasureLink' and LINK or '' end }
end
local wide = 0                                  -- meters have no size until the skin has updated once
local function meter(m) return { GetX = function() return m == 'MeterTitle' and 10 or 500 end, GetW = function() return wide end } end
SKIN = {
  GetVariable = function(_, k, d) return V[k] or d end, GetMeasure = function(_, n) return measure(n) end, GetMeter = function(_, n) return meter(n) end,
  ReplaceVariables = function(_, s) return s end, ParseFormula = function() return 400 end,
  Bang = function(_, b, k, v)
    if b == '!SetVariable' then V[k] = tostring(v) elseif b == '!CommandMeasure' and k == 'MeasureLink' and v == 'Run' then runs = runs + 1 end end,
}
dofile('%s'); Initialize()
local o = {}
for i, ms in ipairs(PING) do
  now = ms; Update()
  o[i] = table.concat({ V.NetLatTxt or 'unset', V.NetPingTxt or 'unset', V.NetJitTxt or 'unset', V.NetLossTxt or 'unset' }, '|')
end
if #NAMES > 0 then
  o = {}
  for i, n in ipairs(NAMES) do
    if n:match('^LINK ') then LINK = n:sub(6); Link() else name = n; Update(); wide = 100 end
    o[i] = (V.NetHeadTxt or 'unset') .. '|' .. runs
  end
end
error(table.concat(o, '\n'), 0)
'''


def shown(t, *pings):
    res = run(STUB % (', '.join(map(str, pings)), '', script('NetFormat.lua', t)))
    assert res and '|' in res, res
    return [l.split('|') for l in res.split('\n')]


def header(t, *names):
    """the header's text and how often the link speed was asked for, after each adapter name ('LINK 1 Gbps': the answer came)"""
    res = run(STUB % ('', ', '.join(f"'{n}'" for n in names), script('NetFormat.lua', t)))
    assert res and '|' in res, res
    return res.split('\n')


def substituted(sec, value):
    """Substitute with RegExpSubstitute=1: each pattern in order; only an empty text may match an empty pattern"""
    assert sec['RegExpSubstitute'] == '1', sec
    for a, b in re.findall(r'"([^"]*)":"([^"]*)"', sec['Substitute']):
        value = re.sub(a, b, value) if value else b if re.search(a, value) else value
    return value


def section(name):
    ini = open(os.path.join(OUT, 'Skins', 'Network Monitoring', 'Network Monitoring.ini'), 'rb').read().decode('utf-16').replace('\r', '')
    return dict(l.split('=', 1) for l in ini.split(f'\n[{name}]\n')[1].split('\n[')[0].split('\n') if '=' in l)


def styled(sec, text):
    """each character's inline size, colour and weight: InlineSettings apply in order, so a later one wins"""
    chars = [{} for _ in text]
    for k in range(2, 12):
        if f'InlineSetting{k}' not in sec:
            break
        kind, value = (x.strip() for x in sec[f'InlineSetting{k}'].split('|', 1))
        for m in re.finditer(sec.get(f'InlinePattern{k}', '.*'), text):
            for i in range(*m.span()):
                chars[i][kind] = value
    return chars


with tempfile.TemporaryDirectory() as t:
    t = t.replace('\\', '/')
    # the plugin's 0 before its first answer is not a reading; an answer, a lost ping and another answer
    r = shown(t, 0, 11.6, -1, 14)
    assert r[0] == ['unset'] * 4, r[0]
    assert r[1][:2] == ['12  MS', '12 MS'] and r[1][3] == '0 %', r[1]
    assert r[2][0].strip() == 'TIMEOUT' and r[2][1] == 'TIMEOUT' and r[2][3] == '50 %', r[2]
    assert r[3][:2] == ['14  MS', '14 MS'] and r[3][3] == '33 %' and r[3][2] == '2.4 MS', r[3]
    # a first ping that is given up counts as lost; a host that answers in under 1 ms reads 0 MS from the third update
    assert shown(t, 0, -1)[1][1] == 'TIMEOUT'
    r = shown(t, 0, 0, 0, 0)
    assert r[1] == ['unset'] * 4 and r[2] == ['0  MS', '0 MS', '-- MS', '0 %'] and r[3][2] == '0.0 MS', r

    sec, lost = section('MeterValLAT'), shown(t, 0, -1)[1][0]
    unit, word = styled(sec, '12  MS')[-1], styled(sec, lost)
    assert sec['Text'] == '#NetLatTxt#' and sec['StringAlign'] == 'Right' and unit['Color'] == '#UnitColor#', (sec, unit)
    assert {(c.get('Size'), c.get('Weight'), c.get('Color')) for c in word[-7:]} == {(unit['Size'], unit['Weight'], '#ThemePrimary2#')}, word
    # DirectWrite takes a line's height and baseline from its largest character: one blank has to stay at the number's size
    assert lost[0] == ' ' and 'Size' not in word[0] and 'Size' not in styled(sec, '12  MS')[0], (lost, word[0])

    cell = [n for n in (f'MeterIVal{i}' for i in range(9)) if section(n)['Text'] == '#NetPingTxt#']
    assert len(cell) == 1 and styled(section(cell[0]), 'TIMEOUT')[0].get('Color') == '#ThemePrimary2#' and not styled(section(cell[0]), '12 MS')[0], cell

    # no connection: SysInfo gives no text, which Rainmeter shows as the number 0 (the LAN IP as nothing)
    for m in ('MeasureType', 'MeasureMask', 'MeasureIP', 'MeasureDNS', 'MeasureGateway'):
        sec = section(m)
        assert substituted(sec, '0') == substituted(sec, '') == '--', m
        for real in ('255.255.255.0', '10.0.0.1', '0.0.0.0', 'Ethernet', 'fe80::1'):
            assert substituted(sec, real) == real, (m, real)
    sec = section('MeasureAdapter')
    assert substituted(sec, '0') == '' and substituted(sec, 'Realtek Gaming 2.5GbE Family Controller') == 'Realtek Gaming 2.5GbE'
    # Rainmeter gives this one as a number only (1 or -1), so its actions have to hang on IfCondition: IfMatch never sees a text
    net = section('MeasureNet')
    assert net['IfCondition'] == 'MeasureNet < 0' and 'IfMatch' not in net, net
    assert '[!CommandMeasure MeasureWAN "Reset"]' in net['IfTrueAction'] and '[!SetVariable NetDownCol "#ThemePrimary2#"]' in net['IfTrueAction'], net
    assert '[!CommandMeasure MeasureWAN "Update"]' in net['IfFalseAction'] and '[!SetVariable NetDownCol "#GraphDown#"]' in net['IfFalseAction'], net
    # the link speed: asked for again only when the adapter changes or comes back, and gone with it
    assert header(t, 'A', 'A', 'LINK 1 Gbps', 'A', '', '', 'A', 'LINK 1 Gbps', 'B', 'LINK 866.7 Mbps', 'B') == [
        'unset|0', 'A|0', 'A  ·  1.0 GBIT/S|0', 'A  ·  1.0 GBIT/S|0', '|0', '|0', 'A|1', 'A  ·  1.0 GBIT/S|1', 'B|2', 'B  ·  867 MBIT/S|2', 'B  ·  867 MBIT/S|2']
    assert header(t, '', '', 'A', 'LINK 1 Gbps') == ['unset|0', '|0', 'A|1', 'A  ·  1.0 GBIT/S|1']       # loaded offline
print('ok   network: pending, answered, lost and under-1-ms pings; TIMEOUT drawn like the MS unit; offline and back')
