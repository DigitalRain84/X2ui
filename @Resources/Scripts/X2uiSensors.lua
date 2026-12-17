-- X2uiSensors.lua (X2UI 4): turns HWiNFO's Gadget list (X2ui-SensorList.ps1 output) into X2ui's sensor settings, and
-- keeps those settings on the same readings when HWiNFO's list changes. Loaded with dofile(); ASCII only.
--   Critical Monitoring: readings in degrees C      Voltage Monitoring: readings in V      Fan Monitoring: RPM and l/h
--   CPU, GPU and Frames: the panels' own rules (X2uiPanels.lua, FramesPanel.lua), so Setup and the panels agree
X2Sensors = {}
local S = X2Sensors

local function trim(s) s = s or ''; s = s:gsub('^%s+', ''); s = s:gsub('%s+$', ''); return s end

-- unit text after the number: "1,183 RPM" -> RPM, "48.2 <deg>C" -> C, "0.000 l/h" -> l/h
local function unitOf(value)
    local u = trim(value):match('^[%-%d%.,%s]*(.-)$') or ''
    u = u:gsub('%s', '')
    local U = u:upper()
    if U == 'RPM' then return 'RPM' end
    if U == 'V' then return 'V' end
    if U:sub(-1) == 'C' and #U <= 4 then return 'C' end
    if U:sub(-1) == 'F' and #U <= 4 then return 'F' end
    if U:lower():match('^l/[hm]') or U:lower() == 'gpm' or U:lower() == 'lpm' then return 'FLOW' end
    return u
end

-- does the reading show something other than zero ("0 RPM" is a fan header with nothing on it)
local function nonzero(value) return trim(value):match('^[^%a]*[1-9]') ~= nil end

-- the number in a reading ("48.2 <deg>C", "48,2 <deg>C", "1,183 RPM"); temperatures only, so a comma alone is a decimal point
local function number(value)
    local n = trim(value):match('^%-?[%d%.,]+') or ''
    if n:find(',', 1, true) and not n:find('.', 1, true) then n = n:gsub(',', '.') else n = n:gsub(',', '') end
    return tonumber(n)
end

-- the parts of a reading's identity that stay put while it runs. A Yes / No reading (NVIDIA's Performance Limit - ...)
-- has no unit, so its value stood in for one and changed whenever the limit did; PresentMon names its sensor after the
-- app in front ("PresentMon [wallpaper64.exe]" -> "PresentMon [game.exe]"). Neither may make a reading look like a new one.
local function idKey(s, l, unit)
    s = (s or ''):gsub('%s*%[[^%]]-%.exe%]%s*$', '')
    local u = (unit or ''):lower()
    if u == 'yes' or u == 'no' then unit = 'yes/no' end
    return s .. '|' .. l .. '|' .. unit
end
-- an identity saved by an older version, in today's form
local function normId(id)
    local s, l, u, n = (id or ''):match('^([^|]*)|(.*)|([^|]*)|(%d+)$')
    if not s then return id end
    return idKey(s, l, u) .. '|' .. n
end

