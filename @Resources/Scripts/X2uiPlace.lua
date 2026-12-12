-- X2uiPlace.lua (X2UI 4): put a popup over another X2UI skin, using that skin's position in Rainmeter.ini.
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
