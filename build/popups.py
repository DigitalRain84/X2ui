"""Critical Monitoring popups: the alert (opened by Critical Monitoring or Voltage Monitoring) and Alert Settings."""
from rm import Ini, S, write_text
from common import skin_head, ICON, ROOT, CLOSE, BELL
import ui
import caps
from crit import add_vars
from panels import F, fix_key

W = 575
REG = ['Measure=Registry', 'RegHKey=HKEY_CURRENT_USER', 'RegKey=SOFTWARE\\HWiNFO64\\VSB']
WARN = '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"></path><path d="M12 9v4M12 17h.01"></path>'
BELLOFF = ('<path d="M8.7 3A6 6 0 0 1 18 8a21.3 21.3 0 0 0 .6 5"></path><path d="M17 17H3s3-2 3-9a4.67 4.67 0 0 1 .3-1.7"></path>'
           '<path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"></path><path d="M2 2l20 20"></path>')


def frame(ini, border='#FrameColor#'):
    ini.sec('MeasureFrostedGlass', 'Measure=Plugin', 'Plugin=FrostedGlass', 'Type=#Effect#', 'Corner=Round', 'BorderVisible=0', 'DarkMode=1', 'UpdateDivider=-1')
    ini.sec('MeterFrame', 'Meter=Shape',
            f'Shape=Rectangle {S(1)},{S(1)},{F("#CritW#-2")},{F("#CritH#-2")},{S(8)} | Fill Color #BGColor#,#Opacity# | StrokeWidth 0',
            f'Shape2=Rectangle {S(1)},{S(1)},{F("#CritW#-2")},{F("#CritH#-2")},{S(8)} | Fill Color #PanelColor#,235 | StrokeWidth {S(2)} | Stroke Color {border}',
            'DynamicVariables=1', 'UpdateDivider=-1')


def close_btn(ini, x, y, action='[!DeactivateConfig]'):
    ui.header_icon(ini, 'IconClose', CLOSE, x, y, 'CClose', action, 'Close', size=16, box=26, sw=1.8)


