"""Sensor detection (X2uiSensors.lua) against real HWiNFO sensor lists (fixtures/sensors, from X2ui-SensorList.ps1).
Checks that detection runs on every list, finds a CPU temperature for Critical Monitoring, and never puts a GPU
temperature there (X2UI 4.0.6)."""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lua import run, lstr, OUT

SCRIPTS = os.path.join(OUT, '@Resources', 'Scripts').replace('\\', '/') + '/'

CODE = r'''unpack = table.unpack; loadstring = load
local rio = io.open; io.open = function(p, m) return rio((tostring(p):gsub('\\', '/')), m) end
dofile(%s .. 'X2uiSensors.lua')
local w, list = X2Sensors.detect(%s, %s, nil)
local by = {}; for _, e in ipairs(list) do by[e.idx] = e end
local o = {}
for _, x in ipairs(w) do
  local k = x[1]:match('^CritTemp(%%d+)$'); local n = tonumber(x[2])
  if k and n and by[n] then o[#o + 1] = by[n].sensor .. '\t' .. by[n].label end
end
error('PICKS\n' .. table.concat(o, '\n'), 0)
'''


def main():
    fails = 0
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sensors', '*.txt'))):
        name = os.path.basename(f)
        res = run(CODE % (lstr(SCRIPTS), lstr(open(f, encoding='utf-8').read()), lstr(SCRIPTS)))
        if not res or not res.startswith('PICKS'):
            print(f'FAIL {name}: {res}'); fails += 1; continue
        picks = [l.split('\t') for l in res.split('\n')[1:] if l]
        gpu = [p for p in picks if 'GPU' in p[0].upper() or 'GPU' in p[1].upper()]
        cpu = [p for p in picks if 'CPU' in p[0].upper() or 'TCTL' in p[1].upper() or 'PACKAGE' in p[1].upper()]
        if gpu:
            print(f'FAIL {name}: GPU temperature in Critical Monitoring: {gpu}'); fails += 1
        elif not cpu:
            print(f'FAIL {name}: no CPU temperature picked: {picks}'); fails += 1
        else:
            print(f'ok   {name}: {len(picks)} critical sensors, none from the GPU')
    return fails


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
