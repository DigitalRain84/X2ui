r"""Slot skins (News, Weather, Clock ...) come to the front when they open and when the pointer moves onto them.
!ZPos 1 then !ZPos 0: going topmost and back to normal leaves the window above every other normal window
(!ZPos 0 alone does nothing to a window that is already normal).

They also carry a send-to-back minus beside the resize icon (slots.head), shown only while the panel overlaps another
X2UI panel. X2uiStack.lua checks that when the skin loads, every few seconds and when the pointer moves onto it, and
Back() raises every X2UI panel this one overlaps above it, each with the same !ZPos 1 / !ZPos 0 that brings a panel to the
front (pushing this window down with !ZPos -1 / 0 is undone by Rainmeter's 'normal skins stay on the desktop' handling on
some setups). For 3 s after that, moving the pointer onto the panel doesn't bring it forward again (Hover()), so it stays
behind while the pointer leaves it.

Every X2UI panel loads On desktop (!ZPos -2), so a program that opens is never covered by a panel: Rainmeter starting,
Setup's LAUNCH, AUTO LAYOUT and refreshes all leave the panels on the desktop. A slot panel opened by hand (Master
Control's buttons, Clock's calendar icon, the alarm link, Critical Monitoring's history icon) still comes to the front:
the opener writes the panel's config to @Resources\X2uiOpen.inc first (open_front), and the panel that finds itself
named there when it loads clears the note and comes forward (Opened). Closing any slot panel clears the note, so a
toggle that closed a panel instead leaves nothing behind. Windows that open over the suite keep their own level: Setup,
resize mode, the alert and alarm popups, X2ui Settings and the settings pages that open over a panel."""
from pages import load, save
from rm import write_text

SLOTS = ['Weather', 'News', 'Process Monitoring', 'Calendar', 'Clock', 'Music', 'History']
FRONT = '[!ZPos "1"][!ZPos "0"]'
HOVER = '[!CommandMeasure MeasureStack "Hover()"]'
OPENED = '[!CommandMeasure MeasureStack "Opened()"]'
OPENFILE = '#@#X2uiOpen.inc'
CLEAR = f'[!WriteKeyValue Variables OpenFront "" "{OPENFILE}"]'
DESKTOP_ZPOS = '[!ZPos "-2"]'
# every other panel: On desktop when it loads
DESKTOP = ['Master Control', 'CPU', 'GPU', 'Critical Monitoring', 'Voltage Monitoring', 'Fan Monitoring', 'Drives',
           'Frames', 'Local AI', 'Network Monitoring', 'System Info', 'Quick Launch']


def drag(name):
    """the panel's drag lock, applied when it loads: Drag<key> in Variables.inc (0 locked, 1 draggable; Module Bay sets it)"""
    from bay import DRAG
    return f'[!Draggable "#Drag{DRAG[name]}#"]'


def open_front(name):
    """a bang for an opener: the slot panel `name` comes to the front when it loads (see Opened)"""
    return f'[!WriteKeyValue Variables OpenFront "#ROOTCONFIG#\\Skins\\{name}" "{OPENFILE}"]'


def build():
    for name in SLOTS:
        rel = f'Skins/{name}/{name}.ini'
        lines = load(rel)
        i = lines.index('[Rainmeter]')
        j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith('['))
        body = lines[i + 1:j]
        assert not any(l.lower().startswith(('onrefreshaction=', 'mouseoveraction=', 'oncloseaction=')) for l in body), name
        assert any(l.strip() == '[MeasureStack]' for l in lines), name   # slots.head(resize=True) adds it
        lines[i + 1:i + 1] = ['; loads On desktop, or in front when opened by hand; comes to the front when the pointer moves onto it (see front.py)',
                              f'OnRefreshAction={drag(name)}{OPENED}', f'OnCloseAction={CLEAR}', f'MouseOverAction={HOVER}']
        save(rel, lines)
    for name in DESKTOP + ['X2ui Settings']:
        rel = f'Skins/{name}/{name}.ini'
        lines = load(rel)
        i = lines.index('[Rainmeter]')
        j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith('[')), len(lines))
        k = next((k for k in range(i + 1, j) if lines[k].lower().startswith('onrefreshaction=')), None)
        first = (DESKTOP_ZPOS if name in DESKTOP else '') + drag(name)
        if k is None:
            lines[i + 1:i + 1] = ['; loads On desktop, locked in place unless Module Bay unlocked it (see front.py)', f'OnRefreshAction={first}']
        else:
            key, val = lines[k].split('=', 1)
            assert DESKTOP_ZPOS not in val and '[!DeactivateConfig]' not in val, name
            lines[k] = f'{key}={first}{val}'
        save(rel, lines)
    write_text('@Resources/Scripts/X2uiStack.lua', stack_lua())
    write_text('@Resources/X2uiOpen.inc', '; X2UI: the slot panel opened by hand, which comes to the front when it loads (front.py)\n[Variables]\nOpenFront=\n')