# ============================================================================ alert popup
def alert():
    ini = Ini('X2UI critical alert\nOpens over Critical Monitoring when a temperature passes its max (Critical Monitoring) or a rail leaves its\n'
              'range (Voltage Monitoring), for 3 updates in a row. The alert sound (AlertSound in Variables.inc) loops until\n'
              'you dismiss or mute it, or every reading is back in range. Logic: @Resources\\Scripts\\AlertPopup.lua.')
    skin_head(ini, 'Critical Alert', W, 826,
              extra_vars=[*[f'CritTemp{k}{m}=' for k in range(1, 14) for m in ('', 'Min', 'Max')], *[f'Sensor{k}AlarmEnabled=0' for k in range(1, 14)],
                          *[f'VoltSlot{k}{m}=' for k in range(1, caps.RAILS + 1) for m in ('', 'Min', 'Max', 'Base', 'BaseID', 'Nom')], *[f'VoltSlot{k}Set=0' for k in range(1, caps.RAILS + 1)],
                          '@Include5=#@#UserSensorInput.inc', 'CClose=#ControlColor#', 'AlertMsg=', 'SoundText=MUTE', 'Deg=°'],
              rain=['; the looping alert sound belongs to Rainmeter, not the skin: stop it however the popup closes', 'OnCloseAction=[PlayStop]'])
    frame(ini, '#AlertColor#')
    for k in range(1, 14):
        ini.sec(f'MeasureC{k}', *REG, f'RegValue=ValueRaw#CritTemp{k}#')
        ini.sec(f'MeasureCName{k}', *REG, f'RegValue=Label#CritTemp{k}#', 'Substitute="(":"",")":"","_":" "', 'UpdateDivider=30')
    for k in range(1, caps.RAILS + 1):
        ini.sec(f'MeasureV{k}', *REG, f'RegValue=ValueRaw#VoltSlot{k}#')
        ini.sec(f'MeasureVName{k}', *REG, f'RegValue=Label#VoltSlot{k}#', 'UpdateDivider=30')
    ini.sec('MeasureAlert', 'Measure=Script', 'ScriptFile=#@#Scripts\\AlertPopup.lua', 'Cards=2', 'Rows=18')

    shapes = __import__('svg2rm').icon_shapes(WARN, 0, 0, 20, '#AlertColor#', sw=1.8, name='Warn')
    ini.sec('IconWarn', 'Meter=Shape', f'X={S(20)}', f'Y={S(13)}', *[f'Shape{"" if i == 0 else i + 1}={s}' for i, s in enumerate(shapes[0])],
            *[f'{a}={b}' for a, b in shapes[1].items()], 'DynamicVariables=1')
    ini.sec('MeterTitle', 'Meter=String', 'MeterStyle=sTitle', 'Text=CRITICAL ALERT', f'X={S(50)}', f'Y={S(23)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(14)}', 'FontColor=#AlertColor#')
    close_btn(ini, 542, 23, '[!CommandMeasure MeasureAlert "Dismiss()"]')
    ini.sec('MeterMsg', 'Meter=String', 'MeterStyle=sText', 'Text=#AlertMsg#', f'X={S(20)}', f'Y={S(48)}', f'W={S(535)}', f'H={S(42)}', 'ClipString=2',
            f'FontSize={ui.pt(14)}')
    for c in (1, 2):
        y = 100 + (c - 1) * 123
        g = f'Group=Card{c}'
        ini.sec(f'Card{c}Box', 'Meter=Shape', f'X={S(20)}', f'Y={S(y)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(534)},{S(110)},{S(4)} | Fill Color #AlertColor#,14 | StrokeWidth {S(1)} | Stroke Color #AlertColor#',
                'DynamicVariables=1', g, 'Hidden=1', comment=f'---------- alert card {c}')
        ini.sec(f'Card{c}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Card{c}Name]', f'X={S(35)}', f'Y={S(y + 13)}', f'FontSize={ui.pt(12)}',
                f'W={S(400)}', f'H={S(16)}', 'ClipString=1', g, 'Hidden=1')
        ini.sec(f'Card{c}Time', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Card{c}Time]', f'X={S(540)}', f'Y={S(y + 13)}', 'StringAlign=Right',
                f'FontSize={ui.pt(12)}', g, 'Hidden=1')
        ini.sec(f'Card{c}Val', 'Meter=String', 'MeterStyle=sValue', f'Text=[#Card{c}Val][#Card{c}Unit]', f'X={S(35)}', f'Y={S(y + 31)}',
                f'FontSize={ui.pt(40)}', 'FontColor=#AlertColor#', 'InlinePattern2=[^0-9.\\-]+$', f'InlineSetting2=Size | {ui.pt(16)}', g, 'Hidden=1')
        ini.sec(f'Card{c}Limit', 'Meter=String', 'MeterStyle=sText', f'Text=[#Card{c}Limit]', f'X={S(540)}', f'Y={S(y + 57)}', 'StringAlign=Right',
                f'FontSize={ui.pt(13)}', 'InlinePattern2=^\\S+', 'InlineSetting2=Color | #LabelColor#', g, 'Hidden=1')
        from panels import fill_bar_shapes, dev_bar_shapes
        ini.sec(f'Card{c}Fill', 'Meter=Shape', f'X={S(35)}', f'Y={S(y + 84)}', *fill_bar_shapes('505', 14, f'[#Card{c}F]'), 'DynamicVariables=1',
                f'Group=Card{c}Fill', 'Hidden=1')
        ini.sec(f'Card{c}Dev', 'Meter=Shape', f'X={S(35)}', f'Y={S(y + 84)}', *dev_bar_shapes('505', 14, f'[#Card{c}D]'), 'DynamicVariables=1',
                f'Group=Card{c}Dev', 'Hidden=1')
    ini.sec('MeterListHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=#ListHead#', f'X={S(20)}', f'Y={S(346)}', f'FontSize={ui.pt(11)}', 'Group=ListHead')
    ui.rule(ini, 'MeterListRule', 20, 364, 535)
    for i in range(18):
        r, c = i % 9, i // 9
        x, y = 20 + c * 276.5, 368 + r * 28
        g = f'Group=Row{i}'
        ini.sec(f'Row{i}Dot', 'Meter=Shape', f'X={S(x)}', f'Y={S(y + 11)}', f'Shape=Ellipse {S(3)},{S(3)},{S(3)} | Fill Color [#Row{i}Col] | StrokeWidth 0',
                'DynamicVariables=1', g, 'Hidden=1')
        ini.sec(f'Row{i}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Row{i}Name]', f'X={S(x + 14)}', f'Y={S(y + 6.5)}', f'FontSize={ui.pt(11)}',
                f'W={S(180)}', f'H={S(15)}', 'ClipString=1', g, 'Hidden=1')
        ini.sec(f'Row{i}Val', 'Meter=String', 'MeterStyle=sValue', f'Text=[#Row{i}Val]', f'X={S(x + 258.5)}', f'Y={S(y + 5.5)}', 'StringAlign=Right',
                f'FontSize={ui.pt(13)}', 'FontWeight=600', g, 'Hidden=1')
        if r < 8:
            ui.rule(ini, f'Row{i}Rule', x, y + 28, 258.5, group=f'Row{i}', hidden=1)
    # sound + buttons, pinned to the bottom of the panel
    ini.sec('MeterSoundHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=SOUND', f'X={S(20)}', f'Y={F("#CritH#-126")}', f'FontSize={ui.pt(11)}')
    ini.sec('MeterSoundRule', 'Meter=Shape', f'X={S(20)}', f'Y={F("#CritH#-108")}', f'Shape=Line 0,0,{S(535)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
            'DynamicVariables=1')
    ini.sec('MeterSoundLab', 'Meter=String', 'MeterStyle=sLabel', 'Text=ALERT SOUND', f'X={S(20)}', f'Y={F("#CritH#-86")}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(12)}')
    ini.sec('MeterSoundName', 'Meter=String', 'MeterStyle=sText', 'Text=#AlertSoundName#', f'X={S(470)}', f'Y={F("#CritH#-86")}', 'StringAlign=RightCenter',
            f'FontSize={ui.pt(13)}', 'ToolTipText=Change it with ALERT SOUND at the bottom of Alert Settings')
    ini.sec('MeterBtnRule', 'Meter=Shape', f'X={S(20)}', f'Y={F("#CritH#-56")}', f'Shape=Line 0,0,{S(535)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
            'DynamicVariables=1')
    v = []
    _, a = ui.button(ini, 'BtnMute', 482, 0, 'MUTE', '[!CommandMeasure MeasureAlert "Mute()"]', w=73, text_var='#SoundText#'); v.append(a)
    _, a = ui.button(ini, 'BtnSettings', 20, 0, 'ALERT SETTINGS', f'[!WriteKeyValue Variables PageAlerts 1 "#ROOTCONFIGPATH#Skins\\Critical Monitoring\\Critical Monitoring.ini"][!Refresh "{ROOT}\\Critical Monitoring"]'
                     f'[!CommandMeasure MeasureAlert "Dismiss()"]',
                     lit=False); v.append(a)
    _, a = ui.button(ini, 'BtnDismiss', 555 - ui.chip_w('DISMISS ALL'), 0, 'DISMISS ALL', '[!CommandMeasure MeasureAlert "Dismiss()"]'); v.append(a)
    for name, yy in [('BtnMute', '#CritH#-101'), ('BtnSettings', '#CritH#-46'), ('BtnDismiss', '#CritH#-46')]:
        fix_key(ini, name, 'Y', F(yy)); fix_key(ini, name + 'Text', 'Y', F(f'{yy}+15'))
    add_vars(ini, v + ['ListHead=EVERYTHING ELSE, IN RANGE', 'AlertSoundName=Current alert sound']
             + [f'Card{c}{k}=' for c in (1, 2) for k in ('Name', 'Time', 'Val', 'Unit', 'Limit')] + [f'Card{c}F=0' for c in (1, 2)] + [f'Card{c}D=0' for c in (1, 2)]
             + [f'Row{i}{k}=' for i in range(18) for k in ('Name', 'Val')] + [f'Row{i}Col=#BarZone2#' for i in range(18)])
    ini.write('Skins/Critical Monitoring/Alert/Alert.ini')
    write_text('@Resources/Scripts/AlertPopup.lua', caps.lua(ALERT_LUA))
    write_text('@Resources/AlertTrigger.inc', '; which reading opened the critical alert (written by Critical / Voltage Monitoring, read by AlertPopup.lua)\n[Alert]\nWhy=\n')
    write_text('@Resources/Scripts/X2uiPlace.lua', PLACE_LUA)


