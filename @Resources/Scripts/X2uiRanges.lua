-- X2uiRanges.lua (X2UI 4)
-- Shared voltage-range inference, used by Voltage Monitoring and the alert popup.
--   ATX  : +12V / +5V / +3.3V / standby rails -> nominal parsed from the name, +-5 %
--   LOAD : VCORE / VSOC / GPU core / VID       -> 0.6 V to 1.5 V (or the session peak), fill bar
--   BAT  : VBAT / CMOS battery                 -> 2.8 to 3.4 V
--   AUTO : anything else                        -> its saved normal reading +-10 % (at least +-0.1 V)
-- Ranges(mode) = 'MANUAL' uses the VoltSlotNMin/Max values from UserSensorInput.inc instead.

X2Ranges = {}

local LOAD = { 'VCORE', 'CPU CORE', 'VDDCR', 'VSOC', 'SOC', 'GPU CORE', 'GPU VDD', 'VID', 'VCCGT', 'VCCSA', 'VCCIN', 'VDDP', 'VDDG' }

local function upper(s) return (s or ''):upper() end

local function nominalFromName(n)
    if n:find('12V') or n:find('+12') or n:find('12 V') then return 12 end
    if n:find('5VSB') or n:find('VSB5') or n:find('+5') or n:find('5V') or n:find('5 V') then return 5 end
    if n:find('3VSB') or n:find('VSB3') or n:find('3.3') or n:find('3VCC') or n:find('AVCC') or n:find('3V3') then return 3.3 end
    -- a voltage written out in the name: '+1.05 ALW', '1.8V DUAL', '+0.9 VTT' (not VIN4: a number glued to letters isn't one)
    local d = n:match('^%+?(%d+%.%d+)') or n:match('%+(%d+%.?%d*)') or n:match('(%d+%.%d+)%s*V')
    if d and tonumber(d) and tonumber(d) > 0 then return tonumber(d) end
    return nil
end

-- a rail with no real name (VIN4, IN3, Voltage #2 ...): a board input whose job is unknown. It is shown, but never
-- raises an alert, whatever its range (AUTO, set per rail, or MANUAL).
function X2Ranges.unnamed(label)
    local n = upper(label):gsub('^%s+', ''):gsub('%s+$', '')
    return n:match('^VIN%s*%d+$') ~= nil or n:match('^IN%s*%d+$') ~= nil or n:match('^VOLTAGE%s*#?%d+$') ~= nil
end

-- returns mode, lo, hi, nom (nom nil for LOAD)
function X2Ranges.classify(label, value, first, peak, manual, mlo, mhi, mnom)
    local n = upper(label)
    if manual then
        local lo, hi = tonumber(mlo), tonumber(mhi)
        if lo and hi and hi > lo then return 'SET', lo, hi, (lo + hi) / 2 end
    end
    for _, k in ipairs(LOAD) do
        if n:find(k, 1, true) then
            local hi = math.max(1.5, (peak or 0) * 1.05)
            return 'LOAD', 0.6, hi, nil
        end
    end
    if n:find('VBAT') or n:find('BATTERY') or n:find('CMOS') then return 'BAT', 2.8, 3.4, 3.1 end
    local nom = nominalFromName(n)
    if nom then return 'ATX', nom * 0.95, nom * 1.05, nom end
    -- a rail with no nominal in its name never alarms on its own (see VoltagePanel.lua). With a Min / Max of its own it is
    -- drawn across them (VIN4: 0-2.2 V): centred on its own centre voltage (VoltSlot<k>Nom) when it has one, else a plain fill
    local lo, hi = tonumber(mlo), tonumber(mhi)
    if lo and hi and hi > lo then return 'AUTO', lo, hi, tonumber(mnom) end
    local f = first or value or 0
    if f <= 0 then f = value or 1 end
    -- with no Min / Max: a deviation bar around its saved normal reading.
    -- A rail with no nominal in its name (VIN4, VIN7 ...) is a general board input whose job is unknown; some follow load.
    -- Judge it loosely, +-10 % (at least +-0.1 V): enough to catch a real fault, not its normal wander (VIN4 here: 0.97-1.04 V).
    local d = math.max(f * 0.10, 0.10)
    return 'AUTO', f - d, f + d, f
end

return X2Ranges
