"""Layout: the deployer (setup's LAUNCH), game mode (rows), docking of the slot skins and auto game mode."""
from rm import write_text
import caps

LAYOUT_LUA = r'''-- X2uiLayout.lua (X2UI 4), runs in Master Control.
--   Layout()     on load: re-applies game mode if it is on, otherwise docks the slot skins
--   Toggle()     game mode on / off (the triangle's top bar)
--   AutoCheck()  auto game mode: called with the game watcher's answer
--   PlaceSlot(rel) moves a slot skin (News, Weather, Clock ...) to the slot
-- Game mode keeps Master Control in the middle of its monitor with a row of skins either side:
--   Row (when it fits):  Clock  Calendar  [Master Control]  News  Weather
--   Stacked / standard:          News    [Master Control]  Weather
-- and Quick Launch centred below when there is room. Everything else is switched off and restored afterwards.
local SELF, ROOT, VARFILE, RESTOREFILE, SETTINGSFILE
local autoOn = false

local function bang(...) local a = { ... }; for i = 1, #a do a[i] = tostring(a[i]) end; SKIN:Bang(unpack(a)) end
-- Game Mode swaps sizes and moves skins in the same breath, so a skin can be moved while it is still its old (bigger)
-- size; Keep On Screen would then shove it sideways off its spot. Off first, then move (c nil = this skin)
local function U() if not X2User then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiUser.lua'))) end return X2User end
local function place(x, y, c)
    U().oursCfg(c or SKIN:ReplaceVariables('#CURRENTCONFIG#'), x, y)   -- X2UI's own move, not yours (user layout layer)
    if c then bang('!KeepOnScreen', 0, c); bang('!SnapEdges', 0, c); bang('!Move', x, y, c) else bang('!KeepOnScreen', 0); bang('!SnapEdges', 0); bang('!Move', x, y) end
end
local function num(s, fb)
    local r = SKIN:ReplaceVariables(s)
    local v = tonumber(r)
    if v == nil and r:match('^%s*%(') then v = tonumber(SKIN:ParseFormula(r)) end
    if v == nil then return fb end
    return v
end
local function S() return num('#Scale#', 1) end
-- monitor geometry in the units skins are placed in (Rainmeter 4.5 and 5.0, X2uiScreen.lua)
local function SCR() if not X2Screen then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiScreen.lua'))) end return X2Screen end
local function scr(k) return SCR().get(k) end
local function setVar(n, v) bang('!SetVariable', n, v); bang('!WriteKeyValue', 'Variables', n, v, VARFILE) end

-- X2UI 4.0 betas kept colour edits in one Themes\User1.inc for every theme. Each theme now has its own Custom<n>.inc:
-- move the old edits (once) to the theme they were made on, then empty User1.inc.
local function readU16(p)
    local f = io.open(p, 'rb'); if not f then return nil end
    local s = f:read('*a'); f:close()
    if s:sub(1, 2) == '\255\254' then s = s:sub(3):gsub('(.)%z', '%1') end
    return s
end
local function writeU16(p, text)
    local f = io.open(p, 'wb'); if not f then return end
    f:write('\255\254' .. text:gsub('\r?\n', '\r\n'):gsub('.', function(c) return c .. '\0' end)); f:close()
end
function migrateUserTheme()
    local themes = SKIN:ReplaceVariables('#@#Themes\\')
    local old = readU16(themes .. 'User1.inc'); if not old then return end
    local keys = {}
    for k, v in old:gmatch('\n[ \t]*([%w]+)[ \t]*=[ \t]*([^\r\n]*)') do if v ~= '' then keys[#keys + 1] = k .. '=' .. v end end
    if #keys == 0 then return end
    local n = tonumber(SKIN:GetVariable('Theme', '2')) or 2
    local cur = readU16(themes .. 'Custom' .. n .. '.inc') or ''
    if not cur:match('\n%s*[%w]+%s*=%s*[^\r\n%s]') then
        writeU16(themes .. 'Custom' .. n .. '.inc', '; Your colour edits for this theme (moved from the old User1.inc).\n[Variables]\n' .. table.concat(keys, '\n') .. '\n')
    end
    writeU16(themes .. 'User1.inc', '; Old user theme layer, no longer loaded. Its edits were moved to Custom<Theme>.inc.\n[Variables]\n')
    -- refresh only if the move really happened (never loop on a file that could not be written)
    local after = readU16(themes .. 'User1.inc') or ''
    if after:match('\n%s*[%w]+%s*=%s*[^\r\n%s]') then
        bang('!Log', 'X2UI: could not move the old theme edits out of User1.inc', 'Warning'); return
    end
    bang('!RefreshGroup', 'X2ui')
end

function Initialize()
    SELF = SKIN:ReplaceVariables('#CURRENTCONFIG#')
    ROOT = SELF:gsub('Master Control$', '')
    VARFILE = SKIN:ReplaceVariables('#@#Variables.inc')
    RESTOREFILE = SKIN:ReplaceVariables('#@#GameModeRestore.txt')
    SETTINGSFILE = SKIN:ReplaceVariables('#SETTINGSPATH#Rainmeter.ini')
    migrateUserTheme()
end

local function readSettings()
    local f = io.open(SETTINGSFILE, 'rb'); if not f then return '' end
    local raw = f:read('*a'); f:close()
    if raw:sub(1, 2) == '\255\254' then
        local out = {}
        for i = 3, #raw - 1, 2 do local lo, hi = raw:byte(i, i + 1); out[#out + 1] = (hi == 0) and string.char(lo) or '?' end
        raw = table.concat(out)
    end
    return raw
end

-- a WindowX / WindowY value from Rainmeter.ini -> screen pixels: "1000", "1000@5" (monitor 5), "50%", "20R" (from the right/bottom)
local function screenPos(v, axis)
    local num, pct, r, mon = tostring(v or ''):match('^%s*(%-?[%d%.]+)(%%?)(R?)@?(%d*)')
    num = tonumber(num); if not num then return nil end
    local m = (mon ~= '' and mon ~= '0') and ('@' .. mon) or ''
    local function sv(k) return scr(k .. m) or 0 end
    local size = sv(axis == 'X' and 'SCREENAREAWIDTH' or 'SCREENAREAHEIGHT')
    if pct == '%' then num = size * num / 100 end
    if r == 'R' then num = size - num end
    if m ~= '' or pct == '%' or r == 'R' then num = num + sv('SCREENAREA' .. axis) end
    return math.floor(num + 0.5)
end

local function activeConfigs()
    local list, pos, section = {}, {}, nil
    for line in readSettings():gmatch('[^\r\n]+') do
        local s = line:match('^%[(.+)%]%s*$')
        if s then section = s; pos[s:lower()] = pos[s:lower()] or {}
        elseif section and section ~= 'Rainmeter' then
            local n = line:match('^%s*Active%s*=%s*(%d+)')
            if n and tonumber(n) > 0 then list[#list + 1] = { name = section, index = tonumber(n) } end
            local wx = line:match('^%s*WindowX%s*=%s*(.-)%s*$'); if wx then pos[section:lower()].x = screenPos(wx, 'X') end
            local wy = line:match('^%s*WindowY%s*=%s*(.-)%s*$'); if wy then pos[section:lower()].y = screenPos(wy, 'Y') end
        end
    end
    for _, c in ipairs(list) do local p = pos[c.name:lower()] or {}; c.x, c.y = p.x, p.y end
    return list
end

-- ------------------------------------------------ sizes per mode
-- Every resizable panel keeps one size for the normal layout and one for game mode: <Key>Full / <Key>Game in Variables.inc.
-- The plain key (FansW, QLW ...) is always the size in use; switching modes saves it under the old mode and loads the other.
local SIZES = { ['Critical Monitoring'] = { 'CritW', 'CritH' }, ['Fan Monitoring'] = { 'FansW', 'FansH' }, ['Voltage Monitoring'] = { 'VoltW', 'VoltH' }, ['Drives'] = { 'DrivesW', 'DrivesH' }, ['Network Monitoring'] = { 'NetW', 'NetH' }, ['System Info'] = { 'InfoW', 'InfoH' }, ['Quick Launch'] = { 'QLW', 'QLH' }, ['Frames'] = { 'FramesW', 'FramesH' }, ['Local AI'] = { 'FramesW', 'FramesH' } }

local function fileVar(key)
    local f = io.open(VARFILE, 'rb'); if not f then return nil end
    local raw = f:read('*a'); f:close()
    if raw:sub(1, 2) == '\255\254' then raw = raw:sub(3):gsub('(.)%z', '%1') end
    return raw:match('\n[ \t]*' .. key .. '[ \t]*=[ \t]*([^\r\n]*)')
end

local function swapSizes(from, to)
    -- read everything first (two panels can share a key, e.g. Frames and Local AI), then write
    local users, cur, want = {}, {}, {}
    for rel, keys in pairs(SIZES) do
        for _, k in ipairs(keys) do users[k] = users[k] or {}; table.insert(users[k], rel) end
    end
    -- sizes are numbers: anything else in the file (an empty key, a half-written line) is treated as no size
    for k in pairs(users) do cur[k] = tonumber(fileVar(k)); want[k] = tonumber(fileVar(k .. to)) end
    local changed = {}
    for k, rels in pairs(users) do
        if cur[k] then
            setVar(k .. from, cur[k])
            if want[k] and want[k] ~= cur[k] then
                setVar(k, want[k])
                for _, rel in ipairs(rels) do changed[rel] = true end
            end
        end
    end
    return changed
end

-- a size key that is not a number (X2UI 4.0 builds before the fix could copy the next line of Variables.inc into an
-- empty one when Game Mode switched) is put back from its saved normal-layout size, and that panel refreshed
local function repairSizes()
    local fixed = {}
    for rel, keys in pairs(SIZES) do
        for _, k in ipairs(keys) do
            if not tonumber(fileVar(k)) then
                local v = tonumber(fileVar(k .. 'Full')) or tonumber(fileVar(k .. 'Game'))
                if v then setVar(k, v); fixed[rel] = true end
            end
            for _, m in ipairs({ 'Full', 'Game' }) do
                local raw = fileVar(k .. m)
                if raw and raw ~= '' and not tonumber(raw) then setVar(k .. m, '') end
            end
        end
    end
    for rel in pairs(fixed) do bang('!Refresh', ROOT .. rel) end
end

-- a config whose folder is gone (X2ui 3's skins after the update still have Active=1 in Rainmeter.ini): opening the
-- folder answers "permission denied" (errno 13) when it exists, "no such file" (2) when it does not
-- (checked against X2UI's own folder first: where the test cannot see that one either, as with a path Lua cannot open,
-- every config counts as there, as before)
local existsCache, testWorks = {}, nil
local function folderAnswer(path)
    local f, _, code = io.open(path, 'r')
    if f then f:close(); return true end
    return code ~= 2
end
local function configExists(name)
    local base = SKIN:ReplaceVariables('#SKINSPATH#')
    if testWorks == nil then testWorks = folderAnswer(base .. SELF) end
    if not testWorks then return true end
    local k = name:lower()
    if existsCache[k] == nil then existsCache[k] = folderAnswer(base .. name) end
    return existsCache[k]
end

local function isActive(name)
    for _, c in ipairs(activeConfigs()) do if c.name:lower() == name:lower() then return true end end
    return false
end

local function cfg(rel) return ROOT .. rel end
-- the slot panel about to be opened by hand comes to the front when it loads (front.py, Opened)
local function openFront(name) bang('!WriteKeyValue', 'Variables', 'OpenFront', name, SKIN:ReplaceVariables('#@#X2uiOpen.inc')) end
-- a slot panel brought forward here: the open slot panels keep the order (X2uiStack.lua, Fronted), so the send-to-back
-- minus shows only on the one on top
local function fronted(rel)
    for _, r in ipairs({ 'Weather', 'News', 'Process Monitoring', 'Calendar', 'Clock', 'Music', 'History' }) do
        if isActive(cfg(r)) then bang('!CommandMeasure', 'MeasureStack', "Fronted('" .. rel .. "')", cfg(r)) end
    end
end
local function ini(rel) return (rel:match('([^\\]+)$')) .. '.ini' end
local function activate(rel) bang('!ActivateConfig', cfg(rel), ini(rel)) end

local function monitorAt(px, py)
    -- every monitor number is tried: the numbering can have gaps (a 32:9 at @8 with nothing at @2-@7)
    for i = 1, 32 do
        local w = scr('WORKAREAWIDTH@' .. i)
        if w and w > 0 then
            local x, y, h = scr('WORKAREAX@' .. i) or 0, scr('WORKAREAY@' .. i) or 0, scr('WORKAREAHEIGHT@' .. i) or 0
            if px >= x and px < x + w and py >= y and py < y + h then return x, y, w, h end
        end
    end
    return scr('WORKAREAX') or 0, scr('WORKAREAY') or 0, scr('WORKAREAWIDTH') or 1920, scr('WORKAREAHEIGHT') or 1080
end

local function mcW() return tonumber(fileVar('MCW')) or num('#MCW#', 389) end   -- Master Control can be resized (MCW / MCH)
local function mcH() return tonumber(fileVar('MCH')) or num('#MCH#', 508) end
-- slot panels that can be resized: their width var in Variables.inc (others are 591 wide)
local SLOTW = { ['Weather'] = 'WxW', ['Clock'] = 'ClockW', ['Calendar'] = 'CalW', ['News'] = 'NewsW', ['Music'] = 'MusicW',
                ['Process Monitoring'] = 'ProcW' }
local function slotW(r)
    if r == '@' then return mcW() end
    local k = SLOTW[r]
    return k and (tonumber(fileVar(k)) or 591) or 591
end
local SLOTH = { ['Weather'] = 'WxH', ['Clock'] = 'ClockH', ['Calendar'] = 'CalH', ['News'] = 'NewsH' }
local function slotH(r)
    if r == '@' then return mcH() end
    local k = SLOTH[r]
    return k and (tonumber(fileVar(k)) or 508) or 508
end
local function myRect() return num('#CURRENTCONFIGX#', 0), num('#CURRENTCONFIGY#', 0), mcW() * S(), mcH() * S() end

-- the slot skins (they share one spot in the normal layout, unless the deployer gave them columns of their own)
local SLOT = { 'Weather', 'News', 'Process Monitoring', 'Calendar', 'Clock', 'Music', 'History' }

local function slotXY()
    local sx, sy = num('#SlotX#', nil), num('#SlotY#', nil)
    if sx and sy and num('#SlotFromLayout#', 0) == 1 then return sx, sy end
    local x, y, w = myRect()
    return x + w + 10 * S(), y
end

local function own(rel)   -- skins the deployer placed in a column of their own stay put
    local list = SKIN:ReplaceVariables('#OwnColumns#')
    return (('|' .. list .. '|'):find('|' .. rel .. '|', 1, true)) ~= nil
end

-- where Rainmeter last saw a skin (active or not), in screen pixels
local function savedPos(name)
    local want, section, x, y = name:lower(), nil, nil, nil
    for line in readSettings():gmatch('[^\r\n]+') do
        local s = line:match('^%[(.+)%]%s*$')
        if s then
            if section == want then break end
            section = s:lower()
        elseif section == want then
            local wx = line:match('^%s*WindowX%s*=%s*(.-)%s*$'); if wx then x = screenPos(wx, 'X') end
            local wy = line:match('^%s*WindowY%s*=%s*(.-)%s*$'); if wy then y = screenPos(wy, 'Y') end
        end
    end
    return x, y
end

local function near(ax, ay, bx, by) return ax and ay and bx and by and math.abs(ax - bx) <= 4 and math.abs(ay - by) <= 4 end

-- A slot skin follows the slot only while it is sitting in it: where the slot is now, where it was the last time we docked
-- (Master Control moved since), or never placed at all. One you have dragged somewhere else stays there, through
-- closing and reopening it and through restarts (Rainmeter puts it back where you left it).
-- Setup's LAUNCH lists every slot skin in SlotFollow: each follows the new slot the next time it is placed, wherever it
-- was before (another monitor, a column of its own in the old arrangement), then drops off the list.
local function follows(rel) return ('|' .. (fileVar('SlotFollow') or '') .. '|'):find('|' .. rel .. '|', 1, true) ~= nil end
local function unfollow(rel)
    local keep = {}
    for r in (fileVar('SlotFollow') or ''):gmatch('[^|]+') do if r ~= rel then keep[#keep + 1] = r end end
    setVar('SlotFollow', table.concat(keep, '|'))
end

local function inSlot(rel, x, y)
    if follows(rel) then return true end
    local px, py = savedPos(cfg(rel))
    if not px or not py then return true end
    return near(px, py, x, y) or near(px, py, tonumber(fileVar('LastSlotX') or ''), tonumber(fileVar('LastSlotY') or ''))
end

local function rememberSlot(x, y)
    if fileVar('LastSlotX') ~= tostring(x) then setVar('LastSlotX', x) end
    if fileVar('LastSlotY') ~= tostring(y) then setVar('LastSlotY', y) end
end

local function slotRound()
    local x, y = slotXY()
    return math.floor(x + 0.5), math.floor(y + 0.5)
end

local function dock()
    local x, y = slotRound()
    for _, rel in ipairs(SLOT) do
        if U().placed(rel) then
            if follows(rel) then unfollow(rel) end      -- yours: it stays where you put it (user layout layer)
        elseif not own(rel) and isActive(cfg(rel)) and inSlot(rel, x, y) then
            U().ours(rel, x, y)
            bang('!SnapEdges', 0, cfg(rel)); bang('!Move', x, y, cfg(rel)); if follows(rel) then unfollow(rel) end
        end
    end
    rememberSlot(x, y)
end

-- Master Control's buttons: open a slot skin, or bring it to the front if it is already open (never closes it).
-- Topmost and back to normal leaves the window above every normal window.
-- hovering a Master Control button brings its open slot skin to the front once the pointer has rested there for
-- HOVER_MS (passing over it does nothing). Topmost and back to normal leaves it above every normal window.
local HOVER_MS = 700
local frontToken = 0

function Front(rel)
    if num('#GM#', 0) == 1 then return end
    frontToken = frontToken + 1
    SKIN:Bang('[!Delay ' .. HOVER_MS .. '][!CommandMeasure MeasureGameModeScript "FrontNow(\'' .. rel .. '\', ' .. frontToken .. ')"]')
end

function FrontCancel() frontToken = frontToken + 1 end

function FrontNow(rel, token)
    if tonumber(token) ~= frontToken then return end    -- the pointer left (or moved on) before the delay ran out
    if isActive(cfg(rel)) then bang('!ZPos', '1', cfg(rel)); bang('!ZPos', '0', cfg(rel)); fronted(rel) end
end

function OpenSlot(rel, file)
    frontToken = frontToken + 1
    local c = cfg(rel)
    if isActive(c) then
        bang('!ZPos', '1', c); bang('!ZPos', '0', c); fronted(rel)
    else
        openFront(c)
        bang('!ActivateConfig', c, file)      -- it comes to the front by itself when it loads (Opened)
        PlaceSlot(rel)
    end
end

function PlaceSlot(rel)
    if num('#GM#', 0) == 1 then return end
    if own(rel) then return end
    if U().placed(rel) then if follows(rel) then unfollow(rel) end; return end
    local x, y = slotRound()
    if inSlot(rel, x, y) then
        U().ours(rel, x, y)
        bang('!SnapEdges', 0, cfg(rel)); bang('!Move', x, y, cfg(rel)); if follows(rel) then unfollow(rel) end
    end
    rememberSlot(x, y)
end

-- ---------------------------------------------------------------- game mode
-- Game Mode's Master Control size (GameModeMCWidth x GameModeMCHeight, 389 x 508 by default: as tall as the panels
-- beside it). Its normal size waits in MCWFull / MCHFull while Game Mode is on.
local function gameMC() return num('#GameModeMCWidth#', 389), num('#GameModeMCHeight#', 508) end

local function rowFor(sw)
    local s, gap = S(), 10 * S()
    local function width(row)
        local t = -gap
        for _, r in ipairs(row) do t = t + slotW(r) * s + gap end
        return t
    end
    local options = { { 'News', '@', 'Weather' }, { '@', 'Weather' }, { '@' } }
    if SKIN:ReplaceVariables('#GameModeLayout#') == 'Row' then table.insert(options, 1, { 'Clock', 'Calendar', '@', 'News', 'Weather' }) end
    for _, row in ipairs(options) do if width(row) <= sw then return row end end
    return { '@' }
end

-- where the Game Mode row goes: every panel's place, and the slots (the row's panels other than Master Control)
local function rowLayout()
    local x, y, w, h = myRect()
    local mx, my, mw, mh = monitorAt(x + w / 2, y + h / 2)
    local s, gap = S(), 10 * S()
    local row = rowFor(mw)
    local total = -gap
    for _, r in ipairs(row) do total = total + slotW(r) * s + gap end
    local rowh = 0
    for _, r in ipairs(row) do rowh = math.max(rowh, slotH(r)) end
    rowh = rowh * s
    local qlh = (tonumber(fileVar('QLH')) or 166) * s
    local withQL = rowh + gap + qlh + gap <= mh
    local block = rowh + (withQL and (gap + qlh) or 0)
    local L = { row = row, s = s, gap = gap, total = total, rowh = rowh, withQL = withQL, items = {}, slots = {} }
    L.x0 = math.floor(mx + (mw - total) / 2)
    if withQL then
        -- Quick Launch sits at the bottom of the work area (just above the taskbar, 10 px off it); the row stays in the
        -- middle of the screen, or moves up just enough to keep its gap above Quick Launch
        L.qlY = math.floor(my + mh - gap - qlh)
        L.y0 = math.floor(math.min(my + (mh - rowh) / 2, L.qlY - gap - rowh))
    else
        L.y0 = math.floor(my + (mh - block) / 2)
    end
    local cx = L.x0
    for _, r in ipairs(row) do
        local it = { rel = r, x = cx, y = L.y0, w = slotW(r), h = slotH(r) }
        L.items[#L.items + 1] = it
        if r ~= '@' then L.slots[#L.slots + 1] = it end
        cx = cx + slotW(r) * s + gap
    end
    return L
end

-- Slot skins opened from Master Control while Game Mode is on (Music, Process Monitoring, or a panel the row has no
-- room for) take a place in the row, over one of its panels, at that panel's size. GMCover remembers them, oldest
-- first:  rel@slot@normal width@normal height@how@x@y   (how: H = hidden by Game Mode, A = already showing,
-- N = opened in Game Mode; x / y: where it was; slot 0 = closed again, waiting for Game Mode to end).
local COVERKEYS = { ['Music'] = { 'MusicW', 'MusicH' }, ['Process Monitoring'] = { 'ProcW', 'ProcH' }, ['History'] = { 'HistW', 'HistH' },
                    ['Clock'] = { 'ClockW', 'ClockH' }, ['Calendar'] = { 'CalW', 'CalH' }, ['News'] = { 'NewsW', 'NewsH' },
                    ['Weather'] = { 'WxW', 'WxH' } }

local function covers()
    local t = {}
    for e in (fileVar('GMCover') or ''):gmatch('[^|]+') do
        local rel, idx, w, h, how, x, y = e:match('^(.-)@(%d+)@([%d%.]*)@([%d%.]*)@([HAN])@(%-?[%d%.]*)@(%-?[%d%.]*)$')
        if rel then
            t[#t + 1] = { rel = rel, idx = tonumber(idx), w = tonumber(w), h = tonumber(h), how = how, x = tonumber(x), y = tonumber(y) }
        end
    end
    return t
end

local function saveCovers(t)
    local out = {}
    for _, c in ipairs(t) do
        out[#out + 1] = table.concat({ c.rel, c.idx, c.w or '', c.h or '', c.how, c.x or '', c.y or '' }, '@')
    end
    setVar('GMCover', table.concat(out, '|'))
end

-- size a skin's W / H variables (design px); true when they changed
local function sizeTo(rel, w, h)
    local k = COVERKEYS[rel]
    if not k or not w or not h then return false end
    w, h = math.floor(w + 0.5), math.floor(h + 0.5)
    if tonumber(fileVar(k[1])) == w and tonumber(fileVar(k[2])) == h then return false end
    setVar(k[1], w); setVar(k[2], h)
    return true
end

local function coverPlace(c, L)
    local slot = L.slots[c.idx]
    if not slot then return end
    local name = cfg(c.rel)
    if sizeTo(c.rel, slot.w, slot.h) and isActive(name) then bang('!Refresh', name) end
    place(slot.x, slot.y, name); bang('!ZPos', '0', name)
end

-- opening: true only when Game Mode starts. Later (Master Control reloading, settling) a row panel you closed stays closed.
local function arrange(opening)
    local L = rowLayout()
    for _, it in ipairs(L.items) do
        if it.rel == '@' then place(it.x, it.y)
        else
            if opening and not isActive(cfg(it.rel)) then activate(it.rel) end
            if isActive(cfg(it.rel)) then place(it.x, it.y, cfg(it.rel)); bang('!ZPos', '0', cfg(it.rel)) end
        end
    end
    if L.withQL then
        -- Quick Launch spans Master Control and at most two panels: the one on each side of it (or two on the side
        -- that has them, when the other has none). Its normal width waits in QLWFull, as for every Game Mode size.
        local k = 1
        for i, it in ipairs(L.items) do if it.rel == '@' then k = i end end
        local a, b = k, k
        if L.items[k - 1] then a = k - 1 end
        if L.items[k + 1] then b = k + 1 end
        if a == k and L.items[k + 2] then b = k + 2 end
        if b == k and L.items[k - 2] then a = k - 2 end
        local left, right = L.items[a], L.items[b]
        L.qlX = left.x
        local want = math.floor((right.x + right.w * L.s - left.x) / L.s + 0.5)
        if tonumber(fileVar('QLW')) ~= want then
            setVar('QLW', want)
            if isActive(cfg('Quick Launch')) then bang('!Refresh', cfg('Quick Launch')) end
        end
        if opening and not isActive(cfg('Quick Launch')) then activate('Quick Launch') end
        if isActive(cfg('Quick Launch')) then place(L.qlX, L.qlY, cfg('Quick Launch')) end
    end
    for _, c in ipairs(covers()) do if c.idx > 0 and isActive(cfg(c.rel)) then coverPlace(c, L) end end
end

-- Game mode hides the other X2UI skins (!Hide / !Show) instead of unloading them: no re-parsing on the way back,
-- so switching is instant. RESTOREFILE lists  H|<config>  (hidden by game mode) and  A|<config>  (row skins already open).
local function rowNames() return { 'Clock', 'Calendar', 'News', 'Weather', 'Quick Launch' } end

local function readRestore()
    local hidden, before = {}, {}
    local f = io.open(RESTOREFILE, 'r')
    if f then
        for line in f:lines() do
            local k, rest = line:match('^([HA])|(.+)$')
            if k == 'H' then hidden[#hidden + 1] = rest
            elseif k == 'A' then
                local name, x, y = rest:match('^(.-)|(%-?%d*)|(%-?%d*)$')
                name = name or rest
                before[name:lower()] = { name = name, x = tonumber(x), y = tonumber(y) }
            else
                local old = line:match('^(.-)|%d+%s*$')   -- X2UI 4.0 early format: everything that was open
                if old then before[old:lower()] = true end
            end
        end
        f:close()
    end
    return hidden, before
end

local function enter(auto, game)
    local x, y = myRect()
    setVar('GMReturnX', x); setVar('GMReturnY', y)
    local keep = { [SELF:lower()] = true }
    for _, r in ipairs(rowNames()) do keep[cfg(r):lower()] = true end
    local popup = { [cfg('Master Control\\Alarm'):lower()] = true, [cfg('Critical Monitoring\\Alert'):lower()] = true }
    local f = io.open(RESTOREFILE, 'w')
    for _, c in ipairs(activeConfigs()) do
        local n = c.name:lower()
        if n == cfg('X2ui Settings'):lower() then
            bang('!DeactivateConfig', c.name)   -- closed, not hidden: the gear then opens it straight away (centred)
        elseif n:sub(1, #ROOT) == ROOT:lower() and not popup[n] and configExists(c.name) then
            if keep[n] then
                if f then f:write('A|', c.name, '|', c.x or '', '|', c.y or '', '\n') end
            else
                if f then f:write('H|', c.name, '\n') end
                bang('!Hide', c.name)
            end
        end
    end
    if f then f:close() end
    setVar('GM', 1)
    setVar('GMCover', '')
    if game then setVar('GMLastGame', game) end
    -- Quick Launch leaves its Module Bay button out in Game Mode (the apps after it move up)
    if isActive(cfg('Quick Launch')) then bang('!CommandMeasure', 'MeasureQLIcons', 'Game(1)', cfg('Quick Launch')) end
    for rel in pairs(swapSizes('Full', 'Game')) do bang('!Refresh', cfg(rel)) end
    local gw, gh = gameMC()
    local resizeMC = mcW() ~= gw or mcH() ~= gh
    if resizeMC then
        setVar('MCWFull', mcW()); setVar('MCHFull', mcH()); setVar('MCW', gw); setVar('MCH', gh)
    end
    bang('!SetVariable', 'GMLabel', 'TOGGLE\r\nGAME\r\nMODE\r\nOFF')
    autoOn = auto and true or false
    setVar('GMAuto', autoOn and 1 or 0)   -- kept in the file: Master Control may reload while Game Mode is on
    arrange(true)
    if resizeMC then bang('!Refresh')         -- Master Control reloads at its game size; on load, Layout() arranges again
    else SKIN:Bang('[!Delay 700][!CommandMeasure MeasureGameModeScript "Settle()"]') end
end

-- a slot skin that Game Mode put in the row and then closed (or that was closed in the row) is still saved at its row
-- place: it follows the slot again, so the next time it opens it goes to the slot rather than where the row was
local function isSlot(rel) for _, r in ipairs(SLOT) do if r == rel then return true end end return false end
local function followSlot(rel)
    if not isSlot(rel) or own(rel) or follows(rel) then return end
    local list = fileVar('SlotFollow') or ''
    setVar('SlotFollow', list == '' and rel or (list .. '|' .. rel))
end

local function leave()
    setVar('GM', 0)
    if isActive(cfg('Quick Launch')) then bang('!CommandMeasure', 'MeasureQLIcons', 'Game(0)', cfg('Quick Launch')) end
    bang('!SetVariable', 'GMLabel', 'TOGGLE\r\nGAME\r\nMODE\r\nON')
    autoOn = false
    setVar('GMAuto', 0)
    local rx, ry = num('#GMReturnX#', nil), num('#GMReturnY#', nil)
    if rx and ry then place(rx, ry) end
    local hidden, before = readRestore()
    -- skins that took a place in the row: back to their own size and place, or closed if Game Mode opened them
    for _, c in ipairs(covers()) do
        local name = cfg(c.rel)
        local sized = sizeTo(c.rel, c.w, c.h)
        if c.how == 'N' then
            if isActive(name) then bang('!DeactivateConfig', name) end
            followSlot(c.rel)
        else
            if c.x and c.y then place(c.x, c.y, name) end
            if sized and isActive(name) then bang('!Refresh', name) end
        end
    end
    setVar('GMCover', '')
    for _, name in ipairs(hidden) do bang('!Show', name) end
    local resized = swapSizes('Game', 'Full')
    for rel in pairs(resized) do bang('!Refresh', cfg(rel)) end
    -- the row skins that were already open go back where they were (Quick Launch is not a docked slot)
    for _, b in pairs(before) do
        if type(b) == 'table' and b.x and b.y and b.name:lower() ~= SELF:lower() then place(b.x, b.y, b.name) end
    end
    local active = {}
    for _, c in ipairs(activeConfigs()) do active[c.name:lower()] = true end
    for name in pairs(before) do   -- early-format restore lists: bring back anything that was unloaded
        if name ~= SELF:lower() and not active[name] then bang('!ActivateConfig', name) end
    end
    local sx, sy = slotRound()
    for _, r in ipairs(rowNames()) do
        local b = before[cfg(r):lower()]
        if not b then
            -- Game Mode opened it for the row: closed again, and back on the slot for next time
            if active[cfg(r):lower()] then bang('!DeactivateConfig', cfg(r)) end
            followSlot(r)
        elseif not active[cfg(r):lower()] and type(b) == 'table' and (near(b.x, b.y, sx, sy) or not (b.x and b.y)) then
            followSlot(r)      -- it was in the slot before Game Mode and was closed in the row: the slot again next time
        end
    end
    os.remove(RESTOREFILE)
    local fw, fh = tonumber(fileVar('MCWFull')), tonumber(fileVar('MCHFull'))
    setVar('MCWFull', ''); setVar('MCHFull', '')
    if fw and fh and (fw ~= mcW() or fh ~= mcH()) then
        setVar('MCW', fw); setVar('MCH', fh)
        bang('!Refresh')                      -- Master Control reloads at its normal size; on load, Layout() docks the slot
    else
        SKIN:Bang('[!Delay 700][!CommandMeasure MeasureGameModeScript "Settle()"]')
    end
end

-- Master Control's slot buttons. Normally: open or close the skin (it goes to the slot). In Game Mode: a panel that is
-- in the row comes to the front; any other slot skin takes a place in the row (the first one free, else the oldest
-- one's), and a second click takes it away again.
function ToggleSlot(rel, file)
    local name = cfg(rel)
    if num('#GM#', 0) ~= 1 then
        if not isActive(name) then openFront(name) end
        bang('!ToggleConfig', name, file)
        PlaceSlot(rel)
        return
    end
    local L = rowLayout()
    for _, it in ipairs(L.items) do
        if it.rel == rel then                 -- a row panel: close it, or open it again in its place
            if isActive(name) then bang('!DeactivateConfig', name)
            else
                activate(rel); place(it.x, it.y, name); bang('!ZPos', '0', name)
            end
            return
        end
    end
    local t = covers()
    local function takeAway(c)
        if c.how == 'N' then
            sizeTo(c.rel, c.w, c.h)
            if isActive(cfg(c.rel)) then bang('!DeactivateConfig', cfg(c.rel)) end
            for i, d in ipairs(t) do if d == c then table.remove(t, i); break end end
        else
            bang('!Hide', cfg(c.rel)); c.idx = 0          -- its size and place come back when Game Mode ends
        end
    end
    local mine
    for _, c in ipairs(t) do if c.rel == rel then mine = c end end
    if mine and mine.idx > 0 then
        if isActive(name) then takeAway(mine); saveCovers(t); return end
        -- closed by hand while it had a place: open it there again
        local slot = L.slots[mine.idx]
        if slot then
            sizeTo(rel, slot.w, slot.h); bang('!ActivateConfig', name, file)
            place(slot.x, slot.y, name); bang('!ZPos', '0', name)
        end
        return
    end
    if #L.slots == 0 then return end
    local used = {}
    for _, c in ipairs(t) do if c.idx > 0 and isActive(cfg(c.rel)) then used[c.idx] = c end end
    for _, c in ipairs(t) do if c.idx > 0 and not isActive(cfg(c.rel)) then c.idx = 0 end end   -- closed by hand: its place is free
    local idx
    -- first a place whose own panel is closed, then any free place, then the oldest one's
    for i = 1, #L.slots do if not used[i] and not isActive(cfg(L.slots[i].rel)) then idx = i; break end end
    if not idx then for i = 1, #L.slots do if not used[i] then idx = i; break end end end
    if not idx then
        for _, c in ipairs(t) do if c.idx > 0 then idx = c.idx; takeAway(c); break end end
    end
    if not mine then
        local hidden = readRestore()
        local how = isActive(name) and 'A' or 'N'
        for _, h in ipairs(hidden) do if h:lower() == name:lower() then how = 'H' end end
        local k = COVERKEYS[rel]
        local px, py = savedPos(name)
        mine = { rel = rel, w = k and tonumber(fileVar(k[1])), h = k and tonumber(fileVar(k[2])), how = how, x = px, y = py }
        t[#t + 1] = mine
    else
        -- taken away earlier and back again: it moves to the end of the queue
        for i, d in ipairs(t) do if d == mine then table.remove(t, i); break end end
        t[#t + 1] = mine
    end
    mine.idx = idx
    saveCovers(t)
    local slot = L.slots[idx]
    if isActive(name) then
        bang('!Show', name)
        coverPlace(mine, L)
    else
        sizeTo(rel, slot.w, slot.h)          -- sized before it loads: no second refresh
        bang('!ActivateConfig', name, file)
        place(slot.x, slot.y, name); bang('!ZPos', '0', name)
    end
end

function Settle() if num('#GM#', 0) == 1 then arrange() else dock() end end
function Toggle()
    if num('#GM#', 0) == 1 then
        leave()
        if num('#AutoGameMode#', 0) == 1 then setVar('GMSuppress', 1) end   -- you said off: auto stays out until the game closes
    else
        enter(false)
    end
    -- the pointer is still on the bar: show the new action straight away
    bang('!SetOption', 'MeterHoverText', 'Text', SKIN:GetVariable('GMLabel', '')); bang('!UpdateMeter', 'MeterHoverText'); bang('!Redraw')
end

-- after an update: the new version's patch notes, once (bay.py). Version differs from NotesSeen -> open Patch Notes, centred
-- on the suite's monitor. Notes already seen, and the window not open: its folder goes (an install carries one; CLOSE also
-- removes it). An install that was never set up (no LayoutName) only marks them seen: Setup comes first.
function Notes()
    local ver = SKIN:GetVariable('Version') or ''
    local seen = fileVar('NotesSeen') or ''
    local name = cfg('Patch Notes')
    if seen ~= ver then
        setVar('NotesSeen', ver)
        if (fileVar('LayoutName') or '') ~= '' and num('#GM#', 0) ~= 1 and configExists(name) then
            bang('!ActivateConfig', name, 'Patch Notes.ini')
            return
        end
    end
    if not isActive(name) and configExists(name) then bang('!CommandMeasure', 'MeasureNotesDel', 'Run') end
end

function Layout()
    repairSizes()
    autoOn = num('#GM#', 0) == 1 and num('#GMAuto#', 0) == 1
    local f = io.open(RESTOREFILE, 'r'); local pending = f ~= nil; if f then f:close() end
    if num('#GM#', 0) == 1 then
        local gw, gh = gameMC()
        if (mcW() ~= gw or mcH() ~= gh) and not tonumber(fileVar('MCWFull')) then
            -- Game Mode was switched on by an earlier build that kept Master Control at its normal size
            setVar('MCWFull', mcW()); setVar('MCHFull', mcH()); setVar('MCW', gw); setVar('MCH', gh)
            bang('!Refresh'); return
        end
        local hidden = readRestore()           -- after a Rainmeter restart the hidden skins come back: hide them again
        local showing = {}
        for _, c in ipairs(covers()) do if c.idx > 0 then showing[cfg(c.rel):lower()] = true end end
        for _, name in ipairs(hidden) do if not showing[name:lower()] then bang('!Hide', name) end end
        arrange()
    elseif pending then
        leave()                                -- game mode was switched off without its way back running: run it now
        return
    else dock() end
    SKIN:Bang('[!Delay 700][!CommandMeasure MeasureGameModeScript "Settle()"]')
end

-- user layout layer: every few seconds, record the panels you moved or resized (not while Game Mode has them)
function Watch()
    if num('#GM#', 0) == 1 then return end
    local f = io.open(RESTOREFILE, 'r'); if f then f:close(); return end
    U().watch()
end

-- auto game mode: the watcher reports GAME|<exe> or NONE
function AutoCheck(out)
    if num('#AutoGameMode#', 0) ~= 1 then return end
    local game = (out or ''):match('GAME|([^\r\n|]+)')
    if not game then
        if num('#GMSuppress#', 0) == 1 then setVar('GMSuppress', 0) end
        if autoOn and num('#GM#', 0) == 1 then leave() end
        return
    end
    if num('#GM#', 0) == 0 and num('#GMSuppress#', 0) ~= 1 then enter(true, game) end
end
'''

