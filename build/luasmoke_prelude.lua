-- mock Rainmeter for luasmoke.py (Lua 5.4 standing in for 5.1)
unpack = table.unpack; loadstring = load
math.pow = function(a, b) return a ^ b end
math.mod = math.fmod
table.getn = function(t) return #t end
string.gfind = string.gmatch
local rawformat = string.format
string.format = function(f, ...)
  local a = table.pack(...); local i = 0
  for flags, spec in tostring(f):gmatch('%%([-+ #0]*%d*%.?%d*)([%a%%])') do
    if spec ~= '%' then
      i = i + 1
      if spec:match('[dixXcou]') and type(a[i]) == 'number' and a[i] ~= math.floor(a[i]) then
        a[i] = a[i] >= 0 and math.floor(a[i]) or math.ceil(a[i])
      end
    end
  end
  return rawformat(f, table.unpack(a, 1, a.n))
end
print = function() end
WARN = {}
local function warn(s) WARN[#WARN + 1] = 'BANG: ' .. s end

local function u16(b)
  if b:sub(1, 2) ~= '\255\254' then
    if b:sub(1, 3) == '\239\187\191' then return b:sub(4) end
    return b
  end
  local o = {}
  for i = 3, #b - 1, 2 do
    local c = b:byte(i) + b:byte(i + 1) * 256
    o[#o + 1] = utf8.char(c)
  end
  return table.concat(o)
end
local function fix(p) p = tostring(p):gsub('\\', '/'); return p end
local rio = io.open
io.open = function(p, m) return rio(fix(p), m) end
local rlines = io.lines
io.lines = function(p, ...) if p then return rlines(fix(p), ...) end return rlines() end
local rrem, rren = os.remove, os.rename
os.remove = function(p) return rrem(fix(p)) end
os.rename = function(a, b) return rren(fix(a), fix(b)) end
io.popen = function() return { read = function() return '' end, lines = function() return function() end end, close = function() end } end
os.execute = function() return 0 end
dofile = function(p)
  local f = assert(rio(fix(p), 'rb'), 'dofile: no file ' .. tostring(p)); local b = f:read('a'); f:close()
  local fn = assert(load(u16(b), '@' .. tostring(p):match('[^\\/]+$')))
  return fn()
end

local BUILTIN = {
  ROOTCONFIG = 'X2ui', CURRENTCONFIG = 'X2ui\\' .. CFG, ['@'] = ROOT:gsub('/', '\\') .. '@Resources\\',
  CURRENTPATH = SKINDIR:gsub('/', '\\'), ROOTCONFIGPATH = ROOT:gsub('/', '\\'), SKINSPATH = ROOT:gsub('X2ui/$', ''):gsub('/', '\\'),
  SETTINGSPATH = SETTINGS:gsub('/', '\\'), PROGRAMPATH = 'C:\\Program Files\\Rainmeter\\', PROGRAMDRIVE = 'C:', ADDONSPATH = SETTINGS:gsub('/', '\\'),
  PLUGINSPATH = SETTINGS:gsub('/', '\\'), CRLF = '\n', CURRENTFILE = (CFG:match('[^\\]+$') or '') .. '.ini',
  CURRENTCONFIGX = '100', CURRENTCONFIGY = '100', CURRENTCONFIGWIDTH = '600', CURRENTCONFIGHEIGHT = '500',
  WORKAREAX = '0', WORKAREAY = '0', WORKAREAWIDTH = '5120', WORKAREAHEIGHT = '1392', SCREENAREAX = '0', SCREENAREAY = '0',
  SCREENAREAWIDTH = '5120', SCREENAREAHEIGHT = '1440', VSCREENAREAX = '0', VSCREENAREAY = '0', VSCREENAREAWIDTH = '7680', VSCREENAREAHEIGHT = '1440',
  PWORKAREAX = '0', PWORKAREAY = '0', PWORKAREAWIDTH = '5120', PWORKAREAHEIGHT = '1392', PSCREENAREAWIDTH = '5120', PSCREENAREAHEIGHT = '1440',
}
local function builtin(k)
  local u = k:upper()
  if BUILTIN[u] then return BUILTIN[u] end
  local base, n = u:match('^(.-)@(%d+)$')
  if base and BUILTIN[base] then
    if n == '2' then
      if base:match('X$') then return base:match('^V') and '0' or '5120' end
      if base:match('WIDTH$') then return '2560' end
      if base:match('HEIGHT$') then return '1400' end
    end
    return BUILTIN[base]
  end
end

local function rv(s, depth)
  s = tostring(s)
  for _ = 1, 6 do
    local before = s
    s = s:gsub('#([%w_@]+)#', function(k)
      local b = builtin(k); if b then return b end
      local v = VARS[k:lower()]; if v then return v end
    end)
    s = s:gsub('%[#([%w_]+)%]', function(k) return VARS[k:lower()] end)
    if s == before then break end
  end
  return s
end

local function opt(sec, k, d)
  local o = SECS[sec]; local v = o and o[k:lower()]
  if v == nil then return d end
  return rv(v)
end

local function measureObj(name)
  local key = name:lower()
  if not SECS[key] then return nil end
  local m = {}
  function m:GetValue() return 0 end
  function m:GetStringValue() return '' end
  function m:GetRelativeValue() return 0 end
  function m:GetMaxValue() return 1 end
  function m:GetMinValue() return 0 end
  function m:GetValueRange() return 1 end
  function m:GetName() return SECNAME[key] end
  function m:GetOption(k, d) return opt(key, k, d or '') end
  function m:GetNumberOption(k, d) return tonumber(opt(key, k, nil)) or d or 0 end
  function m:Enable() end
  function m:Disable() end
  return m
end
local function meterObj(name)
  local key = name:lower()
  if not SECS[key] then return nil end
  local m = {}
  for _, f in ipairs({ 'GetX', 'GetY' }) do m[f] = function() return 10 end end
  for _, f in ipairs({ 'GetW', 'GetH' }) do m[f] = function() return 100 end end
  for _, f in ipairs({ 'SetX', 'SetY', 'SetW', 'SetH', 'Show', 'Hide', 'SetText', 'SetSolidColor' }) do m[f] = function() end end
  function m:GetName() return SECNAME[key] end
  function m:GetOption(k, d) return opt(key, k, d or '') end
  function m:GetNumberOption(k, d) return tonumber(opt(key, k, nil)) or d or 0 end
  return m
end

local function args(s)
  local a = {}; local i = 1; local n = #s
  while i <= n do
    while s:sub(i, i):match('%s') do i = i + 1 end
    if i > n then break end
    if s:sub(i, i + 2) == '"""' then
      local j = s:find('"""', i + 3, true) or n + 1; a[#a + 1] = s:sub(i + 3, j - 1); i = j + 3
    elseif s:sub(i, i) == '"' then
      local j = s:find('"', i + 1, true) or n + 1; a[#a + 1] = s:sub(i + 1, j - 1); i = j + 1
    else
      local j = s:find('%s', i) or n + 1; a[#a + 1] = s:sub(i, j - 1); i = j
    end
  end
  return a
end

local GROUPS
local function hasGroup(g)
  if not GROUPS then
    GROUPS = {}
    for _, o in pairs(SECS) do
      for x in (o.group or ''):gmatch('[^|]+') do GROUPS[x:lower():match('^%s*(.-)%s*$')] = true end
    end
  end
  return GROUPS[g:lower()]
end

local SECB = { showmeter = 1, hidemeter = 1, togglemeter = 1, updatemeter = 1, updatemeasure = 1, enablemeasure = 1, disablemeasure = 1,
  togglemeasure = 1, setoption = 3, commandmeasure = 2, pausemeasure = 1, unpausemeasure = 1 }
local GRPB = { showmetergroup = 1, hidemetergroup = 1, togglemetergroup = 1, updatemetergroup = 1, updatemeasuregroup = 1,
  enablemeasuregroup = 1, disablemeasuregroup = 1, setoptiongroup = 3 }
BANGS = {}
local function doBang(a)
  local b = tostring(a[1] or ''):gsub('^!', ''):lower()
  BANGS[#BANGS + 1] = table.concat(a, ' ')
  if b == 'setvariable' and (a[4] == nil or a[4] == 'X2ui\\' .. CFG) then VARS[tostring(a[2]):lower()] = tostring(a[3]) end
  if SECB[b] and a[2] and #a - 1 <= SECB[b] then
    local t = tostring(a[2])
    if t ~= '*' and not SECS[t:lower()] then warn('!' .. b .. ' ' .. t .. ' (no such section)') end
    if b == 'setoption' and SECS[t:lower()] then SECS[t:lower()][tostring(a[3]):lower()] = tostring(a[4]) end
  end
  if GRPB[b] and a[2] and #a - 1 <= GRPB[b] and not hasGroup(tostring(a[2])) then warn('!' .. b .. ' ' .. tostring(a[2]) .. ' (no such group)') end
end

SKIN = {}
function SKIN:GetVariable(k, d)
  local b = builtin(k); if b then return b end
  local v = VARS[tostring(k):lower()]
  if v == nil then return d end
  return rv(v)
end
function SKIN:ReplaceVariables(s) return rv(s) end
function SKIN:MakePathAbsolute(p)
  p = tostring(p)
  if p:match('^%a:') or p:match('^[\\/]') then return p end
  return BUILTIN.CURRENTPATH .. p
end
function SKIN:ParseFormula(s)
  s = rv(s); local n = tonumber(s); if n then return n end
  local f = load('return ' .. s:gsub('%?', ' and '):gsub(':', ' or '))
  if f then local ok, v = pcall(f); if ok and type(v) == 'number' then return v end end
  return nil
end
function SKIN:GetMeasure(n) return measureObj(tostring(n)) end
function SKIN:GetMeter(n) return meterObj(tostring(n)) end
function SKIN:GetX() return 100 end
function SKIN:GetY() return 100 end
function SKIN:GetW() return 600 end
function SKIN:GetH() return 500 end
function SKIN:Bang(...)
  local a = { ... }
  if #a == 1 and tostring(a[1]):sub(1, 1) == '[' then
    local s = a[1]
    for seg in s:gmatch('%[(![^%[%]]-)%]') do doBang(args(seg)) end
  elseif #a == 1 then
    doBang(args(tostring(a[1])))
  else
    for i = 1, #a do a[i] = tostring(a[i]) end
    doBang(a)
  end
end
SELF = measureObj(SECNAME[ME])

function RUNALL()
  local errs = {}
  local function try(label, f)
    local ok, e = xpcall(f, debug.traceback)
    if not ok then e = tostring(e):gsub('\n%s*%[string "VARS=.*$', ''); errs[#errs + 1] = label .. ': ' .. e end
  end
  local sf = SKIN:MakePathAbsolute(SELF:GetOption('ScriptFile'))
  try('load', function() dofile(sf) end)
  if #errs > 0 then error(table.concat(errs, '\n'), 0) end
  if Initialize then try('Initialize', Initialize) end
  for _ = 1, 3 do if Update then try('Update', Update) end end
  for _, c in ipairs(CALLS) do
    local code = rv(c):gsub('%$UserInput%$', '5'):gsub('%$Mouse[XY]:%%%$', '50'):gsub('%$Mouse[XY]%$', '120')
    try(c, function() local f = assert(load(code)); f() end)
    if Update then try('Update after ' .. c, Update) end
  end
  local seen = {}
  for _, w in ipairs(WARN) do if not seen[w] then seen[w] = true; errs[#errs + 1] = w end end
  if #errs > 0 then error(table.concat(errs, '\n'), 0) end
end
