"""Module Bay and the Patch Notes popup (X2UI 4.0.5).

Module Bay: a window, centred on the suite's monitor, listing every X2UI panel in three groups (telemetry, slot panels,
control). Each cell shows whether the panel is loaded and its size; clicking it loads or unloads the panel (slot panels go
through Master Control, so they open in their slot and come to the front). The padlock in each cell's corner locks the panel
in place or lets it be dragged: the choice is Drag<key> in Variables.inc (0 = locked, the default), which every panel applies
to itself when it loads (front.py) and Module Bay applies at once to a loaded panel. Master Control is the hub and is never
unloaded here. Opened from its Quick Launch button; Game Mode hides it with every other X2UI window.

Patch Notes: the release notes of the installed version (notes/<version>.md, converted at build time), shown once after an
update. Master Control opens it when Version differs from NotesSeen (X2uiLayout.lua, Notes()); CLOSE has Master Control
delete the skin's folder a moment later (RemoveNotes.ps1), so it is gone until the next update brings a new one. Setup's
LAUNCH marks the notes as seen, so a fresh install never shows them."""
import os
import re
from rm import Ini, S, write_text
from common import skin_head, frame, ICON, ROOT, CLOSE
import ui
from crit import add_vars
from extras import shape_icon, RESIZABLE

W, H = 1000, 680

# group, config, label, Drag key, icon (svg)
P = lambda d: f'<path d="{d}"></path>'
MODULES = [
    ('t', 'CPU', 'CPU MONITORING', 'CPU', P('M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3M7 6h10a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1zM10 10h4v4h-4z')),
    ('t', 'GPU', 'GPU MONITORING', 'GPU', P('M2 7h18a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1H2M2 5v14M6 17v2M10 17v2M14 17v2') + '<circle cx="12" cy="12" r="3"></circle>'),
    ('t', 'Critical Monitoring', 'CRITICAL TEMPS', 'Crit', P('M14 14.8V4a2 2 0 0 0-4 0v10.8a4 4 0 1 0 4 0zM12 9v7')),
    ('t', 'Voltage Monitoring', 'VOLTAGE', 'Volt', P('M13 2 4 14h7l-1 8 9-12h-7z')),
    ('t', 'Fan Monitoring', 'FANS', 'Fans', ICON['fan']),
    ('t', 'Drives', 'DRIVES', 'Drives', P('M3 6h18v12H3zM3 11h18M7 15h.01M11 15h6')),
    ('t', 'Network Monitoring', 'NETWORK', 'Net', P('M5 12.5a10 10 0 0 1 14 0M8.5 16a5 5 0 0 1 7 0M2 9a15 15 0 0 1 20 0M12 20h.01')),
    ('t', 'Frames', 'FRAMES', 'Frames', P('M3 4h18v13H3zM8 21h8M12 17v4M7 13l3-4 3 3 4-5')),
    ('t', 'Local AI', 'LOCAL AI', 'AI', P('M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z')),
    ('t', 'System Info', 'SESSION INFO', 'Info', '<circle cx="12" cy="12" r="9"></circle>' + P('M12 11v6M12 7.5h.01')),
    ('s', 'Weather', 'WEATHER', 'Weather', P('M17.5 19a4.5 4.5 0 1 0-1.4-8.8A6 6 0 1 0 6 17.4M8 19h9.5')),
    ('s', 'News', 'NEWS', 'News', P('M4 4h13v16H6a2 2 0 0 1-2-2zM17 8h3v10a2 2 0 0 1-2 2M8 8h5M8 12h5M8 16h3')),
    ('s', 'Clock', 'CLOCK', 'Clock', '<circle cx="12" cy="12" r="9"></circle>' + P('M12 7v5l3 2')),
    ('s', 'Calendar', 'CALENDAR', 'Cal', ICON['calendar']),
    ('s', 'Music', 'MUSIC', 'Music', ICON['music']),
    ('s', 'Process Monitoring', 'PROCESSES', 'Proc', P('M4 6h16M4 12h16M4 18h10')),
    ('s', 'History', 'SENSOR HISTORY', 'Hist', P('M3 3v18h18M7 15l4-4 3 3 5-6')),
    ('c', 'Master Control', 'MASTER CONTROL', 'MC', P('M5 5h14l-7 13zM9 8h6')),
    ('c', 'Quick Launch', 'QUICK LAUNCH', 'QL', P('M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z')),
    ('c', 'X2ui Settings', 'X2UI SETTINGS', 'Settings', ICON['sliders']),
]
GROUPS = [('t', 'TELEMETRY', 'SENSOR PANELS'), ('s', 'SLOT PANELS', 'DOCK BESIDE MASTER CONTROL'), ('c', 'CONTROL', 'SUITE TOOLS')]
DRAG = {rel: key for _g, rel, _l, key, _i in MODULES}     # config -> Drag<key> (front.py applies it on load)
LOCKED_SVG = P('M6 11h12v10H6zM8.5 11V7.5a3.5 3.5 0 0 1 7 0V11')
OPEN_SVG = P('M6 11h12v10H6zM8.5 11V7.5a3.5 3.5 0 0 1 6.8-1.2')
COLS, CW, CH, GAP = 4, (964 - 30) / 4, 68, 10