GAMEWATCH_PS1 = r'''# GameWatch.ps1 (X2UI 4): is a game running? Prints GAME|<exe>|<path> or NONE.
# A game = a program with a window, started from a Steam, Epic, GOG, EA, Ubisoft or Xbox games folder, or any program
# named in @Resources\GameList.txt. A line starting with ! in GameList.txt is never a game (e.g. !wallpaper64.exe).
param([string]$List = '')
$ErrorActionPreference = 'SilentlyContinue'
$names = @(); $never = @()
if ($List -and (Test-Path -LiteralPath $List)) {
    foreach ($l in Get-Content -LiteralPath $List) {
        $l = $l.Trim(); if (-not $l -or $l.StartsWith(';')) { continue }
        $n = ($l -replace '^!', '' -replace '\.exe$', '').ToLower()
        if ($l.StartsWith('!')) { $never += $n } else { $names += $n }
    }
}
# tools that live in game folders but are not games
$skip = '^(steam|steamwebhelper|steamservice|gameoverlayui|crashhandler|unitycrashhandler(32|64)?|easyanticheat.*|beservice|epicwebhelper|.*launcher.*|' +
        'wallpaper(32|64)|wallpaperservice32|webwallpaper32|ui32|vrserver|vrmonitor|vrcompositor|vrdashboard|vrwebhelper|vrstartup|' +
        'redistributable|vc_redist.*|dxsetup|dotnet.*|uninstall.*|unins\d+|setup|installer|dxwebsetup|cefsharp.*|qtwebengineprocess)$'
$pat = '\\steamapps\\common\\|\\Epic Games\\|\\GOG Galaxy\\Games\\|\\GOG Games\\|\\EA Games\\|\\Ubisoft Game Launcher\\games\\|\\XboxGames\\'
$procs = Get-Process
foreach ($p in $procs) {
    $n = $p.ProcessName.ToLower()
    if ($names -contains $n -and $never -notcontains $n) { "GAME|$($p.ProcessName).exe|list"; exit 0 }
}
foreach ($p in $procs) {
    if ($p.MainWindowHandle -eq 0) { continue }
    $n = $p.ProcessName.ToLower()
    if ($never -contains $n -or $n -match $skip) { continue }
    $path = $p.Path
    if ($path -and $path -match $pat -and $path -notmatch '\\Steamworks Shared\\|\\_CommonRedist\\|\\wallpaper_engine\\') { "GAME|$($p.ProcessName).exe|$path"; exit 0 }
}
'NONE'
'''

