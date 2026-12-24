"""Sensor History (HistoryView.lua) under a small mock of Rainmeter. The graph fills a stretched panel and every point stays
inside it, also for a sensor that really reads below zero; one-minute sensor dropouts (0 or -10 on a delta sensor, or a row of
zeros) are left out, while a real one-minute load spike is kept."""
import os, re, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lua import run, lstr, OUT

LUA = r'''
local VARS = { Dot = '.', Deg = 'd', Scale = '1', ZScale = '1' }
SKIN = {
  ReplaceVariables = function(_, s) return ((s:gsub('#([%%w@]+)#', function(k) return k == '@' and %s or (VARS[k] or '') end)):gsub('\\', '/')) end,
  GetVariable = function(_, k, d) return VARS[k] or d end,
  ParseFormula = function(_, s) return tonumber(s) end,
  Bang = function(_, b, k, v) if b == '!SetVariable' then VARS[k] = v end end,
}
VARS.SpareW, VARS.SpareH = '300', '-120'      -- a panel wider and lower than designed: the graph is 849 x 238
dofile(%s)
Initialize()
local fails = {}
local function check(ok, what) if not ok then fails[#fails + 1] = what end end
local function graph(name)
  local maxx, n = 0, 0
  for x, y in VARS.Path:gmatch('(%%-?[%%d%%.]+),(%%-?[%%d%%.]+)') do
    x, y, n = tonumber(x), tonumber(y), n + 1; maxx = math.max(maxx, x)
    check(y >= 0 and y <= 238 and x >= -0.1 and x <= 849.1, name .. ' outside the graph: ' .. x .. ',' .. y)
  end
  check(maxx > 700, name .. ' does not fill the width: ' .. maxx)
  return n, tonumber(VARS.Stats:match('MIN (%%-?[%%d%%.]+)')), tonumber(VARS.Stats:match('MAX (%%-?[%%d%%.]+)'))
end
local n, lo, hi = graph('DELTA')
check(lo and lo > 4, 'DELTA dropouts still counted: MIN ' .. tostring(lo))
check(n == 45, 'DELTA points: ' .. n)
Sensor(1); n, lo, hi = graph('CPU')
check(hi == 86, 'the CPU spike is gone: MAX ' .. tostring(hi)); check(lo and lo > 40, 'CPU zeros still counted: MIN ' .. tostring(lo))
Sensor(1); n, lo, hi = graph('COLD')
check(lo == -10, 'a real reading below zero is gone: MIN ' .. tostring(lo))
check(tonumber(VARS.Axis2:match('%%-?%%d+')) <= -10, 'COLD floor ' .. VARS.Axis2 .. ' above the lowest reading')
error(#fails == 0 and 'OK' or table.concat(fails, '; '), 0)
'''


def main():
    with tempfile.TemporaryDirectory() as d:
        root = d.replace('\\', '/') + '/'
        os.makedirs(root + 'History')
        now = time.time()
        files = {}      # one file a day, as the log writes them (the test may run just after midnight)
        for k in range(50, 0, -1):    # one row a minute for the last 50 minutes
            delta = -10.0 if k in (30, 12) else 0.0 if k == 21 else 4.5 + (k % 3) * 0.3       # three one-minute dropouts
            cpu = 86.0 if k == 25 else 45.0 + k % 4                                            # one real one-minute spike
            cold = -10.0 if k < 20 else 3.0                                                    # really cold for 19 minutes
            row = (0.0, 0.0, 0.0) if k in (40, 41) else (delta, cpu, cold)                    # HWiNFO not answering
            at = time.localtime(now - k * 60)
            files.setdefault(time.strftime('%Y-%m-%d', at), ['time,DELTA,CPU,COLD']).append(
                time.strftime('%H:%M', at) + ',' + ','.join(f'{v:.1f}' for v in row))
        for day, rows in files.items():
            open(root + 'History/' + day + '.csv', 'w').write('\n'.join(rows) + '\n')
        # the shipped script is UTF-16 (Rainmeter reads either); plain Lua needs UTF-8
        b = open(os.environ.get('X2UI_HISTORY_LUA') or os.path.join(OUT, '@Resources', 'Scripts', 'HistoryView.lua'), 'rb').read()
        script = root + 'HistoryView.lua'
        open(script, 'w', encoding='utf-8').write(b.decode('utf-16') if b[:2] == b'\xff\xfe' else b.decode('utf-8-sig'))
        res = run(LUA % (lstr(root), lstr(script)))
    if res != 'OK':
        print('FAIL history:', res); return 1
    print('ok   history: fills the panel, dropouts left out, real spikes and cold readings kept')
    return 0


if __name__ == '__main__':
    sys.exit(main())