def chip(ini, name, xr, yc, textvar, fill, col, size=9.5, extra=()):
    """a chip whose right edge is at xr and centre at yc, as wide as its text: the word, then the shape under it"""
    ini.sec(name + 'Bg', 'Meter=Shape', 'X=0', f'Y={S(yc - 9)}',
            f'Shape=Rectangle ({S(xr)}-[{name}:W]-{S(14)}),0,([{name}:W]+{S(14)}),{S(18)},{S(3)} | Fill Color {fill} | StrokeWidth 0',
            'DynamicVariables=1', *extra)
    ini.sec(name, 'Meter=String', 'MeterStyle=sText', f'Text={textvar}', f'X={S(xr - 7)}', f'Y={S(yc)}', 'StringAlign=RightCenter',
            f'FontSize={ui.pt(size)}', 'FontWeight=600', f'FontColor={col}', f'InlineSetting=CharacterSpacing | {S(1.4)} | {S(1.4)}',
            'DynamicVariables=1', 'Group=ChipWord', *extra)
    # draw order: the shape must come first, so move the word after it
    i = ini.lines.index(f'[{name}Bg]')
    j = ini.lines.index(f'[{name}]')
    bg = ini.lines[i:j]
    del ini.lines[i:j]
    k = ini.lines.index(f'[{name}]')
    ini.lines[k:k] = bg
    # the word measures itself before the shape reads its width: the scripts update the ChipWord group first


