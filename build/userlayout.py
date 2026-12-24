"""User layout layer (X2UI 4.0.6): X2uiUser.lua, loaded with dofile by X2uiLayout.lua (Master Control), X2uiDeploy.lua and
SettingsView.lua.

X2UI writes down every position it gives a panel itself (Ours<key> in @Resources\\UserLayout.inc: AUTO LAYOUT, Setup's
LAUNCH, docking to the slot, Game Mode). Every few seconds Master Control compares each open panel's position in
Rainmeter.ini with that note: a panel somewhere X2UI did not put it was moved by you, and its position (screen pixels, so
the monitor comes with it) and its size go into Pos<key> / Size<key>. RESIZE marks the panel it resized (Dirty<key>), so a
resize that did not move the panel is recorded too.

A panel with a record is yours while the layer is on (UserLayoutOn=1): refreshes, restarts, docking and LAUNCH leave it
where it is (and LAUNCH keeps its size). AUTO LAYOUT is the only thing that moves it: it switches the layer off and lays
everything out as designed, keeping the records. RESTORE USER LAYOUT (X2ui Settings) puts every recorded panel back at its
position and size, opens the ones that are closed, and switches the layer on. Moving a panel after AUTO LAYOUT switches it
on again.

UserLayout.inc is the user's own file: it is not shipped, so no install or update touches it. The first run after the
update only notes where everything is (nothing counts as moved by you until you move it)."""
from rm import write_text
import extras