DEPLOY_LUA = r'''-- X2uiDeploy.lua (X2UI 4): works out where every skin goes for a monitor and loads them (setup's LAUNCH).
-- Arrangements are lists of skins with design positions (px at scale 1); the one that fits largest wins.
-- Below 0.65 text gets too small, so scale stays at 0.65 and the small-screen layouts drop the least important panels.
X2Deploy = {}

local ARR = {
    -- every arrangement tiles its w x h exactly: 10 between panels, nothing at the edges, no gaps (build checks this).
    -- own: slot skins that sit in a place of their own here instead of the shared slot.
    -- seam = { x, y }: where the spare room goes once the arrangement is scaled to the screen. Panels that cross the seam
    -- line grow by the spare room, panels past it move over, so every screen is filled edge to edge (build checks that
    -- stretching keeps the tiling).
    WIDE = { w = 3285, h = 1378, seam = { 700, 900 }, slot = { 399, 200 }, items = {
        { 'System Info', 0, 0 }, { 'Master Control', 0, 200 }, { 'Weather', 399, 200 }, { 'Critical Monitoring', 1000, 200, { CritH = 826 } },
        { 'Network Monitoring', 0, 718, { NetW = 990, NetH = 308 } }, { 'Fan Monitoring', 0, 1036, { FansW = 1575, FansH = 166 } },
        { 'Quick Launch', 0, 1212, { QLW = 1575, QLH = 166, QLCount = 9 } }, { 'CPU', 1585, 0 }, { 'GPU', 1585, 518 },
        { 'Voltage Monitoring', 1585, 1036, { VoltW = 1700, VoltH = 166 } }, { 'Drives', 1585, 1212, { DrivesW = 1700, DrivesH = 166 } } } },
    -- 16:9 (1920 x 1080), as laid out by hand on the real screen: MC over Critical | CPU, GPU, Drives, Voltage, Fans |
    -- the slot (Weather ...), News, Network
    COLUMNS = { w = 2891, h = 1554, seam = { 1000, 800 }, slot = { 2300, 0 }, own = { 'News' }, items = {
        { 'Master Control', 0, 0, { MCW = 580, MCH = 659 } }, { 'Critical Monitoring', 0, 669, { CritW = 580, CritH = 885 } },
        { 'CPU', 590, 0 }, { 'GPU', 590, 518 },
        { 'Drives', 590, 1036, { DrivesW = 1700, DrivesH = 166 } }, { 'Voltage Monitoring', 590, 1212, { VoltW = 1700, VoltH = 166 } },
        { 'Fan Monitoring', 590, 1388, { FansW = 1700, FansH = 166 } },
        { 'Weather', 2300, 0 }, { 'News', 2300, 518 }, { 'Network Monitoring', 2300, 1036, { NetW = 591, NetH = 518 } } } },
    -- smaller screens, richest first: the first that fits at 0.65 or more is used (below 0.65 text gets too small).
    -- Each fits its screen with a taskbar (1536x864, 1366x768, 1280x720, 800x600) and the seam fills the rest.
    S1536 = { w = 2301, h = 1202, seam = { 1200, 300 }, slot = { 0, 694 }, items = {
        { 'Master Control', 0, 0, { MCW = 591, MCH = 684 } }, { 'Weather', 0, 694 }, { 'CPU', 601, 0 }, { 'GPU', 601, 518 },
        { 'Fan Monitoring', 601, 1036, { FansW = 1700, FansH = 166 } } } },
    -- no room for the slot of its own here: slot skins open over the GPU (slotOver)
    S1366 = { w = 2099, h = 1026, seam = { 1000, 300 }, slot = { 399, 518 }, slotOver = true, items = {
        { 'Master Control', 0, 0, { MCW = 389, MCH = 850 } }, { 'Quick Launch', 0, 860, { QLW = 389, QLH = 166, QLCount = 3 } },
        { 'CPU', 399, 0 }, { 'GPU', 399, 518 } } },
    S1280 = { w = 1700, h = 1026, seam = { 1300, 300 }, slot = { 508, 518 }, items = {
        { 'CPU', 0, 0 }, { 'Master Control', 0, 518, { MCW = 498, MCH = 508 } }, { 'Weather', 508, 518 },
        { 'Network Monitoring', 1109, 518, { NetW = 591, NetH = 508 } } } },
    S800 = { w = 1192, h = 818, seam = { 300, 700 }, slot = { 601, 0 }, items = {
        { 'Master Control', 0, 0, { MCW = 591, MCH = 508 } }, { 'Weather', 601, 0 },
        { 'Quick Launch', 0, 518, { QLW = 1192, QLH = 300, QLCount = 6 } } } },
}
local SMALL = { 'S1536', 'S1366', 'S1280', 'S800' }
-- every panel's standard size (from Variables.inc's defaults): LAUNCH puts these back first, so sizes dragged for another
-- monitor never carry over into the new layout; the arrangement's own sizes (items' 4th field) are written after
local DEFAULTS = { --DEFAULTS-- }
-- each panel's width / height variable
local SIZEVAR = { --SIZEVARS-- }
local EVERY = { 'System Info', 'Master Control', 'Weather', 'Critical Monitoring', 'Network Monitoring', 'Fan Monitoring', 'Quick Launch', 'CPU', 'GPU',
                'Voltage Monitoring', 'Drives', 'News', 'Clock', 'Calendar', 'Music', 'Process Monitoring', 'Frames', 'Local AI' }

local function round(x) return math.floor(x + 0.5) end
local SLOTSKINS = { 'Weather', 'News', 'Process Monitoring', 'Calendar', 'Clock', 'Music', 'History' }

-- WIDE with 0-3 spare columns of slot skins to its right (591 + 10 each); 3 = the 32:9 layout
local function wideVariant(a, cols, extra)
    local items, own = {}, {}
    for _, it in ipairs(a.items) do items[#items + 1] = { it[1], it[2], it[3], it[4] } end
    local sx, dw = a.w + 10, a.w
    if cols >= 3 then
        -- 32:9: Frames (or Local AI) under the GPU, Voltage and Drives move to the spare columns at 1793 wide
        for i = #items, 1, -1 do if items[i][1] == 'Voltage Monitoring' or items[i][1] == 'Drives' then table.remove(items, i) end end
        local fx = (extra == 'Local AI') and 'Local AI' or 'Frames'
        items[#items + 1] = { fx, 1585, 1036, { FramesW = 1700, FramesH = 342 } }
        items[#items + 1] = { 'Clock', sx, 0 }; items[#items + 1] = { 'Calendar', sx, 518 }
        items[#items + 1] = { 'News', sx + 601, 0 }; items[#items + 1] = { 'Music', sx + 601, 518, { MusicW = 1192 } }
        items[#items + 1] = { 'Process Monitoring', sx + 1202, 0 }   -- Music runs on under it (set by hand on the 32:9)
        items[#items + 1] = { 'Voltage Monitoring', sx, 1036, { VoltW = 1793, VoltH = 166 } }
        items[#items + 1] = { 'Drives', sx, 1212, { DrivesW = 1793, DrivesH = 166 } }
        own = { 'Clock', 'Calendar', 'News', 'Music', 'Process Monitoring' }
        dw = sx + 1793
    elseif cols >= 1 then
        items[#items + 1] = { 'Clock', sx, 0 }; items[#items + 1] = { 'Calendar', sx, 518 }; own = { 'Clock', 'Calendar' }
        if cols >= 2 then items[#items + 1] = { 'News', sx + 601, 0 }; items[#items + 1] = { 'Music', sx + 601, 518 }; own[#own + 1] = 'News'; own[#own + 1] = 'Music' end
        dw = sx + 601 * cols - 10
    end
    return items, own, dw
end

-- stretch an arrangement by ex / ey design px at its seam: panels crossing the seam line grow (their size variables are
-- written), panels past it move over. Returns the items and the slot's new place and size.
local function stretch(a, items, ex, ey)
    local sx, sy = a.seam[1], a.seam[2]
    local out = {}
    local function fit(x, y, w, h)
        local nx, nw, ny, nh = x, w, y, h
        if x < sx and x + w > sx then nw = w + ex elseif x >= sx then nx = x + ex end
        if y < sy and y + h > sy then nh = h + ey elseif y >= sy then ny = y + ey end
        return nx, ny, nw, nh
    end
    for _, it in ipairs(items) do
        local vars = {}
        for k, v in pairs(it[4] or {}) do vars[k] = v end
        local wk, hk = SIZEVAR[it[1]][1], SIZEVAR[it[1]][2]
        local nx, ny, nw, nh = fit(it[2], it[3], vars[wk] or DEFAULTS[wk], vars[hk] or DEFAULTS[hk])
        if nw ~= (vars[wk] or DEFAULTS[wk]) then vars[wk] = nw end
        if nh ~= (vars[hk] or DEFAULTS[hk]) then vars[hk] = nh end
        out[#out + 1] = { it[1], nx, ny, vars }
    end
    local slx, sly, slw, slh = fit(a.slot[1], a.slot[2], 591, 508)
    return out, slx, sly, slw, slh
end

-- grow = { Fans = true, Drives = true, Voltage = true }: those panels are set to ROWS: EXTENDED. Where the arrangement has
-- Quick Launch, one of them takes its place, so the layout stays tidy: Fans grows down into it (it sits right above it, the
-- same width); else Voltage moves into it and Drives grows up into Voltage's; else Drives moves into it and Voltage grows
-- down into Drives'. Any other EXTENDED panel just grows taller where it is (X2Deploy.launch).
local function size(it, wk, hk) return (it[4] and it[4][wk]) or DEFAULTS[wk], (it[4] and it[4][hk]) or DEFAULTS[hk] end
local function growInto(items, grow)
    if not grow then return items end
    local idx = {}
    for i, it in ipairs(items) do idx[it[1]] = i end
    local q = idx['Quick Launch']
    if not q then return items end
    local Q = items[q]
    local qw, qh = size(Q, 'QLW', 'QLH')
    local function copyVars(t) local o = {}; for k, v in pairs(t or {}) do o[k] = v end; return o end
    if grow.Fans and idx['Fan Monitoring'] then
        local F = items[idx['Fan Monitoring']]
        local fw, fh = size(F, 'FansW', 'FansH')
        if F[2] == Q[2] and fw == qw and F[3] + fh + 10 == Q[3] then
            local v = copyVars(F[4]); v.FansW, v.FansH = fw, fh + 10 + qh
            items[idx['Fan Monitoring']] = { F[1], F[2], F[3], v }
            table.remove(items, q)
            return items
        end
    end
    if grow.Drives and idx['Drives'] and idx['Voltage Monitoring'] then
        local D, V = items[idx['Drives']], items[idx['Voltage Monitoring']]
        local dw, dh = size(D, 'DrivesW', 'DrivesH')
        local vw, vh = size(V, 'VoltW', 'VoltH')
        if D[2] == V[2] and dw == vw and V[3] + vh + 10 == D[3] then
            local vv = copyVars(V[4]); vv.VoltW, vv.VoltH = qw, qh
            local dv = copyVars(D[4]); dv.DrivesW, dv.DrivesH = dw, dh + 10 + vh
            items[idx['Voltage Monitoring']] = { V[1], Q[2], Q[3], vv }
            items[idx['Drives']] = { D[1], V[2], V[3], dv }
            table.remove(items, q)
            return items
        end
    end
    -- Voltage: Drives (right under it, the same width) moves into Quick Launch's place and Voltage grows down into Drives'
    if grow.Voltage and idx['Drives'] and idx['Voltage Monitoring'] then
        local D, V = items[idx['Drives']], items[idx['Voltage Monitoring']]
        local dw, dh = size(D, 'DrivesW', 'DrivesH')
        local vw, vh = size(V, 'VoltW', 'VoltH')
        if D[2] == V[2] and dw == vw and V[3] + vh + 10 == D[3] then
            local dv = copyVars(D[4]); dv.DrivesW, dv.DrivesH = qw, qh
            local vv = copyVars(V[4]); vv.VoltW, vv.VoltH = vw, vh + 10 + dh
            items[idx['Drives']] = { D[1], Q[2], Q[3], dv }
            items[idx['Voltage Monitoring']] = { V[1], V[2], V[3], vv }
            table.remove(items, q)
        end
    end
    return items
end

-- returns arrangement name, scale, list of {rel, x, y, vars}, slot x/y, own-column list, origin, slot w/h
-- The big arrangements (COLUMNS, and WIDE with 0-3 spare columns) are each scaled to fit the work area; of those that
-- reach 0.65, the one that covers the most of the screen before stretching wins (the closest natural fit). When none
-- does, the richest small arrangement that fits at 0.65 is used. Either way the winner is then stretched at its seam
-- to fill the screen edge to edge.
function X2Deploy.plan(W, H, extra, grow)
    local best, bs, bcover, bitems, bown, bdw = nil, 0, -1, nil, nil, 0
    local function fitScale(dw, h) return math.floor(math.min(W / dw, H / h) * 1000) / 1000 end   -- Scale is saved to 3 places
    local function copy(a)
        local items = {}
        for _, it in ipairs(a.items) do items[#items + 1] = { it[1], it[2], it[3], it[4] } end
        return items, { unpack(a.own or {}) }, a.w
    end
    local function try(name, items, own, dw)
        local a = ARR[name]
        local sc = fitScale(dw, a.h)
        if sc < 0.65 then return end
        local cover = (dw * sc) * (a.h * sc) / (W * H)
        if cover > bcover + 0.001 or (math.abs(cover - bcover) <= 0.001 and sc > bs) then
            best, bs, bcover, bitems, bown, bdw = name, sc, cover, items, own, dw
        end
    end
    for cols = 0, 3 do try('WIDE', wideVariant(ARR.WIDE, cols, extra)) end
    try('COLUMNS', copy(ARR.COLUMNS))
    if not best then
        for _, name in ipairs(SMALL) do
            local a = ARR[name]
            local sc = fitScale(a.w, a.h)
            if sc >= 0.65 or name == SMALL[#SMALL] then
                best, bs = name, sc
                bitems, bown, bdw = copy(a)
                break
            end
        end
    end
    local a = ARR[best]
    bitems = growInto(bitems, grow)
    local ex, ey = math.max(0, math.floor(W / bs - bdw)), math.max(0, math.floor(H / bs - a.h))
    local items, slx, sly, slw, slh = stretch(a, bitems, ex, ey)
    local ox, oy = round((W - (bdw + ex) * bs) / 2), round((H - (a.h + ey) * bs) / 2)
    return best, bs, items, ox + slx * bs, oy + sly * bs, bown, ox, oy, slw, slh
end

-- load the plan on monitor n (work area); mode 'full' or 'game'
-- fresh: a first setup, or X2ui Settings > AUTO LAYOUT: the arrangement exactly as designed, every panel back to ROWS: DEFAULT.
-- Otherwise (setup run again) panels set to EXTENDED stay two rows tall: one takes Quick Launch's place where the
-- arrangement allows (growInto), the rest just grow taller where they are; what they cover is the user's choice.
-- auto: X2ui Settings > AUTO LAYOUT (moves every panel and switches the user layout layer off). Otherwise (Setup's LAUNCH)
-- panels you placed keep their place and size while the layer is on (X2uiUser.lua).
function X2Deploy.launch(n, mode, extra, fresh, auto)
    local R = SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\'
    if not X2User then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiUser.lua'))) end
    if auto then X2User.suspend() end
    local mine = function(rel) return not auto and X2User.placed(rel) end
    local V = SKIN:ReplaceVariables('#@#Variables.inc')
    -- monitor geometry in the units skins are placed in (Rainmeter 4.5 and 5.0, X2uiScreen.lua)
    if not X2Screen then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiScreen.lua'))) end
    local function val(k) return X2Screen.get(k) or 0 end
    local mx, my = val('WORKAREAX@' .. n), val('WORKAREAY@' .. n)
    local W, H = val('WORKAREAWIDTH@' .. n), val('WORKAREAHEIGHT@' .. n)
    if W <= 0 then mx, my, W, H = val('WORKAREAX'), val('WORKAREAY'), val('WORKAREAWIDTH'), val('WORKAREAHEIGHT') end
    -- Values are read from the files, so any skin can run a launch (Setup, X2ui Settings > AUTO LAYOUT).
    local texts = {}
    local function fileVal(key)
        for _, f in ipairs({ V, SKIN:ReplaceVariables('#@#UserSensorInput.inc') }) do
            if not texts[f] then
                local h = io.open(f, 'rb'); local t = h and h:read('*a') or ''; if h then h:close() end
                if t:sub(1, 2) == '\255\254' then t = t:sub(3):gsub('(.)%z', '%1') end
                texts[f] = '\n' .. t
            end
            local v = texts[f]:match('\n[ \t]*' .. key .. '[ \t]*=[ \t]*([^\r\n]*)')
            if v then return v end
        end
        return ''
    end
    -- ROWS: EXTENDED (see growInto, and the panels' own growth below); a fresh layout puts every panel back to DEFAULT
    local ROWVAR = { ['Fan Monitoring'] = { 'FansRows', 'FansH', 'Fans' }, ['Drives'] = { 'DrivesRows', 'DrivesH', 'Drives' },
                     ['Voltage Monitoring'] = { 'VoltRows', 'VoltH', 'Voltage' } }
    local function extended(key) local r = fileVal(key):lower(); return r == 'extended' or r == 'expand' end
    local grow = {}
    for _, rv in pairs(ROWVAR) do
        if fresh then SKIN:Bang('!WriteKeyValue', 'Variables', rv[1], 'default', V) else grow[rv[3]] = extended(rv[1]) end
    end
    local best, s, items, slx, sly, own, ox, oy, slw, slh = X2Deploy.plan(W, H, extra, grow)
    local w = function(k, v) SKIN:Bang('!WriteKeyValue', 'Variables', k, tostring(v), V) end
    -- Game Mode starts from nothing: panels it hid are shown, its restore list and saved places go. Left behind, Master
    -- Control would run Game Mode's way back when it reloads and move Master Control and the row panels (Clock first)
    -- back to where they were before Game Mode: the old arrangement, or the old monitor
    local restore = SKIN:ReplaceVariables('#@#GameModeRestore.txt')
    local rf = io.open(restore, 'r')
    if rf then
        for line in rf:lines() do
            local hid = line:match('^H|(.+)$')
            if hid then SKIN:Bang('!Show', hid) end
        end
        rf:close()
        os.remove(restore)
    end
    w('GMCover', ''); w('GMReturnX', ''); w('GMReturnY', ''); w('GMAuto', 0)
    w('Scale', string.format('%.3f', s)); w('LayoutName', best); w('LayoutMonitor', n); w('GM', 0)
    -- a launch from Setup has nothing to announce: this version's patch notes count as seen (Notes() in X2uiLayout.lua)
    w('NotesSeen', SKIN:GetVariable('Version') or '')
    if fresh then w('QLRows', 'default') end
    w('SlotX', round(mx + slx)); w('SlotY', round(my + sly)); w('SlotFromLayout', 1); w('OwnColumns', table.concat(own, '|'))
    -- every slot skin without a place of its own here follows the new slot the next time it opens (X2uiLayout.lua)
    local isOwn, follow = {}, {}
    for _, r in ipairs(own) do isOwn[r] = true end
    for _, r in ipairs(SLOTSKINS) do if not isOwn[r] and not mine(r) then follow[#follow + 1] = r end end
    w('SlotFollow', table.concat(follow, '|'))
    -- standard sizes first; Game Mode's saved copies (k .. 'Full' / k .. 'Game') are emptied too, or its next toggle would
    -- bring the old monitor's sizes back
    for k, v in pairs(DEFAULTS) do w(k, v); w(k .. 'Full', ''); w(k .. 'Game', '') end
    -- the slot stretched with its arrangement: every slot skin that opens in it takes its size
    for _, r in ipairs(follow) do
        if slw ~= 591 then w(SIZEVAR[r][1], slw) end
        if slh ~= 508 then w(SIZEVAR[r][2], slh) end
    end
    for _, it in ipairs(items) do if it[4] then for k, v in pairs(it[4]) do w(k, v) end end end
    -- EXTENDED panels the arrangement could not give Quick Launch's place to: two rows tall where they are
    for _, it in ipairs(items) do
        local rv = ROWVAR[it[1]]
        if rv and grow[rv[3]] then
            local h = (it[4] and it[4][rv[2]]) or DEFAULTS[rv[2]]
            if h < 300 then w(rv[2], math.max(2 * h + 10, 300)) end
        end
    end
    local wanted = {}
    for _, it in ipairs(items) do wanted[it[1]] = it end
    -- panels you placed keep the size you gave them
    for rel in pairs(X2User.PANELS) do if mine(rel) then X2User.applySize(rel) end end
    for _, rel in ipairs(EVERY) do
        if not wanted[rel] and not mine(rel) then SKIN:Bang('!DeactivateConfig', R .. rel) end
    end
    for _, it in ipairs(items) do
        local cfg = R .. it[1]
        if mine(it[1]) then
            SKIN:Bang('!ActivateConfig', cfg, it[1] .. '.ini')
        else
        SKIN:Bang('!ActivateConfig', cfg, it[1] .. '.ini')
        -- Keep On Screen off first: the skin is still its old monitor's size when it is moved (it only shrinks on the
        -- refresh below), and with it on Windows-edge clamping shoved anything that overhung the screen to the left
        SKIN:Bang('!KeepOnScreen', '0', cfg)
        -- Snap To Edges off too: Rainmeter pulls a skin onto a neighbour's edge when it is moved or resized near one,
        -- and with Windows display scaling (Rainmeter 5.0) its reach covers X2UI's 10 px gaps
        SKIN:Bang('!SnapEdges', '0', cfg)
        local px, py = round(mx + ox + it[2] * s), round(my + oy + it[3] * s)
        X2User.ours(it[1], px, py)
        SKIN:Bang('!Move', tostring(px), tostring(py), cfg)
        end
    end
    SKIN:Bang('!RefreshGroup', 'X2ui')
    if mode == 'game' then SKIN:Bang('[!Delay 1500][!CommandMeasure MeasureGameModeScript "Toggle()" "' .. R .. 'Master Control"]') end
    return best, s
end

return X2Deploy
'''