def bay():
    ini = Ini('X2UI Module Bay\nEvery X2UI panel: click one to load or unload it; its padlock locks it in place or lets it be dragged\n'
              '(Drag<panel> in Variables.inc, 0 = locked). Opened from Quick Launch; hidden in Game Mode.')
    v = ['CloseC=#ControlColor#', 'CountText=', 'LockText=ALL LOCKED', 'LockFill=#ChipOffFill#', 'LockCol=#ChipOffText#']
    skin_head(ini, 'Module Bay', W, H, update=1000, extra_vars=['CClose=#ControlColor#'])
    frame(ini, W, H)
    ui.title(ini, 'MODULE', 'BAY')
    ui.header_icon(ini, 'IconClose', CLOSE, W - 18 - 13, 21, 'CClose', '[!DeactivateConfig]', 'Close', size=16)
    chip(ini, 'MeterLock', W - 18 - 34 - 10, 21, '#LockText#', '#LockFill#', '#LockCol#', size=10)
    ini.sec('MeterCount', 'Meter=String', 'MeterStyle=sText', 'Text=#CountText#', f'Y={S(21)}',
            'StringAlign=RightCenter', f'FontSize={ui.pt(10)}', 'FontWeight=600', 'FontColor=#ChipOffText#', 'DynamicVariables=1',
            # left of the lock chip
            f'X=({S(W - 18 - 34 - 10)}-[MeterLock:W]-{S(14)}-{S(16)})', f'InlineSetting=CharacterSpacing | {S(1.4)} | {S(1.4)}')
    ui.rule(ini, 'HeadRule', 0, 51.5, W)
    y = 66
    i = 0
    for g, title, note in GROUPS:
        ini.sec(f'Group{g}', 'Meter=String', 'MeterStyle=sLabel', f'Text={title}', f'X={S(18)}', f'Y={S(y + 6)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(11)}', 'FontWeight=600', 'FontColor=#TitleColor#', f'InlineSetting=CharacterSpacing | {S(2.2)} | {S(2.2)}')
        # the note starts 16 px after the heading's measured right edge (R), whatever the font draws
        ini.sec(f'Group{g}Note', 'Meter=String', 'MeterStyle=sLabel', f'Text={note}', f'X={S(16)}R', f'Y={S(y + 6)}',
                'StringAlign=LeftCenter', f'FontSize={ui.pt(10)}')
        y += 20
        items = [m for m in MODULES if m[0] == g]
        for n, (_g, rel, label, key, svg) in enumerate(items):
            i += 1
            r, c = divmod(n, COLS)
            x0, y0 = 18 + c * (CW + GAP), y + r * (CH + GAP)
            ini.sec(f'Cell{i}', 'Meter=Shape', f'X={S(x0)}', f'Y={S(y0)}',
                    f'Shape=Rectangle {S(.5)},{S(.5)},{S(CW - 1)},{S(CH - 1)},{S(4)} | Fill Color [#C{i}Bg] | StrokeWidth {S(1)} | Stroke Color [#C{i}Bd]',
                    'DynamicVariables=1', f'LeftMouseUpAction=[!CommandMeasure MeasureBay "Toggle({i})"]',
                    f'MouseOverAction=[!CommandMeasure MeasureBay "Hover({i}, 1)"]', f'MouseLeaveAction=[!CommandMeasure MeasureBay "Hover({i}, 0)"]',
                    f'ToolTipText=[#C{i}Tip]', comment=f'---------- {label.lower()}')
            shape_icon(ini, f'Icon{i}', svg, x0 + 13, y0 + 23, 22, f'[#C{i}Ic]', sw=1.6)
            ini.sec(f'Name{i}', 'Meter=String', 'MeterStyle=sText', f'Text={label}', f'X={S(x0 + 47)}', f'Y={S(y0 + 23)}', 'StringAlign=LeftCenter',
                    f'FontSize={ui.pt(11.5)}', 'FontWeight=600', f'FontColor=[#C{i}Nm]', f'W={S(CW - 47 - 36)}', f'H={S(18)}', 'ClipString=1',
                    f'InlineSetting=CharacterSpacing | {S(1.3)} | {S(1.3)}')
            ini.sec(f'Sub{i}', 'Meter=String', 'MeterStyle=sText', f'Text=[#C{i}Sub]', f'X={S(x0 + 47)}', f'Y={S(y0 + 47)}', 'StringAlign=LeftCenter',
                    f'FontSize={ui.pt(9.5)}', f'FontColor=[#C{i}Sb]', f'W={S(CW - 47 - 70)}', f'H={S(16)}', 'ClipString=1',
                    f'InlineSetting=CharacterSpacing | {S(1.2)} | {S(1.2)}')
            chip(ini, f'Chip{i}', x0 + CW - 10, y0 + 47, f'[#C{i}Chip]', f'[#C{i}CF]', f'[#C{i}CT]', size=9)
            # the padlock: its own button over the cell's corner
            lx, ly = x0 + CW - 30, y0 + 6
            ini.sec(f'Lock{i}', 'Meter=Shape', f'X={S(lx)}', f'Y={S(ly)}',
                    f'Shape=Rectangle 0,0,{S(24)},{S(24)},{S(3)} | Fill Color [#C{i}LF] | StrokeWidth 0', 'DynamicVariables=1',
                    f'LeftMouseUpAction=[!CommandMeasure MeasureBay "Lock({i})"]', f'ToolTipText=[#C{i}LTip]',
                    f'MouseOverAction=[!CommandMeasure MeasureBay "LockHover({i}, 1)"]', f'MouseLeaveAction=[!CommandMeasure MeasureBay "LockHover({i}, 0)"]')
            shape_icon(ini, f'LockC{i}', LOCKED_SVG, lx + 5.5, ly + 5.5, 13, f'[#C{i}LC]', sw=2, extra=[f'Hidden=[#C{i}Free]'])
            shape_icon(ini, f'LockO{i}', OPEN_SVG, lx + 5.5, ly + 5.5, 13, f'[#C{i}LC]', sw=2, extra=[f'Hidden=(1-[#C{i}Free])'])
            v += [f'C{i}{k}=' for k in ('Sub', 'Chip', 'Tip', 'LTip')]
            v += [f'C{i}Bg=0,0,0,1', f'C{i}Bd=#BoxColor#', f'C{i}Ic=#DimColor#', f'C{i}Nm=#DimColor#', f'C{i}Sb=#DimColor#', f'C{i}CF=#ChipOffFill#',
                  f'C{i}CT=#ChipOffText#', f'C{i}LF=0,0,0,1', f'C{i}LC=#LabelColor#', f'C{i}Free=0']
        rows = (len(items) + COLS - 1) // COLS
        y += rows * CH + (rows - 1) * GAP + 14
    ui.rule(ini, 'FootRule', 0, H - 62.5, W)
    # MANUAL at the left: opens the Manual skin (manual.py) and closes Module Bay (two Stay topmost windows: Rainmeter decides
    # which is in front, so Module Bay steps aside), the hint after it, clipped short of the buttons on the right
    btn_left = W - 18 - sum(ui.chip_w(t) + 10 for t in ('DONE', 'LOAD ALL', 'LOCK ALL'))
    mw = ui.chip_w('MANUAL')
    _, a = ui.button(ini, 'BtnManual', 18, H - 46, 'MANUAL', f'[!ActivateConfig "{ROOT}\\Manual" "Manual.ini"][!DeactivateConfig]', w=mw, lit=False)
    v.append(a)
    ui.set_key(ini, 'BtnManualText', 'FontColor', '#HeaderColor#')
    ini.sec('MeterHint', 'Meter=String', 'MeterStyle=sLabel', 'Text=CLICK A PANEL TO LOAD OR UNLOAD IT  ·  ITS PADLOCK TOGGLES DRAGGING',
            f'X={S(18 + mw + 14)}', f'Y={S(H - 31)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(10)}',
            f'W={S(btn_left - (18 + mw + 14) - 14)}', f'H={S(18)}', 'ClipString=1')
    bx = W - 18
    for name, text, act, lit in (('BtnDone', 'DONE', '[!DeactivateConfig]', True),
                                 ('BtnLoadAll', 'LOAD ALL', '[!CommandMeasure MeasureBay "LoadAll()"]', False),
                                 ('BtnLockAll', 'LOCK ALL', '[!CommandMeasure MeasureBay "LockAll()"]', False)):
        w = ui.chip_w(text)
        bx -= w
        _, a = ui.button(ini, name, bx, H - 46, text, act, w=w, lit=lit)
        v.append(a)
        if not lit:
            ui.set_key(ini, name + 'Text', 'FontColor', '#HeaderColor#')
        bx -= 10
    spec = '|'.join(f'{g};{rel};{key};{(RESIZABLE.get(rel) or ("", ""))[0] or ""};{(RESIZABLE.get(rel) or ("", ""))[1] or ""}' for g, rel, _l, key, _i in MODULES)
    ini.sec('MeasureBay', 'Measure=Script', 'ScriptFile=#@#Scripts\\ModuleBay.lua', f'Modules={spec}', f'WinW={W}', f'WinH={H}', 'UpdateDivider=2',
            comment='which panels are loaded (Rainmeter.ini), every 2 s; toggles, locks')
    add_vars(ini, v)
    ini.write('Skins/Module Bay/Module Bay.ini')
    write_text('@Resources/Scripts/ModuleBay.lua', BAY_LUA.replace('@CENTRE@\n', CENTRE_LUA))


