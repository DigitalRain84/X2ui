"""Monitor geometry for Rainmeter 4.5 and 5.0 (X2uiScreen.lua) and the measures every skin carries for it."""
from rm import write_text

# every X2UI skin: what Rainmeter 5.0 says about the displays and about this skin (UpdateDivider=-1: read once, and again
# whenever X2uiScreen.lua asks). In 4.5 the [$...] variables do not exist and the string stays as written.
FIELDS = ['X', 'Y', 'W', 'H', 'PhysicalX', 'PhysicalY', 'PhysicalW', 'PhysicalH',
          'WorkAreaX', 'WorkAreaY', 'WorkAreaW', 'WorkAreaH',
          'WorkAreaPhysicalX', 'WorkAreaPhysicalY', 'WorkAreaPhysicalW', 'WorkAreaPhysicalH', 'DpiFactor']
NDISP = 8
SCREEN_STRING = '|'.join(
    ['[$DisplayCount]', '[$SkinX]', '[$SkinY]', '[$SkinPhysicalX]', '[$SkinPhysicalY]', '[$SkinZoomFactor]', '[$SkinDpiFactor]']
    + [f'[$Display{i}{f}]' for i in range(1, NDISP + 1) for f in FIELDS])
LAYERS = 'Software\\Microsoft\\Windows NT\\CurrentVersion\\AppCompatFlags\\Layers'


def measures(ini):
    ini.sec('MeasureX2Screen', 'Measure=String', 'String=' + SCREEN_STRING, 'DynamicVariables=1', 'UpdateDivider=-1',
            comment='Rainmeter 5.0 display and skin geometry for X2uiScreen.lua (unused in 4.5)')
    for n, hk in (('MeasureX2DpiFlag', 'HKEY_CURRENT_USER'), ('MeasureX2DpiFlag2', 'HKEY_LOCAL_MACHINE')):
        ini.sec(n, 'Measure=Registry', f'RegHKey={hk}', f'RegKey={LAYERS}', 'RegValue=#PROGRAMPATH#Rainmeter.exe',
                'UpdateDivider=-1', comment="Windows' DPI override on Rainmeter.exe, if set (X2uiScreen.lua)")