function S.parse(out)
    local topo, list, seen = nil, {}, {}
    for line in (out or ''):gmatch('[^\r\n]+') do
        line = line:gsub('^\239\187\191', '')
        local f, start = {}, 1
        while true do
            local i = line:find('\t', start, true)
            if not i then f[#f + 1] = line:sub(start) break end
            f[#f + 1] = line:sub(start, i - 1); start = i + 1
        end
        f[1] = trim(f[1])
        if f[1] == 'TOPO' then
            topo = { cores = tonumber(f[2]) or 0, logical = tonumber(f[3]) or 0 }
        elseif tonumber(f[1]) and #f >= 4 then
            local e = { idx = tonumber(f[1]), sensor = trim(f[2]), label = trim(f[3]), value = trim(f[4]) }
            e.s, e.l, e.unit = e.sensor:lower(), e.label:lower(), unitOf(e.value)
            e.gpu = e.s:match('^[di]?gpu %[#(%d+)%]'); e.igpu = e.s:match('^igpu') ~= nil
            e.cpu = e.s:match('^cpu %[#%d+%]') ~= nil
            e.dimm = e.s:find('dimm', 1, true) ~= nil
            e.drive = e.s:match('^s%.m%.a%.r%.t%.') ~= nil or e.s:match('^drive:') ~= nil
            e.on = nonzero(e.value); e.num = number(e.value)
            -- identity: sensor | label | unit | n-th time that combination appears (some chips repeat their labels)
            local k = idKey(e.s, e.l, e.unit)
            seen[k] = (seen[k] or 0) + 1
            e.id = k .. '|' .. seen[k]
            list[#list + 1] = e
        end
    end
    table.sort(list, function(a, b) return a.idx < b.idx end)
    return topo, list
end

-- the discrete GPU: the GPU [#n] group with the most recognised readings, integrated graphics last (as X2uiPanels.lua)
local function chooseGpu(list)
    local score, best, bs = {}, nil, -1e9
    for _, e in ipairs(list) do
        if e.gpu then
            local s = (score[e.gpu] or 0) + 0.01
            if e.l == 'gpu temperature' or e.l == 'gpu power' or e.l == 'gpu clock' or e.l == 'gpu core load' then s = s + 2 end
            if e.igpu or e.s:find('intel', 1, true) or e.s:find('uhd', 1, true) or e.s:find('iris', 1, true) then s = s - 5 end
            score[e.gpu] = s
        end
    end
    for g, s in pairs(score) do if s > bs or (s == bs and tonumber(g) < tonumber(best)) then best, bs = g, s end end
    return best
end

-- first reading that passes ok() and matches the label list: exact labels first, then labels that start with one,
-- then (patterns written '*text') labels that contain it. A label ending in '$' only matches exactly.
local function find(list, used, ok, labels)
    for _, lab in ipairs(labels) do
        local sub = lab:sub(1, 1) == '*'
        local exact = lab:sub(-1) == '$'
        local want = lab:gsub('^%*', ''):gsub('%$$', '')
        for pass = 1, 3 do
            if (pass == 3) == sub then
                for _, e in ipairs(list) do
                    if not used[e.idx] and ok(e) then
                        local hit
                        if pass == 1 then hit = e.l == want
                        elseif pass == 2 then hit = not exact and e.l:sub(1, #want) == want
                        else hit = e.l:find(want, 1, true) ~= nil end
                        if hit then return e end
                    end
                end
            end
            if exact then break end
        end
    end
end

local function isBoardish(e) return not (e.cpu or e.gpu or e.igpu or e.dimm or e.drive) end

-- ---------------------------------------------------------------- Critical Monitoring: 13 temperatures (degrees C)
-- in order of importance; a kind this PC does not have is skipped, so the slots stay packed
local function crit(list, gpu)
    -- a temperature input with nothing connected reads -40, 0, 103, 127 ...: only 1 to 120 counts
    local C = function(e) return e.unit == 'C' and not e.l:find('limit', 1, true) and e.num ~= nil and e.num <= 120 and (e.num >= 1 or (e.l:find('delta', 1, true) and e.num > -20)) end
    local dg = function(e) return C(e) and gpu ~= nil and e.gpu == gpu end
    local nogpu = function(e) return C(e) and not e.gpu and not e.igpu end
    local KINDS = {
        { 30, 95,  function(e) return C(e) and e.cpu end, { 'cpu (tctl/tdie)', 'cpu package', 'cpu die (average)', 'core max', 'cpu (tdie)', 'cpu (tctl)', '*package' } },
        { 30, 95,  nogpu, { 'cpu$', 'cpu package', 'cpu temperature', '*cpu temp' } },
        { 30, 90,  dg, { 'gpu temperature', 'gpu temp', 'gpu core temperature', 'gpu edge temperature', '*gpu temp', '*edge' } },
        { 30, 105, function(e) return dg(e) and not e.l:find('mem', 1, true) end, { 'gpu hot spot temperature', 'gpu hotspot temperature', '*hot spot', '*hotspot', 'gpu junction temperature' } },
        { 30, 105, dg, { 'gpu memory junction temperature', 'gpu memory temperature', '*memory junction', '*mem junc', '*m-junc', '*vram temp', '*memory temperature', '*mem temp' } },
        { 20, 50,  nogpu, { '*coolant', '*water', '*liquid', '*loop' } },
        { 15, 40,  nogpu, { '*ambient', '*intake', '*inlet', '*room', '*case' } },
        { 15, 45,  nogpu, { '*exhaust', '*outlet' } },
        { 0, 10,   nogpu, { '*delta' } },
        { 20, 70,  function(e) return C(e) and isBoardish(e) end, { 'motherboard', 'system', 'systin', 'mainboard', 'mb', '*motherboard', '*system' } },
        { 20, 100, function(e) return nogpu(e) and not e.cpu end, { 'mos', 'vrm', '*vrm mos', '*mosfet', '*power stage', '*vr mos', '*vrm' } },
        { 30, 90,  function(e) return C(e) and isBoardish(e) end, { '*chipset', 'pch', '*pch temp' } },
        { 20, 70,  function(e) return C(e) and e.drive and e.s:find('%[c:') ~= nil end, { 'drive temperature', '*temperature' } },
        { 20, 80,  function(e) return nogpu(e) and not e.cpu end, { 'spd hub temperature', '*dimm', '*spd', 'dram', '*memory temp' } },
        { 30, 95,  function(e) return C(e) and e.cpu end, { 'cpu ccd1 (tdie)', 'cpu ccd1', 'ccd1', 'p-core max', 'cpu ia cores' } },
        { 30, 95,  function(e) return C(e) and e.cpu end, { 'cpu ccd2 (tdie)', 'cpu ccd2', 'ccd2', 'e-core max', 'cpu iod hotspot', 'cpu gt cores', 'cpu soc' } },
        { 20, 70,  function(e) return C(e) and e.drive end, { 'drive temperature', '*temperature' } },
    }
    local used, out = {}, {}
    local function take(e, lo, hi) used[e.idx] = true; out[#out + 1] = { e = e, min = lo, max = hi } end
    for i, k in ipairs(KINDS) do
        if #out >= 13 then break end
        -- the board's own 'CPU' sensor only when the processor reports none
        if i ~= 2 or #out == 0 or not out[1].e.cpu then
            local e = find(list, used, k[3], k[4]); if e then take(e, k[1], k[2]) end
        end
    end
    -- still room: other drives, then other named temperatures (not per-core or per-chip readings, not unlabelled inputs)
    for _, e in ipairs(list) do
        if #out >= 13 then break end
        if not used[e.idx] and C(e) and e.drive and e.l:find('temperature', 1, true) then take(e, 20, 70) end
    end
    for _, e in ipairs(list) do
        if #out >= 13 then break end
        if not used[e.idx] and C(e) and not e.igpu and not e.l:match('^core%s*%d') and not e.l:match('^[pe]%-core%s*%d')
           and not e.l:match('memory %a%d') and not e.l:match('^auxtin') and not e.l:match('^temp%d') and not e.l:find('tsi', 1, true)
           and not e.l:match('^temperature %d') and not (e.l == 'cpu' and out[1] and out[1].e.cpu) then
            take(e, 20, 95)
        end
    end
    return out
end

-- ---------------------------------------------------------------- Voltage Monitoring: every rail (V), up to 40
local function volts(list)
    local V = function(e) return e.unit == 'V' end
    -- the motherboard's monitoring chip: the group (not CPU / GPU / memory / fan controller) with the most voltages and a +12V or Vcore
    local count, mark = {}, {}
    for _, e in ipairs(list) do
        if V(e) and isBoardish(e) and not e.l:find('fan', 1, true) then
            count[e.s] = (count[e.s] or 0) + 1
            if e.l:find('12v', 1, true) or e.l:find('vcore', 1, true) or e.l:find('5v', 1, true) then mark[e.s] = true end
        end
    end
    local board, bn = nil, 0
    for s, n in pairs(count) do if mark[s] and n > bn then board, bn = s, n end end
    local B = function(e) return V(e) and e.s == board end
    local any = function(e) return V(e) and not e.gpu and not e.igpu and not e.l:find('fan', 1, true) end
    local KINDS = {
        { B, { 'vcore', 'cpu core', 'cpu vcore', '*vcore', 'cpu core voltage' } },
        { function(e) return V(e) and e.cpu end, { 'cpu core voltage (svi3 tfn)', 'cpu core voltage (svi2 tfn)', 'cpu core voltage', '*vddcr_vdd voltage', 'core vids' } },
        { B, { '+12v', '12v', '*+12v', '*12v' } }, { any, { '+12v', '12v' } },
        { B, { '+5v', '5v', '*+5v' } },
        { B, { '+3.3v', '3.3v', '*+3.3v', '*3.3v', '3vcc', 'avcc' } },
        { B, { 'dram', '*dram', '*vdimm', '*vddq', '*ddr', 'memory', '*vdd mem' } },
        { function(e) return V(e) and e.dimm end, { 'vdd (swa) voltage', '*vdd' } },
        { B, { 'vddcr_soc', '*soc', 'vccsa', '*system agent', '*vsoc' } },
        { function(e) return V(e) and e.cpu end, { 'cpu vddcr_soc voltage (svi3 tfn)', '*soc voltage', '*system agent' } },
        { B, { 'vdd_misc', '*vddp', '*vdd_misc', 'vccio', '*vccin aux', '*vcc_io', '*vccin' } },
        { B, { '3vsb', '*3vsb', '*standby', '*sb' } },
        { B, { 'vbat', '*vbat', '*cmos', '*battery' } },
        { B, { 'vtt', '*vtt', '+1.8v', '*1.8v', '*1.05', '*vpp', '*pch' } },
    }
    local used, out, got = {}, {}, {}
    for i, k in ipairs(KINDS) do
        if #out >= 40 then break end
        -- 2, 4, 8, 10 stand in for a reading the board chip does not have (CPU-reported Vcore / SoC, any +12V, memory module VDD)
        if not (i == 2 and got[1]) and not (i == 4 and got[3]) and not (i == 8 and got[7]) and not (i == 10 and got[9]) then
            local e = find(list, used, k[1], k[2])
            if e then used[e.idx] = true; out[#out + 1] = e; got[i] = true end
        end
    end
    -- then every other rail, up to 40 (the panel's slots): the board chip's named voltages, other board-side chips
    -- (VRM controllers, chipset, PSU, fan / pump controllers' supply), the CPU's own rails, the memory modules'; inputs with
    -- no real name (VIN4 ...) last, from any of them. Never per-core VIDs, fan or pump voltages, or the graphics' rails
    -- (the CPU and GPU panels show those).
    local function rail(e)
        return V(e) and not e.gpu and not e.igpu and not e.drive and not e.l:find('vid', 1, true)
            and not e.l:find('fan', 1, true) and not e.l:find('pump', 1, true)
    end
    local GROUPS = { B, function(e) return isBoardish(e) and e.s ~= board end, function(e) return e.cpu end, function(e) return e.dimm end }
    for pass = 1, 2 do
        for _, inGroup in ipairs(GROUPS) do
            for _, e in ipairs(list) do
                if #out >= 40 then break end
                local generic = e.l:match('^vin%d+$') ~= nil
                if not used[e.idx] and rail(e) and inGroup(e) and (pass == 2) == generic then used[e.idx] = true; out[#out + 1] = e end
            end
        end
    end
    return out
end

-- ---------------------------------------------------------------- Fan Monitoring: every fan, pump and flow sensor (RPM, l/h), up to 36
local function fans(list, gpu)
    local out, used = {}, {}
    local function add(e)
        if #out >= 36 or used[e.idx] then return end
        for _, o in ipairs(out) do if o.l == e.l and o.value == e.value and o.s ~= e.s then return end end
        used[e.idx] = true; out[#out + 1] = e
    end
    for _, e in ipairs(list) do if e.unit == 'RPM' and e.on and not e.gpu and not e.igpu then add(e) end end
    -- graphics card fans even when stopped (most stop at idle)
    for _, e in ipairs(list) do if e.unit == 'RPM' and (e.gpu or e.igpu) then add(e) end end
    for _, e in ipairs(list) do if e.unit == 'FLOW' then add(e) end end
    -- then every fan reading 0 RPM (headers with nothing on them yet, fans stopped at idle): last, so they never push a
    -- turning fan off the panel; they show grey until they turn
    for _, e in ipairs(list) do if e.unit == 'RPM' then add(e) end end
    return out
end

-- ---------------------------------------------------------------- CPU, GPU, Frames: the panels' own rules
local function readU16(path)
    local f = io.open(path, 'rb'); if not f then return nil end
    local s = f:read('*a'); f:close()
    if s:sub(1, 2) == '\255\254' then s = s:sub(3):gsub('(.)%z', '%1') end   -- these files are ASCII
    return s
end

local function sandbox(path, proxy)
    local src = readU16(path); if not src then return nil end
    local env = setmetatable({ SKIN = proxy }, { __index = _G })
    local fn
    if setfenv then fn = loadstring(src, 'panel'); if fn then setfenv(fn, env) end else fn = load(src, 'panel', 't', env) end
    if not fn or not pcall(fn) then return nil end
    return env
end

-- per-core readings by label (as X2uiPanels.lua): AMD and Intel 'Core 3 VID'; temperatures 'Core3 (CCD1)', 'Core 3', 'P-core 3'
local function coreLists(list)
    local vid, tmp = {}, {}
    for _, e in ipairs(list) do
        if e.cpu then
            local n = e.label:match('^[Cc]ore%s*(%d+)%s+VID$')
            if n and not vid[tonumber(n)] then vid[tonumber(n)] = e.idx end
            local t = e.label:match('^[Cc]ore%s*(%d+)%s*%(CCD%d+%)$')
            if not t and e.unit == 'C' then t = e.label:match('^[PEpe]%-[Cc]ore%s*(%d+)$') or e.label:match('^[Cc]ore%s*(%d+)$') end
            if t and not tmp[tonumber(t)] then tmp[tonumber(t)] = e.idx end
        end
    end
    local function join(t)
        local mx = -1
        for k in pairs(t) do if k > mx then mx = k end end
        local o = {}
        for k = 0, mx do o[#o + 1] = t[k] and tostring(t[k]) or '' end
        return table.concat(o, ',')
    end
    return join(vid), join(tmp)
end

-- every setting detection decides: { {key, value}, ... } (empty values clear slots this PC has no reading for)
-- family: nil = everything, or 'crit' / 'volt' / 'fan'
function S.detect(out, scripts, family)
    local topo, list = S.parse(out)
    if #list == 0 then return nil end
    local gpu = chooseGpu(list)
    local w = {}
    local function put(k, v) w[#w + 1] = { k, v == nil and '' or tostring(v) } end
    if not family or family == 'crit' then
        local c = crit(list, gpu)
        for k = 1, 13 do
            local t = c[k]
            put('CritTemp' .. k, t and t.e.idx or '')
            if t then put('CritTemp' .. k .. 'Min', t.min); put('CritTemp' .. k .. 'Max', t.max) end
        end
    end
    if not family or family == 'volt' then
        local v = volts(list)
        for k = 1, 40 do put('VoltSlot' .. k, v[k] and v[k].idx or '') end
    end
    if not family or family == 'fan' then
        local f = fans(list, gpu)
        for k = 1, 36 do put('FanSlot' .. k, f[k] and f[k].idx or '') end
    end
    if not family then
        put('FanScan402', '1'); put('VoltScan402', '1')   -- the panels' one-time fill (X2uiDetect.lua Once) is not needed after this
        put('CPUFreqID', '')    -- X2UI 2's clock setting; CPUClockID (below) replaces it
        local capture = {}
        local proxy = {}
        function proxy:GetVariable(k, d) return d end           -- detection starts from nothing: no reading is kept
        function proxy:ReplaceVariables(t) return t end
        function proxy:GetMeasure() return { GetStringValue = function() return out end, GetValue = function() return 0 end } end
        function proxy:Bang(b, sec, key, val) if b == '!WriteKeyValue' and key and val then capture[#capture + 1] = { key, val } end end
        local P = sandbox(scripts .. 'X2uiPanels.lua', proxy)
        if P and P.ParseScan and P.Assign then
            local t2, entries = P.ParseScan(out)
            for _, m in ipairs({ 'CPU', 'GPU' }) do
                local ok, res = pcall(P.Assign, t2, entries, m)
                if ok and res then for _, x in ipairs(res) do put(x[1], x[2]) end end
            end
            -- a fresh detection shows the discrete card (the GPU panel's dGPU / iGPU chips change it) in the current layout
            put('GPUSource', ''); put('GPULayout402', '1'); put('GPUStash402', '1')
            -- every CPU / GPU reading the panels know, so a reading this PC lacks is cleared rather than left on an old number
            for _, id in ipairs(S.PANELKEYS) do
                local have = false
                for _, x in ipairs(w) do if x[1] == id then have = true end end
                if not have then put(id, '') end
            end
        end
        for _, x in ipairs(w) do if x[1] == 'CPUStat1ID' and x[2] ~= '' then put('CPUClockID', x[2]) end end
        local vids, temps = coreLists(list)
        put('CPUCoreVIDs', vids); put('CPUCoreTemps', temps)
        local F = sandbox(scripts .. 'FramesPanel.lua', proxy)
        if F and F.ScanDone then pcall(F.ScanDone) end
        for _, x in ipairs(capture) do put(x[1], x[2]) end
        for _, id in ipairs(S.FRAMEKEYS) do
            local have = false
            for _, x in ipairs(capture) do if x[1] == id then have = true end end
            if not have then put(id, '') end
        end
    end
    return w, list
end

S.PANELKEYS = { 'CPUTempID', 'CPUTemp2ID', 'CPUTemp3ID', 'CPUStat1ID', 'CPUStat2ID', 'CPUStat3ID', 'CPUMultID', 'CPUiGPUID', 'CPUClockID',
    'GPUTempID', 'GPUTemp2ID', 'GPUTemp3ID', 'GPULimPowerID', 'GPULimThermID', 'GPULimVoltID', 'GPULimMaxVID', 'GPULimUtilID', 'GPULimSLIID' }
for k = 1, 20 do S.PANELKEYS[#S.PANELKEYS + 1] = 'GPUStat' .. k .. 'ID' end
S.FRAMEKEYS = { 'FrFpsID', 'FrLowID', 'FrFtID', 'FrGpuBusyID', 'FrDispID', 'FrPresID', 'FrCpuBusyID', 'FrLatID' }

-- ---------------------------------------------------------------- keeping settings on their readings
-- every setting that holds one HWiNFO reading number
function S.tracked()
    local t = {}
    for _, k in ipairs(S.PANELKEYS) do t[#t + 1] = k end
    for _, k in ipairs(S.FRAMEKEYS) do t[#t + 1] = k end
    for _, k in ipairs({ 'CPUStat0ID', 'GPUFpsPresID', 'GPUFpsDispID' }) do t[#t + 1] = k end
    for k = 1, 13 do t[#t + 1] = 'CritTemp' .. k end
    for k = 1, 40 do t[#t + 1] = 'VoltSlot' .. k; t[#t + 1] = 'VoltSlot' .. k .. 'BaseID' end
    for k = 1, 36 do t[#t + 1] = 'FanSlot' .. k end
    return t
end
S.LISTKEYS = { 'CPUCoreVIDs', 'CPUCoreTemps' }

-- the [Variables] of UserSensorInput.inc as a table
function S.readVars(path)
    local s = readU16(path) or ''
    local v = {}
    for line in s:gmatch('[^\r\n]+') do
        local k, val = line:match('^%s*([%w_]+)%s*=%s*(.-)%s*$')
        if k then v[k] = val end
    end
    return v
end

function S.readSources(path)
    local src = {}
    local f = io.open(path, 'r'); if not f then return src end
    for line in f:lines() do
        local k, n, id = line:match('^([%w_%.]+)\t(%d+)\t(.*)$')
        if k then src[k] = { idx = tonumber(n), id = normId(id) } end
    end
    f:close()
    return src
end

-- lost: settings cleared because their reading left HWiNFO's list ({ key = identity }); they are kept as number 0 so the
-- reading goes back in when it returns
local function writeSources(path, vars, list, keys, lost)
    local byIdx = {}
    for _, e in ipairs(list) do byIdx[e.idx] = e end
    local lines = {}
    for _, k in ipairs(keys) do
        local n = tonumber(vars[k] or '')
        if n and byIdx[n] then lines[#lines + 1] = k .. '\t' .. n .. '\t' .. byIdx[n].id
        elseif lost and lost[k] and (vars[k] or '') == '' then lines[#lines + 1] = k .. '\t0\t' .. lost[k] end
    end
    -- per-core lists: each number on its own line (CPUCoreTemps.3 = core 3)
    for _, k in ipairs(S.LISTKEYS) do
        local i = 0
        for n in ((vars[k] or '') .. ','):gmatch('([^,]*),') do
            n = tonumber(n)
            if n and byIdx[n] then lines[#lines + 1] = k .. '.' .. i .. '\t' .. n .. '\t' .. byIdx[n].id end
            i = i + 1
        end
    end
    local f = io.open(path, 'w'); if not f then return end
    f:write(table.concat(lines, '\n'), '\n'); f:close()
end

-- remember which reading every setting points at now (after detection, or when the list is unchanged)
function S.record(path, vars, list) writeSources(path, vars, list, S.tracked()) end

-- the list changed: move each setting back to its reading. Returns the changes { {key, value}, ... } and saves the new places.
--   a setting whose number still shows the remembered reading:  unchanged
--   a setting whose number now shows something else:              moved to where its reading is now (cleared if it is gone,
--                                                                 and put back when the reading returns)
--   a setting changed since it was remembered (a manual choice):  kept, and remembered from now on
function S.check(path, vars, list)
    local src = S.readSources(path)
    local byIdx, byId = {}, {}
    for _, e in ipairs(list) do byIdx[e.idx] = e; byId[e.id] = e end
    local changes, lost = {}, {}
    local function moved(key, n)
        local r = src[key]
        if n and r and n == r.idx and (not byIdx[n] or byIdx[n].id ~= r.id) then
            local e = byId[r.id]
            if not e then lost[key] = r.id end
            return e and tostring(e.idx) or ''
        end
    end
    for _, k in ipairs(S.tracked()) do
        local new = moved(k, tonumber(vars[k] or ''))
        local r = src[k]
        if not new and r and r.idx == 0 and (vars[k] or '') == '' then
            -- cleared earlier because its reading had gone: back in if it has returned, else still waiting for it
            if byId[r.id] then new = tostring(byId[r.id].idx) else lost[k] = r.id end
        end
        if new then changes[#changes + 1] = { k, new }; vars[k] = new end
    end
    for _, k in ipairs(S.LISTKEYS) do
        local o, i, any = {}, 0, false
        for n in ((vars[k] or '') .. ','):gmatch('([^,]*),') do
            local new = moved(k .. '.' .. i, tonumber(n))
            if new then any = true; o[#o + 1] = new else o[#o + 1] = n end
            i = i + 1
        end
        if any then local v = table.concat(o, ','); changes[#changes + 1] = { k, v }; vars[k] = v end
    end
    writeSources(path, vars, list, S.tracked(), lost)
    return changes
end