CENTRE_LUA = r'''-- centre this window on the suite's monitor (LayoutMonitor), in the units skins are placed in (Rainmeter 4.5 and 5.0:
-- X2uiScreen.lua, the same geometry the layout uses); WinW/WinH are the window's unscaled size, set by bay.py
local function centre()
    if not X2Screen then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiScreen.lua'))) end
    local n = SKIN:GetVariable('LayoutMonitor') or ''; if n == '' then n = '1' end
    local function g(k) return X2Screen.get(k .. '@' .. n) end
    local x, y, w, h = g('WORKAREAX'), g('WORKAREAY'), g('WORKAREAWIDTH'), g('WORKAREAHEIGHT')
    if not w or w <= 0 then  -- that monitor is gone: the primary one
        x, y, w, h = X2Screen.get('WORKAREAX'), X2Screen.get('WORKAREAY'), X2Screen.get('WORKAREAWIDTH'), X2Screen.get('WORKAREAHEIGHT')
    end
    local s = tonumber(SKIN:ReplaceVariables('#Scale#')) or 1
    local ww, wh = (tonumber(SELF:GetOption('WinW', '0')) or 0) * s, (tonumber(SELF:GetOption('WinH', '0')) or 0) * s
    -- free-floating windows (Module Bay, Patch Notes, Manual): centred when they open, always draggable, never drag-locked
    SKIN:Bang('!SnapEdges', '0'); SKIN:Bang('!Draggable', '1')
    SKIN:Bang('!Move', tostring(math.floor((x or 0) + ((w or 1920) - ww) / 2)), tostring(math.floor((y or 0) + ((h or 1080) - wh) / 2)))
    SKIN:Bang('!ZPos', '2')  -- Stay topmost: above everything, the one exception to On desktop
end
'''