PLACE_LUA = r'''-- X2uiPlace.lua (X2UI 4): put a popup over another X2UI skin, using that skin's position in Rainmeter.ini.
-- X2Place.over(config) moves the current skin onto config's window (if it is active); returns true when it did.
X2Place = {}
-- monitor geometry in the units skins are placed in (Rainmeter 4.5 and 5.0, X2uiScreen.lua)
local function SCR() if not X2Screen then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiScreen.lua'))) end return X2Screen end
local function scr(k) return SCR().get(k) end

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

local function iniPos(config)
    local f = io.open(SKIN:ReplaceVariables('#SETTINGSPATH#') .. 'Rainmeter.ini', 'rb')
    if not f then return nil end
    local text = f:read('*all'); f:close()
    -- Rainmeter.ini is UTF-16: drop the zero bytes so the ASCII section and key names can be matched
    if text:byte(1) == 255 and text:byte(2) == 254 then text = text:sub(3):gsub('%z', '') end
    local want = '[' .. config:lower() .. ']'
    local inSec, x, y, active = false, nil, nil, nil
    for line in text:gmatch('[^\r\n]+') do
        local l = line:lower()
        if l:sub(1, 1) == '[' then
            if inSec then break end
            inSec = (l == want)
        elseif inSec then
            local k, v = line:match('^%s*([%w]+)%s*=%s*(.-)%s*$')
            if k == 'WindowX' then x = screenPos(v, 'X') elseif k == 'WindowY' then y = screenPos(v, 'Y') elseif k == 'Active' then active = tonumber(v) end
        end
    end
    if active and active > 0 and x and y then return x, y end
    return nil
end

function X2Place.over(config)
    local x, y = iniPos(config)
    if x then
        -- Keep On Screen off first: on a refresh the popup is moved before it takes its new size, and a popup still
        -- tall from another monitor gets shoved up (X2ui Settings landed on Master Control after setup)
        SKIN:Bang('!KeepOnScreen', '0'); SKIN:Bang('!SnapEdges', '0')
        SKIN:Bang('!Move', tostring(x), tostring(y))
        return true
    end
    return false
end

-- X2Place.centre(w, h, config): centre the current skin (w x h screen px) on the work area of the monitor that holds
-- config's window (the primary monitor's when config is not open)
function X2Place.centre(w, h, config)
    local px, py = iniPos(config)
    local function sv(k) return scr(k) end
    local x, y, mw, mh = sv('WORKAREAX') or 0, sv('WORKAREAY') or 0, sv('WORKAREAWIDTH') or 1920, sv('WORKAREAHEIGHT') or 1080
    if px then
        for i = 1, 32 do       -- monitor numbers can have gaps
            local ww = sv('WORKAREAWIDTH@' .. i)
            if ww and ww > 0 then
                local wx, wy, wh = sv('WORKAREAX@' .. i) or 0, sv('WORKAREAY@' .. i) or 0, sv('WORKAREAHEIGHT@' .. i) or 0
                if px >= wx and px < wx + ww and py >= wy and py < wy + wh then x, y, mw, mh = wx, wy, ww, wh; break end
            end
        end
    end
    SKIN:Bang('!KeepOnScreen', '0'); SKIN:Bang('!SnapEdges', '0')
    SKIN:Bang('!Move', tostring(math.floor(x + (mw - w) / 2)), tostring(math.floor(y + (mh - h) / 2)))
end

return X2Place
'''

