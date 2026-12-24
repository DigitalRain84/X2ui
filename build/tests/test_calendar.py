"""Calendar (CalendarView.lua) under a small mock of Rainmeter: weeks start on the day set in CalWeekStart, biweekly
entries fall every 14 days from their first date (and not before it), and a day shows two entries before +N.
The same biweekly entry is then followed for a year in several time zones, on the grid and as a reminder (MCWatch.lua)."""
import datetime, os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lua import run, lstr, script as utf8_copy, OUT

LUA = r'''
local V = { CalWeekStart = '7', CalHolidays = '0' }
local GROUPS = {}
SKIN = {
  ReplaceVariables = function(_, s) return (s:gsub('#@#', %s):gsub('\\', '/')) end,
  GetVariable = function(_, k, d) return V[k] or d end,
  Bang = function(_, b, k, v)
    if b == '!SetVariable' then V[k] = tostring(v) elseif b == '!ShowMeterGroup' then GROUPS[k] = true elseif b == '!HideMeterGroup' then GROUPS[k] = false end
  end,
}
os.date = (function(real) return function(f, t) if f == '*t' and t == nil then return real('*t', os.time({ year = 2026, month = 12, day = 23, hour = 12 })) end return real(f, t) end end)(os.date)
dofile(%s)
Initialize()
local fails = {}
local function check(ok, what) if not ok then fails[#fails + 1] = what end end
check(V.Dow0 == 'SAT' and V.Dow6 == 'FRI', 'week starts Saturday: headers ' .. tostring(V.Dow0) .. '..' .. tostring(V.Dow6))
-- December 2026: the 1st is a Tuesday; with Saturday first it is the 4th cell (index 3)
check(V.CD3 == '1' and V.CD2 ~= '1', 'Dec 1 in cell 3, got CD3=' .. tostring(V.CD3))
-- biweekly from Sat Dec 12: on Dec 12 and 26, not Dec 19 or Dec 5
local function cellOf(d) for c = 0, 41 do if V['CD' .. c] == tostring(d) and c >= 3 and c < 3 + 31 then return c end end end
local function has(d, text) local c = cellOf(d); return (V['CEA' .. c] or ''):find(text, 1, true) or (V['CE' .. c] or ''):find(text, 1, true) end
check(has(12, 'PAYDAY') and has(26, 'PAYDAY'), 'biweekly on Dec 12 and 26')
check(not has(19, 'PAYDAY') and not has(5, 'PAYDAY'), 'biweekly not on Dec 19 or Dec 5')
-- Dec 26 has three entries: Payday, Gym, Movie -> first, second with +1
local c26 = cellOf(26)
check(V['CEA' .. c26] ~= '' and GROUPS['TagA' .. c26] and GROUPS['Tag' .. c26] and (V['CE' .. c26] or ''):find('+1', 1, true), 'two entries and +1 on Dec 26: ' .. tostring(V['CEA' .. c26]) .. ' / ' .. tostring(V['CE' .. c26]))
-- clicking the third weekday name (Monday when weeks start Saturday) starts weeks on Monday
WeekStart(2)
check(V.Dow0 == 'MON' and V.CalWeekStart == '2', 'WeekStart(2) -> Monday, got ' .. tostring(V.Dow0))
error(#fails == 0 and 'OK' or table.concat(fails, '; '), 0)
'''


# a year of the grid (one line a month: the days that show the entry), then a year of mornings in Master Control
YEAR = r'''
local ROOT, NOW = %s, 0
local V, GROUPS, POPS = { CalWeekStart = '2', CalHolidays = '0', ReminderLead = '60' }, {}, {}
SKIN = {
  ReplaceVariables = function(_, s) return (s:gsub('#@#', ROOT):gsub('\\', '/')) end,
  GetVariable = function(_, k, d) return V[k] or d end, GetX = function() return 0 end, GetY = function() return 0 end,
  Bang = function(_, b, k, v, w)
    if b == '!SetVariable' then V[k] = tostring(v) elseif b == '!ShowMeterGroup' then GROUPS[k] = true elseif b == '!HideMeterGroup' then GROUPS[k] = false
    elseif b == '!WriteKeyValue' and v == 'PopBig' then POPS[#POPS + 1] = w end
  end,
}
local rtime, rdate = os.time, os.date
os.time = function(t) if t then return rtime(t) end return NOW end
os.date = function(f, t) return rdate(f, t or NOW) end
local out = {}
NOW = rtime({ year = 2026, month = 12, day = 23, hour = 12 })
dofile(ROOT .. 'CalendarView.lua'); Initialize()
for _ = 1, 13 do
  local o = {}
  for c = 0, 41 do if GROUPS['TagA' .. c] and V['CEA' .. c]:find('PAYDAY', 1, true) then o[#o + 1] = V['CD' .. c] end end
  out[#out + 1] = table.concat(o, ','); Next()
end
dofile(ROOT .. 'MCWatch.lua'); Initialize()
local r = {}
for d = 0, 380 do
  for _, at in ipairs({ { 8, 0 }, { 23, 30 } }) do      -- 09:00 and 00:30 entries, an hour ahead
    NOW = rtime({ year = 2026, month = 12, day = 15 + d, hour = at[1], min = at[2], sec = 5 })
    local n = #POPS; Update()
    for i = n + 1, #POPS do r[#r + 1] = rdate('%%Y-%%m-%%d ', NOW) .. POPS[i] end
  end
end
error(table.concat(out, ';') .. '\n' .. table.concat(r, ';'), 0)
'''