BAY_LUA = r'''-- ModuleBay.lua (X2UI 4): the Module Bay window (bay.py). Option Modules: group;config;dragkey;widthvar;heightvar | ...
local MODS, ROOT, VARS, MC = {}, '', '', ''
local on, free, hover, lhover = {}, {}, {}, {}
@CENTRE@
local SLOT = { Weather = 1, News = 1, ['Process Monitoring'] = 1, Calendar = 1, Clock = 1, Music = 1, History = 1 }
local pending = 0      -- updates to wait before reading Rainmeter.ini again after a toggle (it is written a moment later)

local function v(k) return SKIN:GetVariable(k) or '' end
local function set(k, x) SKIN:Bang('!SetVariable', k, x) end
local function num(s) local r = SKIN:ReplaceVariables(s); return tonumber(r) or tonumber(SKIN:ParseFormula(r)) or tonumber(SKIN:ParseFormula('(' .. r .. ')')) end

-- which X2UI panels are loaded, from Rainmeter.ini (UTF-16: the zero bytes are dropped to read it)
local function readActive()
    local f = io.open(SKIN:ReplaceVariables('#SETTINGSPATH#') .. 'Rainmeter.ini', 'rb')
    local act = {}
    if not f then return act end
    local text = f:read('*all'); f:close()
    if text:byte(1) == 255 and text:byte(2) == 254 then text = text:sub(3):gsub('%z', '') end
    local cur
    for line in text:gmatch('[^\r\n]+') do
        local sec = line:match('^%[(.+)%]%s*$')
        if sec then cur = sec:lower()
        elseif cur then
            local n = line:match('^%s*Active%s*=%s*(%d+)')
            if n then act[cur] = tonumber(n) > 0 end
        end
    end
    return act
end

local function cfg(m) return ROOT .. m.rel end

local function draw()
    local loaded, loose = 0, 0
    for i, m in ipairs(MODS) do
        local isOn, isFree, locked = on[i], free[i], m.rel == 'Master Control'
        if isOn then loaded = loaded + 1 end
        if isFree then loose = loose + 1 end
        local c = 'C' .. i
        local h = hover[i]
        if locked then
            set(c .. 'Bg', '#ChipOnFill#,160'); set(c .. 'Bd', '#TitleColor#,140'); set(c .. 'Ic', '#TitleColor#'); set(c .. 'Nm', '#ValueColor#')
            set(c .. 'Sb', '#LabelColor#'); set(c .. 'Chip', 'LOCKED'); set(c .. 'CF', '#TitleColor#,45'); set(c .. 'CT', '#TitleColor#')
            set(c .. 'Sub', 'THE HUB'); set(c .. 'Tip', 'Master Control is the hub: it stays loaded')
        elseif isOn then
            set(c .. 'Bg', '#ChipOnFill#,160'); set(c .. 'Bd', h and '#ControlColor#' or '#BoxColor#,110'); set(c .. 'Ic', '#HeaderColor#')
            set(c .. 'Nm', '#ValueColor#'); set(c .. 'Sb', '#LabelColor#'); set(c .. 'Chip', 'ON'); set(c .. 'CF', '#ChipOnFill#'); set(c .. 'CT', '#ChipOnText#')
            local w, hh = m.wv ~= '' and num('#' .. m.wv .. '#'), m.hv ~= '' and num('#' .. m.hv .. '#')
            set(c .. 'Sub', (w and hh) and (math.floor(w + .5) .. ' × ' .. math.floor(hh + .5)) or 'LOADED')
            set(c .. 'Tip', 'Click to unload')
        else
            set(c .. 'Bg', '0,0,0,1'); set(c .. 'Bd', h and '#ControlColor#' or '#BoxColor#,60'); set(c .. 'Ic', '#DimColor#')
            set(c .. 'Nm', '#DimColor#'); set(c .. 'Sb', '#DimColor#'); set(c .. 'Chip', 'OFF'); set(c .. 'CF', '#ChipOffFill#'); set(c .. 'CT', '#ChipOffText#')
            set(c .. 'Sub', 'NOT LOADED'); set(c .. 'Tip', 'Click to load')
        end
        local lh = lhover[i]
        set(c .. 'Free', isFree and '1' or '0')
        set(c .. 'LC', isFree and '#TertiaryColor#' or (lh and '#ControlColor#' or '#LabelColor#'))
        set(c .. 'LF', isFree and '#ChipOnFill#' or (lh and '#ChipOnFill#' or '0,0,0,1'))
        set(c .. 'LTip', isFree and 'Draggable: click to lock it in place' or 'Locked in place: click to let it be dragged')
    end
    set('CountText', loaded .. ' OF ' .. #MODS .. ' LOADED')
    set('LockText', loose > 0 and (loose .. ' DRAGGABLE') or 'ALL LOCKED')
    set('LockFill', loose > 0 and '#ChipOnFill#' or '#ChipOffFill#')
    set('LockCol', loose > 0 and '#TertiaryColor#' or '#ChipOffText#')
    SKIN:Bang('!UpdateMeterGroup', 'ChipWord'); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

local function read()
    local act = readActive()
    for i, m in ipairs(MODS) do on[i] = act[cfg(m):lower()] == true end
end

function Initialize()
    ROOT = v('ROOTCONFIG') .. '\\Skins\\'
    MC = ROOT .. 'Master Control'
    VARS = SKIN:ReplaceVariables('#@#Variables.inc')
    for item in (SELF:GetOption('Modules', '') .. '|'):gmatch('([^|]*)|') do
        local g, rel, key, wv, hv = item:match('^([^;]*);([^;]*);([^;]*);([^;]*);(.*)$')
        if g then MODS[#MODS + 1] = { group = g, rel = rel, key = key, wv = wv, hv = hv } end
    end
    for i, m in ipairs(MODS) do free[i] = v('Drag' .. m.key) == '1' end
    read()
    centre()  -- a window: centred on the suite's monitor, in front, not draggable
    draw()
end

function Update()
    if pending > 0 then pending = pending - 1; return 0 end
    local before = {}
    for i = 1, #MODS do before[i] = on[i] end
    read()
    for i = 1, #MODS do if before[i] ~= on[i] then draw(); break end end
    return 0
end

local function open(i, want)
    local m = MODS[i]
    if m.rel == 'Master Control' or on[i] == want then return end
    local c = cfg(m)
    if SLOT[m.rel] then
        -- through Master Control: it opens in its slot and comes to the front, or closes
        SKIN:Bang('!CommandMeasure', 'MeasureGameModeScript', "ToggleSlot('" .. m.rel .. "', '" .. m.rel .. ".ini')", MC)
    elseif want then
        SKIN:Bang('!ActivateConfig', c, m.rel .. '.ini')
    else
        SKIN:Bang('!DeactivateConfig', c)
    end
    on[i] = want
    pending = 2
end

function Toggle(i) i = tonumber(i); if MODS[i] then open(i, not on[i]); draw() end end
function LoadAll() for i = 1, #MODS do open(i, true) end; draw() end
function Hover(i, h) hover[tonumber(i)] = tonumber(h) == 1; draw() end
function LockHover(i, h) lhover[tonumber(i)] = tonumber(h) == 1; draw() end

local function setFree(i, f)
    local m = MODS[i]
    free[i] = f
    local x = f and '1' or '0'
    SKIN:Bang('!WriteKeyValue', 'Variables', 'Drag' .. m.key, x, VARS)
    set('Drag' .. m.key, x)
    if on[i] then SKIN:Bang('!Draggable', x, cfg(m)); SKIN:Bang('!SetVariable', 'Drag' .. m.key, x, cfg(m)) end
end
function Lock(i) i = tonumber(i); if MODS[i] then setFree(i, not free[i]); draw() end end
function LockAll() for i = 1, #MODS do if free[i] then setFree(i, false) end end; draw() end
'''