def build():
    write_text('@Resources/Scripts/X2uiLayout.lua', LAYOUT_LUA)
    import re, extras
    from rm import OUT
    b = open(f'{OUT}/@Resources/Variables.inc', 'rb').read()
    vt = b[2:].decode('utf-16-le') if b[:2] == b'\xff\xfe' else b.decode('utf-8')
    keys = sorted({k for w, h, _, _ in extras.RESIZABLE.values() for k in (w, h) if k})
    defs = []
    for k in keys:
        m = re.search(r'^' + k + r'=(\d+)\s*$', vt, re.M)
        assert m, f'no default for {k} in Variables.inc'
        defs.append(f'{k} = {m.group(1)}')
    sv = ', '.join(f"['{rel}'] = {{ '{w}', '{h}' }}" for rel, (w, h, _, _) in sorted(extras.RESIZABLE.items()))
    write_text('@Resources/Scripts/X2uiDeploy.lua', caps.lua(DEPLOY_LUA).replace('--DEFAULTS--', ', '.join(defs)).replace('--SIZEVARS--', sv))
    check_arrangements(DEPLOY_LUA, dict(re.findall(r'^(\w+)=(\d+)\s*$', vt, re.M)), extras.RESIZABLE)
    write_text('@Resources/Scripts/GameWatch.ps1', GAMEWATCH_PS1)