SCREEN_LUA = r'''-- X2uiScreen.lua (X2UI 4): monitor geometry in the units Rainmeter places skins in.
--   X2Screen.get('WORKAREAX@5')   like tonumber(SKIN:ReplaceVariables('#WORKAREAX@5#')), in placement units
--   X2Screen.monitors()           every monitor once: { idx, x, y, w, h (placement units), pw, ph (physical pixels), k }
--   X2Screen.k(n)                 physical pixels per placement unit on monitor n (1 in Rainmeter 4.5)
-- Rainmeter 4.5 works in physical pixels: the #SCREENAREA# / #WORKAREA# variables are used as they are.
-- Rainmeter 5.0 follows Windows display scaling. Those variables are logical (physical / scaling), and skins are placed in
-- logical units too - unless Rainmeter.exe carries Windows' "Override high DPI scaling behavior: Application" setting (a
-- common fix in the 4.5 days): then 5.0 places skins in physical pixels and zooms them back to 100%, while the variables
-- stay logical, so a layout worked out from them lands short and high. In that case the physical sizes are used, from
-- 5.0's [$Display...] variables (MeasureX2Screen), matched to each monitor number by its logical rectangle.
X2Screen = {}
local NF = 17                 -- fields per display in MeasureX2Screen, see screen.py
local function ms(n) local m = SKIN:GetMeasure(n); return m and m:GetStringValue() or '' end
local function lv(k) return tonumber(SKIN:ReplaceVariables('#' .. k .. '#')) end

local function data()
    local m = SKIN:GetMeasure('MeasureX2Screen'); if not m then return nil end
    SKIN:Bang('!UpdateMeasure', 'MeasureX2Screen')
    local s = m:GetStringValue() or ''
    if s == '' or s:find('[$', 1, true) then return nil end            -- Rainmeter 4.5
    local t = {}
    for v in (s .. '|'):gmatch('([^|]*)|') do t[#t + 1] = tonumber(v) or 0 end
    local d = { count = t[1], x = t[2], y = t[3], px = t[4], py = t[5], zoom = t[6], dpi = t[7], disp = {} }
    for i = 0, (#t - 7) / NF - 1 do
        local b = 7 + i * NF
        local e = { X = t[b + 1], Y = t[b + 2], W = t[b + 3], H = t[b + 4], PX = t[b + 5], PY = t[b + 6], PW = t[b + 7], PH = t[b + 8],
                    WX = t[b + 9], WY = t[b + 10], WW = t[b + 11], WH = t[b + 12], WPX = t[b + 13], WPY = t[b + 14], WPW = t[b + 15],
                    WPH = t[b + 16], DPI = t[b + 17] }
        if e.W > 0 and e.PW > 0 then d.disp[#d.disp + 1] = e end
    end
    return d
end

-- true when skins are placed in physical pixels while the monitor variables are logical (see above)
local function physical(d)
    if not d then return false end
    local scaled = false
    for _, e in ipairs(d.disp) do if math.abs(e.PW - e.W) > 1 or math.abs(e.PH - e.H) > 1 then scaled = true end end
    if not scaled then return false end                                 -- 100% everywhere: both are the same
    if d.dpi > 1.01 then
        -- on a scaled monitor the skin's own numbers tell: placed in physical pixels, its physical and logical
        -- positions are the same; at 0,0 they are the same anyway, and the 4.5-style zoom (1 / scaling) tells
        if d.x ~= 0 or d.y ~= 0 then return math.abs(d.px - d.x) <= 1 and math.abs(d.py - d.y) <= 1 end
        if math.abs(d.zoom * d.dpi - 1) < 0.02 then return true end
    end
    -- the skin sits on a 100% monitor: Windows' DPI override on Rainmeter.exe decides
    return (ms('MeasureX2DpiFlag') .. ' ' .. ms('MeasureX2DpiFlag2')):upper():find('HIGHDPIAWARE', 1, true) ~= nil
end

local cache, cacheAt = nil, -1
local function state()
    local now = os.time()                 -- read again each second: a call works through many monitor numbers at once
    if cache == nil or now ~= cacheAt then local d = data(); cache = { d = d, phys = physical(d) }; cacheAt = now end
    return cache
end

-- the 5.0 display whose logical rectangle is the legacy monitor's (pre 'P' = primary, at '@n' or '')
local function display(d, pre, at)
    local x, y, w, h = lv(pre .. 'SCREENAREAX' .. at), lv(pre .. 'SCREENAREAY' .. at), lv(pre .. 'SCREENAREAWIDTH' .. at), lv(pre .. 'SCREENAREAHEIGHT' .. at)
    if not (x and y and w and h) then return nil end
    for _, e in ipairs(d.disp) do
        if math.abs(e.X - x) <= 1 and math.abs(e.Y - y) <= 1 and math.abs(e.W - w) <= 1 and math.abs(e.H - h) <= 1 then return e end
    end
    return nil
end

local PHYS = { SCREEN = { X = 'PX', Y = 'PY', WIDTH = 'PW', HEIGHT = 'PH' }, WORK = { X = 'WPX', Y = 'WPY', WIDTH = 'WPW', HEIGHT = 'WPH' } }

function X2Screen.get(k)
    local legacy = lv(k)
    local st = state()
    if not st.phys then return legacy end
    local pre, kind, field, at = k:match('^(P?)(%u-)AREA(%u+)(.*)$')
    local e = kind and PHYS[kind] and display(st.d, pre, at)
    if e then return e[PHYS[kind][field]] end
    if legacy and st.d.disp[1] then return math.floor(legacy * st.d.disp[1].DPI + 0.5) end
    return legacy
end

-- physical pixels per placement unit on monitor n (n '' = the skin's own monitor), and its physical size
function X2Screen.k(n)
    local st = state(); if not st.d then return 1, nil, nil end
    local at = (n and n ~= '') and ('@' .. n) or ''
    local e = display(st.d, '', at); if not e then return 1, nil, nil end
    if st.phys then return 1, e.PW, e.PH end
    return e.PW / math.max(1, e.W), e.PW, e.PH
end

-- every monitor once, by number: Rainmeter's numbers can have gaps, and a number with no monitor answers with the primary
-- monitor's values, so a rectangle seen before is the same monitor again
function X2Screen.monitors()
    local list, seen = {}, {}
    for i = 1, 16 do
        local w = X2Screen.get('SCREENAREAWIDTH@' .. i)
        if w and w > 0 then
            local x, y, h = X2Screen.get('SCREENAREAX@' .. i) or 0, X2Screen.get('SCREENAREAY@' .. i) or 0, X2Screen.get('SCREENAREAHEIGHT@' .. i) or 0
            local key = x .. ',' .. y .. ',' .. w .. ',' .. h
            if not seen[key] then
                seen[key] = true
                local k, pw, ph = X2Screen.k(i)
                list[#list + 1] = { idx = i, x = x, y = y, w = w, h = h, k = k, pw = pw or math.floor(w * k + 0.5), ph = ph or math.floor(h * k + 0.5) }
            end
        end
    end
    return list
end

-- true when Rainmeter.exe carries Windows' DPI override and Rainmeter 5.0 is placing skins in physical pixels
function X2Screen.physical() return state().phys end
'''