# ======================================================================================= PATCH NOTES
NW, NH = 760, 620


def notes_text(version):
    """notes/<version>.md -> the popup's text: headings in capitals, '■' bullets, nested '–' points, markup removed"""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, 'notes', f'{version}.md')
    if not os.path.exists(path):
        return f'Notes for {version} are on the release page.'
    out = []
    for raw in open(path, encoding='utf-8').read().splitlines():
        line = raw.rstrip()
        if re.match(r'^##\s', line):              # the title: the header already says it
            continue
        m = re.match(r'^###\s+(.*)$', line)
        if m:
            if out and out[-1] != '':
                out.append('')
            out.append(m.group(1).strip().upper())
            continue
        line = line.replace('**', '').replace('`', '')
        m = re.match(r'^(\s*)-\s+(.*)$', line)
        if m:
            out.append(('        –  ' if m.group(1) else '■  ') + m.group(2))
            continue
        out.append(line.strip())
    while out and out[0] == '':
        out.pop(0)
    while out and out[-1] == '':
        out.pop()
    # paragraphs: one blank line between blocks; Rainmeter wants the line breaks as #CRLF#
    # [x] would read as a measure or meter reference: escaped, it shows as written
    out = [re.sub(r'\[([^\[\]]*)\]', r'[*\1*]', o) for o in out]
    text = '#CRLF#'.join(out)
    return text, [o for o in out if re.match(r'^[A-Z][A-Z ]+$', o)]