def stack_lua():
    from extras import RESIZABLE
    sizes = ',\n'.join(f"    ['{cfg}'] = {{ '{w}', '{h}' }}" for cfg, (w, h, _a, _b) in RESIZABLE.items() if w and h)
    slots = ', '.join(f"['{n}'] = true" for n in SLOTS)
    return STACK_LUA.replace('@SIZES@', sizes).replace('@SLOTS@', slots)


STACK_LUA = r'''-- X2uiStack.lua (X2UI 4): the send-to-back minus on the slot panels (Weather, News, Music, Clock, Calendar ...).
-- The minus shows only while this panel overlaps another open X2UI panel. Positions come from Rainmeter.ini, sizes from
-- each panel's width / height variables (times Scale); this panel uses its live position and size.
-- Check() runs when the skin loads, every few seconds and when the pointer moves onto the panel; Back() sends it behind.
local SIZES = {
@SIZES@
}
local SLOT = { @SLOTS@ }   -- the panels that run this script
-- the panels brought forward while this one has been loaded, oldest first (panel names, lower case). Rainmeter can't say
-- which window is above which, so the slot panels tell each other (Fronted) whenever one comes forward, and one that loads
-- on the desktop says so (Sunk). The minus shows only on a panel that came forward after everything it overlaps.
local order = {}
local MIN = 8          -- overlap (screen px) in both directions before it counts: panels side by side don't
local EVERY = 3        -- seconds between checks while nothing happens
local last, shown, backAt = -1, nil, -100
local HOLD = 3       -- seconds after Back() that hovering doesn't bring the panel forward

local function num(v) return tonumber(SKIN:ParseFormula(SKIN:ReplaceVariables(v))) or tonumber(v) end

-- a WindowX / WindowY value from Rainmeter.ini -> screen px ("1000", "1000@5", "50%", "20R"), as X2uiPlace.lua reads it
local function screenPos(v, axis)
    local n, pct, r, mon = tostring(v or ''):match('^%s*(%-?[%d%.]+)(%%?)(R?)@?(%d*)')
    n = tonumber(n); if not n then return nil end
    local m = (mon ~= '' and mon ~= '0') and ('@' .. mon) or ''
    local function sv(k) return num('#' .. k .. m .. '#') or 0 end
    local size = sv(axis == 'X' and 'SCREENAREAWIDTH' or 'SCREENAREAHEIGHT')
    if pct == '%' then n = size * n / 100 end
    if r == 'R' then n = size - n end
    if m ~= '' or pct == '%' or r == 'R' then n = n + sv('SCREENAREA' .. axis) end
    return n
end

-- every open X2UI panel's top-left corner, from Rainmeter.ini (UTF-16: the zero bytes are dropped to read it)
local function positions(root)
    local f = io.open(SKIN:ReplaceVariables('#SETTINGSPATH#') .. 'Rainmeter.ini', 'rb')
    if not f then return {} end
    local text = f:read('*all'); f:close()
    if text:byte(1) == 255 and text:byte(2) == 254 then text = text:sub(3):gsub('%z', '') end
    local out, cur = {}, nil
    for line in text:gmatch('[^\r\n]+') do
        local sec = line:match('^%[(.+)%]%s*$')
        if sec then
            cur = nil
            local name = sec:sub(#root + 1)
            if sec:lower():sub(1, #root) == root:lower() and SIZES[name] then cur = { name = name }; out[#out + 1] = cur end
        elseif cur then
            local k, v = line:match('^%s*([%w]+)%s*=%s*(.-)%s*$')
            if k == 'WindowX' then cur.x = screenPos(v, 'X') elseif k == 'WindowY' then cur.y = screenPos(v, 'Y')
            elseif k == 'Active' then cur.on = (tonumber(v) or 0) > 0 end
        end
    end
    return out
end

local function rootOf() return SKIN:GetVariable('ROOTCONFIG') .. '\\Skins\\' end
local function myName() local root = rootOf(); return SKIN:GetVariable('CURRENTCONFIG'):sub(#root + 1) end
local function drop(n) n = n:lower(); for i = #order, 1, -1 do if order[i] == n then table.remove(order, i) end end end
local function bump(n) drop(n); order[#order + 1] = n:lower() end
local function rank(n) n = n:lower(); for i = #order, 1, -1 do if order[i] == n then return i end end return 0 end
-- tell every other open slot panel that `name` came forward (Fronted) or went back to the desktop (Sunk)
local function tell(fn, name)
    local root, me = rootOf(), myName()
    for _, p in ipairs(positions(root)) do
        if p.on and SLOT[p.name] and p.name ~= me then SKIN:Bang('!CommandMeasure', 'MeasureStack', fn .. "('" .. name .. "')", root .. p.name) end
    end
end

-- the names of the open X2UI panels this one overlaps
local function overlapping()
    local root = rootOf()
    local me = myName()
    local x, y = num('#CURRENTCONFIGX#'), num('#CURRENTCONFIGY#')
    local w, h = num('#CURRENTCONFIGWIDTH#'), num('#CURRENTCONFIGHEIGHT#')
    local list = {}
    if not (x and y and w and h) then return list end
    local sc = num('#Scale#') or 1
    for _, p in ipairs(positions(root)) do
        if p.on and p.x and p.y and p.name ~= me then
            local kw, kh = SIZES[p.name][1], SIZES[p.name][2]
            local pw, ph = (num('#' .. kw .. '#') or 0) * sc, (num('#' .. kh .. '#') or 0) * sc
            local ox = math.min(x + w, p.x + pw) - math.max(x, p.x)
            local oy = math.min(y + h, p.y + ph) - math.max(y, p.y)
            if ox > MIN and oy > MIN then list[#list + 1] = p.name end
        end
    end
    return list
end

function Check()
    last = os.time()
    -- on top: brought forward, and after every panel it overlaps (a panel never brought forward is on the desktop, below)
    local mine, on = rank(myName()), false
    if mine > 0 then for _, n in ipairs(overlapping()) do if rank(n) < mine then on = true; break end end end
    if on ~= shown then
        shown = on
        SKIN:Bang('!SetVariable', 'StackHide', on and '0' or '1')
        SKIN:Bang('!SetVariable', 'CIconBack', SKIN:GetVariable('ControlColor'))
        SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
    end
end

function Back()
    backAt = os.time()
    local root = rootOf()
    for _, n in ipairs(overlapping()) do
        SKIN:Bang('!ZPos', '1', root .. n); SKIN:Bang('!ZPos', '0', root .. n)
        bump(n); tell('Fronted', n)
    end
    Check()
end

-- another panel came forward, or went back to the desktop
function Fronted(n) bump(n); Check() end
function Sunk(n) drop(n); Check() end

local function forward()
    SKIN:Bang('!ZPos', '1'); SKIN:Bang('!ZPos', '0')
    local me = myName()
    bump(me); tell('Fronted', me)
end

-- the skin loaded: in front if an opener named it in X2uiOpen.inc (the note is cleared), else On desktop
function Opened()
    local path = SKIN:ReplaceVariables('#@#X2uiOpen.inc')
    local f = io.open(path, 'r')
    local text = f and f:read('*a') or ''
    if f then f:close() end
    local want = (text:match('OpenFront=([^\r\n]*)') or ''):lower():gsub('%s+$', '')
    if want ~= '' and want == SKIN:GetVariable('CURRENTCONFIG'):lower() then
        SKIN:Bang('!WriteKeyValue', 'Variables', 'OpenFront', '', path)
        forward()
    else
        SKIN:Bang('!ZPos', '-2')
        drop(myName()); tell('Sunk', myName())
    end
    Check()
end

-- the pointer moved onto the panel: to the front, unless the minus sent it back a moment ago
function Hover()
    if os.time() - backAt >= HOLD then forward() end
    Check()
end

function Update()
    if os.time() - last >= EVERY then Check() end
    return shown and 1 or 0
end
'''