ALERT_LUA = r'''-- AlertPopup.lua (X2UI 4): the critical alert over Critical Monitoring.
-- Collects every temperature (CritTemp1-13) and rail (VoltSlot1-@RAILS@), shows the out-of-range ones as cards
-- (first two) and everything else as a list; loops the alert sound until dismissed, muted or all clear.

local CARDS, ROWS
local seen = {}         -- key -> { since = time first out of range, worst = furthest reading }; kept after it recovers
local order = {}        -- keys in the order they went out
local trig              -- { key, val }: the reading that opened this popup (written by Critical / Voltage Monitoring)
local playing, muted = false, false
local firstRun = true
local DEG = ''

local function v(name) return ((SKIN:GetVariable(name) or ''):gsub('^%s+', ''):gsub('%s+$', '')) end   -- one value (gsub also returns a count)
local function num(m) local x = SKIN:GetMeasure(m); return x and x:GetValue() or 0 end
local function str(m) local x = SKIN:GetMeasure(m); return x and x:GetStringValue() or '' end
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end

function Initialize()
    dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiRanges.lua')))
    dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiPlace.lua')))
    DEG = SKIN:GetVariable('Deg') or ''   -- the degree sign comes from the skin (Lua here is ASCII only)
    CARDS = tonumber(SELF:GetOption('Cards', '2')) or 2
    ROWS = tonumber(SELF:GetOption('Rows', '18')) or 18
    X2Place.over(SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\Critical Monitoring')
    local f = io.open(SKIN:ReplaceVariables('#@#AlertTrigger.inc'), 'r')
    if f then
        local t = f:read('*all'); f:close()
        if t:sub(1, 2) == '\255\254' then t = t:sub(3):gsub('(.)%z', '%1') end
        local key, val = t:match('Why=(%w+)|([%-%d%.]+)')
        if key then trig = { key = key, val = tonumber(val) } end
        -- used up: if Rainmeter reopens this popup on its own (it was open when Windows shut down), there is no trigger
        SKIN:Bang('!WriteKeyValue', 'Alert', 'Why', '', SKIN:ReplaceVariables('#@#AlertTrigger.inc'))
    end
    local snd = v('AlertSound')
    set('AlertSoundName', (snd:match('([^\\]+)%.%w+$') or 'Alert sound'))
end

local function sound(on)
    if on and not playing and not muted then
        -- Play / PlayLoop / PlayStop are Rainmeter bangs without a '!'
        SKIN:Bang('[PlayLoop "' .. SKIN:ReplaceVariables('#AlertSound#') .. '"]'); playing = true
    elseif not on and playing then
        SKIN:Bang('[PlayStop]'); playing = false
    end
end

local function collect()
    local items = {}
    for k = 1, 13 do
        if v('CritTemp' .. k) ~= '' then
            local val = num('MeasureC' .. k)
            local lo, hi = tonumber(v('CritTemp' .. k .. 'Min')) or 0, tonumber(v('CritTemp' .. k .. 'Max')) or 100
            if hi <= lo then hi = lo + 100 end
            local on = v('Sensor' .. k .. 'AlarmEnabled') == '1'
            items[#items + 1] = { key = 'C' .. k, name = str('MeasureCName' .. k):upper(), val = val, unit = DEG, dec = 1,
                out = on and val > hi, lo = lo, hi = hi, kind = 'temp',
                limit = string.format('LIMIT %d-%d%s', lo, hi, DEG) }
        end
    end
    local manual = v('VoltRanges'):upper() == 'MANUAL'
    local valerts = v('VoltAlerts') == '1'
    for k = 1, @RAILS@ do
        local slot = v('VoltSlot' .. k)
        if slot ~= '' then
            local val = num('MeasureV' .. k)
            if val > 0 then
                -- same rules as Voltage Monitoring: its saved normal reading for AUTO rails (none yet: no alert), its MANUAL / per-rail ranges
                local base = (v('VoltSlot' .. k .. 'BaseID') == slot) and tonumber(v('VoltSlot' .. k .. 'Base')) or nil
                local mode, lo, hi, nom = X2Ranges.classify(str('MeasureVName' .. k), val, base or val, val, manual or v('VoltSlot' .. k .. 'Set') == '1',
                    v('VoltSlot' .. k .. 'Min'), v('VoltSlot' .. k .. 'Max'), v('VoltSlot' .. k .. 'Nom'))
                items[#items + 1] = { key = 'V' .. k, name = str('MeasureVName' .. k):upper(), val = val, unit = ' V', dec = 3,
                    -- AUTO rails and rails with no real name (VIN4 ...) never alarm (see VoltagePanel.lua)
                    out = valerts and mode ~= 'LOAD' and mode ~= 'AUTO' and not X2Ranges.unnamed(str('MeasureVName' .. k)) and (val < lo or val > hi),
                    lo = lo, hi = hi, nom = nom, kind = mode,
                    limit = string.format('RANGE %.2f-%.2f V', lo, hi) }
            end
        end
    end
    return items
end

local function worse(it, a, b)
    if it.nom then return (math.abs(b - it.nom) > math.abs(a - it.nom)) and b or a end
    return math.max(a, b)
end

local function fmt(it, x) return string.format('%.' .. it.dec .. 'f', x) end

function Update()
    local items = collect()
    local now = os.date('%I:%M %p'):gsub('^0', '')
    local byKey = {}
    for _, it in ipairs(items) do byKey[it.key] = it end
    if trig and byKey[trig.key] then
        seen[trig.key] = { since = now, worst = trig.val }; order[#order + 1] = trig.key
        trig = nil
    end
    local active, cleared, rest = {}, {}, {}
    for _, it in ipairs(items) do
        if it.out then
            if not seen[it.key] then seen[it.key] = { since = now, worst = it.val }; order[#order + 1] = it.key end
            seen[it.key].worst = worse(it, seen[it.key].worst, it.val)
        end
    end
    for _, key in ipairs(order) do
        local it = byKey[key]
        if it then if it.out then active[#active + 1] = it else cleared[#cleared + 1] = it end end
    end
    for _, it in ipairs(items) do if not seen[it.key] then rest[#rest + 1] = it end end
    -- opened with nothing to show (restored at Rainmeter start, no trigger, everything in range): close again
    if firstRun then
        firstRun = false
        if #active == 0 and #cleared == 0 then SKIN:Bang('!DeactivateConfig'); return 0 end
    end
    local alerts = {}
    for _, it in ipairs(active) do alerts[#alerts + 1] = it end
    for _, it in ipairs(cleared) do alerts[#alerts + 1] = it end
    -- cards: still out of range first, then the ones that went out and came back (worst reading shown, now in the limit line)
    for c = 1, CARDS do
        local it = alerts[c]
        if it then
            local sn = seen[it.key]
            local shown = it.out and it.val or sn.worst
            set('Card' .. c .. 'Name', it.name)
            set('Card' .. c .. 'Time', it.out and ('SINCE ' .. sn.since) or (sn.since .. '  -  BACK IN RANGE'))
            set('Card' .. c .. 'Val', fmt(it, shown)); set('Card' .. c .. 'Unit', it.unit)
            set('Card' .. c .. 'Limit', it.out and it.limit or ('WORST, NOW ' .. fmt(it, it.val) .. it.unit .. '   ' .. it.limit))
            SKIN:Bang('!ShowMeterGroup', 'Card' .. c)
            if it.kind == 'temp' or it.kind == 'LOAD' then
                set('Card' .. c .. 'F', string.format('%.4f', math.max(0.03, math.min(1, (shown - it.lo) / (it.hi - it.lo)))))
                SKIN:Bang('!ShowMeterGroup', 'Card' .. c .. 'Fill'); SKIN:Bang('!HideMeterGroup', 'Card' .. c .. 'Dev')
            else
                local half = (it.hi - it.lo) / 2
                set('Card' .. c .. 'D', string.format('%.4f', math.max(-1, math.min(1, (shown - it.nom) / half))))
                SKIN:Bang('!ShowMeterGroup', 'Card' .. c .. 'Dev'); SKIN:Bang('!HideMeterGroup', 'Card' .. c .. 'Fill')
            end
        else
            SKIN:Bang('!HideMeterGroup', 'Card' .. c); SKIN:Bang('!HideMeterGroup', 'Card' .. c .. 'Fill'); SKIN:Bang('!HideMeterGroup', 'Card' .. c .. 'Dev')
        end
    end
    -- list: alerts beyond the cards first (rust dot), then everything in range
    local list = {}
    for c = CARDS + 1, #alerts do list[#list + 1] = alerts[c] end
    for _, it in ipairs(rest) do list[#list + 1] = it end
    for i = 0, ROWS - 1 do
        local it = list[i + 1]
        if it then
            set('Row' .. i .. 'Name', it.name)
            set('Row' .. i .. 'Val', string.format('%.' .. it.dec .. 'f', it.val) .. it.unit)
            set('Row' .. i .. 'Col', it.out and '#AlertColor#' or '#BarZone2#')
            SKIN:Bang('!ShowMeterGroup', 'Row' .. i)
        else
            SKIN:Bang('!HideMeterGroup', 'Row' .. i)
        end
    end
    local n = #active
    if n == 0 and #cleared > 0 then
        set('AlertMsg', 'Back in range now. ' .. ((#cleared == 1) and 'The card shows the reading that set off the alert and how far it went.'
            or 'The cards show the readings that set off the alert and how far they went.'))
    elseif n == 0 then
        set('AlertMsg', 'Every reading is back in range.')
    elseif n == 1 then
        set('AlertMsg', 'One reading is outside its limit. The alert sound repeats until it is dismissed or back in range.')
    else
        set('AlertMsg', n .. ' readings are outside their limits. The alert sound repeats until they are dismissed or back in range.')
    end
    set('ListHead', (#active > CARDS) and 'EVERYTHING ELSE' or 'EVERYTHING ELSE, IN RANGE')
    sound(n > 0)
    return n
end

function Mute()
    muted = not muted
    if muted then sound(false) end
    set('SoundText', muted and 'UNMUTE' or 'MUTE')
    SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

function Dismiss()
    sound(false)
    SKIN:Bang('!DeactivateConfig')
end
'''