def check_arrangements(lua, defaults, resizable):
    """every ARR arrangement must tile its w x h: panels inside, none overlapping (the slot may lie on Weather, or anywhere with
    slotOver), and every right / bottom edge either on the edge of the area or 10 from the next panel. Checked as built and
    stretched at its seam (as X2Deploy.plan does), so filling a screen never opens a gap. Fails the build."""
    import re
    i = lua.find('local ARR = {'); j = lua.find('\n}\n', i)
    body = lua[i:j]
    size = {rel: (w, h) for rel, (w, h, _, _) in resizable.items()}
    bad = []

    def tiles(name, W, H, R, slot, over):
        sx, sy, sw, sh = slot
        if not (0 <= sx and sx + sw <= W and 0 <= sy and sy + sh <= H):
            bad.append(f'{name}: slot outside the area')
        if not over and not any(r[1] == sx and r[2] == sy and r[3] == sw and r[4] == sh for r in R):
            bad.append(f'{name}: slot is not on a panel (Weather) and slotOver is not set')
        for a in R:
            if a[1] < 0 or a[2] < 0 or a[1] + a[3] > W or a[2] + a[4] > H:
                bad.append(f'{name}: {a[0]} outside {W}x{H}')
            for b in R:
                if a is b: continue
                if min(a[1] + a[3], b[1] + b[3]) > max(a[1], b[1]) and min(a[2] + a[4], b[2] + b[4]) > max(a[2], b[2]):
                    bad.append(f'{name}: {a[0]} overlaps {b[0]}')
            r, bt = a[1] + a[3], a[2] + a[4]
            if r != W and not any(b[1] == r + 10 and b[2] < bt and b[2] + b[4] > a[2] for b in R):
                bad.append(f'{name}: gap right of {a[0]} (ends {r}, area {W})')
            if bt != H and not any(b[2] == bt + 10 and b[1] < r and b[1] + b[3] > a[1] for b in R):
                bad.append(f'{name}: gap under {a[0]} (ends {bt}, area {H})')

    def stretched(seam, ex, ey):
        def fit(x, y, w, h):
            if x < seam[0] < x + w: w += ex
            elif x >= seam[0]: x += ex
            if y < seam[1] < y + h: h += ey
            elif y >= seam[1]: y += ey
            return x, y, w, h
        return fit

    grown = 0
    for m in re.finditer(r'(\w+) = \{ w = (\d+), h = (\d+), seam = \{ (\d+), (\d+) \}, slot = \{ (\d+), (\d+) \}([^{]*?)items = \{', body):
        k, d = m.end(), 1
        while d:
            d += {'{': 1, '}': -1}.get(body[k], 0); k += 1
        name, W, H = m.group(1), int(m.group(2)), int(m.group(3))
        seam = (int(m.group(4)), int(m.group(5)))
        over = 'slotOver' in m.group(8)
        R = []
        for it in re.finditer(r"\{ '([^']+)', (\d+), (\d+)(?:, \{([^}]*)\})? \}", body[m.end():k - 1]):
            rel, x, y = it.group(1), int(it.group(2)), int(it.group(3))
            o = dict(re.findall(r'(\w+) = (\d+)', it.group(4) or ''))
            wv, hv = size[rel]
            R.append((rel, x, y, int(o.get(wv, defaults[wv])), int(o.get(hv, defaults[hv]))))
        slot = (int(m.group(6)), int(m.group(7)), 591, 508)
        if not (0 < seam[0] < W and 0 < seam[1] < H):
            bad.append(f'{name}: seam outside the area')
        variants = [('', R)]
        # growInto (Lua): Fans down into Quick Launch's place, or Voltage into it and Drives up into Voltage's
        q = next((r for r in R if r[0] == 'Quick Launch'), None)
        fr = next((r for r in R if r[0] == 'Fan Monitoring'), None)
        dr = next((r for r in R if r[0] == 'Drives'), None)
        vr = next((r for r in R if r[0] == 'Voltage Monitoring'), None)
        if q and fr and fr[1] == q[1] and fr[3] == q[3] and fr[2] + fr[4] + 10 == q[2]:
            variants.append((' fans grown', [r for r in R if r not in (q, fr)] + [(fr[0], fr[1], fr[2], fr[3], fr[4] + 10 + q[4])]))
        if q and dr and vr and dr[1] == vr[1] and dr[3] == vr[3] and vr[2] + vr[4] + 10 == dr[2]:
            variants.append((' drives grown', [r for r in R if r not in (q, dr, vr)] + [(vr[0], q[1], q[2], q[3], q[4]), (dr[0], vr[1], vr[2], dr[3], dr[4] + 10 + vr[4])]))
        if q and dr and vr and dr[1] == vr[1] and dr[3] == vr[3] and vr[2] + vr[4] + 10 == dr[2]:
            variants.append((' voltage grown', [r for r in R if r not in (q, dr, vr)] + [(dr[0], q[1], q[2], q[3], q[4]), (vr[0], vr[1], vr[2], vr[3], vr[4] + 10 + dr[4])]))
        if name == 'WIDE':
            grown = len(variants) - 1
        for tag, RR in variants:
            for ex, ey in ((0, 0), (151, 0), (0, 97), (300, 250)):
                f = stretched(seam, ex, ey)
                tiles(f'{name}{tag} +{ex}x{ey}', W + ex, H + ey, [(r[0], *f(*r[1:])) for r in RR], f(*slot), over)
    assert {'WIDE', 'COLUMNS', 'S1536', 'S1366', 'S1280', 'S800'} <= set(re.findall(r'(\w+) = \{ w = ', body)), 'deploy arrangements: one went unchecked'
    assert grown >= 3, 'deploy arrangements: WIDE should allow Fans, Drives and Voltage to grow'
    assert not bad, 'deploy arrangements:\n  ' + '\n  '.join(sorted(set(bad)))