USER_LUA = r'''-- X2uiUser.lua (X2UI 4.0.6): the user layout layer (see userlayout.py)
X2User = {}
local PANELS = { --PANELS-- }
X2User.PANELS = PANELS

local FILE, VARFILE, SETTINGSFILE, ROOT
local cache

local function init()
    if FILE then return end
    FILE = SKIN:ReplaceVariables('#@#UserLayout.inc')
    VARFILE = SKIN:ReplaceVariables('#@#Variables.inc')
    SETTINGSFILE = SKIN:ReplaceVariables('#SETTINGSPATH#Rainmeter.ini')
    ROOT = SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\'
    -- !WriteKeyValue never creates a file (Rainmeter logs "File not found" and writes nothing), and no release ships
    -- UserLayout.inc, so it is made here on first use (4.0.6 never made it, so nothing was ever recorded)
    local f = io.open(FILE, 'rb')
    if f then f:close() else f = io.open(FILE, 'wb'); if f then f:write('[Variables]\r\n'); f:close() end end
end

local function readText(p)
    local f = io.open(p, 'rb'); if not f then return nil end
    local s = f:read('*a'); f:close()
    if s:sub(1, 2) == '\255\254' then
        local out = {}
        for i = 3, #s - 1, 2 do local lo, hi = s:byte(i, i + 1); out[#out + 1] = (hi == 0) and string.char(lo) or '?' end
        s = table.concat(out)
    end
    return s:gsub('^\239\187\191', '')
end

local function key(rel) return (rel:gsub('[^%w]', '')) end
X2User.key = key
function X2User.cfg(rel) init(); return ROOT .. rel end

function X2User.read()
    init()
    if cache then return cache end
    cache = {}
    for k, v in ('\n' .. (readText(FILE) or '')):gmatch('\n[ \t]*([%w]+)[ \t]*=[ \t]*([^\r\n]*)') do cache[k] = v end
    return cache
end

local function put(k, v)
    X2User.read()[k] = tostring(v)
    SKIN:Bang('!WriteKeyValue', 'Variables', k, tostring(v), FILE)
end
X2User.put = put

local function xy(s) local x, y = tostring(s or ''):match('^%s*(%-?%d+)%s*,%s*(%-?%d+)'); return tonumber(x), tonumber(y) end
local function near(ax, ay, bx, by) return ax and ay and bx and by and math.abs(ax - bx) <= 4 and math.abs(ay - by) <= 4 end

function X2User.on() return X2User.read().UserLayoutOn == '1' end
function X2User.has(rel) return X2User.read()['Pos' .. key(rel)] ~= nil and X2User.read()['Pos' .. key(rel)] ~= '' end
-- a panel X2UI leaves alone: recorded, and the layer is on
function X2User.placed(rel) return X2User.on() and X2User.has(rel) end

-- X2UI is about to move a panel: write the position down so the watcher does not take it for yours
function X2User.ours(rel, x, y)
    x, y = math.floor((tonumber(x) or 0) + 0.5), math.floor((tonumber(y) or 0) + 0.5)
    local k = 'Ours' .. key(rel)
    if X2User.read()[k] ~= (x .. ',' .. y) then put(k, x .. ',' .. y) end
end

-- the same, for a config name (X2ui\\Skins\\Weather); anything that is not a panel is ignored
function X2User.oursCfg(c, x, y)
    init()
    local rel = tostring(c or ''):sub(#ROOT + 1)
    if c and c:sub(1, #ROOT):lower() == ROOT:lower() and PANELS[rel] then X2User.ours(rel, x, y) end
end

-- Rainmeter.ini: every X2UI panel's Active flag and position (screen pixels)
local function settings()
    if not X2Screen then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiScreen.lua'))) end
    local function screenPos(v, axis)
        local n, pct, r, mon = tostring(v or ''):match('^%s*(%-?[%d%.]+)(%%?)(R?)@?(%d*)')
        n = tonumber(n); if not n then return nil end
        local m = (mon ~= '' and mon ~= '0') and ('@' .. mon) or ''
        local function sv(k) return X2Screen.get(k .. m) or 0 end
        local size = sv(axis == 'X' and 'SCREENAREAWIDTH' or 'SCREENAREAHEIGHT')
        if pct == '%' then n = size * n / 100 end
        if r == 'R' then n = size - n end
        if m ~= '' or pct == '%' or r == 'R' then n = n + sv('SCREENAREA' .. axis) end
        return math.floor(n + 0.5)
    end
    local out, section = {}, nil
    for line in (readText(SETTINGSFILE) or ''):gmatch('[^\r\n]+') do
        local s = line:match('^%[(.+)%]%s*$')
        if s then
            section = nil
            if s:sub(1, #ROOT):lower() == ROOT:lower() and PANELS[s:sub(#ROOT + 1)] then section = s:sub(#ROOT + 1); out[section] = {} end
        elseif section then
            local a = line:match('^%s*Active%s*=%s*(%d+)'); if a then out[section].active = tonumber(a) > 0 end
            local wx = line:match('^%s*WindowX%s*=%s*(.-)%s*$'); if wx then out[section].x = screenPos(wx, 'X') end
            local wy = line:match('^%s*WindowY%s*=%s*(.-)%s*$'); if wy then out[section].y = screenPos(wy, 'Y') end
        end
    end
    return out
end

local function varText() return '\n' .. (readText(VARFILE) or '') end
local function sizeOf(rel, vt)
    local p = PANELS[rel]; if not p then return '' end
    local parts = {}
    for _, k in ipairs(p) do
        local v = vt:match('\n[ \t]*' .. k .. '[ \t]*=[ \t]*([^\r\n]*)')
        if tonumber(v) then parts[#parts + 1] = k .. ':' .. tonumber(v) end
    end
    return table.concat(parts, '|')
end

-- every few seconds in Master Control (not in Game Mode): record what you moved or resized
function X2User.watch()
    init(); cache = nil
    local t, pos = X2User.read(), settings()
    if t.Init ~= '1' then
        -- the first run: note where everything is; nothing counts as yours until you move it
        for rel, p in pairs(pos) do if p.active and p.x and p.y then X2User.ours(rel, p.x, p.y) end end
        put('Init', '1'); put('UserLayoutOn', '0')
        return
    end
    local vt
    for rel, p in pairs(pos) do
        if p.active and p.x and p.y then
            local k = key(rel)
            local ox, oy = xy(t['Ours' .. k]); local ux, uy = xy(t['Pos' .. k])
            local dirty = t['Dirty' .. k] == '1'
            if dirty or (not near(p.x, p.y, ox, oy) and not near(p.x, p.y, ux, uy)) then
                vt = vt or varText()
                put('Pos' .. k, p.x .. ',' .. p.y)
                put('Size' .. k, sizeOf(rel, vt))
                if dirty then put('Dirty' .. k, '') end
                if t.UserLayoutOn ~= '1' then put('UserLayoutOn', '1') end
            end
        end
    end
end

-- RESIZE: the panel it resized is recorded on the next watch, moved or not
function X2User.dirty(rel) init(); if PANELS[rel] then put('Dirty' .. key(rel), '1') end end

-- AUTO LAYOUT: the layer goes off (the records stay for RESTORE USER LAYOUT)
function X2User.suspend() init(); put('UserLayoutOn', '0') end

-- a recorded panel's sizes back into Variables.inc (LAUNCH keeps them; RESTORE puts them back)
function X2User.applySize(rel)
    local s = X2User.read()['Size' .. key(rel)] or ''
    for k, v in s:gmatch('([%w]+):(%-?[%d%.]+)') do SKIN:Bang('!WriteKeyValue', 'Variables', k, v, VARFILE) end
end

-- RESTORE USER LAYOUT: every recorded panel at its size and position, opened if it is closed; the layer goes on
function X2User.restore()
    init(); cache = nil
    local t, pos, n = X2User.read(), settings(), 0
    for rel in pairs(PANELS) do
        local x, y = xy(t['Pos' .. key(rel)])
        if x and y then
            n = n + 1
            X2User.applySize(rel)
            local c = ROOT .. rel
            if not (pos[rel] and pos[rel].active) then SKIN:Bang('!ActivateConfig', c, rel .. '.ini') end
            X2User.ours(rel, x, y)
            SKIN:Bang('!KeepOnScreen', '0', c); SKIN:Bang('!SnapEdges', '0', c); SKIN:Bang('!Move', tostring(x), tostring(y), c)
        end
    end
    if n > 0 then put('UserLayoutOn', '1'); SKIN:Bang('!RefreshGroup', 'X2ui') end
    return n
end

return X2User
'''


def build():
    panels = ', '.join(f"['{rel}'] = {{ " + ', '.join(f"'{k}'" for k in (w, h) if k) + ' }' for rel, (w, h, _, _) in sorted(extras.RESIZABLE.items()))
    write_text('@Resources/Scripts/X2uiUser.lua', USER_LUA.replace('--PANELS--', panels))