# ============================================================================ alert settings
def settings():
    N = 13
    ini = Ini('X2UI critical temp alerts\nMin / max and the alert switch for each Critical Monitoring sensor. Click a value to type a new one;\n'
              'click the bell to turn that alert on or off. Everything is saved to UserSensorInput.inc straight away.')
    skin_head(ini, 'Alert Settings', W, 826,
              extra_vars=[*[f'CritTemp{k}{m}=' for k in range(1, N + 1) for m in ('', 'Min', 'Max')], *[f'Sensor{k}AlarmEnabled=0' for k in range(1, N + 1)],
                          '@Include5=#@#UserSensorInput.inc', 'CClose=#ControlColor#', 'RH=((#CritH#-118)/13)',
                          *[f'RowOff{k}=0' for k in range(1, N + 1)]])
    frame(ini)
    crit = f'{ROOT}\\Critical Monitoring'
    for k in range(1, N + 1):
        ini.sec(f'MeasureName{k}', *REG, f'RegValue=Label#CritTemp{k}#', 'Substitute="(":"",")":"","_":" "', 'UpdateDivider=-1')
        ini.sec(f'MeasureSlot{k}', 'Measure=String', f'String=#CritTemp{k}#', 'IfMatch=^\\s*$', f'IfMatchAction=[!SetVariable RowOff{k} 1]',
                'UpdateDivider=-1')
        for m, x in (('Min', 355), ('Max', 435)):
            ini.sec(f'MeasureIn{m}{k}', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
                    f'FontSize={ui.pt(14)}', 'StringAlign=Center', 'InputNumber=1', 'InputLimit=4', f'DefaultValue=#CritTemp{k}{m}#',
                    f'X={S(x)}', f'Y={F(f"62+{k - 1}*#RH#+(#RH#-30)/2")}', f'W={S(70)}', f'H={S(30)}', 'DynamicVariables=1', 'UpdateDivider=-1',
                    f'Command1=[!WriteKeyValue Variables "CritTemp{k}{m}" "$UserInput$" "#@#UserSensorInput.inc"][!Refresh]')
    ini.sec('MeterTitle', 'Meter=String', 'MeterStyle=sTitle', 'Text=CRITICAL TEMP ALERTS', f'X={S(18)}', f'Y={S(21)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(14)}', 'InlinePattern2=^\\S+', 'InlineSetting2=Color | #TitleColor#')
    close_btn(ini, 544, 21, f'[!Refresh "{crit}"][!DeactivateConfig]')
    v = []
    ini.sec('MeasureOrder', 'Measure=Script', 'ScriptFile=#@#Scripts\\Reorder.lua', 'Kind=crit', f'Slots={N}', 'UpdateDivider=-1')
    for t, x, al in [('SENSOR', 18, 'Left'), ('MIN', 390, 'Center'), ('MAX', 470, 'Center'), ('ALERT', 535, 'Center')]:
        ini.sec(f'MeterCol{t}', 'Meter=String', 'MeterStyle=sLabel', f'Text={t}', f'X={S(x)}', f'Y={S(43)}', f'StringAlign={al}', f'FontSize={ui.pt(11)}')
    ui.rule(ini, 'MeterHeadRule', 18, 61.5, 539)
    for k in range(1, N + 1):
        y0 = f'(62+{k - 1}*#RH#)'
        g = f'Group=Row{k}'
        ini.sec(f'Row{k}Name', 'Meter=String', 'MeterStyle=sLabel', f'MeasureName=MeasureName{k}', f'X={S(18)}', f'Y={F(f"{y0}+#RH#/2")}',
                'StringAlign=LeftCenter', f'FontSize={ui.pt(12)}', f'W={S(262)}', f'H={S(16)}', 'ClipString=1', g, comment=f'---------- sensor {k}')
        v.append(ui.arrow_btn(ini, f'Row{k}Up', S(290), F(f'{y0}+#RH#/2-11'), 'up', f'[!CommandMeasure MeasureOrder "Move({k},-1)"]', 'Move up', extra=[g]))
        v.append(ui.arrow_btn(ini, f'Row{k}Down', S(316), F(f'{y0}+#RH#/2-11'), 'down', f'[!CommandMeasure MeasureOrder "Move({k},1)"]', 'Move down', extra=[g]))
        for m, x in (('Min', 355), ('Max', 435)):
            ini.sec(f'Row{k}{m}Box', 'Meter=Shape', f'X={S(x)}', f'Y={F(f"{y0}+(#RH#-30)/2")}',
                    f'Shape=Rectangle {S(.5)},{S(.5)},{S(69)},{S(29)},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
                    'DynamicVariables=1', g, f'LeftMouseUpAction=[!CommandMeasure MeasureIn{m}{k} "ExecuteBatch 1"]')
            ini.sec(f'Row{k}{m}', 'Meter=String', 'MeterStyle=sValue', f'Text=#CritTemp{k}{m}#°', f'X={S(x + 35)}', f'Y={F(f"{y0}+#RH#/2")}',
                    'StringAlign=CenterCenter', f'FontSize={ui.pt(14)}', 'InlinePattern2=°', 'InlineSetting2=Color | #UnitColor#', g)
        tog = (f'[!SetVariable Sensor{k}AlarmEnabled (1-#Sensor{k}AlarmEnabled#)]'
               f'[!WriteKeyValue Variables Sensor{k}AlarmEnabled (1-#Sensor{k}AlarmEnabled#) "#@#UserSensorInput.inc"][!UpdateMeterGroup Row{k}][!Redraw]')
        ui.header_icon(ini, f'Row{k}Bell', BELL, 535, 0, f'CBell{k}', tog, 'Alert on - click to turn off', size=18, box=30,
                       extra=[g, f'Hidden=(#Sensor{k}AlarmEnabled#=0)'])
        fix_key(ini, f'Row{k}Bell', 'Y', F(f'{y0}+#RH#/2-15'))
        ui.header_icon(ini, f'Row{k}BellOff', BELLOFF, 535, 0, f'COff{k}', tog, 'Alert off - click to turn on', size=18, box=30,
                       extra=[g, f'Hidden=(#Sensor{k}AlarmEnabled#=1)'])
        fix_key(ini, f'Row{k}BellOff', 'Y', F(f'{y0}+#RH#/2-15'))
        if k < N:
            ini.sec(f'Row{k}Rule', 'Meter=Shape', f'X={S(18)}', f'Y={F(f"{y0}+#RH#")}', f'Shape=Line 0,0,{S(539)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#,110',
                    'DynamicVariables=1', g)
    ini.sec('MeterFootRule', 'Meter=Shape', f'X={S(18)}', f'Y={F("#CritH#-56")}', f'Shape=Line 0,0,{S(539)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
            'DynamicVariables=1')
    allset = lambda val: ''.join(f'[!WriteKeyValue Variables Sensor{k}AlarmEnabled {val} "#@#UserSensorInput.inc"]' for k in range(1, N + 1)) + '[!Refresh]'
    for name, x, txt, act, lit in [('BtnAllOn', 18, 'ALL ON', allset(1), False), ('BtnAllOff', 18 + ui.chip_w('ALL ON') + 10, 'ALL OFF', allset(0), False),
                                   ('BtnSound', 18 + ui.chip_w('ALL ON') + ui.chip_w('ALL OFF') + 20, 'ALERT SOUND', '[!CommandMeasure MeasureSoundPicker "Open()"]', False),
                                   ('BtnSave', 557 - ui.chip_w('SAVE & EXIT'), 'SAVE & EXIT', f'[!Refresh "{crit}"][!DeactivateConfig]', True)]:
        _, a = ui.button(ini, name, x, 0, txt, act, lit=lit); v.append(a)
        fix_key(ini, name, 'Y', F('#CritH#-46')); fix_key(ini, name + 'Text', 'Y', F('#CritH#-31'))
    add_vars(ini, v + [f'CBell{k}=#ControlColor#' for k in range(1, N + 1)] + [f'COff{k}=#DimColor#' for k in range(1, N + 1)])
    # empty slots: rows hide through RowOff<k> (a variable, so it combines with the page's own Hidden formula)
    import re
    sec = None
    for i, l in enumerate(ini.lines):
        m = re.match(r'^\[(.+)\]$', l)
        if m: sec = m.group(1); continue
        g = re.match(r'^Group=Row(\d+)$', l)
        if g and sec:
            k = g.group(1)
            j = i
            while ini.lines[j] != '': j += 1
            block = ini.lines[i:j]
            hid = [n for n in range(i, j) if ini.lines[n].startswith('Hidden=')]
            if hid:
                n = hid[0]; ini.lines[n] = f'Hidden=((#RowOff{k}#=1)||{ini.lines[n][7:]})'
            else:
                ini.lines.insert(j, f'Hidden=#RowOff{k}#')
            if not any(x.startswith('DynamicVariables=') for x in block): ini.lines.insert(j, 'DynamicVariables=1')
    sound_picker(ini)
    ini.write('Skins/Critical Monitoring/Alert Settings/Alert Settings.ini')
    write_text('@Resources/Scripts/SoundPicker.lua', PICKER_LUA)
    write_text('@Resources/Scripts/SoundList.ps1', SOUNDLIST_PS1)