def patch_notes():
    from foundation import VERSION
    res = notes_text(VERSION)
    text, heads = res if isinstance(res, tuple) else (res, [])
    ini = Ini('X2UI Patch Notes\nShown once after an update (Master Control opens it when Version differs from NotesSeen). CLOSE removes this skin\n'
              'until the next update brings a new one.')
    skin_head(ini, 'Patch Notes', NW, NH, update=1000, extra_vars=['CClose=#ControlColor#', 'NotesY=0'])
    frame(ini, NW, NH)
    ui.title(ini, 'PATCH', 'NOTES')
    close = (f'[!CommandMeasure MeasureNotesDel "Run" "#ROOTCONFIG#\\Skins\\Master Control"][!DeactivateConfig]')
    ui.header_icon(ini, 'IconClose', CLOSE, NW - 18 - 13, 21, 'CClose', close, 'Close', size=16)
    chip(ini, 'MeterVer', NW - 18 - 34 - 10, 21, f'X2UI {VERSION}', '#ChipOnFill#', '#ChipOnText#', size=10)
    ui.rule(ini, 'HeadRule', 0, 51.5, NW)
    top, bottom = 66, NH - 62
    # the text scrolls inside a box (Container): mouse wheel anywhere over it. A container is never drawn; its alpha masks what it
    # holds, so it must be opaque (a near-transparent fill hides the text)
    ini.sec('MeterNotesBox', 'Meter=Shape', f'X={S(18)}', f'Y={S(top)}', f'Shape=Rectangle 0,0,{S(NW - 36)},{S(bottom - top - 10)} | Fill Color 255,255,255,255 | StrokeWidth 0',
            'MouseScrollUpAction=[!CommandMeasure MeasureNotes "Scroll(-1)"]', 'MouseScrollDownAction=[!CommandMeasure MeasureNotes "Scroll(1)"]')
    pat = '|'.join(re.escape(h) for h in heads) or 'ADDED|FIXED|CHANGED|UPDATING'
    ini.sec('MeterNotes', 'Meter=String', 'MeterStyle=sText', 'Container=MeterNotesBox', f'Text={text}', 'X=0', 'Y=#NotesY#',
            f'W={S(NW - 36 - 14)}', 'ClipString=2', 'MouseScrollUpAction=[!CommandMeasure MeasureNotes "Scroll(-1)"]', 'MouseScrollDownAction=[!CommandMeasure MeasureNotes "Scroll(1)"]', f'FontSize={ui.pt(12.5)}', 'FontColor=#HeaderColor#', 'DynamicVariables=1',
            f'InlinePattern=(?m)^({pat})\\r?$', 'InlineSetting=Color | #TitleColor#',
            f'InlinePattern2=(?m)^({pat})\\r?$', 'InlineSetting2=Weight | 600',
            f'InlinePattern3=(?m)^({pat})\\r?$', f'InlineSetting3=CharacterSpacing | {S(2.2)} | {S(2.2)}',
            'InlinePattern4=(?m)^■  ([^:]{1,60}:)', 'InlineSetting4=Color | #ValueColor#',
            'InlinePattern5=(?m)^■  ([^:]{1,60}:)', 'InlineSetting5=Weight | 600',
            'InlinePattern6=(?m)^(■)', 'InlineSetting6=Color | #TitleColor#')
    ui.rule(ini, 'FootRule', 0, NH - 62.5, NW)
    ini.sec('MeterHint', 'Meter=String', 'MeterStyle=sLabel', 'Text=SCROLL FOR MORE  ·  CLOSING REMOVES THESE NOTES UNTIL THE NEXT UPDATE',
            f'X={S(18)}', f'Y={S(NH - 31)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(10)}',
            f'W={S(NW - 18 - ui.chip_w("CLOSE") - 18 - 14)}', f'H={S(18)}', 'ClipString=1')
    _, a = ui.button(ini, 'BtnClose', NW - 18 - ui.chip_w('CLOSE'), NH - 46, 'CLOSE', close, w=ui.chip_w('CLOSE'))
    ini.sec('MeasureNotes', 'Measure=Script', 'ScriptFile=#@#Scripts\\PatchNotes.lua', f'BoxH={S(bottom - top - 10)}', f'WinW={NW}', f'WinH={NH}')
    add_vars(ini, [a])
    ini.write('Skins/Patch Notes/Patch Notes.ini')
    write_text('@Resources/Scripts/PatchNotes.lua', NOTES_LUA.replace('@CENTRE@\n', CENTRE_LUA))
    write_text('@Resources/Scripts/RemoveNotes.ps1', REMOVE_PS1)