SNAP = '[!SnapEdges "0"]'


def snap_off():
    """Every X2UI skin turns Rainmeter's Snap To Edges off for itself when it loads or refreshes. Rainmeter pulls a skin
    onto a neighbouring skin's edge whenever the skin is moved or changes size near one; with Windows display scaling
    (Rainmeter 5.0) that reach covers X2UI's 10 px gaps, so panels jumped onto their neighbours after a launch or refresh."""
    import glob, os
    from rm import OUT
    from pages import load, save
    for path in glob.glob(os.path.join(OUT, 'Skins', '**', '*.ini'), recursive=True):
        rel = os.path.relpath(path, OUT)
        lines = load(rel)
        if '[Rainmeter]' not in lines:
            continue
        i = lines.index('[Rainmeter]')
        j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith('[')), len(lines))
        k = next((k for k in range(i + 1, j) if lines[k].lower().startswith('onrefreshaction=')), None)
        if k is not None:
            if '[!DeactivateConfig]' in lines[k] or SNAP in lines[k]:
                continue
            key, val = lines[k].split('=', 1)
            lines[k] = f'{key}={SNAP}{val}'
        else:
            lines[i + 1:i + 1] = ['; Snap To Edges off: X2UI places its panels itself (see screen.py)', f'OnRefreshAction={SNAP}']
        save(rel, lines)


def tips_clear():
    """Every tooltip opens with an empty line, so its text starts below the mouse pointer: Windows puts a tooltip's corner
    at the pointer's tip, and with display scaling (and Rainmeter 5.0's own DPI handling) the larger pointer covered the
    first words. A leading line is the one gap Rainmeter keeps - it trims leading spaces from every option."""
    import glob, os
    from rm import OUT
    from pages import load, save
    for path in glob.glob(os.path.join(OUT, 'Skins', '**', '*.ini'), recursive=True):
        rel = os.path.relpath(path, OUT)
        lines = load(rel)
        changed = False
        for i, l in enumerate(lines):
            if l.lower().startswith('tooltiptext='):
                key, val = l.split('=', 1)
                if val.strip() and not val.startswith('#CRLF#'):
                    lines[i] = f'{key}=#CRLF#{val}'; changed = True
        if changed:
            save(rel, lines)


def build():
    write_text('@Resources/Scripts/X2uiScreen.lua', SCREEN_LUA)
    snap_off()
    tips_clear()
