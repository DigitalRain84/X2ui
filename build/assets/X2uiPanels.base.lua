-- X2uiPanels.lua
-- Shared by Skins\CPU\CPU.ini and Skins\GPU\GPU.ini (PanelMode=CPU or GPU).
--   * formats every HWiNFO reading with its unit (MHz, W, V, %, RPM, MB->GB ...)
--   * names each slot from its HWiNFO label unless a <Slot>Name override is set
--   * scales the history graphs (0-100 for % readings, otherwise the session peak)
--   * CPU: hides the cores this CPU does not have, shows single-thread cores as one value
--   * auto-detect: runs X2ui-SensorList.ps1 (read-only), matches HWiNFO labels and
--     writes the chosen indexes to UserSensorInput.inc, then refreshes this skin.
-- Lua 5.1 (Rainmeter); ASCII only (the degree sign comes from the skin's #Deg# variable).

local MODE, DEG, SENSORFILE, LOGFILE
local MAXCORES = 32
local sent = {}              -- last value pushed to each variable
local peak = {}              -- session peak per readout
local measures = {}
local firstUpdate = true
local autoScan = false
local scanning = false
local statusTimer = 0

-- slot key, id variable, default name
local SLOTS = {
  CPU = {
    temps = { {'CPUTemp','CPUTempID','PACKAGE'}, {'CPUTemp2','CPUTemp2ID','TEMP 2'}, {'CPUTemp3','CPUTemp3ID','TEMP 3'} },
    -- CPUStat0 = LOAD tile: Windows' total CPU load unless a HWiNFO index is assigned
    stats = { {'CPUStat0','CPUStat0ID','LOAD', fallback='MeasureCPULoad'}, {'CPUStat1','CPUStat1ID','CLOCK'},
              {'CPUStat2','CPUStat2ID','POWER'}, {'CPUStat3','CPUStat3ID','VCORE'} },
  },
  GPU = {
    temps = { {'GPUTemp','GPUTempID','GPU'}, {'GPUTemp2','GPUTemp2ID','HOT SPOT'}, {'GPUTemp3','GPUTemp3ID','MEMORY'} },
    stats = { {'GPUStat1','GPUStat1ID','LOAD'}, {'GPUStat2','GPUStat2ID','CORE CLOCK'}, {'GPUStat3','GPUStat3ID','POWER'},
              {'GPUStat4','GPUStat4ID','MEM CLOCK'}, {'GPUStat5','GPUStat5ID','VRAM'}, {'GPUStat6','GPUStat6ID','FAN'},
              {'GPUStat7','GPUStat7ID','VOLTAGE'}, {'GPUStat8','GPUStat8ID','MEM CTRL'}, {'GPUStat9','GPUStat9ID','VIDEO ENG'},
              {'GPUStat10','GPUStat10ID','FRAMERATE'} },
  },
}

-- Auto-detect rules, tried in order. Each alternative: group ('cpu', 'gpu' or 'any'), unit class(es), labels.
-- Labels are HWiNFO's own (lower case). A label matches exactly first, then as a prefix; a trailing '$' means exact only.
local RULES = {
  CPUTempID  = { {'cpu', 'C', {'cpu (tctl/tdie)', 'cpu package', 'cpu die (average)', 'core max', 'cpu (tdie)', 'cpu (tctl)'}},
                 {'any', 'C', {'cpu package', 'cpu$'}} },
  CPUTemp2ID = { {'cpu', 'C', {'ccd1', 'cpu ccd1', 'p-core max', 'cpu ia cores', 'core max'}} },
  CPUTemp3ID = { {'cpu', 'C', {'ccd2', 'cpu ccd2', 'e-core max', 'cpu gt cores', 'l3 cache', 'cpu iod hotspot', 'cpu soc', 'cpu die (average)'}} },
  CPUStat1ID = { {'cpu', 'MHz', {'core clocks (avg)', 'core clocks', 'average effective clock', 'core 0 clock', 'core 0 t0 effective clock'}} },
  CPUStat2ID = { {'cpu', 'W', {'cpu package power', 'cpu ppt', 'package power', 'cpu power', 'cpu core power'}},
                 {'any', 'W', {'cpu package power', 'cpu power$'}} },
  CPUStat3ID = { {'any', 'V', {'vcore$', 'cpu core voltage (svi3 tfn)', 'cpu core voltage (svi2 tfn)', 'cpu core voltage', 'cpu vcore',
                               'core vids (avg)', 'core vid (avg)', 'core vids', 'core vid'}} },

  GPUTempID  = { {'gpu', 'C', {'gpu temperature', 'gpu edge temperature', 'gpu core temperature', 'gpu temp$', 'gpu core temp'}} },
  GPUTemp2ID = { {'gpu', 'C', {'gpu hot spot temperature', 'gpu hotspot temperature', 'gpu hot spot', 'gpu hotspot', 'gpu junction temperature'}} },
  GPUTemp3ID = { {'gpu', 'C', {'gpu memory junction temperature', 'gpu memory temperature', 'gpu mem temperature', 'gpu vram temperature',
                               'gpu mem junction', 'gpu mem junc', 'gpu memory junc', 'gpu vram temp'}} },
  GPUStat1ID = { {'gpu', '%', {'gpu core load', 'gpu utilization', 'gpu load', 'gpu d3d usage', 'gpu usage'}} },
  GPUStat2ID = { {'gpu', 'MHz', {'gpu clock', 'gpu core clock', 'gpu effective clock', 'gpu shader clock'}} },
  GPUStat3ID = { {'gpu', 'W', {'gpu power', 'total board power', 'gpu asic power', 'gpu ppt', 'total graphics power', 'gpu core power', 'gpu chip power'}} },
  GPUStat4ID = { {'gpu', 'MHz', {'gpu memory clock', 'gpu mem clock', 'memory clock'}} },
  GPUStat5ID = { {'gpu', {MB=true, GB=true}, {'gpu memory allocated', 'gpu d3d memory dedicated', 'gpu memory used', 'gpu dedicated memory', 'gpu memory usage'}} },
  GPUStat6ID = { {'gpu', 'RPM', {'gpu fan1', 'gpu fan', 'fan1'}}, {'gpu', '%', {'gpu fan1', 'gpu fan'}} },
  GPUStat7ID = { {'gpu', 'V', {'gpu core voltage', 'gpu voltage', 'gpu core (vddc)', 'gpu vddc', 'gpu core'}} },
  GPUStat8ID = { {'gpu', '%', {'gpu memory controller load', 'gpu memory usage', 'gpu memory load', 'gpu mem controller load'}} },
  GPUStat9ID = { {'gpu', '%', {'gpu video engine load', 'gpu video decode 0 load', 'gpu video decode load', 'gpu vcn load'}} },
  GPUStat10ID = { {'any', 'FPS', {'framerate', 'framerate (presented)', 'fps'}}, {'gpu', '%', {'gpu bus load'}} },
}
local ORDER = {
  CPU = {'CPUTempID', 'CPUTemp2ID', 'CPUTemp3ID', 'CPUStat1ID', 'CPUStat2ID', 'CPUStat3ID'},
  GPU = {'GPUTempID', 'GPUTemp2ID', 'GPUTemp3ID', 'GPUStat1ID', 'GPUStat2ID', 'GPUStat3ID', 'GPUStat4ID', 'GPUStat5ID',
         'GPUStat6ID', 'GPUStat7ID', 'GPUStat8ID', 'GPUStat9ID', 'GPUStat10ID'},
}

-- short display names for common HWiNFO labels (anything else is shortened generically)
local NAMES = {
  ['cpu (tctl/tdie)'] = 'TCTL/TDIE', ['cpu package'] = 'PACKAGE', ['cpu die (average)'] = 'DIE AVG', ['core max'] = 'CORE MAX',
  ['cpu ia cores'] = 'IA CORES', ['cpu gt cores (graphics)'] = 'GT CORES', ['core clocks (avg)'] = 'CLOCK',
  ['average effective clock'] = 'EFF CLOCK', ['cpu package power'] = 'POWER', ['cpu ppt'] = 'PPT', ['vcore'] = 'VCORE',
  ['cpu core voltage (svi3 tfn)'] = 'VCORE', ['cpu core voltage (svi2 tfn)'] = 'VCORE', ['core vids (avg)'] = 'VID', ['core vid (avg)'] = 'VID',
  ['ccd1 (tdie)'] = 'CCD1', ['ccd2 (tdie)'] = 'CCD2',
  ['gpu temperature'] = 'GPU', ['gpu hot spot temperature'] = 'HOT SPOT', ['gpu memory junction temperature'] = 'MEMORY',
  ['gpu core load'] = 'LOAD', ['gpu clock'] = 'CORE CLOCK', ['gpu power'] = 'POWER', ['total board power (tbp)'] = 'BOARD PWR',
  ['gpu memory clock'] = 'MEM CLOCK', ['gpu memory allocated'] = 'VRAM', ['gpu d3d memory dedicated'] = 'VRAM',
  ['gpu fan1'] = 'FAN', ['gpu core voltage'] = 'VOLTAGE', ['gpu memory controller load'] = 'MEM CTRL',
  ['gpu video engine load'] = 'VIDEO ENG', ['framerate'] = 'FRAMERATE', ['gpu bus load'] = 'BUS LOAD',
  ['total cpu usage'] = 'CPU USAGE', ['max cpu/thread usage'] = 'MAX THREAD', ['core clocks'] = 'CLOCK', ['cpu ccd1 (tdie)'] = 'CCD1', ['cpu ccd2 (tdie)'] = 'CCD2',
  ['gputemp'] = 'GPU', ['gpuhotspot'] = 'HOT SPOT', ['gpumemjunc'] = 'MEMORY', ['gpumemjunction'] = 'MEMORY',
  ['gpufan'] = 'FAN', ['gpufana'] = 'FAN', ['gpufan1'] = 'FAN', ['gpucoreload'] = 'LOAD',
}

-- ------------------------------------------------------------------ helpers
local function trim(s)
  s = s or ''
  s = s:gsub('^%s+', '')
  s = s:gsub('%s+$', '')
  return s
end

local function nospace(s)
  return (s:gsub('%s', ''))
end

local function var(name)
  local v = SKIN:GetVariable(name)
  if v == nil then return '' end
  return trim(v)
end

local function setVar(name, value)
  if sent[name] ~= value then
    SKIN:Bang('!SetVariable', name, value)
    sent[name] = value
  end
end

local function M(name)
  local m = measures[name]
  if m == nil then
    m = SKIN:GetMeasure(name) or false
    measures[name] = m
  end
  return m or nil
end

local function mValue(name)
  local m = M(name)
  if m then return m:GetValue() end
  return 0
end

local function mString(name)
  local m = M(name)
  if m then return trim(m:GetStringValue()) end
  return ''
end

local function round(v) return math.floor(v + 0.5) end

-- unit class from a HWiNFO formatted value such as "2,505.0 MHz", "58 <deg>C", "1.250 V", "4,512 MB"
local function unitClass(value)
  local u = trim(value or ''):match('^[%-%d%.,%s]*(.-)$') or ''
  u = u:gsub('%s', '')
  local U = u:upper()
  if U == '' then return '' end
  if U == 'MHZ' then return 'MHz' end
  if U == 'GHZ' then return 'GHz' end
  if U == 'W' then return 'W' end
  if U == 'V' then return 'V' end
  if U == 'A' then return 'A' end
  if U == '%' then return '%' end
  if U == 'RPM' then return 'RPM' end
  if U == 'MB' then return 'MB' end
  if U == 'GB' then return 'GB' end
  if U == 'FPS' then return 'FPS' end
  if U:sub(-1) == 'C' and #U <= 4 then return 'C' end   -- degree sign + C (bytes vary by encoding)
  if U:sub(-1) == 'F' and #U <= 4 then return 'F' end
  return u
end

-- number text and unit text for a reading
local function fmt(v, cls)
  if cls == 'C' or cls == 'F' then return tostring(round(v)) .. DEG, DEG .. cls end
  if cls == 'MHz' or cls == 'RPM' or cls == '%' or cls == 'FPS' then return tostring(round(v)), cls end
  if cls == 'W' then if v < 100 then return string.format('%.1f', v), 'W' end return tostring(round(v)), 'W' end
  if cls == 'V' then if v < 10 then return string.format('%.3f', v), 'V' end return string.format('%.2f', v), 'V' end
  if cls == 'MB' then if v >= 1000 then return string.format('%.1f', v / 1024), 'GB' end return tostring(round(v)), 'MB' end
  if cls == 'GB' or cls == 'GHz' then return string.format('%.1f', v), cls end
  if v < 10 then return string.format('%.2f', v), cls end
  if v < 100 then return string.format('%.1f', v), cls end
  return tostring(round(v)), cls
end

local function shortName(label)
  local l = trim(label):lower()
  if NAMES[l] then return NAMES[l] end
  local ns = (l:gsub('%s', ''))
  for k, v in pairs(NAMES) do
    if k:gsub('%s', '') == ns then return v end
  end
  local s = l:gsub('%s*%b()', '')
  s = s:gsub(' temperature$', ''):gsub(' temp$', '')
  local rest = s:gsub('^[cg]pu%s*', '')
  if trim(rest) ~= '' then s = rest end
  s = s:gsub('memory', 'mem'):gsub('controller', 'ctrl'):gsub('voltage', 'volt')
  s = trim(s):upper()
  if s == '' then s = trim(label):upper() end
  if #s > 12 then s = s:sub(1, 12) end
  return s
end

-- ------------------------------------------------------------------ CPU core grid
local function layoutCores()
  local threads = tonumber(var('CPUThreads')) or 0
  local smt = tonumber(var('CPUSMTCores')) or 0
  if threads <= 0 then
    for k = 0, MAXCORES - 1 do
      SKIN:Bang('!HideMeterGroup', 'Core' .. k)
      SKIN:Bang('!DisableMeasureGroup', 'CoreM' .. k)
    end
    SKIN:Bang('!ShowMeter', 'MeterTopologyStatus')
    return false
  end
  if smt > math.floor(threads / 2) then smt = math.floor(threads / 2) end
  if smt < 0 then smt = 0 end
  local cores = math.min(threads - smt, MAXCORES)
  for k = 0, MAXCORES - 1 do
    if k >= cores then
      SKIN:Bang('!HideMeterGroup', 'Core' .. k)
      SKIN:Bang('!DisableMeasureGroup', 'CoreM' .. k)
    elseif k >= smt then
      SKIN:Bang('!HideMeterGroup', 'Core' .. k .. 'SMT')
      SKIN:Bang('!ShowMeterGroup', 'Core' .. k .. 'One')
      SKIN:Bang('!DisableMeasureGroup', 'CoreM' .. k .. 'T1')
    end
  end
  return true
end

-- ------------------------------------------------------------------ Rainmeter entry points
function Initialize()
  MODE = var('PanelMode')
  if MODE ~= 'GPU' then MODE = 'CPU' end
  DEG = SKIN:GetVariable('Deg') or ''
  -- same path style as the other X2ui scripts (GetVariable('@') is not reliable)
  SENSORFILE = SKIN:ReplaceVariables('#@#UserSensorInput.inc')
  LOGFILE = SKIN:ReplaceVariables('#@#Scripts\\Logs\\X2uiPanels-' .. MODE .. '.log')
  setVar('MotionText', var('CycloMotion') == '0' and 'OFF' or 'ON')

  local known = true
  if MODE == 'CPU' then
    known = layoutCores()
    -- LOAD tile with no HWiNFO index: graph Windows' total load
    if var('CPUStat0ID') == '' then SKIN:Bang('!SetOption', 'MeasureCPUStat0Graph', 'Formula', 'MeasureCPULoad') end
  end
  local anyId = false
  for _, id in ipairs(ORDER[MODE]) do
    if var(id) ~= '' then anyId = true end
  end
  autoScan = (not known) or (not anyId)
end

local function updateTemp(slot)
  local key, idvar, default = slot[1], slot[2], slot[3]
  local base = idvar:gsub('ID$', '')
  local label = (var(idvar) ~= '') and mString('Measure' .. key .. 'Label') or ''
  local name = var(base .. 'Name')
  if name == '' then name = (label ~= '') and shortName(label) or default end
  setVar('Lbl' .. key, name)
  if label == '' then
    setVar('Txt' .. key, '--')
    setVar('Txt' .. key .. 'Peak', '--')
    return
  end
  local cls = unitClass(mString('Measure' .. key .. 'Unit'))
  if cls == '' then cls = 'C' end
  local pk = mValue('Measure' .. key .. 'Peak')
  local text, unit = fmt(mValue('Measure' .. key), cls)
  local ptext = (fmt(pk, cls))
  -- rings take any reading: temperatures use the cyclotron range, % fills 0-100, anything else 0-peak
  local lo, hi
  if cls == 'C' or cls == 'F' then
    lo, hi = var(MODE .. 'CycloMin'), var(MODE .. 'CycloMax')
  elseif cls == '%' then
    lo, hi = '0', '100'
    text, ptext = text .. '%', ptext .. '%'
  else
    lo, hi = '0', string.format('%.2f', math.max(pk * 1.1, 0.001))
    if unit ~= '' then ptext = ptext .. ' ' .. unit end
  end
  setVar('Txt' .. key, text)
  setVar('Txt' .. key .. 'Peak', ptext)
  setVar('CycloLo' .. key, lo)
  setVar('CycloHi' .. key, hi)
end

local function updateStat(slot)
  local key, idvar, default = slot[1], slot[2], slot[3]
  local base = idvar:gsub('ID$', '')
  local useFallback = slot.fallback and var(idvar) == ''
  local label = (var(idvar) ~= '') and mString('Measure' .. key .. 'Label') or ''
  local name = var(base .. 'Name')
  if name == '' then name = (label ~= '') and shortName(label) or default end
  setVar('Lbl' .. key, name)
  if label == '' and not useFallback then
    setVar('Txt' .. key, '--')
    setVar('Unit' .. key, '')
    setVar('Peak' .. key, '--')
    return
  end
  local cls, v
  if useFallback then
    cls, v = '%', mValue(slot.fallback)
  else
    cls, v = unitClass(mString('Measure' .. key .. 'Unit')), mValue('Measure' .. key)
  end
  local p = math.max(peak[key] or 0, v)
  peak[key] = p
  local text, unit = fmt(v, cls)
  setVar('Txt' .. key, text)
  setVar('Unit' .. key, unit)
  setVar('Peak' .. key, (fmt(p, cls)))
  -- graph scale: fixed for percentages, otherwise the session peak plus 10 % headroom
  local fixed = tonumber(var(base .. 'Max'))
  local mx
  if fixed and fixed > 0 then mx = fixed
  elseif cls == '%' then mx = 100
  else mx = math.max(p * 1.1, 0.001) end
  local mxs = string.format('%.2f', mx)
  if sent['Max' .. key] ~= mxs then
    setVar('Max' .. key, mxs)
    SKIN:Bang('!UpdateMeasure', 'Measure' .. key .. 'Graph')
  end
end

function Update()
  if firstUpdate then
    firstUpdate = false
    if autoScan then Scan(false) end
  end
  for _, slot in ipairs(SLOTS[MODE].temps) do updateTemp(slot) end
  for _, slot in ipairs(SLOTS[MODE].stats) do updateStat(slot) end
  if statusTimer > 0 then
    statusTimer = statusTimer - 1
    if statusTimer == 0 then setVar('ScanStatus', '') end
  end
  return 0
end

-- ------------------------------------------------------------------ settings actions
function ToggleMotion()
  local m = (var('CycloMotion') == '0') and '1' or '0'
  SKIN:Bang('!SetVariable', 'CycloMotion', m)
  SKIN:Bang('!WriteKeyValue', 'Variables', 'CycloMotion', m, SKIN:ReplaceVariables('#CURRENTPATH##CURRENTFILE#'))
  setVar('MotionText', m == '0' and 'OFF' or 'ON')
  SKIN:Bang('!UpdateMeter', '*')
  SKIN:Bang('!Redraw')
end

-- ------------------------------------------------------------------ auto-detect
function Scan(force)
  if scanning then return end
  scanning = true
  setVar('ScanStatus', 'SCANNING HWiNFO...')
  statusTimer = 0
  SKIN:Bang('!HideMeterGroup', 'Settings')
  SKIN:Bang('!ShowMeter', 'MeterTitle')
  SKIN:Bang('!UpdateMeter', 'MeterScanStatus')
  SKIN:Bang('!Redraw')
  SKIN:Bang('!CommandMeasure', 'MeasureSensorScan', 'Run')
end

local function split(line)
  local f, start = {}, 1
  while true do
    local i = line:find('\t', start, true)
    if not i then f[#f + 1] = line:sub(start) break end
    f[#f + 1] = line:sub(start, i - 1)
    start = i + 1
  end
  return f
end

-- parse the helper's output into topology + readings
function ParseScan(out)
  local topo, entries = nil, {}
  for line in (out or ''):gmatch('[^\r\n]+') do
    line = line:gsub('^\239\187\191', '')   -- UTF-8 byte-order mark from PowerShell
    local f = split(line)
    f[1] = trim(f[1] or '')
    if f[1] == 'TOPO' then
      topo = { cores = tonumber(f[2]) or 0, logical = tonumber(f[3]) or 0 }
    elseif tonumber(f[1]) and #f >= 4 then
      local sensor = trim(f[2]):lower()
      entries[#entries + 1] = {
        idx = tonumber(f[1]), sensor = sensor, label = trim(f[3]), l = trim(f[3]):lower(),
        unit = unitClass(f[4]), gpu = sensor:match('^[di]?gpu %[#(%d+)%]'), igpu = sensor:match('^igpu') ~= nil,
        cpu = sensor:match('^cpu %[#%d+%]') ~= nil, n = nospace(trim(f[3]):lower()),
      }
    end
  end
  table.sort(entries, function(a, b) return a.idx < b.idx end)
  return topo, entries
end

-- the discrete GPU: the GPU [#n] group with the most recognised readings, integrated graphics last
local function chooseGpu(entries)
  local score = {}
  for _, e in ipairs(entries) do
    if e.gpu then
      local s = score[e.gpu] or 0
      if e.l == 'gpu temperature' or e.l == 'gpu power' or e.l == 'gpu clock' or e.l == 'gpu core load' or e.l == 'gpu memory clock' then s = s + 2 end
      s = s + 0.01
      if e.igpu or e.sensor:find('intel', 1, true) or e.sensor:find('radeon%(tm%) graphics') or e.sensor:find('uhd', 1, true) or e.sensor:find('iris', 1, true) then s = s - 5 end
      score[e.gpu] = s
    end
  end
  local best, bestScore = nil, -1e9
  for g, s in pairs(score) do
    if s > bestScore or (s == bestScore and tonumber(g) < tonumber(best)) then best, bestScore = g, s end
  end
  return best
end

local function unitOk(want, cls)
  if type(want) == 'table' then return want[cls] == true end
  return want == cls
end

local function pick(entries, rule, gpu, used)
  for _, alt in ipairs(rule) do
    local group, want, labels = alt[1], alt[2], alt[3]
    for _, lab in ipairs(labels) do
      local exactOnly = lab:sub(-1) == '$'
      if exactOnly then lab = lab:sub(1, -2) end
      for pass = 1, exactOnly and 1 or 2 do
        for _, e in ipairs(entries) do
          local inGroup = (group == 'any') or (group == 'cpu' and e.cpu) or (group == 'gpu' and gpu ~= nil and e.gpu == gpu)
          if inGroup and not used[e.idx] and unitOk(want, e.unit) then
            local nl = nospace(lab)
            if (pass == 1 and (e.l == lab or e.n == nl)) or (pass == 2 and (e.l:sub(1, #lab) == lab or e.n:sub(1, #nl) == nl)) then
              used[e.idx] = true
              return e.idx
            end
          end
        end
      end
    end
  end
  return nil
end

-- returns the list of {variable, value} this panel should write
function Assign(topo, entries, mode)
  local writes = {}
  if mode == 'CPU' and topo and topo.logical > 0 then
    local smt = math.max(0, topo.logical - topo.cores)
    if smt > topo.cores then smt = topo.cores end
    writes[#writes + 1] = {'CPUThreads', tostring(topo.logical)}
    writes[#writes + 1] = {'CPUSMTCores', tostring(smt)}
  end
  local gpu = chooseGpu(entries)
  local used = {}
  for _, id in ipairs(ORDER[mode]) do
    local idx = pick(entries, RULES[id], gpu, used)
    if idx then writes[#writes + 1] = {id, tostring(idx)} end
  end
  return writes
end

local function writeLog(lines)
  local f = io.open(LOGFILE, 'w')
  if not f then return end
  f:write(table.concat(lines, '\r\n'), '\r\n')
  f:close()
end

function ScanDone()
  scanning = false
  local out = SKIN:GetMeasure('MeasureSensorScan'):GetStringValue() or ''
  local topo, entries = ParseScan(out)
  local writes = Assign(topo, entries, MODE)
  local log = { 'X2ui ' .. MODE .. ' panel sensor scan  ' .. os.date('%Y-%m-%d %H:%M:%S'),
                'helper output: ' .. #out .. ' characters',
                'topology: ' .. (topo and (topo.cores .. ' cores, ' .. topo.logical .. ' logical processors') or 'not reported'),
                'HWiNFO Gadget readings: ' .. #entries, '' }
  local changed, found, picked = false, 0, {}
  for _, w in ipairs(writes) do
    picked[w[1]] = w[2]
    if w[1]:sub(-2) == 'ID' then found = found + 1 end
    if var(w[1]) ~= w[2] then
      SKIN:Bang('!WriteKeyValue', 'Variables', w[1], w[2], SENSORFILE)
      changed = true
    end
  end
  local byIdx = {}
  for _, e in ipairs(entries) do byIdx[tostring(e.idx)] = e end
  for _, id in ipairs(ORDER[MODE]) do
    local e = picked[id] and byIdx[picked[id]]
    log[#log + 1] = string.format('%-12s %s', id, e and (picked[id] .. '  ' .. e.label .. '  [' .. e.sensor .. ']  unit=' .. e.unit) or 'no match (kept: ' .. (var(id) ~= '' and var(id) or 'empty') .. ')')
  end
  log[#log + 1] = ''
  log[#log + 1] = 'written to: ' .. SENSORFILE .. (changed and '' or '  (nothing changed)')
  log[#log + 1] = ''
  log[#log + 1] = 'helper output:'
  for line in out:gmatch('[^\r\n]+') do
    log[#log + 1] = '  ' .. line
  end
  writeLog(log)
  if changed then
    SKIN:Bang('!Refresh')
    return
  end
  if #out == 0 then
    setVar('ScanStatus', 'SCAN FAILED: NO OUTPUT FROM POWERSHELL')
  elseif #entries == 0 then
    setVar('ScanStatus', 'NO HWiNFO GADGET READINGS FOUND')
  else
    setVar('ScanStatus', 'SENSORS UP TO DATE (' .. found .. '/' .. #ORDER[MODE] .. ')')
  end
  statusTimer = 10
end