# the form: a biweekly entry added on Dec 24 and changed from its Jan 7 page keeps counting from Dec 24
FORM = r'''
local ROOT = %s
local V = { CalWeekStart = '7', CalHolidays = '0' }
SKIN = { ReplaceVariables = function(_, s) return (s:gsub('#@#', ROOT):gsub('\\', '/')) end, GetVariable = function(_, k, d) return V[k] or d end,
  Bang = function(_, b, k, v) if b == '!SetVariable' then V[k] = tostring(v) end end }
local rdate, now = os.date, os.time({ year = 2026, month = 12, day = 23, hour = 12 })
os.date = function(f, t) return rdate(f, t or now) end
dofile(ROOT .. 'CalendarView.lua'); Initialize()
local function cell(d, from) for c = from, 41 do if V['CD' .. c] == tostring(d) then return c end end end
local function file() local f = io.open(ROOT .. 'Calendar/Events.txt'); local s = f:read('*a'); f:close(); return (s:gsub('%%s+$', '')) end
OpenDay(cell(24, 3)); SetTitle('Pay | day'); SetTime('9am'); SetRepeat('biweekly'); Save()
assert(file() == 'biweekly 2026-12-24 09:00|Pay / day', file())
Back(); Next(); OpenDay(cell(7, 3)); RowClick(0); SetTime('10:30 PM'); Save()
assert(file() == 'biweekly 2026-12-24 22:30|Pay / day', file())
RowClick(0); SetRepeat('weekly'); Save(); assert(file() == 'weekly Thu 22:30|Pay / day', file())
RowClick(0); SetRepeat('biweekly'); Save(); assert(file() == 'biweekly 2027-01-07 22:30|Pay / day', file())
TagClick(0); TagClick(0); assert(file() == '', file())
error('OK', 0)
'''


def year(tz, d):
    first, days = datetime.date(2026, 12, 24), []
    while first <= datetime.date(2027, 12, 31):
        days.append(first); first += datetime.timedelta(14)
    grid = ';'.join(','.join(str(x.day) for x in days if (x.year, x.month) == ym) for ym in [(2026, 12)] + [(2027, m) for m in range(1, 13)])
    last = datetime.date(2026, 12, 15) + datetime.timedelta(380)
    pops = sorted([(x, 'Payday') for x in days] + [(x + datetime.timedelta(k), 'Night') for x in days for k in (0,)])
    os.environ['TZ'] = tz; time.tzset()
    res = run(YEAR % lstr(d + '/')).split('\n')
    assert res[0] == grid, f'{tz}: the grid shows {res[0]}, expected {grid}'
    want = ';'.join(f'{x} {t}' for x, t in sorted(pops, key=lambda p: (p[0], p[1] == 'Night')) if x <= last)
    assert res[1] == want, f'{tz}: reminders {res[1][:300]}, expected {want[:300]}'


def main():
    with tempfile.TemporaryDirectory() as d:
        d = d.replace('\\', '/')
        os.makedirs(d + '/Calendar/ics')
        # Payday reminds at 08:00 the same day, Night (00:30 on the 25th, 8th ...) at 23:30 the evening before
        open(d + '/Calendar/Events.txt', 'w').write('biweekly 2026-12-24 09:00|Payday\nbiweekly 2026-12-25 00:30|Night\n')
        utf8_copy('CalendarView.lua', d); utf8_copy('MCWatch.lua', d)
        for tz in ('America/Chicago', 'Europe/London', 'Pacific/Auckland', 'Asia/Kolkata', 'UTC'):
            year(tz, d)
        open(d + '/Calendar/Events.txt', 'w').close()
        res = run(FORM % lstr(d + '/'))
        assert res == 'OK', res
    with tempfile.TemporaryDirectory() as d:
        root = d.replace('\\', '/') + '/'
        os.makedirs(root + 'Calendar/ics')
        open(root + 'Calendar/Events.txt', 'w').write('biweekly 2026-12-12 09:00|Payday\n2026-12-26|Gym\n2026-12-26 19:00|Movie\n')
        b = open(os.path.join(OUT, '@Resources', 'Scripts', 'CalendarView.lua'), 'rb').read()
        script = root + 'CalendarView.lua'
        open(script, 'w', encoding='utf-8').write(b.decode('utf-16') if b[:2] == b'\xff\xfe' else b.decode('utf-8-sig'))
        res = run(LUA % (lstr(root), lstr(script)))
    if res != 'OK':
        print('FAIL calendar:', res); return 1
    print('ok   calendar: week start, two entries a day, the event form, biweekly for a year in five time zones (grid and reminders)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