PK_ROWS = 16


def sound_picker(ini):
    """ALERT SOUND: a page inside Alert Settings that covers the rest of the skin and lists every .wav in @Resources\\Sounds
    (all folders) and Windows' own sounds. Click one to use it (it plays once); DONE / X go back."""
    g = 'Group=Picker'
    ini.sec('MeasureSoundList', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\SoundList.ps1" -Root "#@#Sounds"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=20000', 'FinishAction=[!CommandMeasure MeasureSoundPicker "Listed()"]',
            comment='---------- ALERT SOUND picker: lists the sound files')
    ini.sec('MeasureSoundPicker', 'Measure=Script', 'ScriptFile=#@#Scripts\\SoundPicker.lua', f'Rows={PK_ROWS}', 'UpdateDivider=-1')
    ini.sec('PKCover', 'Meter=Shape',
            f'Shape=Rectangle {S(1)},{S(1)},{F("#CritW#-2")},{F("#CritH#-2")},{S(8)} | Fill Color #BGColor#,255 | StrokeWidth 0',
            f'Shape2=Rectangle {S(1)},{S(1)},{F("#CritW#-2")},{F("#CritH#-2")},{S(8)} | Fill Color #PanelColor#,235 | StrokeWidth {S(2)} | Stroke Color #FrameColor#',
            'DynamicVariables=1', g, 'Hidden=(#PKOpen#=0)', 'LeftMouseUpAction=[]', 'MouseOverAction=[]',
            'MouseScrollUpAction=[!CommandMeasure MeasureSoundPicker "Scroll(-1)"]', 'MouseScrollDownAction=[!CommandMeasure MeasureSoundPicker "Scroll(1)"]',
            comment='covers the rest of the skin while the picker is open (and takes its clicks)')
    ini.sec('PKTitle', 'Meter=String', 'MeterStyle=sTitle', 'Text=ALERT SOUND', f'X={S(18)}', f'Y={S(21)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(14)}', 'InlinePattern2=^\\S+', 'InlineSetting2=Color | #TitleColor#', g, 'Hidden=(#PKOpen#=0)')
    ui.header_icon(ini, 'PKClose', CLOSE, 544, 21, 'CPKClose', '[!Refresh]', 'Back to the alert settings', extra=[g, 'Hidden=(#PKOpen#=0)'])
    ini.sec('PKNowLab', 'Meter=String', 'MeterStyle=sLabel', 'Text=IN USE', f'X={S(18)}', f'Y={S(50)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}', g, 'Hidden=(#PKOpen#=0)')
    ini.sec('PKNow', 'Meter=String', 'MeterStyle=sValue', 'Text=#PKNow#', f'X={S(90)}', f'Y={S(50)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(13)}',
            f'W={S(370)}', f'H={S(18)}', 'ClipString=1', 'DynamicVariables=1', g, 'Hidden=(#PKOpen#=0)')
    ini.sec('PKStatus', 'Meter=String', 'MeterStyle=sLabel', 'Text=#PKStatus#', f'X={S(557)}', f'Y={S(50)}', 'StringAlign=RightCenter', f'FontSize={ui.pt(11)}',
            'DynamicVariables=1', g, 'Hidden=(#PKOpen#=0)')
    ui.rule(ini, 'PKHeadRule', 18, 68.5, 539, group='Picker', hidden='(#PKOpen#=0)')
    rh = f'((#CritH#-74-66)/{PK_ROWS})'
    v = []
    for i in range(PK_ROWS):
        y0 = f'(72+{i}*{rh})'
        gr = f'Group=Picker | PKRow{i}'
        ini.sec(f'PKRow{i}Box', 'Meter=Shape', f'X={S(18)}', f'Y={F(f"{y0}+2")}',
                f'Shape=Rectangle 0,0,{S(539)},({rh}*#Scale#-{S(4)}),{S(3)} | Fill Color [#PKFill{i}] | StrokeWidth {S(1)} | Stroke Color [#PKLine{i}]',
                'DynamicVariables=1', gr, f'Hidden=((#PKOpen#=0)||(#PKShow{i}#=0))',
                f'MouseOverAction=[!SetVariable PKLine{i} "#BoxColor#"][!UpdateMeter PKRow{i}Box][!Redraw]',
                f'MouseLeaveAction=[!SetVariable PKLine{i} "0,0,0,1"][!UpdateMeter PKRow{i}Box][!Redraw]',
                f'LeftMouseUpAction=[!CommandMeasure MeasureSoundPicker "Pick({i})"]',
                'MouseScrollUpAction=[!CommandMeasure MeasureSoundPicker "Scroll(-1)"]', 'MouseScrollDownAction=[!CommandMeasure MeasureSoundPicker "Scroll(1)"]',
                comment=f'sound row {i}')
        ini.sec(f'PKRow{i}Name', 'Meter=String', 'MeterStyle=sValue', f'Text=[#PKName{i}]', f'X={S(32)}', f'Y={F(f"{y0}+{rh}/2")}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(13)}', f'FontColor=[#PKCol{i}]', f'W={S(300)}', f'H={S(18)}', 'ClipString=1', 'DynamicVariables=1', gr, f'Hidden=((#PKOpen#=0)||(#PKShow{i}#=0))')
        ini.sec(f'PKRow{i}Dir', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#PKDir{i}]', f'X={S(543)}', f'Y={F(f"{y0}+{rh}/2")}', 'StringAlign=RightCenter',
                f'FontSize={ui.pt(11)}', f'W={S(200)}', f'H={S(15)}', 'ClipString=1', 'DynamicVariables=1', gr, f'Hidden=((#PKOpen#=0)||(#PKShow{i}#=0))')
        v += [f'PKShow{i}=0', f'PKName{i}=', f'PKDir{i}=', f'PKFill{i}=0,0,0,1', f'PKLine{i}=0,0,0,1', f'PKCol{i}=#ValueColor#']
    ini.sec('PKFootRule', 'Meter=Shape', f'X={S(18)}', f'Y={F("#CritH#-56")}', f'Shape=Line 0,0,{S(539)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
            'DynamicVariables=1', g, 'Hidden=(#PKOpen#=0)')
    for name, x, txt, act, lit in [('PKPrev', 18, 'PREV', '[!CommandMeasure MeasureSoundPicker "Scroll(-16)"]', False),
                                   ('PKNext', 18 + ui.chip_w('PREV') + 10, 'NEXT', '[!CommandMeasure MeasureSoundPicker "Scroll(16)"]', False),
                                   ('PKDone', 557 - ui.chip_w('DONE'), 'DONE', '[!Refresh]', True)]:
        _, a = ui.button(ini, name, x, 0, txt, act, lit=lit, group='Picker', hidden='(#PKOpen#=0)'); v.append(a)
        fix_key(ini, name, 'Y', F('#CritH#-46')); fix_key(ini, name + 'Text', 'Y', F('#CritH#-31'))
    ini.sec('PKCount', 'Meter=String', 'MeterStyle=sLabel', 'Text=#PKCount#', f'X={S(18 + ui.chip_w("PREV") + ui.chip_w("NEXT") + 30)}', f'Y={F("#CritH#-31")}',
            'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}', 'DynamicVariables=1', g, 'Hidden=(#PKOpen#=0)')
    add_vars(ini, v + ['PKOpen=0', 'PKNow=', 'PKStatus=', 'PKCount=', 'CPKClose=#ControlColor#'])