NOTES_LUA = r'''-- PatchNotes.lua (X2UI 4): centre the Patch Notes window on the suite's monitor and scroll its text.
local y, step = 0, 0
local function num(s) local r = SKIN:ReplaceVariables(s); return tonumber(r) or tonumber(SKIN:ParseFormula(r)) or tonumber(SKIN:ParseFormula('(' .. r .. ')')) end
@CENTRE@
function Initialize()
    local s = tonumber(SKIN:ReplaceVariables('#Scale#')) or 1
    step = 60 * s
    centre()
end
function Scroll(d)
    local m = SKIN:GetMeter('MeterNotes')
    local h = m and m:GetH() or 0
    local box = num(SELF:GetOption('BoxH', '0')) or 0
    y = math.max(math.min(0, box - h), math.min(0, y - d * step))
    SKIN:Bang('!SetVariable', 'NotesY', tostring(math.floor(y)))
    SKIN:Bang('!UpdateMeter', 'MeterNotes'); SKIN:Bang('!Redraw')
end
function Update() return 0 end
'''

REMOVE_PS1 = r'''# RemoveNotes.ps1 (X2UI 4): Master Control runs this when the Patch Notes window closes. It waits a moment (the skin has
# just been unloaded) and removes Skins\Patch Notes; the next update brings a new one.
param([Parameter(Mandatory = $true)][string]$Root)
$Root = [IO.Path]::GetFullPath($Root.Trim().Trim('"')).TrimEnd('\')
$dir = Join-Path $Root 'Skins\Patch Notes'
Start-Sleep -Seconds 2
if ((Split-Path $dir -Leaf) -eq 'Patch Notes' -and (Test-Path -LiteralPath (Join-Path $dir 'Patch Notes.ini'))) {
    Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction SilentlyContinue
}
'''


def build():
    bay()
    patch_notes()