def build():
    alert(); settings()


SOUNDLIST_PS1 = r"""# SoundList.ps1 (X2UI 4): every .wav the alert can use, for the ALERT SOUND picker in Alert Settings.
# Prints X|<path> for X2UI's own sounds (@Resources\Sounds, all folders) and W|<path> for Windows' sounds (Windows\Media).
param([string]$Root = '')
[Console]::OutputEncoding = [Text.Encoding]::UTF8
if ($Root -and (Test-Path -LiteralPath $Root)) {
    Get-ChildItem -LiteralPath $Root -Recurse -File -Filter *.wav -ErrorAction SilentlyContinue | Sort-Object FullName | ForEach-Object { 'X|' + $_.FullName }
}
$media = Join-Path $env:windir 'Media'
Get-ChildItem -LiteralPath $media -File -Filter *.wav -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object { 'W|' + $_.FullName }
"""

PICKER_LUA = r"""-- SoundPicker.lua (X2UI 4): the ALERT SOUND page inside Alert Settings.
-- Open() shows the page and asks SoundList.ps1 for the files; Pick(i) makes row i the alert sound (saved to Variables.inc,
-- plays once); Scroll(n) moves the list; DONE / X refresh the skin, which closes the page.
local files, top, ROWS, ROOT, P = {}, 0, 16, '', ''

local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local function stem(p) return (p:match('([^\\]+)%.[^%.\\]+$') or p) end
local function low(p) return (p or ''):gsub('/', '\\'):lower() end

function Initialize()
    ROWS = tonumber(SELF:GetOption('Rows', '16')) or 16
    ROOT = SKIN:ReplaceVariables('#@#Sounds\\')
    -- inside Critical Monitoring this page's sections carry a prefix (ASMeasureSoundPicker ...)
    P = (SELF:GetName() or ''):gsub('MeasureSoundPicker$', '')
end

local function redraw() SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw') end

local function current() return SKIN:ReplaceVariables('#AlertSound#') end

local function draw()
    local cur = low(current())
    set('PKNow', stem(current()))
    for i = 0, ROWS - 1 do
        local f = files[top + i + 1]
        if f then
            local on = low(f.path) == cur
            set('PKName' .. i, f.name); set('PKDir' .. i, f.dir)
            set('PKFill' .. i, on and '#ChipOnFill#' or '0,0,0,1')
            set('PKCol' .. i, on and '#ChipOnText#' or '#ValueColor#')
            set('PKShow' .. i, 1)
        else
            set('PKShow' .. i, 0)
        end
    end
    if #files > 0 then
        set('PKCount', string.format('%d-%d OF %d', top + 1, math.min(top + ROWS, #files), #files))
    else
        set('PKCount', '')
    end
    redraw()
end

function Open()
    files = {}
    set('PKOpen', 1)
    set('PKStatus', 'LOOKING FOR SOUNDS...')
    draw()
    SKIN:Bang('!CommandMeasure', P .. 'MeasureSoundList', 'Run')
end

function Listed()
    local m = SKIN:GetMeasure(P .. 'MeasureSoundList')
    local out = m and m:GetStringValue() or ''
    files = {}
    local rootLow = low(ROOT)
    for line in out:gmatch('[^\r\n]+') do
        local kind, path = line:match('^([XW])|(.+)$')
        if path then
            local dir = 'WINDOWS'
            if kind == 'X' then
                local rel = path:sub(#ROOT + 1)
                if low(path):sub(1, #rootLow) ~= rootLow then rel = path end
                dir = ((rel:match('^(.*)\\[^\\]+$') or ''):gsub('\\', ' / ')):upper()
                if dir == '' then dir = 'X2UI' end
            end
            files[#files + 1] = { path = path, name = stem(path), dir = dir }
        end
    end
    -- open the list where the sound in use is
    local cur = low(current())
    for i, f in ipairs(files) do
        if low(f.path) == cur then top = math.max(0, math.min(i - 1 - math.floor(ROWS / 2), #files - ROWS)); break end
    end
    set('PKStatus', (#files == 0) and 'NO SOUND FILES FOUND' or 'CLICK ONE TO USE IT')
    draw()
end

function Scroll(n)
    top = math.max(0, math.min(top + n, #files - ROWS))
    draw()
end

function Pick(i)
    local f = files[top + i + 1]
    if not f then return end
    SKIN:Bang('!WriteKeyValue', 'Variables', 'AlertSound', f.path, SKIN:ReplaceVariables('#@#Variables.inc'))
    set('AlertSound', f.path)
    SKIN:Bang('[Play "' .. f.path .. '"]')
    set('PKStatus', 'SAVED')
    draw()
end
"""
