"""Fan, Voltage, Drive, Network and System Info panels."""
import idpage
import caps
import math, re
from rm import Ini, S, write_text
DRV_LUA = r'''-- DrivesView.lua (X2UI 4): finds the drives (Scripts\Get-DriveList.ps1: every local or removable drive), keeps them in your order
-- (gear > REORDER), and shows remaining life / warning / failure from Scripts\Get-DriveHealth.ps1.
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local MAXDRIVES = @DRIVES@
local function letter(k) return ((SKIN:GetVariable('Drive' .. k .. 'Letter') or ''):gsub('[%s:\\/]', ''):upper()) end

function Initialize() ShowRows() end

-- a listed drive without its type yet (new, or set by Setup or an older build): read the types. Checked on the skin's
-- first update - not in Initialize, while the skin is still loading - and again after every drive detection.
local function typesMissing()
    for k = 1, MAXDRIVES do
        if letter(k) ~= '' and (SKIN:GetVariable('Drive' .. k .. 'Type') or '') == '' then return true end
    end
    return false
end
local function readTypes() SKIN:Bang('!CommandMeasure', 'MeasureDriveTypes', 'Run') end
local function checkTypes() if typesMissing() then readTypes() end end
-- the types are also read again once after every load and by DETECT DRIVES, so a wrong reading never stays. Detected() starts
-- it, when the drives are as listed: the script writes them by place in the list.
local again = true
-- DISK: a drive only HWiNFO can name, read before HWiNFO was running (at startup). Read again with the next few detections.
local tries = 6
local function unnamed()
    for k = 1, MAXDRIVES do
        if letter(k) ~= '' and SKIN:GetVariable('Drive' .. k .. 'Type') == 'DISK' then return true end
    end
    return false
end
function Redetect() again = true; tries = 6; SKIN:Bang('!CommandMeasure', 'MeasureDetect', 'Run') end
local first = true
function Update()
    if first then first = false; checkTypes() end
    return 0
end

-- MeasureDetect finished: "C:|D:|E:". Drives already listed keep their places (gone ones drop out, the rest close up),
-- new ones go at the end in letter order. Each drive's type and model move with it.
function Detected()
    local out = SKIN:GetMeasure('MeasureDetect'):GetStringValue() or ''
    local found, list = {}, {}
    for l in out:gmatch('([A-Za-z]):') do l = l:upper(); if not found[l] then found[l] = true; list[#list + 1] = l end end
    if #list == 0 then return end                     -- the script failed: leave the drives as they are
    local cur, kind, model, order, seen = {}, {}, {}, {}, {}
    for k = 1, MAXDRIVES do
        local l = letter(k)
        if l ~= '' then
            cur[#cur + 1] = l
            kind[l] = SKIN:GetVariable('Drive' .. k .. 'Type') or ''; model[l] = SKIN:GetVariable('Drive' .. k .. 'Model') or ''
        end
    end
    for _, l in ipairs(cur) do if found[l] and not seen[l] then seen[l] = true; order[#order + 1] = l end end
    table.sort(list)
    for _, l in ipairs(list) do if not seen[l] then seen[l] = true; order[#order + 1] = l end end
    local same = #order == #cur
    for i = 1, #order do if order[i] ~= cur[i] then same = false end end
    if same then
        if again then again = false; readTypes()
        elseif tries > 0 and unnamed() then tries = tries - 1; readTypes()
        else checkTypes() end
        return
    end
    local vars = SKIN:ReplaceVariables('#@#Variables.inc')
    local types = SKIN:ReplaceVariables('#CURRENTPATH#DriveTypes.inc')
    for k = 1, MAXDRIVES do
        local l = order[k]
        SKIN:Bang('!WriteKeyValue', 'Variables', 'Drive' .. k .. 'Letter', l and (l .. ':') or '', vars)
        SKIN:Bang('!WriteKeyValue', 'Variables', 'Drive' .. k .. 'Type', l and kind[l] or '', types)
        SKIN:Bang('!WriteKeyValue', 'Variables', 'Drive' .. k .. 'Model', l and model[l] or '', types)
    end
    SKIN:Bang('!Refresh')
end

-- ROWS (gear menu): DEFAULT: the panel one row tall; EXTENDED: two rows tall. Rows past what shows are reached with the ROW
-- chip. Older values: expand counts as extended, auto / page as default.
local ROWS = { default = 'DEFAULT', extended = 'EXTENDED' }
local NEXT = { default = 'extended', extended = 'default' }
local function rowsNow() local r = (SKIN:GetVariable('DrivesRows') or ''):lower(); return (r == 'extended' or r == 'expand') and 'extended' or 'default' end
function ShowRows() set('DrvRows', ROWS[rowsNow()]) end
-- the panel's own height: EXTENDED two rows tall, DEFAULT one. Nothing else moves and the layout is not made again.
function CycleRows()
    local r = NEXT[rowsNow()]
    local vars = SKIN:ReplaceVariables('#@#Variables.inc')
    local h = tonumber(SKIN:ParseFormula(SKIN:ReplaceVariables('#DrivesH#'))) or 166
    if r == 'extended' and h < 300 then h = math.max(2 * h + 10, 300) elseif r == 'default' and h >= 300 then h = math.min(math.max(math.floor((h - 10) / 2), 166), 299) end
    SKIN:Bang('!WriteKeyValue', 'Variables', 'DrivesRows', r, vars)
    SKIN:Bang('!WriteKeyValue', 'Variables', 'DrivesH', tostring(h), vars)
    SKIN:Bang('!Refresh')
end

-- lines: <slot>|<life %>|<YES|NO|blank warning>|<YES|NO|blank failure>|<HWINFO|WINDOWS|NONE>
-- three chips above each drive: LIFE nn% (amber under 50, red under 20), WARNING (amber when YES), FAILURE (red when YES)
function Health()
    local out = SKIN:GetMeasure('MeasureHealth'):GetStringValue() or ''
    local on, onT, off, offT = '#ChipOnFill#', '#ChipOnText#', '#ChipOffFill#', '#ChipOffText#'
    for line in out:gmatch('[^\r\n]+') do
        local k, life, warn, fail, src = line:match('^(%d+)|([%d]*)|(%u*)|(%u*)|(%u*)')
        if k then
            local n = tonumber(life)
            set('Drive' .. k .. 'Life', n and ('LIFE ' .. n .. '%') or 'LIFE --')
            local lf, lt = off, offT
            if n then lf = on; lt = (n < 20 and '#BarZone4#') or (n < 50 and '#BarZone3#') or onT end
            set('LFill' .. k, lf); set('LCol' .. k, lt)
            set('WFill' .. k, warn == 'YES' and on or off); set('WCol' .. k, warn == 'YES' and '#BarZone3#' or offT)
            set('FFill' .. k, fail == 'YES' and on or off); set('FCol' .. k, fail == 'YES' and '#BarZone4#' or offT)
            local from = (src == 'HWINFO' and 'HWiNFO S.M.A.R.T.') or (src == 'WINDOWS' and 'Windows disk health') or 'no source'
            set('Drive' .. k .. 'HSrc', from)
            set('Drive' .. k .. 'WTip', 'Drive warning: ' .. (warn ~= '' and warn or 'not reported') .. '  (' .. from .. ')')
            set('Drive' .. k .. 'FTip', 'Drive failure: ' .. (fail ~= '' and fail or 'not reported') .. '  (' .. from .. ')')
        end
    end
    SKIN:Bang('!UpdateMeterGroup', 'Health'); SKIN:Bang('!Redraw')
end
'''
DRIVELIST_PS1 = r'''# Get-DriveList.ps1 (X2UI 4): the drives with a letter and a disk in them - local disks (internal or USB) and
# removable ones (USB sticks, SD / microSD cards; an empty card-reader slot has no size, so it stays out) - as C:|D:|E:.
# Network drives stay out: one that is offline stalls the space readings.
$ErrorActionPreference = 'SilentlyContinue'
$d = @(Get-CimInstance Win32_LogicalDisk | Where-Object { ($_.DriveType -eq 3 -or $_.DriveType -eq 2) -and $_.Size -gt 0 } |
       ForEach-Object { $_.DeviceID } | Sort-Object)
Write-Output ($d -join '|')
'''

DRIVEINFO_PS1 = r'''# Get-DriveInfo.ps1 (X2UI 4): the kind and model of the disk behind each drive letter, for the Drives panel.
#   -Drives "C:|D:||..."  slot order, blanks kept     -OutputFile  Drives\DriveTypes.inc (written only when it changes)
# Kinds: NVME, SATA SSD, SSD, HDD, USB, SD CARD, NETWORK, OPTICAL, VIRTUAL, ARRAY, DISK (a local disk Windows will not
# describe). Each drive is read on its own, so one that cannot be read never stops the rest. Prints CHANGED, OK or FAILED.
# A reading without details (SSD, DISK) never replaces a precise one of the same drive.
param([string]$Drives = '', [Parameter(Mandatory = $true)][string]$OutputFile)
$ErrorActionPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'

# every disk, read once: Get-Disk (bus, model) and Get-PhysicalDisk (media, spindle speed), by disk number
$disk = @{}; $phys = @{}
try { foreach ($x in @(Get-Disk -ErrorAction Stop)) { $disk[[string]$x.Number] = $x } } catch { }
try { foreach ($x in @(Get-PhysicalDisk -ErrorAction Stop)) { $phys[[string]$x.DeviceId] = $x } } catch { }
# Win32_DiskDrive: the hardware ID names NVMe where the bus is hidden (RAID mode, some drivers)
$wmi = @{}
try { foreach ($x in @(Get-CimInstance Win32_DiskDrive -ErrorAction Stop)) { $wmi[[string]$x.Index] = $x } } catch { }
# HWiNFO's S.M.A.R.T. sensors, by drive letter: "S.M.A.R.T.: MODEL (SERIAL) [D:, E:]". Only NVMe drives report available spare.
$hw = @{}
$vsb = Get-ItemProperty -Path 'HKCU:\Software\HWiNFO64\VSB' -ErrorAction SilentlyContinue
if ($vsb) {
    for ($i = 0; $i -lt 2000; $i++) {
        $sn = $vsb."Sensor$i"; if ($null -eq $sn) { if ($i -gt 0 -and $null -eq $vsb."Label$i") { break } else { continue } }
        if ($sn -notmatch 'S\.M\.A\.R\.T\.?:?\s*(.*?)\s*(\([^()]*\))?\s*\[([A-Z]:[^\]]*)\]') { continue }
        $hm = $Matches[1]; $hl = $Matches[3]
        foreach ($c in [regex]::Matches($hl, '([A-Z]):')) {
            $k = $c.Groups[1].Value
            if (-not $hw.ContainsKey($k)) { $hw[$k] = @{ Model = ($hm -replace '\s{2,}', ' '); Spare = $false } }
            if ([string]$vsb."Label$i" -match '(?i)available spare') { $hw[$k].Spare = $true }
        }
    }
}
function Norm([string]$v) { return ($v -replace '[^A-Za-z0-9]', '').ToUpper() }

function Clean([string]$v) {
    if (-not $v) { return '' }
    $v = ($v -replace '[\r\n\t#;\[\]=]+', ' ' -replace '\s{2,}', ' ').Trim()
    return (-join ($v.ToCharArray() | ForEach-Object { if ([int]$_ -ge 32 -and [int]$_ -le 126) { $_ } else { '?' } }))
}

function DiskNumber([string]$l) {
    try { $p = Get-Partition -DriveLetter $l -ErrorAction Stop | Select-Object -First 1; if ($p) { return [string]$p.DiskNumber } } catch { }
    try {   # older Windows / no Storage module: logical disk -> partition -> disk drive
        $ld = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($l):'" -ErrorAction Stop
        foreach ($pt in @(Get-CimAssociatedInstance -InputObject $ld -ResultClassName Win32_DiskPartition -ErrorAction Stop)) {
            foreach ($dd in @(Get-CimAssociatedInstance -InputObject $pt -ResultClassName Win32_DiskDrive -ErrorAction Stop)) { return [string]$dd.Index }
        }
    } catch { }
    if ($hw.ContainsKey($l)) {   # Windows can't say (a dynamic disk): the one disk with the model HWiNFO names for this letter
        $want = Norm $hw[$l].Model
        $hit = @(@($disk.Keys) + @($phys.Keys) + @($wmi.Keys) | Select-Object -Unique | Where-Object {
            $k = $_; $want -and @($disk[$k].FriendlyName, $phys[$k].FriendlyName, $wmi[$k].Model | Where-Object { $_ -and (Norm $_) -eq $want }).Count })
        if ($hit.Count -eq 1) { return [string]$hit[0] }
    }
    return $null
}

function Kind([string]$drive) {
    $l = ([regex]::Match($drive, '[A-Za-z]')).Value.ToUpper()
    if (-not $l) { return @('', '') }
    $ld = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($l):'"
    if ($ld) {
        switch ([int]$ld.DriveType) {
            4 { return @('NETWORK', [string]$ld.ProviderName) }
            5 { return @('OPTICAL', '') }
        }
    }
    $n = DiskNumber $l
    $d = if ($null -ne $n) { $disk[$n] } else { $null }
    $p = if ($null -ne $n) { $phys[$n] } else { $null }
    $w = if ($null -ne $n) { $wmi[$n] } else { $null }
    $h = $hw[$l]
    $media = "$(if ($p) { $p.MediaType })".ToUpper()   # (quoted: an empty $() has no ToUpper and would end the drive's reading)
    # the Storage module names these; a bare CIM read gives the numbers instead ($bus and $BUS would be one variable)
    $BUSNAME = @{ '3' = 'ATA'; '7' = 'USB'; '8' = 'RAID'; '11' = 'SATA'; '12' = 'SD'; '13' = 'MMC'; '14' = 'VIRTUAL'; '15' = 'FILE BACKED VIRTUAL'; '16' = 'SPACES'; '17' = 'NVME' }
    # Get-Disk's bus first, then Get-PhysicalDisk's; unknown (0) and unspecified say nothing
    $buses = @($(if ($d) { $d.BusType }), $(if ($p) { $p.BusType }) | ForEach-Object { ([string]$_).ToUpper() } |
               ForEach-Object { if ($BUSNAME.ContainsKey($_)) { $BUSNAME[$_] } else { $_ } } | Where-Object { $_ -and $_ -notmatch '^(0|UNKNOWN|UNSPECIFIED)$' })
    $bus = if ($buses.Count) { [string]$buses[0] } else { '' }
    if ($media -eq '3') { $media = 'HDD' } elseif ($media -eq '4') { $media = 'SSD' }
    $model = [string]$(if ($d -and $d.FriendlyName) { $d.FriendlyName } elseif ($p) { $p.FriendlyName } else { '' })
    if (-not $model -and $w) { $model = [string]$w.Model }
    if (-not $model -and $h) { $model = [string]$h.Model }
    $m = $model.ToUpper()
    # spindle speed: a number, or a word such as Unknown on some disks (it ended the drive's reading): -1 then, as for none
    $spin = -1; $sp = [int64]0
    if ($p -and [int64]::TryParse("$($p.SpindleSpeed)", [ref]$sp)) { $spin = $sp }
    if ($buses -contains 'NVME' -or $m -match 'NVME' -or ($w -and [string]$w.PNPDeviceID -match 'NVME')) { return @('NVME', $model) }
    if ($h -and $h.Spare -and $bus -ne 'USB') { return @('NVME', $model) }
    if ($bus -eq 'SD' -or $bus -eq 'MMC' -or $m -match '\b(SD|SDXC|SDHC|MICROSD|MMC)\b|CARD READER|SD/MMC') { return @('SD CARD', $model) }
    if ($bus -eq 'USB' -or ($ld -and [int]$ld.DriveType -eq 2)) { return @('USB', $model) }
    if ($bus -match 'FILE BACKED VIRTUAL|VIRTUAL') { return @('VIRTUAL', $model) }
    if ($bus -eq 'RAID' -or $bus -eq 'SPACES') { return @('ARRAY', $model) }
    $ssd = $media -eq 'SSD' -or $spin -eq 0 -or $m -match '\bSSD\b|SOLID STATE'
    $hdd = $media -eq 'HDD' -or ($spin -gt 0 -and $spin -lt 4294967295)
    if ($ssd) { if ($bus -eq 'SATA' -or $bus -eq 'ATA') { return @('SATA SSD', $model) } else { return @('SSD', $model) } }
    if ($hdd) { return @('HDD', $model) }
    return @('DISK', $model)
}

$old = ''
try { if (Test-Path -LiteralPath $OutputFile) { $old = ([IO.File]::ReadAllText($OutputFile)) -replace "`r?`n", "`r`n" } } catch { }
function Old([string]$key) { return ([regex]::Match($old, "(?m)^$key=([^`r`n]*)")).Groups[1].Value }

$lines = New-Object System.Collections.Generic.List[string]
[void]$lines.Add('[Variables]')
$list = @($Drives -split '\|')
for ($i = 0; $i -lt $list.Count; $i++) {
    $k = @('', '')
    try { $k = Kind $list[$i] } catch { if ($list[$i] -match '[A-Za-z]') { $k = @('DISK', '') } }
    $ot = Old "Drive$($i + 1)Type"; $om = Old "Drive$($i + 1)Model"
    if (@('SSD', 'DISK') -contains $k[0] -and $ot -and @('SSD', 'DISK') -notcontains $ot -and (-not $k[1] -or (Clean $k[1]) -ceq $om)) { $k = @($ot, $om) }
    [void]$lines.Add(('Drive{0}Type={1}' -f ($i + 1), (Clean $k[0])))
    [void]$lines.Add(('Drive{0}Model={1}' -f ($i + 1), (Clean $k[1])))
}
$new = ($lines -join "`r`n") + "`r`n"
if ($old -ceq $new) { Write-Output 'OK'; exit 0 }
# CHANGED makes the panel load again: only when the file really was written
try { [IO.File]::WriteAllText($OutputFile, $new, [Text.Encoding]::ASCII); Write-Output 'CHANGED' } catch { Write-Output 'FAILED' }
'''

HEALTH_PS1 = r'''# Get-DriveHealth.ps1 (X2UI 4): remaining life, drive warning and drive failure for the disks behind drive letters.
# Prints  <slot>|<life % or blank>|<YES|NO|blank warning>|<YES|NO|blank failure>|<HWINFO|WINDOWS|NONE>
# HWiNFO first: its S.M.A.R.T. readings "Drive Remaining Life", "Drive Warning" and "Drive Failure" (each needs
# "Report value in Gadget" ticked in HWiNFO), matched to the drive by the letter in HWiNFO's sensor name, else by model. Otherwise Windows' own disk health:
# life = 100 - wear, warning = health "Warning", failure = health "Unhealthy".
param([string]$Drives = '')   # slot order: "C:|D:||..." (blank slots kept, so line numbers match the slots)
$ErrorActionPreference = 'SilentlyContinue'
function Norm([string]$s) { ($s -replace '[^A-Za-z0-9]', '').ToLower() }

# HWiNFO gadget readings, grouped by sensor
$smart = @{}
$vsb = Get-ItemProperty -Path 'HKCU:\Software\HWiNFO64\VSB' -ErrorAction SilentlyContinue
if ($vsb) {
    for ($i = 0; $i -lt 2000; $i++) {
        $sn = $vsb."Sensor$i"; if ($null -eq $sn) { if ($i -gt 0 -and $null -eq $vsb."Label$i") { break } else { continue } }
        if ($sn -notmatch 'S\.M\.A\.R\.T') { continue }
        $lab = [string]$vsb."Label$i"; $val = [string]$vsb."Value$i"
        if (-not $smart.ContainsKey($sn)) { $smart[$sn] = @{} }
        if ($lab -match '(?i)remaining life') { $smart[$sn].Life = ($val -replace '[^0-9.]', '') }
        elseif ($lab -match '(?i)drive warning') { $smart[$sn].Warn = $val }
        elseif ($lab -match '(?i)drive failure') { $smart[$sn].Fail = $val }
    }
}
function YesNo([string]$v) { if ($v -match '(?i)^\s*(yes|1)') { 'YES' } elseif ($v -match '(?i)^\s*(no|0)') { 'NO' } else { '' } }

$letters = @($Drives -split '\|')
for ($i = 0; $i -lt $letters.Count; $i++) {
    $l = ([string]$letters[$i]) -replace '[:\\\s]', ''
    if (-not $l) { continue }
    $life = ''; $warn = ''; $fail = ''; $src = 'NONE'
    $part = Get-Partition -DriveLetter $l -ErrorAction SilentlyContinue | Select-Object -First 1
    $disk = if ($part) { Get-Disk -Number $part.DiskNumber -ErrorAction SilentlyContinue } else { $null }
    $pd = if ($part) { Get-PhysicalDisk | Where-Object { $_.DeviceId -eq [string]$part.DiskNumber } | Select-Object -First 1 } else { $null }
    # HWiNFO: the S.M.A.R.T. sensor that names this drive letter ("... [C:]" or "[D:, E:]"), else the one holding
    # this disk's model (and its serial, when two disks share a model)
    $hits = @($smart.Keys | Where-Object { $_ -match ('\[([A-Z]:,\s*)*' + $l + ':') })
    if (-not $hits.Count -and $disk -and $smart.Count) {
        $model = Norm $disk.FriendlyName; $serial = Norm $disk.SerialNumber
        $hits = @($smart.Keys | Where-Object { $model -and (Norm $_).Contains($model) })
        if ($hits.Count -gt 1 -and $serial) { $s2 = @($hits | Where-Object { (Norm $_).Contains($serial) }); if ($s2.Count) { $hits = $s2 } }
    }
    if ($hits.Count) {
        $h = $smart[$hits[0]]
        if ($h.Life) { $life = [string][math]::Round([double]$h.Life) }
        $warn = YesNo $h.Warn; $fail = YesNo $h.Fail; $src = 'HWINFO'
    }
    # Windows fills whatever HWiNFO did not report
    if ($pd) {
        if (-not $life) { $rc = $pd | Get-StorageReliabilityCounter -ErrorAction SilentlyContinue; if ($rc -and $null -ne $rc.Wear) { $life = [string](100 - [int]$rc.Wear) } }
        $hs = [string]$pd.HealthStatus
        if (-not $warn -and $hs) { $warn = if ($hs -eq 'Warning') { 'YES' } else { 'NO' } }
        if (-not $fail -and $hs) { $fail = if ($hs -eq 'Unhealthy') { 'YES' } else { 'NO' } }
        if ($src -eq 'NONE') { $src = 'WINDOWS' }
    }
    "$($i + 1)|$life|$warn|$fail|$src"
}
'''
REORDER_LUA = r"""-- Reorder.lua (X2UI 4): move a sensor (or drive) one place left/right by swapping two slots.
-- Options: Kind = crit | fan | volt | drive, Slots = number of slots. Keys live in UserSensorInput.inc unless given a file.
local KEYS = {
    crit = { 'CritTemp%d', 'CritTemp%dMin', 'CritTemp%dMax', 'Sensor%dAlarmEnabled' },
    fan = { 'FanSlot%d', 'FanSlot%dName' },
    volt = { 'VoltSlot%d', 'VoltSlot%dMin', 'VoltSlot%dMax', 'VoltSlot%dSet', 'VoltSlot%dBase', 'VoltSlot%dBaseID', 'VoltSlot%dBaseName', 'VoltSlot%dNom' },
    drive = { { 'Drive%dLetter', '#@#Variables.inc' }, { 'Drive%dType', '#CURRENTPATH#DriveTypes.inc' }, { 'Drive%dModel', '#CURRENTPATH#DriveTypes.inc' } },
}
local kind, n
function Initialize()
    kind = SELF:GetOption('Kind', 'fan')
    n = tonumber(SELF:GetOption('Slots', '9')) or 9
end
function Move(k, d)
    local j = k + d
    if j < 1 or j > n or not KEYS[kind] then return end
    -- drives are packed (no gaps): a drive moves only onto another drive
    if kind == 'drive' and (SKIN:GetVariable('Drive' .. j .. 'Letter') or ''):match('%S') == nil then return end
    for _, f in ipairs(KEYS[kind]) do
        local key, file = f, '#@#UserSensorInput.inc'
        if type(f) == 'table' then key, file = f[1], f[2] end
        file = SKIN:ReplaceVariables(file)
        local a, b = string.format(key, k), string.format(key, j)
        local va, vb = SKIN:GetVariable(a) or '', SKIN:GetVariable(b) or ''
        SKIN:Bang('!WriteKeyValue', 'Variables', a, vb, file)
        SKIN:Bang('!WriteKeyValue', 'Variables', b, va, file)
    end
    -- a skin with a reorder mode (Order): keep it on through the refresh, so several moves don't each need gear > REORDER
    if SKIN:GetVariable('Order') then
        SKIN:Bang('!WriteKeyValue', 'Variables', 'Order', '1', SKIN:ReplaceVariables('#CURRENTPATH##CURRENTFILE#'))
    end
    SKIN:Bang('!Refresh')
end
"""
from common import skin_head, ICON, ROOT
from svg2rm import icon_shapes
import ui
from crit import add_vars

# drive health chip icons (stroke icons, 24-unit grid)
DRV_LIFE = '<rect x="2" y="7" width="17" height="10" rx="2"></rect><path d="M22 11v2"></path><path d="M6 10v4M10 10v4"></path>'
DRV_WARN = '<path d="M12 3 2 21h20Z"></path><path d="M12 10v4"></path><path d="M12 17.5v.5"></path>'
DRV_FAIL = '<path d="M8 2h8l6 6v8l-6 6H8l-6-6V8z"></path><path d="m9 9 6 6M15 9l-6 6"></path>'

REG = ['Measure=Registry', 'RegHKey=HKEY_CURRENT_USER', 'RegKey=SOFTWARE\\HWiNFO64\\VSB']


def F(expr):
    """design-px expression (may contain #Vars#) -> scaled formula"""
    return f'(({expr})*#Scale#)'


def frame_var(ini, wv, hv):
    """the standard frame, sized by #wv# x #hv# so the deployer can resize the panel"""
    ini.sec('MeasureFrostedGlass', 'Measure=Plugin', 'Plugin=FrostedGlass', 'Type=#Effect#', 'Corner=Round', 'BorderVisible=0', 'DarkMode=1', 'UpdateDivider=-1')
    ini.sec('MeterFrame', 'Meter=Shape',
            f'Shape=Rectangle {S(1)},{S(1)},{F(f"#{wv}#-2")},{F(f"#{hv}#-2")},{S(8)} | Fill Color #BGColor#,#Opacity# | StrokeWidth 0',
            f'Shape2=Rectangle {S(1)},{S(1)},{F(f"#{wv}#-2")},{F(f"#{hv}#-2")},{S(8)} | Fill Color #PanelColor#,120 | StrokeWidth {S(2)} | Stroke Color #FrameColor#',
            'DynamicVariables=1', 'UpdateDivider=-1')


def gear_var(ini, wv):
    ui.header_icon(ini, 'IconGear', ui.GEARSVG, 0, 21, 'CGear', '[!ToggleMeterGroup Menu][!UpdateMeterGroup Menu][!Redraw]', 'Settings',
                   extra=[f'X={F(f"#{wv}#-18-26")}'])
    # header_icon wrote X from cx=0; the extra X above is the one used (first key wins in this file? no: replace)


def fix_key(ini, meter, key, val):
    """replace key= in a section already written"""
    inside = False
    for k, l in enumerate(ini.lines):
        if l == f'[{meter}]':
            inside = True; continue
        if inside and l.startswith(key + '='):
            ini.lines[k] = f'{key}={val}'; return
        if inside and l == '':
            ini.lines.insert(k, f'{key}={val}'); return


def fix_x(ini, meter, x):
    fix_key(ini, meter, 'X', x)


def boxf(ini, name, x, y, w, h, r=4, group=None, extra=()):
    """box with formula geometry (strings in design px)"""
    ini.sec(name, 'Meter=Shape', f'X={F(x)}', f'Y={F(y)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{F(f"{w}-1")},{F(f"{h}-1")},{S(r)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'DynamicVariables=1', *([f'Group={group}'] if group else []), *extra)


def menu_var(ini, wv, items):
    """gear menu for a resizable panel: buttons spread over the default width (the strip itself follows #wv#)"""
    return items


# ============================================================================ FANS
FAN_TRAIL = [(15.5, 0), (19, 6), (21, 9), (24, 13), (27, 16), (30, 20), (33, 23), (34.5, 28), (35.6, 35), (36.2, 42)]
FAN_LEAD = [(15.5, 60), (19, 58), (21, 57), (24, 56), (27, 56), (30, 56), (33, 56), (35, 56), (36.2, 55), (36.8, 49)]


def fan_blades(cx, cy, k, spin):
    """6 blade paths drawn once at angle 0, each turned with the Shape Rotate modifier about the fan's centre
    (anchor = the centre, measured from the blade's own top-left), as X2ui 2 did: cheap enough for 10 frames a second."""
    import math
    tr = FAN_TRAIL[::2] + [FAN_TRAIL[-1]]
    ld = FAN_LEAD[::2] + [FAN_LEAD[-1]]
    pts = tr + list(reversed(ld))
    paths = []
    for b in range(6):
        d = [(r * k * math.cos(math.radians(a + 60 * b)), r * k * math.sin(math.radians(a + 60 * b))) for r, a in pts]
        mnx, mny = min(x for x, _ in d), min(y for _, y in d)
        p = [f'(({cx}{d[0][0]:+.3f})*#Scale#),(({cy}{d[0][1]:+.3f})*#Scale#)'] + \
            [f'LineTo (({cx}{x:+.3f})*#Scale#),(({cy}{y:+.3f})*#Scale#)' for x, y in d[1:]] + ['ClosePath 1']
        paths.append((' | '.join(p), f'Rotate ({spin}),({-mnx:.3f}*#Scale#),({-mny:.3f}*#Scale#)'))
    return paths


def pump_vanes(cx, cy, k, spin, n=5):
    """pump impeller: n swept vanes (thin filled crescents from the hub out to the casing), turned like the fan blades"""
    import math
    out = []
    for b in range(n):
        lead, trail = [], []
        for j in range(9):
            t = j / 8
            r = 11 + 19 * t
            a = math.radians(360 / n * b + 62 * t ** 1.15)
            w = (3.0 - 1.0 * t) / r                       # half thickness, as an angle
            lead.append((r * math.cos(a - w), r * math.sin(a - w)))
            trail.append((r * math.cos(a + w), r * math.sin(a + w)))
        d = [(x * k, y * k) for x, y in lead + list(reversed(trail))]
        mnx, mny = min(x for x, _ in d), min(y for _, y in d)
        p = [f'(({cx}{d[0][0]:+.3f})*#Scale#),(({cy}{d[0][1]:+.3f})*#Scale#)'] + \
            [f'LineTo (({cx}{x:+.3f})*#Scale#),(({cy}{y:+.3f})*#Scale#)' for x, y in d[1:]] + ['ClosePath 1']
        out.append((' | '.join(p), f'Rotate ({spin}),({-mnx:.3f}*#Scale#),({-mny:.3f}*#Scale#)'))
    return out


# ============================================================================ ROWS AND PAGES
# Fans and Drives hold two rows of slots. A panel tall enough for two rows (Setup makes it so when the second row is in use
# and Quick Launch can give up its place) shows both; at one row high the second row is a page, flipped with the page
# chip in the header (or the mouse wheel over it). Slot positions are fixed at load: each slot's meters get its row
# offset added to their Y, and read the one-row "band" height (#HB#) in place of the panel height, so every existing
# formula still holds. SlotView.lua decides which slots show.
SLOTVIEW_LUA = r'''-- SlotView.lua (X2UI 4): which slots of a panel with rows of slots (Fans: 2 rows, Drives: 4) show, a page at a time. Options: Prefix (meter group and Off
-- variable stem), Slots, PerRow, Used (variable pattern, %d = slot), UsedMode (set = not blank, one = "1"), Dual (variable:
-- 1 when the panel is tall enough for both rows), MeasureGroups (1: switch the slot's measures too), AfterShow (bang
-- pattern run after a slot is shown, %d = slot).
local prefix, n, per, usedPat, usedMode, dualVar, mgroups, after
local page = 0

local function bang(...) SKIN:Bang(...) end
local function used(k)
    local v = SKIN:GetVariable(string.format(usedPat, k)) or ''
    if usedMode == 'one' then return v == '1' end
    return v:match('%S') ~= nil
end

function Initialize()
    prefix = SELF:GetOption('Prefix', 'Fan')
    n = tonumber(SELF:GetOption('Slots', '18')) or 18
    per = tonumber(SELF:GetOption('PerRow', '9')) or 9
    usedPat = SELF:GetOption('Used', 'FanSlot%d')
    usedMode = SELF:GetOption('UsedMode', 'set')
    dualVar = SELF:GetOption('Dual', 'Dual')
    mgroups = SELF:GetOption('MeasureGroups', '0') == '1'
    after = SELF:GetOption('AfterShow', '')
    ShowRows()
end

local pages = 1
function Apply()
    -- rows of PerRow slots; a page holds one row, or two when the panel is tall enough (Dual). Slot k sits in row
    -- floor((k-1)/per) and shows when that row is on the current page (its meters are placed by the row's place on it).
    local dual = tonumber(SKIN:ParseFormula(SKIN:ReplaceVariables('#' .. dualVar .. '#'))) == 1
    local rpp = dual and 2 or 1
    local rows = 1
    for k = 1, n do if used(k) then rows = math.max(rows, math.floor((k - 1) / per) + 1) end end
    pages = math.ceil(rows / rpp)
    if page >= pages then page = 0 end
    for k = 1, n do
        local r = math.floor((k - 1) / per)
        local show = used(k) and math.floor(r / rpp) == page
        bang(show and '!ShowMeterGroup' or '!HideMeterGroup', prefix .. k)
        if mgroups then bang(show and '!EnableMeasureGroup' or '!DisableMeasureGroup', prefix .. k) end
        bang('!SetVariable', prefix .. 'Off' .. k, show and '0' or '1')
        if show and after ~= '' then SKIN:Bang((after:gsub('%%d', tostring(k)))) end
    end
    local paged = pages > 1
    bang('!SetVariable', 'Paged', paged and '1' or '0')
    -- the chip counts what each click steps through: ROW 1, ROW 2 ... (an extended panel's ROW holds two rows of sensors)
    bang('!SetVariable', 'PageText', paged and ('ROW ' .. (page + 1)) or '')
    -- the word first: the chip under it (drawn before it) sizes itself to the word's new width in the same update
    bang('!UpdateMeter', 'MeterPageChip'); bang('!UpdateMeter', 'MeterPageChipBg')
    bang('!UpdateMeter', '*'); bang('!Redraw')
end

function Page(d)
    page = (page + (d or 1)) % math.max(pages, 1)
    Apply()
end

-- ROWS (gear menu), when the skin gives RowsVar (a Variables.inc key: default / extended), RowsText (the variable the menu
-- shows) and HeightVar (the panel's height key): DEFAULT: the panel one row tall; EXTENDED: two rows tall. Either way,
-- rows past what shows are reached with the ROW chip. Older values: expand counts as extended, auto / page as default.
local ROWS = { default = 'DEFAULT', extended = 'EXTENDED' }
local NEXT = { default = 'extended', extended = 'default' }
local function rowsNow()
    local r = (SKIN:GetVariable(SELF:GetOption('RowsVar', '')) or ''):lower()
    return (r == 'extended' or r == 'expand') and 'extended' or 'default'
end
function ShowRows()
    if SELF:GetOption('RowsVar', '') ~= '' then bang('!SetVariable', SELF:GetOption('RowsText', 'RowsText'), ROWS[rowsNow()]) end
end
-- the panel's own height: EXTENDED two rows tall, DEFAULT one. Nothing else moves and the layout is not made again:
-- where the panel sits, and what it covers, is the user's choice.
local function setRows(key, hvar)
    local r = NEXT[rowsNow()]
    local vars = SKIN:ReplaceVariables('#@#Variables.inc')
    local h = tonumber(SKIN:ParseFormula(SKIN:ReplaceVariables('#' .. hvar .. '#'))) or 166
    if r == 'extended' and h < 300 then h = math.max(2 * h + 10, 300) elseif r == 'default' and h >= 300 then h = math.min(math.max(math.floor((h - 10) / 2), 140), 299) end
    bang('!WriteKeyValue', 'Variables', key, r, vars)
    bang('!WriteKeyValue', 'Variables', hvar, tostring(h), vars)
    bang('!Refresh')
end
function CycleRows()
    local key = SELF:GetOption('RowsVar', '')
    if key ~= '' then setRows(key, SELF:GetOption('HeightVar', '')) end
end

function Update() return page end
'''


def rowify(ini, names, off, hvar, hb='#HB#'):
    """slot meters (by section name): add the slot's row offset (design px formula) to Y, and read the one-row band
    height in place of the panel height"""
    names = set(names)
    cur, idx, secs = None, {}, {}
    for i, l in enumerate(ini.lines):
        if l.startswith('[') and l.endswith(']'):
            cur = l[1:-1]
            secs.setdefault(cur, [])
        elif cur is not None:
            secs[cur].append(i)
    for name in names:
        lines = secs.get(name, [])
        if not any(ini.lines[i].startswith('Meter=') for i in lines):
            continue
        for i in lines:
            l = ini.lines[i]
            if l.startswith('Y='):
                v = l[2:]
                assert not re.search(r'[rR]$', v), f'{name}: relative Y'
                l = f'Y=(({v})+({off})*#Scale#)'
            ini.lines[i] = l.replace(f'#{hvar}#', hb)


def secs_since(ini, i0):
    return [l[1:-1] for l in ini.lines[i0:] if l.startswith('[') and l.endswith(']')]


def page_chip(ini, wv, measure, extra_hidden='', order_shift=False):
    """ROW (or PAGE) in the header, left of the panel's icons: a small chip. Clicking it steps to the next row (wrapping);
    scrolling on it steps back and forward. order_shift: the panel reorders across pages, so the chip stays while
    reordering, left of the DONE button"""
    nxt, prv = f'[!CommandMeasure {measure} "Page(1)"]', f'[!CommandMeasure {measure} "Page(-1)"]'
    # right edge as far from the resize icon's drawing (7 into its box) as the icons' drawings are from each other (~22);
    # while reordering, 8 left of DONE
    xe = f"#{wv}#-18-26-68-15" + ("-(#Order#*19)" if order_shift else "")
    hid = f'Hidden=((#Paged#=0){extra_hidden})'
    # the chip (drawn first, under its word): 22 tall, 10 either side of the word; it takes the mouse
    ini.sec('MeterPageChipBg', 'Meter=Shape', 'X=0', f'Y={S(10)}',
            f'Shape=Rectangle ({F(xe)}-[MeterPageChip:W]-{S(20)}),0,([MeterPageChip:W]+{S(20)}),{S(22)},{S(3)} | Fill Color #ChipOnFill# | StrokeWidth 0',
            'DynamicVariables=1', hid, f'LeftMouseUpAction={nxt}', f'MouseScrollUpAction={prv}', f'MouseScrollDownAction={nxt}',
            'MouseOverAction=[!SetVariable PageChipCol "#ControlActive#"][!UpdateMeter MeterPageChip][!Redraw]',
            'MouseLeaveAction=[!SetVariable PageChipCol "#ChipOnText#"][!UpdateMeter MeterPageChip][!Redraw]')
    ini.sec('MeterPageChip', 'Meter=String', 'MeterStyle=sLabel', 'Text=#PageText#', f'X={F(xe + "-10")}', f'Y={S(21)}',
            'StringAlign=RightCenter', f'FontSize={ui.pt(10)}', 'FontWeight=600', 'FontColor=#PageChipCol#', 'DynamicVariables=1', hid)


FAN_IDS = [(f'FanSlot{k}', f'FAN {k}') for k in range(1, caps.FANS + 1)]
VOLT_IDS = [(f'VoltSlot{k}', f'RAIL {k}') for k in range(1, caps.RAILS + 1)]


def fans():
    n, PER = caps.FANS, caps.FAN_PER
    W0, H0 = 1575, 166
    ini = Ini(f'X2UI Fan Monitoring\nEvery fan, pump and flow sensor from HWiNFO, up to {n} (FanSlot1-{n} in UserSensorInput.inc), in rows of {PER}. Two rows show\n'
              'when the panel is tall enough (gear > ROWS: EXTENDED makes it two rows tall), else one; the rest are reached with the ROW chip. Give a fan your own name with\n'
              'FanSlotNName=... in that file; blank uses the HWiNFO label. Stopped fans turn grey. Animation (gear menu) turns the blades of running fans slowly: 2 degrees every 100 ms.\n'
              'A sensor with "pump" in its name (any capitals) shows a pump instead: casing with its outlet and a smaller fan inside, turning at the same speed as the fans.')
    skin_head(ini, 'Fan Monitoring', W0, H0, update='(#FanAnim#=1?100:2000)',
              extra_vars=[*[f'FanSlot{k}Name=' for k in range(1, n + 1)], *[f'FanSlot{k}=' for k in range(PER + 1, n + 1)],
                          '@Include5=#@#UserSensorInput.inc', 'CGear=#ControlColor#',
                          f'CW=((#FansW#-36-{(PER - 1) * 12})/{PER})', 'Dual=(#FansH#>=300?1:0)', 'HB=(#Dual#=1?((#FansH#-64)/2+54):#FansH#)',
                          'RC=(69+(#HB#-81)/2)'])
    frame_var(ini, 'FansW', 'FansH')
    ui.importer_measure(ini, 'fan', once='FanScan402')
    ini.sec('MeasureAnimWrite', 'Measure=Calc', 'Formula=#FanAnim#', 'DynamicVariables=1', 'UpdateDivider=-1',
            'IfCondition=MeasureAnimWrite = 1', 'IfTrueAction=[!SetVariable AnimText "ON"]', 'IfFalseAction=[!SetVariable AnimText "OFF"]',
            'OnUpdateAction=[!WriteKeyValue Variables FanAnim [MeasureAnimWrite] "#@#Variables.inc"][!UpdateMeterGroup Menu][!Redraw]')
    ini.sec('MeasureFrameDiv', 'Measure=Calc', 'Formula=#FanAnim#', 'UpdateDivider=-1', 'IfCondition=MeasureFrameDiv = 1',
            'IfTrueAction=[!SetVariable FanFrameDiv 1]', 'IfFalseAction=[!SetVariable FanFrameDiv 1]')
    for i in range(n):
        k = i + 1
        ini.sec(f'MeasureRPM{k}', *REG, f'RegValue=ValueRaw#FanSlot{k}#', f'Group=Fan{k}', 'UpdateDivider=(#FanAnim#=1?20:1)',
                f'IfCondition=MeasureRPM{k} >= 1',
                f'IfTrueAction=[!SetVariable FanCol{k} "#AccentColor#"][!SetVariable FanVal{k} "#ValueColor#"]',
                f'IfFalseAction=[!SetVariable FanCol{k} "#BarZone1#"][!SetVariable FanVal{k} "#BarZone1#"]')
        ini.sec(f'MeasureUnit{k}', *REG, f'RegValue=Value#FanSlot{k}#', f'Group=Fan{k}', 'UpdateDivider=-1', 'RegExpSubstitute=1',
                'Substitute="^[-0-9.,\\s]+":"","^$":"RPM"',
                comment='unit from HWiNFO: RPM, or l/h for a flow sensor. The pattern must never match an empty string ("+" not "*"): Rainmeter would replace forever and freeze' if k == 1 else None)
        ini.sec(f'MeasureLabel{k}', *REG, f'RegValue=Label#FanSlot{k}#', f'Group=Fan{k}', 'UpdateDivider=(#FanAnim#=1?20:1)',
                'RegExpSubstitute=1', 'Substitute="[()_]":" ","\\s+":" ","^\\s+|\\s+$":""')
        ini.sec(f'MeasureName{k}', 'Measure=String', f'String=#FanSlot{k}Name#', 'IfMatch=^\\s*$',
                f'IfMatchAction=[!SetOption MeterName{k} MeasureName MeasureLabel{k}]', f'IfNotMatchAction=[!SetOption MeterName{k} MeasureName MeasureName{k}]',
                'UpdateDivider=-1', 'DynamicVariables=1')
        ini.sec(f'MeasurePumpTest{k}', 'Measure=String', f'String=#FanSlot{k}Name# [MeasureLabel{k}]', 'DynamicVariables=1', f'Group=Fan{k}', 'UpdateDivider=20',
                'IfMatch=(?i)pump', f'IfMatchAction=[!SetVariable Pump{k} 1][!UpdateMeter MeterFan{k}][!UpdateMeter MeterPump{k}][!Redraw]',
                f'IfNotMatchAction=[!SetVariable Pump{k} 0][!UpdateMeter MeterFan{k}][!UpdateMeter MeterPump{k}][!Redraw]',
                comment='a sensor called ...pump... (any capitals, its HWiNFO label or your own name) shows the pump icon')
        ini.sec(f'MeasureStart{k}', 'Measure=Calc', 'Formula=Random', 'LowBound=0', 'HighBound=359', 'UpdateDivider=-1')
        ini.sec(f'MeasureSpin{k}', 'Measure=Calc', f'Formula=(MeasureSpin{k} + (MeasureRPM{k} >= 1 ? 2 : 0) * #FanAnim#) % 360', f'Group=Fan{k}', comment='animation on: 2 degrees every 100 ms while the fan turns (slow and smooth, as in X2ui 2), random start angle' if k == 1 else None)
    ui.title(ini, 'FAN', 'MONITORING')
    gear_fix(ini, 'FansW')
    k_icon = 52 / 80
    ini.sec('MeasureSlots', 'Measure=Script', 'ScriptFile=#@#Scripts\\SlotView.lua', 'Prefix=Fan', f'Slots={n}', f'PerRow={PER}', 'Used=FanSlot%d',
            'RowsVar=FansRows', 'RowsText=FanRows', 'HeightVar=FansH',
            'UsedMode=set', 'Dual=Dual', 'MeasureGroups=1', 'UpdateDivider=-1', 'OnUpdateAction=[!CommandMeasure MeasureSlots "Apply()"]',
            comment='which fans show: the filled slots, both rows when the panel is tall enough, else the row on the page chip')
    for i in range(n):
        k = i + 1
        c, r = i % PER, i // PER
        i0 = len(ini.lines)
        g = f'Group=Fan{k}'
        x0 = f'(18+{c}*(#CW#+12))'
        tc = f'({x0}+#CW#/2)'
        boxf(ini, f'MeterNameBox{k}', x0, '42', '#CW#', '22', group=f'Fan{k}')
        ini.sec(f'MeterName{k}', 'Meter=String', 'MeterStyle=sLabel', f'MeasureName=MeasureLabel{k}', f'X={F(tc)}', f'Y={F("53")}',
                'StringAlign=CenterCenter', f'FontSize={ui.pt(11)}', f'W={F("#CW#-8")}', f'H={S(16)}', 'ClipString=1', g)
        boxf(ini, f'MeterBox{k}', x0, '69', '#CW#', '(#FansH#-81)', group=f'Fan{k}')
        # fan: ring, six blades (turning), hub
        # icon + reading centred together in the cell for a four-digit reading (fixed, so the icon never moves when the
        # number changes width); shorter numbers just end a little earlier
        gw = f'({76 * k_icon:.2f}+12+66)'
        left = f'({tc}-{gw}/2)'
        cx = f'{left}+{38 * k_icon:.2f}'
        blades = fan_blades(cx, '#RC#', k_icon * 0.92, f'([MeasureStart{k}]+[MeasureSpin{k}])')
        opts = ['Meter=Shape', 'X=0', 'Y=0',
                f'Shape=Ellipse {F(cx)},{F("#RC#")},{S(38 * k_icon)} | Fill Color 0,0,0,0 | StrokeWidth {S(2.6 * k_icon)} | Stroke Color #FanCol{k}#']
        for b, (p, rot) in enumerate(blades):
            opts.append(f'Shape{b + 2}=Path B{b} | Fill Color #FanCol{k}# | StrokeWidth 0 | {rot}')
            opts.append(f'B{b}={p}')
        opts.append(f'Shape8=Ellipse {F(cx)},{F("#RC#")},{S(9 * k_icon)} | Fill Color #PanelColor# | StrokeWidth {S(2.6 * k_icon)} | Stroke Color #FanCol{k}#')
        # fan / pump: shown by their Hidden formulas only (not in group Fan<k>: a !ShowMeterGroup would override the formula)
        ini.sec(f'MeterFan{k}', *opts, 'DynamicVariables=1', f'Group=FanIcon{k}', 'UpdateDivider=#FanFrameDiv#', f'Hidden=((#Pump{k}#=1)||(#FanOff{k}#=1))')
        # pump (as X2ui 2 drew it): a volute casing, point-symmetric. The wall is one filled outline: a circle-ish band whose
        # outer edge spirals out (top-left and bottom-right quarters) into two straight tabs, the outlet at the top running
        # right and the inlet at the bottom running left. The tabs' inner edges are tangent to the casing's inner circle, so
        # nothing reaches inside it: the gap between the casing and the inner fan stays clear. A smaller fan turns inside.
        import math
        u = k_icon
        RI, RO, TT, TL = 31.75, 38.25, 9.5, 40        # inner radius, outer radius, tab thickness, tab length (design units)
        RT = RI + TT                                    # tab outer edge (the spiral grows from RO to RT)
        def P(x, y):                                    # design units, y up -> skin coordinates
            return f'{F(f"{cx}{x * u:+.3f}")},{F(f"#RC#{-y * u:+.3f}")}'
        def arc(a0, a1, r0, r1, step=6):
            n = max(2, int(abs(a1 - a0) / step))
            out = []
            for j in range(n + 1):
                t = j / n
                a = math.radians(a0 + (a1 - a0) * t)
                r = r0 + (r1 - r0) * (0.5 - 0.5 * math.cos(math.pi * t))   # eased, so it meets the circle smoothly
                out.append((r * math.cos(a), r * math.sin(a)))
            return out
        notch = math.degrees(math.asin(RI / RO))        # where the outer circle meets a tab's inner edge (~56 deg)
        pts = [(TL, RI), (TL, RT), (0, RT)]
        pts += arc(90, 180, RT, RO)                     # top-left: spiral from the outlet tab down to the casing
        pts += arc(180, 180 + notch, RO, RO)            # left, round to where the inlet tab leaves
        pts += [(-TL, -RI), (-TL, -RT), (0, -RT)]       # inlet tab, running left along the bottom
        pts += arc(270, 360, RT, RO)                    # bottom-right: spiral back to the casing
        pts += arc(0, notch, RO, RO)                    # right, round to the outlet tab's underside
        wall = [P(*pts[0])] + [f'LineTo {P(*p)}' for p in pts[1:]] + ['ClosePath 1']
        inner = 0.74                                    # inner fan size against a fan
        pblades = fan_blades(cx, '#RC#', u * 0.92 * inner, f'([MeasureStart{k}]+[MeasureSpin{k}])')
        popts = ['Meter=Shape', 'X=0', 'Y=0',
                 f'Shape=Path PW | Fill Color #FanCol{k}# | StrokeWidth 0',
                 f'PW={" | ".join(wall)}',
                 f'Shape2=Ellipse {F(cx)},{F("#RC#")},{S(RI * u)} | StrokeWidth 0',
                 'Shape3=Combine Shape | Exclude Shape2',
                 f'Shape4=Ellipse {F(cx)},{F("#RC#")},{S(28 * u)} | Fill Color 0,0,0,0 | StrokeWidth {S(1.6 * u)} | Stroke Color #FanCol{k}#']
        for b2, (p, rot) in enumerate(pblades):
            popts.append(f'Shape{b2 + 5}=Path V{b2} | Fill Color #FanCol{k}# | StrokeWidth 0 | {rot}')
            popts.append(f'V{b2}={p}')
        n2 = len(pblades) + 5
        popts.append(f'Shape{n2}=Ellipse {F(cx)},{F("#RC#")},{S(9 * u * inner)} | Fill Color #PanelColor# | StrokeWidth {S(2.6 * u * inner)} | Stroke Color #FanCol{k}#')
        ini.sec(f'MeterPump{k}', *popts, 'DynamicVariables=1', f'Group=FanIcon{k}', 'UpdateDivider=#FanFrameDiv#', f'Hidden=((#Pump{k}#=0)||(#FanOff{k}#=1))')
        ini.sec(f'MeterRPM{k}', 'Meter=String', 'MeterStyle=sValue', f'MeasureName=MeasureRPM{k}', 'NumOfDecimals=0',
                f'X={F(f"{left}+{76 * k_icon + 12:.2f}")}', f'Y={F("#RC#-21")}', f'FontSize={ui.pt(28)}', f'FontColor=#FanVal{k}#', 'DynamicVariables=1', g)
        ini.sec(f'MeterRPMUnit{k}', 'Meter=String', 'MeterStyle=sUnit', f'MeasureName=MeasureUnit{k}', f'X={F(f"{left}+{76 * k_icon + 13:.2f}")}', f'Y={F("#RC#+13")}',
                f'FontSize={ui.pt(10)}', 'DynamicVariables=1', g)
        rowify(ini, secs_since(ini, i0), f'(({r}%(1+#Dual#))*(#HB#-44))', 'FansH')
    page_chip(ini, 'FansW', 'MeasureSlots', order_shift=True)
    v = gear_menu_var(ini, 'FansW', [
        ('BtnDetect', 'AUTO-DETECT FANS', '[!CommandMeasure MeasureImport "Run"][!SetOption BtnDetectText Text "DETECTING..."][!UpdateMeter BtnDetectText][!Redraw]'),
        ('BtnOrder', 'REORDER', '[!SetVariable Order 1][!HideMeterGroup Menu][!UpdateMeter *][!Redraw]'),
        ('BtnRows', 'ROWS: #FanRows#', '[!CommandMeasure MeasureSlots "CycleRows()"]'),
        ('BtnAnim', 'ANIMATION: #AnimText#', '[!WriteKeyValue Variables FanAnim (1-#FanAnim#) "#@#Variables.inc"][!Refresh]'),
        ('BtnFile', 'EDIT SENSOR IDS', idpage.open_action(FAN_IDS)),
    ], W0)

    # ---- reorder mode (gear > REORDER): arrows on the name boxes move a sensor one place; DONE leaves
    ini.sec('MeasureOrder', 'Measure=Script', 'ScriptFile=#@#Scripts\\Reorder.lua', 'Kind=fan', f'Slots={n}', 'UpdateDivider=-1')
    ov = ['Order=0', 'Paged=0', 'PageText=', 'PageChipCol=#ChipOnText#']
    for i in range(n):
        k = i + 1
        c, r = i % PER, i // PER
        i0 = len(ini.lines)
        x0 = f'(18+{c}*(#CW#+12))'
        hid = f'Hidden=((#Order#=0)||(#FanOff{k}#=1))'
        ov.append(ui.arrow_btn(ini, f'OrdL{k}', F(x0), S(42), 'left', f'[!CommandMeasure MeasureOrder "Move({k},-1)"]', 'Move left',
                               extra=[hid, 'Group=Order']))
        ov.append(ui.arrow_btn(ini, f'OrdR{k}', F(f'{x0}+#CW#-22'), S(42), 'right', f'[!CommandMeasure MeasureOrder "Move({k},1)"]', 'Move right',
                               extra=[hid, 'Group=Order']))
        rowify(ini, secs_since(ini, i0), f'(({r}%(1+#Dual#))*(#HB#-44))', 'FansH')
        ov.append(f'FanOff{k}=0')
    _, a = ui.button(ini, 'BtnOrderDone', 0, 6, 'DONE', '[!SetVariable Order 0][!WriteKeyValue Variables Order 0 "#CURRENTPATH##CURRENTFILE#"][!UpdateMeter *][!Redraw]', w=80, hidden='(#Order#=0)')
    fix_key(ini, 'BtnOrderDone', 'X', F('#FansW#-18-30-10-80')); fix_key(ini, 'BtnOrderDone', 'Y', S(6))
    fix_key(ini, 'BtnOrderDoneText', 'X', F('#FansW#-18-30-10-40')); fix_key(ini, 'BtnOrderDoneText', 'Y', S(21))
    ov.append(a)
    add_vars(ini, ov)
    ui.set_key(ini, 'BtnRows', 'ToolTipText', 'How tall the panel is.#CRLF#DEFAULT: one row of fans.#CRLF#EXTENDED: two rows.#CRLF#'
               'Rows past those are reached with the ROW chip either way. Only this panel changes size; nothing else moves.')
    add_vars(ini, v + ['AnimText=ON', 'FanFrameDiv=1', 'FanRows=DEFAULT'] + [f'Pump{k}=0' for k in range(1, n + 1)] + [f'FanCol{k}=#AccentColor#' for k in range(1, n + 1)] + [f'FanVal{k}=#ValueColor#' for k in range(1, n + 1)])
    idpage.add(ini, FAN_IDS, 'FansW', 'FansH', W0, H0, per_page=PER)
    ini.write('Skins/Fan Monitoring/Fan Monitoring.ini')


def gear_fix(ini, wv):
    ui.gear(ini, 0)
    fix_x(ini, 'IconGear', F(f'#{wv}#-18-26'))


def resize_action(name):
    return (f'[!WriteKeyValue Variables ResizeTarget "{name}" "#@#Variables.inc"][!ActivateConfig "{ROOT}\\Resize" "Resize.ini"]'
            '[!HideMeterGroup Menu][!Redraw]')


def gear_menu_var(ini, wv, items, w0, h0=None):
    """gear page for a resizable panel: follows #wv# x #hv# (FansW -> FansH ...)"""
    hv = wv[:-1] + 'H'
    H0 = {'FramesH': 342, 'NetH': 308, 'InfoH': 190}.get(hv, 166)
    return ui.gear_menu(ini, w0, items, wexpr=f'#{wv}#', hexpr=f'#{hv}#', h0=h0 or H0)


# ============================================================================ VOLTAGE
def voltage():
    n, PER = caps.RAILS, caps.RAIL_PER
    W0, H0 = 1700, 166
    ini = Ini(f'X2UI Voltage Monitoring\nEvery rail from HWiNFO, up to {n} (VoltSlot1-{n}), in rows of {PER}: two rows show when the panel is tall enough (gear > ROWS:\n'
              'EXTENDED makes it two rows tall), else one; the rest are reached with the ROW chip. Ranges are inferred (Scripts\\X2uiRanges.lua):\n'
              '  ATX  - +12V/+5V/+3.3V/standby rails: nominal from the rail name, +-5%, centred deviation bar\n'
              '  LOAD - VCORE/SOC/GPU core: 0.6 V up to 1.5 V or the session peak, normal fill bar\n'
              '  AUTO - anything else: first reading +-5%, centred deviation bar\n'
              'RANGES: MANUAL in the gear menu uses VoltSlotNMin/Max from UserSensorInput.inc for every rail.\n'
              'A rail outside its range for 3 updates opens the alert popup over Critical Monitoring (VoltAlerts=1).')
    skin_head(ini, 'Voltage Monitoring', W0, H0,
              extra_vars=[*[f'VoltSlot{k}{m}=' for k in range(1, n + 1) for m in ('', 'Min', 'Max')], *[f'VoltSlot{k}Set=0' for k in range(1, n + 1)], *[f'VoltSlot{k}{m}=' for k in range(1, n + 1) for m in ('Base', 'BaseID')],
                          '@Include5=#@#UserSensorInput.inc', 'CGear=#ControlColor#',
                          f'CW=((#VoltW#-36-{(PER - 1) * 12})/{PER})', 'Dual=(#VoltH#>=300?1:0)', 'HB=(#Dual#=1?((#VoltH#-64)/2+54):#VoltH#)',
                          'RC=(69+(#HB#-81)/2)'])
    frame_var(ini, 'VoltW', 'VoltH')
    ui.importer_measure(ini, 'volt', once='VoltScan402')
    for i in range(n):
        k = i + 1
        # every rail's readings keep running whichever row is on screen: the alerts watch all of them
        ini.sec(f'MeasureVolt{k}', *REG, f'RegValue=ValueRaw#VoltSlot{k}#', f'Group=Rail{k}', comment=f'---------- rail {k}')
        ini.sec(f'MeasureVoltName{k}', *REG, f'RegValue=Label#VoltSlot{k}#', f'Group=Rail{k}', 'UpdateDivider=300',
                'RegExpSubstitute=1', 'Substitute="[()_]":" ","\\s+":" ","^\\s+|\\s+$":""')
        ini.sec(f'MeasureVMin{k}', 'Measure=String', f'String=#VoltSlot{k}Min#', 'UpdateDivider=-1')
        ini.sec(f'MeasureVMax{k}', 'Measure=String', f'String=#VoltSlot{k}Max#', 'UpdateDivider=-1')
    ini.sec('MeasureRanges', 'Measure=Script', 'ScriptFile=#@#Scripts\\VoltagePanel.lua', f'Rails={n}', 'Alert=1',
            comment='works out each rail\'s range and bar, and opens the alert popup')
    ui.title(ini, 'VOLTAGE', 'MONITORING')
    gear_fix(ini, 'VoltW')
    ini.sec('MeasureSlots', 'Measure=Script', 'ScriptFile=#@#Scripts\\SlotView.lua', 'Prefix=Rail', f'Slots={n}', f'PerRow={PER}', 'Used=VoltSlot%d',
            'RowsVar=VoltRows', 'RowsText=RailRows', 'HeightVar=VoltH', 'UsedMode=set', 'Dual=Dual', 'UpdateDivider=-1', 'OnUpdateAction=[!CommandMeasure MeasureSlots "Apply()"]',
            comment='which rails show: the filled slots, both rows when the panel is tall enough, else the row on the ROW chip')
    for i in range(n):
        k = i + 1
        c, r = i % PER, i // PER
        i0 = len(ini.lines)
        g = f'Group=Rail{k}'
        x0 = f'(18+{c}*(#CW#+12))'
        tc = f'({x0}+#CW#/2)'
        boxf(ini, f'MeterNameBox{k}', x0, '42', '#CW#', '22', group=f'Rail{k}')
        ini.sec(f'MeterName{k}', 'Meter=String', 'MeterStyle=sLabel', f'MeasureName=MeasureVoltName{k}', f'X={F(tc)}', f'Y={F("53")}',
                'StringAlign=CenterCenter', f'FontSize={ui.pt(11)}', f'W={F("#CW#-8")}', f'H={S(16)}', 'ClipString=1', 'StringCase=Upper', g,
                f'ToolTipText=[MeasureVoltName{k}]#CRLF#[#VMode{k}]  [#VLo{k}] - [#VHi{k}] V')
        boxf(ini, f'MeterBox{k}', x0, '69', '#CW#', '(#VoltH#-81)', group=f'Rail{k}')
        ini.sec(f'MeterVolt{k}', 'Meter=String', 'MeterStyle=sValue', f'MeasureName=MeasureVolt{k}', 'NumOfDecimals=2', 'Text=%1 V',
                f'X={F(tc)}', f'Y={F("#RC#-27")}', 'StringAlign=Center', f'FontSize={ui.pt(28)}',
                'InlinePattern2= V$', f'InlineSetting2=Size | {ui.pt(10)}', 'InlinePattern3= V$', 'InlineSetting3=Color | #UnitColor#', g)
        bx = f'({x0}+12)'
        bw_expr = '(#CW#-24)'
        # LOAD rails: fill bar; the rest: centred deviation bar. VoltagePanel.lua picks one (VWant 1 / 2); both stay hidden while the
        # rail is on another row (RailOff, from SlotView.lua). Not in group Rail<k>: a !ShowMeterGroup would override the formulas.
        ini.sec(f'MeterFill{k}', 'Meter=Shape', f'X={F(bx)}', f'Y={F("#RC#+16")}', *fill_bar_shapes(bw_expr, 8, f'[#VFill{k}]'),
                'DynamicVariables=1', f'Hidden=((#RailOff{k}#=1)||(#VWant{k}#<>1))')
        ini.sec(f'MeterDev{k}', 'Meter=Shape', f'X={F(bx)}', f'Y={F("#RC#+16")}', *dev_bar_shapes(bw_expr, 8, f'[#VDev{k}]'),
                'DynamicVariables=1', f'Hidden=((#RailOff{k}#=1)||(#VWant{k}#<>2))')
        # fill bars' normal point (the centre set for the rail, else its saved normal reading): the mark the centred bars have
        ini.sec(f'MeterMark{k}', 'Meter=Shape', f'X={F(f"{bx}+{bw_expr}*Clamp([#VMark{k}],0,1)")}', f'Y={F("#RC#+16")}',
                f'Shape=Line 0,{S(-2)},0,{S(10)} | StrokeWidth {S(1.5)} | Stroke Color #TertiaryColor#',
                'DynamicVariables=1', f'Hidden=((#RailOff{k}#=1)||(#VMarkOn{k}#=0))')
        rowify(ini, secs_since(ini, i0), f'(({r}%(1+#Dual#))*(#HB#-44))', 'VoltH')
    page_chip(ini, 'VoltW', 'MeasureSlots', order_shift=True)
    v = gear_menu_var(ini, 'VoltW', [
        ('BtnRanges', 'RANGES: #VoltRanges#', '[!SetVariable VoltRanges "[#VoltRangesNext]"][!WriteKeyValue Variables VoltRanges "[#VoltRangesNext]" "#@#Variables.inc"][!Refresh]'),
        ('BtnEdit', 'EDIT RANGES', f'[!ActivateConfig "{ROOT}\\Voltage Monitoring\\Ranges" "Ranges.ini"][!SnapEdges 0 "{ROOT}\\Voltage Monitoring\\Ranges"][!Move "#CURRENTCONFIGX#" "#CURRENTCONFIGY#" "{ROOT}\\Voltage Monitoring\\Ranges"][!ZPos "2" "{ROOT}\\Voltage Monitoring\\Ranges"][!HideMeterGroup Menu][!Redraw]'),
        ('BtnOrder', 'REORDER', '[!SetVariable Order 1][!HideMeterGroup Menu][!UpdateMeter *][!Redraw]'),
        ('BtnRows', 'ROWS: #RailRows#', '[!CommandMeasure MeasureSlots "CycleRows()"]'),
        ('BtnAlerts', 'ALERTS: #VoltAlertText#', '[!SetVariable VoltAlerts (1-#VoltAlerts#)][!WriteKeyValue Variables VoltAlerts (1-#VoltAlerts#) "#@#Variables.inc"][!Refresh]'),
        ('BtnFile', 'EDIT SENSOR IDS', idpage.open_action(VOLT_IDS)),
        ('BtnDetect', 'AUTO-DETECT', '[!CommandMeasure MeasureImport "Run"][!SetOption BtnDetectText Text "DETECTING..."][!UpdateMeter BtnDetectText][!Redraw]'),
    ], W0)
    ui.set_key(ini, 'BtnRows', 'ToolTipText', 'How tall the panel is.#CRLF#DEFAULT: one row of rails.#CRLF#EXTENDED: two rows.#CRLF#'
               'Rows past those are reached with the ROW chip either way. Only this panel changes size; nothing else moves.')
    add_vars(ini, v + [f'VFill{k}=0' for k in range(1, n + 1)] + [f'VDev{k}=0' for k in range(1, n + 1)] + [f'VMark{k}=-1' for k in range(1, n + 1)]
             + [f'VWant{k}=0' for k in range(1, n + 1)] + [f'VMarkOn{k}=0' for k in range(1, n + 1)]
             + [f'VMode{k}=' for k in range(1, n + 1)] + [f'VLo{k}=' for k in range(1, n + 1)] + [f'VHi{k}=' for k in range(1, n + 1)]
             + ['VoltRangesNext=MANUAL', 'VoltAlertText=ON', 'RailRows=DEFAULT', 'Paged=0', 'PageText=', 'PageChipCol=#ChipOnText#'])
    ini.sec('MeasureRangesText', 'Measure=String', 'String=#VoltRanges#', 'IfMatch=AUTO', 'IfMatchAction=[!SetVariable VoltRangesNext "MANUAL"]',
            'IfNotMatchAction=[!SetVariable VoltRangesNext "AUTO"]', 'UpdateDivider=-1')
    ini.sec('MeasureAlertText', 'Measure=Calc', 'Formula=#VoltAlerts#', 'IfCondition=MeasureAlertText = 1',
            'IfTrueAction=[!SetVariable VoltAlertText "ON"]', 'IfFalseAction=[!SetVariable VoltAlertText "OFF"]', 'UpdateDivider=-1')

    # ---- reorder mode (gear > REORDER): arrows on the name boxes move a sensor one place; DONE leaves
    ini.sec('MeasureOrder', 'Measure=Script', 'ScriptFile=#@#Scripts\\Reorder.lua', 'Kind=volt', f'Slots={n}', 'UpdateDivider=-1')
    ov = ['Order=0']
    for i in range(n):
        k = i + 1
        c, r = i % PER, i // PER
        i0 = len(ini.lines)
        x0 = f'(18+{c}*(#CW#+12))'
        hid = f'Hidden=((#Order#=0)||(#RailOff{k}#=1))'
        ov.append(ui.arrow_btn(ini, f'OrdL{k}', F(x0), S(42), 'left', f'[!CommandMeasure MeasureOrder "Move({k},-1)"]', 'Move left',
                               extra=[hid, 'Group=Order']))
        ov.append(ui.arrow_btn(ini, f'OrdR{k}', F(f'{x0}+#CW#-22'), S(42), 'right', f'[!CommandMeasure MeasureOrder "Move({k},1)"]', 'Move right',
                               extra=[hid, 'Group=Order']))
        rowify(ini, secs_since(ini, i0), f'(({r}%(1+#Dual#))*(#HB#-44))', 'VoltH')
        ov.append(f'RailOff{k}=0')
    _, a = ui.button(ini, 'BtnOrderDone', 0, 6, 'DONE', '[!SetVariable Order 0][!WriteKeyValue Variables Order 0 "#CURRENTPATH##CURRENTFILE#"][!UpdateMeter *][!Redraw]', w=80, hidden='(#Order#=0)')
    fix_key(ini, 'BtnOrderDone', 'X', F('#VoltW#-18-30-10-80')); fix_key(ini, 'BtnOrderDone', 'Y', S(6))
    fix_key(ini, 'BtnOrderDoneText', 'X', F('#VoltW#-18-30-10-40')); fix_key(ini, 'BtnOrderDoneText', 'Y', S(21))
    ov.append(a)
    add_vars(ini, ov)
    idpage.add(ini, VOLT_IDS, 'VoltW', 'VoltH', W0, H0, per_page=PER)
    ini.write('Skins/Voltage Monitoring/Voltage Monitoring.ini')
    write_text('@Resources/Scripts/X2uiRanges.lua', RANGES_LUA)
    write_text('@Resources/Scripts/VoltagePanel.lua', VOLT_LUA)


def _dash():
    return f'StrokeStartCap Flat | StrokeEndCap Flat | StrokeDashes {ui.SEG:.4f},{ui.GAP:.4f} | StrokeDashCap Flat'


def fill_bar_shapes(wexpr, h, lit):
    """tick bar with a formula width (design-px expression); lit = 0..1"""
    ym = S(h / 2)
    W = F(wexpr)
    out = [f'Shape=Rectangle 0,0,{W},{S(h)} | Fill Color 0,0,0,1 | StrokeWidth 0',
           f'Shape2=Line 0,{ym},{W},{ym} | Stroke Color #BarOff# | StrokeWidth {S(h)} | {_dash()}']
    zones = [0, .27, .54, .79, 1]
    for z in range(4):
        a, b = F(f'{wexpr}*{zones[z]}'), F(f'{wexpr}*{zones[z + 1]}')
        litw = F(f'{wexpr}*Clamp({lit},0,1)')
        out.append(f'Shape{z + 3}=Line {a},{ym},(Max({a},Min({litw},{b}))),{ym} | Stroke Color #BarZone{z + 1}# | StrokeWidth {S(h)} | {_dash()}')
    return out


def dev_bar_shapes(wexpr, h, dev):
    """centred deviation bar: dev -1..1, 0 = nominal (centre). Teal near the centre, amber, then rust at both ends."""
    ym = S(h / 2)
    W = F(wexpr)
    half = F(f'{wexpr}/2')
    out = [f'Shape=Rectangle 0,0,{W},{S(h)} | Fill Color 0,0,0,1 | StrokeWidth 0',
           f'Shape2=Line 0,{ym},{W},{ym} | Stroke Color #BarOff# | StrokeWidth {S(h)} | {_dash()}']
    edges = [0, .4, .75, 1.0]
    cols = ['#BarZone2#', '#BarZone3#', '#BarZone4#']
    k = 3
    for side in (1, -1):
        lit = F(f'{wexpr}/2*Clamp({side}*({dev}),0,1)')
        for z in range(3):
            a, b = F(f'{wexpr}/2*{edges[z]}'), F(f'{wexpr}/2*{edges[z + 1]}')
            sgn = '+' if side == 1 else '-'
            x0 = f'({half}{sgn}{a})'
            x1 = f'({half}{sgn}Max({a},Min({lit},{b})))'
            out.append(f'Shape{k}=Line {x0},{ym},{x1},{ym} | Stroke Color {cols[z]} | StrokeWidth {S(h)} | {_dash()}')
            k += 1
    out.append(f'Shape{k}=Line {half},{S(-2)},{half},{S(h + 2)} | StrokeWidth {S(1.5)} | Stroke Color #TertiaryColor#')
    return out


RANGES_LUA = r'''-- X2uiRanges.lua (X2UI 4)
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
'''

VOLT_LUA = r'''-- VoltagePanel.lua (X2UI 4): ranges, bars and alerts for Voltage Monitoring

local N, sum, cnt, peak, over, shown, marked, t0
local GRACE, RUN = 60, 5   -- no alerts for the first 60 s after loading; a rail must be out for 5 updates in a row (10 s)

function Initialize()
    dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiRanges.lua')))
    N = tonumber(SELF:GetOption('Rails', '10')) or 10
    sum, cnt, peak, over, shown, marked = {}, {}, {}, {}, {}, {}
    t0 = os.time()
end

local function str(m) local x = SKIN:GetMeasure(m); return x and x:GetStringValue() or '' end
local function num(m) local x = SKIN:GetMeasure(m); return x and x:GetValue() or 0 end

-- AUTO rails (no nominal in the name) are judged against their own normal reading: the average of the first 30 readings,
-- saved once to UserSensorInput.inc (VoltSlotNBase, for sensor VoltSlotNBaseID) so the panel and the alert popup use the
-- same value and it survives refreshes. Until it is saved, an AUTO rail never raises an alert.
local function baseOf(k, slot, v)
    if SKIN:GetVariable('VoltSlot' .. k .. 'BaseID', '') == slot then
        local b = tonumber(SKIN:GetVariable('VoltSlot' .. k .. 'Base', ''))
        if b and b > 0 then return b, true end
    end
    sum[k] = (sum[k] or 0) + v; cnt[k] = (cnt[k] or 0) + 1
    local avg = sum[k] / cnt[k]
    if cnt[k] >= 30 then
        local file = SKIN:ReplaceVariables('#@#UserSensorInput.inc')
        local txt = string.format('%.4f', avg)
        SKIN:Bang('!WriteKeyValue', 'Variables', 'VoltSlot' .. k .. 'Base', txt, file)
        SKIN:Bang('!WriteKeyValue', 'Variables', 'VoltSlot' .. k .. 'BaseID', slot, file)
        SKIN:Bang('!WriteKeyValue', 'Variables', 'VoltSlot' .. k .. 'BaseName', str('MeasureVoltName' .. k), file)
        SKIN:Bang('!SetVariable', 'VoltSlot' .. k .. 'BaseName', str('MeasureVoltName' .. k))
        SKIN:Bang('!SetVariable', 'VoltSlot' .. k .. 'Base', txt); SKIN:Bang('!SetVariable', 'VoltSlot' .. k .. 'BaseID', slot)
        return avg, true
    end
    return avg, false
end


function Update()
    local manual = SKIN:GetVariable('VoltRanges', 'AUTO'):upper() == 'MANUAL'
    local alerts = tonumber(SKIN:GetVariable('VoltAlerts', '1')) == 1
    for k = 1, N do
        local slot = SKIN:GetVariable('VoltSlot' .. k, '')
        if slot ~= '' then
            local v = num('MeasureVolt' .. k)
            if v > 0 then
                local base, settled = baseOf(k, slot, v)
                peak[k] = math.max(peak[k] or 0, v)
                local mode, lo, hi, nom = X2Ranges.classify(str('MeasureVoltName' .. k), v, base, peak[k], manual or SKIN:GetVariable('VoltSlot' .. k .. 'Set', '0') == '1',
                    str('MeasureVMin' .. k), str('MeasureVMax' .. k), SKIN:GetVariable('VoltSlot' .. k .. 'Nom', ''))
                SKIN:Bang('!SetVariable', 'VMode' .. k, mode)
                SKIN:Bang('!SetVariable', 'VLo' .. k, string.format('%.2f', lo))
                SKIN:Bang('!SetVariable', 'VHi' .. k, string.format('%.2f', hi))
                local want = (mode == 'LOAD' or not nom) and 'Fill' or 'Dev'
                local mark = tonumber(SKIN:GetVariable('VoltSlot' .. k .. 'Nom', '')) or base
                local showMark = (want == 'Fill' and mark ~= nil)
                SKIN:Bang('!SetVariable', 'VMark' .. k, showMark and string.format('%.4f', (mark - lo) / (hi - lo)) or '-1')
                if marked[k] ~= showMark then
                    SKIN:Bang('!SetVariable', 'VMarkOn' .. k, showMark and '1' or '0'); SKIN:Bang('!UpdateMeter', 'MeterMark' .. k); marked[k] = showMark
                end
                if want == 'Fill' then
                    SKIN:Bang('!SetVariable', 'VFill' .. k, string.format('%.4f', math.max(0.04, math.min(1, (v - lo) / (hi - lo)))))
                else
                    local half = (hi - lo) / 2
                    SKIN:Bang('!SetVariable', 'VDev' .. k, string.format('%.4f', math.max(-1, math.min(1, (v - nom) / half))))
                end
                if shown[k] ~= want then
                    -- the bars' Hidden formulas read VWant (and RailOff, so a rail on another row stays hidden)
                    SKIN:Bang('!SetVariable', 'VWant' .. k, want == 'Fill' and '1' or '2')
                    SKIN:Bang('!UpdateMeter', 'MeterFill' .. k); SKIN:Bang('!UpdateMeter', 'MeterDev' .. k)
                    shown[k] = want
                end
                -- the sensor at this index must still be the one the slot was set up with: right after boot HWiNFO is still
                -- building its list, and an index can briefly hold another reading. Rails saved before names were kept learn it here.
                local label = str('MeasureVoltName' .. k)
                local saved = SKIN:GetVariable('VoltSlot' .. k .. 'BaseName', '')
                local warm = os.time() - t0 >= GRACE
                if warm and saved == '' and label ~= '' and settled then
                    SKIN:Bang('!WriteKeyValue', 'Variables', 'VoltSlot' .. k .. 'BaseName', label, SKIN:ReplaceVariables('#@#UserSensorInput.inc'))
                    SKIN:Bang('!SetVariable', 'VoltSlot' .. k .. 'BaseName', label); saved = label
                end
                local same = (saved == '') or (saved == label)
                -- AUTO rails (no nominal in the name: VIN4 ...) are board inputs whose job is unknown; some follow load (VIN4 here
                -- 0.97-1.13 V). They show their reading but never sound the alarm unless given a range (per rail or MANUAL).
                if alerts and warm and same and mode ~= 'LOAD' and mode ~= 'AUTO' and not X2Ranges.unnamed(label) and (v < lo or v > hi) then
                    over[k] = (over[k] or 0) + 1
                    if over[k] == RUN then
                        local cfg = SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\Critical Monitoring\\Alert'
                        -- tell the popup which reading set it off, so it can show it even if it is back in range by then
                        SKIN:Bang('!WriteKeyValue', 'Alert', 'Why', 'V' .. k .. '|' .. string.format('%.3f', v), SKIN:ReplaceVariables('#@#AlertTrigger.inc'))
                        -- kept (not cleared by the popup): the last thing that set the alert off, for checking afterwards
                        SKIN:Bang('!WriteKeyValue', 'Alert', 'Last', string.format('%s | %s | %.3f V | range %.3f-%.3f | sensor %s', os.date('%Y-%m-%d %H:%M:%S'),
                            label, v, lo, hi, slot), SKIN:ReplaceVariables('#@#AlertTrigger.inc'))
                        SKIN:Bang('!ActivateConfig', cfg, 'Alert.ini')
                        SKIN:Bang('!ZPos', '2', cfg)
                    end
                else
                    over[k] = 0
                end
            end
        end
    end
    return 0
end
'''


# ============================================================================ DRIVES
_R = 'stroke="#c" fill="none"'
HDD = ('<rect x="7" y="4" width="60" height="66" rx="6" stroke-width="4"></rect>'
       '<circle cx="37" cy="31" r="20" stroke-width="4"></circle><circle cx="37" cy="31" r="4" fill="currentColor" stroke="none"></circle>'
       '<path d="M57 60 L44 38" stroke-width="4"></path><circle cx="57" cy="60" r="4.5" stroke-width="3"></circle><path d="M15 63h14" stroke-width="3"></path>')
SSD = ('<rect x="7" y="9" width="60" height="56" rx="5" stroke-width="4"></rect><rect x="17" y="18" width="40" height="24" rx="2" stroke-width="3"></rect>'
       '<path d="M22 27h22M22 33h14" stroke-width="3"></path><path d="M15 57h18M40 57h10M55 57h4" stroke-width="4"></path>')
NVME = ('<path d="M24 66 V8 a3 3 0 0 1 3 -3 h6 a4 4 0 0 0 8 0 h6 a3 3 0 0 1 3 3 V66 Z" stroke-width="4"></path>'
        '<rect x="30" y="14" width="14" height="11" rx="1" stroke-width="3"></rect><rect x="30" y="31" width="14" height="18" rx="1" stroke-width="3"></rect>'
        '<path d="M28 59v5M32 59v5M36 59v5M43 59v5M47 59v5" stroke-width="2.4"></path>')

USB = ('<rect x="25" y="5" width="24" height="20" rx="2" stroke-width="4"></rect><path d="M31 12h4M39 12h4" stroke-width="3"></path>'
       '<rect x="18" y="25" width="38" height="44" rx="5" stroke-width="4"></rect>'
       '<path d="M37 59V36M37 36l-5 6M37 36l5 6M37 52l-8 -5M37 48l8 -4" stroke-width="3"></path>')
SDCARD = ('<path d="M13 19 L26 6 H58 a3 3 0 0 1 3 3 V65 a3 3 0 0 1 -3 3 H16 a3 3 0 0 1 -3 -3 Z" stroke-width="4"></path>'
          '<path d="M31 12v10M38 12v10M45 12v10M52 12v10" stroke-width="3"></path>'
          '<rect x="22" y="38" width="30" height="20" rx="2" stroke-width="3"></rect>')
NETDRV = ('<rect x="7" y="6" width="60" height="34" rx="5" stroke-width="4"></rect><path d="M15 31h20" stroke-width="3"></path>'
          '<circle cx="55" cy="23" r="3.5" fill="currentColor" stroke="none"></circle>'
          '<path d="M37 40V54M9 61H31M43 61H65" stroke-width="4"></path><circle cx="37" cy="61" r="6" stroke-width="4"></circle>')
# the drive art per kind (Scripts\Get-DriveInfo.ps1's words); anything else (HDD, DISK, ARRAY ...) is the hard disk
DRIVE_ART = (('NVMe', NVME, '^NVME$'), ('SSD', SSD, 'SSD'), ('USB', USB, '^USB'), ('SD', SDCARD, '^SD CARD$'),
             ('Net', NETDRV, '^NETWORK$'), ('HDD', HDD, '^(?!NVME$|.*SSD|USB|SD CARD$|NETWORK$).*$'))


def art_shapes(svg, name, cx_expr, cy_expr):
    """74x74 drive art drawn at (cx-37, cy-37); per-element stroke widths kept"""
    els = re.findall(r'<(?:path|circle|rect)\b[^>]*>(?:</\w+>)?', svg)
    shapes, paths = [], {}
    for j, el in enumerate(els):
        swm = re.search(r'stroke-width="([\d.]+)"', el)
        sw = float(swm.group(1)) if swm else 3
        sh, ps = icon_shapes(el, 0, 0, 24, '#AccentColor#', sw=sw, name=f'{name}E{j}')
        shapes += sh; paths.update(ps)
    # move from 0,0 to the formula origin: icon_shapes emits (n*#Scale#); wrap with an offset
    ox, oy = F(f'{cx_expr}-37'), F(f'{cy_expr}-37')
    def shift(s):
        return s
    return shapes, paths, ox, oy


def drives():
    n, PER = caps.DRIVES, caps.DRIVE_PER
    W0, H0 = 1700, 166
    ini = Ini('X2UI Drives\nEvery local or removable drive, found by Scripts\\Get-DriveList.ps1 at load and every five minutes (gear > DETECT DRIVES runs it now),\n'
              f'up to {n}, in rows of {PER} (Drive1Letter-Drive{n}Letter in Variables.inc). Your order stays (gear > REORDER); new drives go at the end.\n'
              f'Two rows show when the panel is tall enough (gear > ROWS: EXTENDED makes it two rows tall), else one;\n'
              'the rest are reached with the ROW chip. Type (NVMe / SATA SSD / HDD / USB / SD card ...) is read by Scripts\\Get-DriveInfo.ps1 into\n'
              'Drives\\DriveTypes.inc.')
    skin_head(ini, 'Drives', W0, H0,
              pre_vars=[f'Drive{k}Letter=' for k in range(1, n + 1)],
              extra_vars=['@Include5=#CURRENTPATH#DriveTypes.inc', 'CGear=#ControlColor#',
                          f'CW=((#DrivesW#-36-{(PER - 1) * 12})/{PER})', 'Dual=(#DrivesH#>=300?1:0)', 'HB=(#Dual#=1?((#DrivesH#-66)/2+56):#DrivesH#)',
                          'RC=(70+(#HB#-82)/2)'])
    frame_var(ini, 'DrivesW', 'DrivesH')
    ini.sec('MeasureDriveTypes', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\Get-DriveInfo.ps1" '
            + '-Drives "' + '|'.join(f'#Drive{k}Letter#' for k in range(1, n + 1)) + '" -OutputFile "#CURRENTPATH#DriveTypes.inc"',
            'State=Hide', 'OutputType=UTF8', 'IfMatch=CHANGED', 'IfMatchAction=[!Refresh]', 'DynamicVariables=1')
    ini.sec('MeasureDrives', 'Measure=Script', 'ScriptFile=#@#Scripts\\DrivesView.lua', 'UpdateDivider=-1')
    ini.sec('MeasureHealth', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\Get-DriveHealth.ps1" '
            + '-Drives "' + '|'.join(f'#Drive{k}Letter#' for k in range(1, n + 1)) + '"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=60000', 'FinishAction=[!CommandMeasure MeasureDrives "Health()"]',
            comment='drive life / warning / failure (HWiNFO S.M.A.R.T., else Windows): at load, then every 30 minutes')
    ini.sec('MeasureHealthTimer', 'Measure=Calc', 'Formula=1', 'UpdateDivider=900', 'OnUpdateAction=[!CommandMeasure MeasureHealth "Run"]')
    ini.sec('MeasureDetect', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\Get-DriveList.ps1"', 'State=Hide', 'OutputType=UTF8',
            'Timeout=30000', 'FinishAction=[!CommandMeasure MeasureDrives "Detected()"][!SetOption BtnTypesText Text "DETECT DRIVES"]',
            comment='which drives there are: at load, then every five minutes')
    ini.sec('MeasureDetectTimer', 'Measure=Calc', 'Formula=1', 'UpdateDivider=150', 'OnUpdateAction=[!CommandMeasure MeasureDetect "Run"]')
    for i in range(n):
        k = i + 1
        L = f'#Drive{k}Letter#'
        ini.sec(f'MeasureHas{k}', 'Measure=String', f'String={L}', 'IfMatch=^\\s*$', 'UpdateDivider=-1',
                'IfMatchAction=' + ''.join(f'[!DisableMeasure Measure{m}{k}]' for m in ('Total', 'Free', 'Used', 'Label', 'Pct')) + f'[!SetVariable DrvOK{k} 0]',
                comment=f'---------- drive {k}: no letter, no drive (an empty Drive= would read C:)')
        ini.sec(f'MeasureTotal{k}', 'Measure=FreeDiskSpace', f'Drive={L}', 'Total=1', 'UpdateDivider=30', 'IgnoreRemovable=0',
                f'IfCondition=MeasureTotal{k} > 0', f'IfTrueAction=[!SetVariable DrvOK{k} 1][!CommandMeasure MeasureSlots "Apply()"]',
                f'IfFalseAction=[!SetVariable DrvOK{k} 0][!CommandMeasure MeasureSlots "Apply()"]')
        ini.sec(f'MeasureFree{k}', 'Measure=FreeDiskSpace', f'Drive={L}', 'UpdateDivider=10', 'IgnoreRemovable=0')
        ini.sec(f'MeasureUsed{k}', 'Measure=FreeDiskSpace', f'Drive={L}', 'InvertMeasure=1', 'UpdateDivider=10', 'IgnoreRemovable=0')
        ini.sec(f'MeasureLabel{k}', 'Measure=FreeDiskSpace', f'Drive={L}', 'Label=1', 'UpdateDivider=60', 'IgnoreRemovable=0',
                'RegExpSubstitute=1', 'Substitute="^$":"LOCAL DISK"')
        ini.sec(f'MeasurePct{k}', 'Measure=Calc', f'Formula=MeasureTotal{k} > 0 ? Round(MeasureUsed{k} / MeasureTotal{k} * 100) : 0', 'UpdateDivider=10')
        im = []
        for j, (art, _, rx) in enumerate(DRIVE_ART):
            sfx = '' if j == 0 else str(j + 1)
            im += [f'IfMatch{sfx}={rx}', f'IfMatchAction{sfx}=' + ''.join(f'[!{"Show" if a2 == art else "Hide"}Meter Art{a2}{k}]' for a2, _, _ in DRIVE_ART)]
        ini.sec(f'MeasureType{k}', 'Measure=String', f'String=#Drive{k}Type#', 'UpdateDivider=-1', 'IfMatchMode=1', *im)
    ui.title(ini, 'DRIVE', 'MONITORING')
    gear_fix(ini, 'DrivesW')
    ini.sec('MeasureSlots', 'Measure=Script', 'ScriptFile=#@#Scripts\\SlotView.lua', 'Prefix=Drive', f'Slots={n}', f'PerRow={PER}', 'Used=DrvOK%d',
            'UsedMode=one', 'Dual=Dual', 'AfterShow=[!UpdateMeasure MeasureType%d]', 'UpdateDivider=-1', 'OnUpdateAction=[!CommandMeasure MeasureSlots "Apply()"]',
            comment='which drives show: the ones that exist, both rows when the panel is tall enough, else the row on the page chip')
    ov = ['Order=0']
    for i in range(n):
        k = i + 1
        c, r = i % PER, i // PER
        i0 = len(ini.lines)
        g = f'Group=Drive{k}'
        x0 = f'(18+{c}*(#CW#+12))'
        boxf(ini, f'MeterCard{k}', x0, '70', '#CW#', '(#DrivesH#-82)', group=f'Drive{k}')
        # three health chips above the card, equal widths and gaps, spanning the card edge to edge: LIFE nn%, WARNING, FAILURE.
        # icon + word sit centred in each chip (gw = icon 14 + gap 5 + the word's width)
        cw = '((#CW#-12)/3)'
        hid_h = f'Hidden=((#DriveOff{k}#=1)||(#Order#=1))'
        for j, (nm, gw, svg, tvar, fvar, cvar, tip) in enumerate((
                ('Life', 84, DRV_LIFE, f'#Drive{k}Life#', f'#LFill{k}#', f'#LCol{k}#', f'Remaining drive life (#Drive{k}HSrc#)'),
                ('Warn', 86, DRV_WARN, 'WARNING', f'#WFill{k}#', f'#WCol{k}#', f'#Drive{k}WTip#'),
                ('Fail', 78, DRV_FAIL, 'FAILURE', f'#FFill{k}#', f'#FCol{k}#', f'#Drive{k}FTip#'))):
            cx = f'{x0}+{j}*({cw}+6)'
            gx = f'{cx}+{cw}/2-{gw / 2}'
            ini.sec(f'MeterH{nm}Chip{k}', 'Meter=Shape', f'X={F(cx)}', f'Y={S(44)}',
                    f'Shape=Rectangle 0,0,{F(cw)},{S(21)},{S(3)} | Fill Color {fvar} | StrokeWidth 0',
                    'DynamicVariables=1', 'Group=Health', hid_h, f'ToolTipText={tip}')
            sh, pa = icon_shapes(svg, 0, 3.5, 14, cvar, sw=1.8, name=f'H{nm}{k}')
            ini.sec(f'MeterH{nm}Icon{k}', 'Meter=Shape', f'X={F(gx)}', f'Y={S(44)}',
                    *[f'Shape{"" if i == 0 else i + 1}={x}' for i, x in enumerate(sh)], *[f'{a2}={b2}' for a2, b2 in pa.items()],
                    'DynamicVariables=1', 'Group=Health', hid_h, f'ToolTipText={tip}')
            ini.sec(f'MeterH{nm}{k}', 'Meter=String', 'MeterStyle=sText', f'Text={tvar}', f'X={F(f"{gx}+19")}', f'Y={S(54.5)}',
                    'StringAlign=LeftCenter', f'FontSize={ui.pt(9.5)}', f'FontColor={cvar}', 'FontWeight=600',
                    f'InlineSetting=CharacterSpacing | {S(1)} | {S(1)}', 'DynamicVariables=1', 'Group=Health', hid_h)
        for art, svg, _ in DRIVE_ART:
            shapes, paths, ox, oy = art_shapes(svg, f'{art}{k}', f'({x0}+14+37)', '#RC#')
            opts = ['Meter=Shape', f'X={ox}', f'Y={oy}'] + [f'Shape{"" if j == 0 else j + 1}={s}' for j, s in enumerate(shapes)] + [f'{a}={b}' for a, b in paths.items()]
            ini.sec(f'Art{art}{k}', *opts, 'DynamicVariables=1', g, 'Hidden=1')
        tx = f'({x0}+102)'
        tw = '(#CW#-116)'
        ini.sec(f'MeterLetter{k}', 'Meter=String', 'MeterStyle=sLabel', f'MeasureName=MeasureLabel{k}', f'Text=[#Drive{k}Letter#] %1',
                f'X={F(tx)}', f'Y={F("#RC#-29")}', f'FontSize={ui.pt(12)}', f'W={F(f"{tw}-60")}', f'H={S(16)}', 'ClipString=1', g)
        ini.sec(f'MeterType{k}', 'Meter=String', 'MeterStyle=sLabel', f'Text=#Drive{k}Type#', f'X={F(f"{tx}+{tw}")}', f'Y={F("#RC#-29")}',
                'StringAlign=Right', f'FontSize={ui.pt(12)}', g)
        ini.sec(f'MeterRule{k}', 'Meter=Shape', f'X={F(tx)}', f'Y={F("#RC#-11")}', f'Shape=Line 0,0,{F(tw)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
                'DynamicVariables=1', g)
        ini.sec(f'MeterUsed{k}', 'Meter=String', 'MeterStyle=sValue', f'MeasureName=MeasureUsed{k}', 'AutoScale=1k', 'NumOfDecimals=1', 'Text=%1B USED',
                f'X={F(tx)}', f'Y={F("#RC#-7")}', f'FontSize={ui.pt(14)}', 'InlinePattern2= USED$', f'InlineSetting2=Size | {ui.pt(11)}',
                'InlinePattern3= USED$', 'InlineSetting3=Color | #UnitColor#', 'InlinePattern4=B USED$', 'InlineSetting4=Weight | 400', g)
        ini.sec(f'MeterFree{k}', 'Meter=String', 'MeterStyle=sValue', f'MeasureName=MeasureFree{k}', 'AutoScale=1k', 'NumOfDecimals=1', 'Text=%1B FREE',
                f'X={F(f"{tx}+{tw}")}', f'Y={F("#RC#-7")}', 'StringAlign=Right', f'FontSize={ui.pt(14)}', 'InlinePattern2= FREE$',
                f'InlineSetting2=Size | {ui.pt(11)}', 'InlinePattern3= FREE$', 'InlineSetting3=Color | #UnitColor#', g)
        ini.sec(f'MeterBar{k}', 'Meter=Shape', f'X={F(tx)}', f'Y={F("#RC#+17")}',
                *fill_bar_shapes(f'({tw}-42)', 10, f'Max([MeasurePct{k}],3)/100'), 'DynamicVariables=1', g)
        ini.sec(f'MeterPct{k}', 'Meter=String', 'MeterStyle=sValue', f'MeasureName=MeasurePct{k}', 'Text=%1%', f'X={F(f"{tx}+{tw}")}',
                f'Y={F("#RC#+22")}', 'StringAlign=RightCenter', f'FontSize={ui.pt(12)}', 'FontWeight=400', g)
        hid = f'Hidden=((#Order#=0)||(#DriveOff{k}#=1))'
        ov.append(ui.arrow_btn(ini, f'OrdL{k}', F(x0), S(43.5), 'left', f'[!CommandMeasure MeasureOrder "Move({k},-1)"]', 'Move left',
                               extra=[hid, 'Group=Order']))
        ov.append(ui.arrow_btn(ini, f'OrdR{k}', F(f'{x0}+#CW#-22'), S(43.5), 'right', f'[!CommandMeasure MeasureOrder "Move({k},1)"]', 'Move right',
                               extra=[hid, 'Group=Order']))
        # its row's place on the page: the first, or the second when the panel shows two rows
        rowify(ini, secs_since(ini, i0), f'(({r}%(1+#Dual#))*(#HB#-46))', 'DrivesH')
    page_chip(ini, 'DrivesW', 'MeasureSlots', order_shift=True)
    # ---- reorder mode (gear > REORDER): arrows move a drive one place; DONE leaves
    ini.sec('MeasureOrder', 'Measure=Script', 'ScriptFile=#@#Scripts\\Reorder.lua', 'Kind=drive', f'Slots={n}', 'UpdateDivider=-1')
    _, a = ui.button(ini, 'BtnOrderDone', 0, 6, 'DONE', '[!SetVariable Order 0][!WriteKeyValue Variables Order 0 "#CURRENTPATH##CURRENTFILE#"][!UpdateMeter *][!Redraw]', w=80, hidden='(#Order#=0)')
    fix_key(ini, 'BtnOrderDone', 'X', F('#DrivesW#-18-30-10-80')); fix_key(ini, 'BtnOrderDone', 'Y', S(6))
    fix_key(ini, 'BtnOrderDoneText', 'X', F('#DrivesW#-18-30-10-40')); fix_key(ini, 'BtnOrderDoneText', 'Y', S(21))
    ov.append(a)
    v = gear_menu_var(ini, 'DrivesW', [
        ('BtnOrder', 'REORDER', '[!SetVariable Order 1][!HideMeterGroup Menu][!UpdateMeter *][!Redraw]'),
        ('BtnRows', 'ROWS: #DrvRows#', '[!CommandMeasure MeasureDrives "CycleRows()"]'),
        ('BtnHealth', 'CHECK HEALTH', '[!CommandMeasure MeasureHealth "Run"]'),
        ('BtnTypes', 'DETECT DRIVES', '[!CommandMeasure MeasureDrives "Redetect()"][!SetOption BtnTypesText Text "DETECTING..."][!UpdateMeter BtnTypesText][!Redraw]'),
    ], W0)
    ui.set_key(ini, 'BtnRows', 'ToolTipText', 'How tall the panel is.#CRLF#DEFAULT: one row of drives.#CRLF#EXTENDED: two rows.#CRLF#'
               'Rows past those are reached with the ROW chip either way. Only this panel changes size; nothing else moves.')
    add_vars(ini, ov)
    add_vars(ini, v + [f'Drive{k}Type=' for k in range(1, n + 1)] + [f'DrvOK{k}=0' for k in range(1, n + 1)] + [f'DriveOff{k}=0' for k in range(1, n + 1)]
             + ['Dot=·', 'Paged=0', 'PageText=', 'DrvRows=DEFAULT', 'PageChipCol=#ChipOnText#']
             + [f'{a}{k}={b}' for k in range(1, n + 1) for a, b in (('LFill', '#ChipOffFill#'), ('LCol', '#ChipOffText#'), ('WFill', '#ChipOffFill#'),
                                                                     ('WCol', '#ChipOffText#'), ('FFill', '#ChipOffFill#'), ('FCol', '#ChipOffText#'))]
             + [f'Drive{k}{a}={b}' for k in range(1, n + 1) for a, b in (('Life', 'LIFE --'), ('HSrc', 'not read yet'), ('WTip', 'Drive warning'),
                                                                         ('FTip', 'Drive failure'))])
    # the @Include of DriveTypes.inc must come after these blanks so detected types win
    _move_include_last(ini, '@Include5=#CURRENTPATH#DriveTypes.inc')
    ini.write('Skins/Drives/Drives.ini')
    write_text('Skins/Drives/DriveTypes.inc', '[Variables]\n' + ''.join(f'Drive{k}Type=\nDrive{k}Model=\n' for k in range(1, n + 1)))
    write_text('@Resources/Scripts/Get-DriveList.ps1', DRIVELIST_PS1)
    write_text('@Resources/Scripts/Get-DriveInfo.ps1', DRIVEINFO_PS1)


def _move_include_last(ini, line):
    for k, l in enumerate(ini.lines):
        if l == '[Variables]':
            j = k + 1
            while ini.lines[j] != '':
                j += 1
            ini.lines.remove(line)
            ini.lines.insert(j - 1, line)
            return


# ============================================================================ NETWORK
def stat_pair(ini, lab, x0, k1, v1, k2, v2, extra=()):
    """The line under a Network graph: the first stat at the left, the second at the right, each clipped to its half, so
    both stay whole on narrow panels (PEAK / SESSION, JITTER / LOSS)."""
    y = F("#GY#+#GH#+3")
    for side, (k, v) in (('L', (k1, v1)), ('R', (k2, v2))):
        right = side == 'R'
        ini.sec(f'MeterStat{lab}{side}', 'Meter=String', 'MeterStyle=sUnit', f'Text={k}  {v}',
                f'X={F(f"{x0}+#GW#") if right else F(x0)}', f'Y={y}', *(['StringAlign=Right'] if right else []), f'FontSize={ui.pt(10)}',
                f'W={F("#GW#*" + ("0.47" if right else "0.53"))}', f'H={S(16)}', 'ClipString=1',
                f'InlinePattern2={k}  (.*)$', 'InlineSetting2=Color | #HeaderColor#', 'DynamicVariables=1', *extra)


def network():
    W0, H0 = 990, 308
    ini = Ini('X2UI Network Monitoring\nDownload / upload for the best adapter (Rainmeter NetIn/NetOut), with a 2- or 8-minute graph,\n'
              'peaks since load, adapter type and state, LAN/WAN IP (WAN masked; click it to show), DNS and ping.')
    skin_head(ini, 'Network Monitoring', W0, H0,
              extra_vars=['CGear=#ControlColor#',
                          # LATENCY gets a third graph column where the panel is wide enough (800 design px); narrower, PING stays in the grid
                          'Lat=(#NetW#>=800?1:0)', 'GW=((#NetW#-36-16*(1+#Lat#))/(2+#Lat#))', 'IW=((#NetW#-36-60)/4)',
                          'GY=75', 'GH=(#NetH#-75-12-86-24)'])
    frame_var(ini, 'NetW', 'NetH')
    ini.sec('MeasureIn', 'Measure=NetIn', 'Interface=Best', 'UpdateDivider=#NetGraphDiv#')
    ini.sec('MeasureOut', 'Measure=NetOut', 'Interface=Best', 'UpdateDivider=#NetGraphDiv#')
    # SESSION: bytes moved since the panel loaded (the adapter's running total less its value at load)
    ini.sec('MeasureInTotal', 'Measure=NetIn', 'Interface=Best', 'Cumulative=1', 'UpdateDivider=5')
    ini.sec('MeasureOutTotal', 'Measure=NetOut', 'Interface=Best', 'Cumulative=1', 'UpdateDivider=5')
    ini.sec('MeasureInBase', 'Measure=Calc', 'Formula=(MeasureInBase=0 ? MeasureInTotal : MeasureInBase)', 'UpdateDivider=5')
    ini.sec('MeasureOutBase', 'Measure=Calc', 'Formula=(MeasureOutBase=0 ? MeasureOutTotal : MeasureOutBase)', 'UpdateDivider=5')
    ini.sec('MeasurePeakIn', 'Measure=Calc', 'Formula=Max(MeasurePeakIn, MeasureIn)')
    ini.sec('MeasurePeakOut', 'Measure=Calc', 'Formula=Max(MeasurePeakOut, MeasureOut)')
    ini.sec('MeasureNetFmt', 'Measure=Script', 'ScriptFile=#@#Scripts\\NetFormat.lua',
            comment='speeds and peaks scaled to the right unit (KBIT/S, MBIT/S, GBIT/S or KB/S, MB/S, GB/S), graph span')
    si = lambda name, t, *x: ini.sec(name, 'Measure=Plugin', 'Plugin=SysInfo', f'SysInfoType={t}', 'SysInfoData=Best', 'UpdateDivider=5', *x)
    # with no adapter, SysInfo has no text and Rainmeter shows its number, 0: the header is left blank and the cells read --
    none = ['RegExpSubstitute=1', 'Substitute="^0?$":"--"']
    si('MeasureAdapter', 'ADAPTER_DESCRIPTION', 'RegExpSubstitute=1',
       'Substitute="(?i)\\s*(family controller|controller|network connection|adapter|\\(R\\)|\\(TM\\))":"","\\s+":" ","^0$":""')
    si('MeasureType', 'ADAPTER_TYPE', *none)
    si('MeasureLAN', 'LAN_CONNECTIVITY', 'Substitute="-1":"DISCONNECTED","1":"CONNECTED"')
    # no internet: the speeds, graphs and arrows change from the graph colours to the theme's primary 2 until it is back. The WAN
    # address is cleared, and looked up again as soon as the connection returns (its own lookup is every 80 minutes). The test
    # is on the number (1 or -1): IfMatch sees no text here, Substitute or not, so up to 4.0.7 this never happened
    si('MeasureNet', 'INTERNET_CONNECTIVITY', 'Substitute="-1":"DISCONNECTED","1":"CONNECTED"', 'IfCondition=MeasureNet < 0',
       'IfTrueAction=[!SetVariable NetDownCol "#ThemePrimary2#"][!SetVariable NetUpCol "#ThemePrimary2#"][!CommandMeasure MeasureWAN "Reset"][!UpdateMeasure MeasureDNS][!UpdateMeter *][!Redraw]',
       'IfFalseAction=[!SetVariable NetDownCol "#GraphDown#"][!SetVariable NetUpCol "#GraphUp#"][!CommandMeasure MeasureWAN "Update"][!UpdateMeasure MeasureDNS][!UpdateMeter *][!Redraw]')
    si('MeasureMask', 'NET_MASK', *none)
    si('MeasureIP', 'IP_ADDRESS', *none)
    ini.sec('MeasureDNS', 'Measure=Plugin', 'Plugin=SysInfo', 'SysInfoType=DNS_SERVER', 'UpdateDivider=30', *none)
    ini.sec('MeasureWAN', 'Measure=WebParser', 'URL=https://api.ipify.org', 'RegExp=(?siU)^(.*)$', 'StringIndex=1', 'UpdateRate=2400',
            'Substitute="":"--"')
    ini.sec('MeasureWANMasked', 'Measure=String', 'String=[MeasureWAN]', 'DynamicVariables=1', 'UpdateDivider=1', 'RegExpSubstitute=1',
            'Substitute="\\d":"•"')
    # a ping every update (2 s): LATENCY's reading, graph, jitter and loss (NetFormat.lua); a lost ping returns TimeoutValue
    ini.sec('MeasurePing', 'Measure=Plugin', 'Plugin=PingPlugin', 'DestAddress=#PingHost#', 'UpdateRate=1', 'Timeout=1800', 'TimeoutValue=-1')
    ini.sec('MeasurePingGraph', 'Measure=Calc', 'Formula=Max(MeasurePing, 0)', 'UpdateDivider=#NetGraphDiv#', comment='the LATENCY graph: a sample with the speed graphs')
    si('MeasureGateway', 'GATEWAY_ADDRESS', *none)
    # link speed of the adapter with the default route (Get-NetAdapter), on load and every 10 minutes
    ini.sec('MeasureLink', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\NetLink.ps1"', 'State=Hide', 'OutputType=UTF8',
            'Timeout=20000', 'RegExpSubstitute=1', 'Substitute="[\\r\\n]+":""', 'FinishAction=[!CommandMeasure MeasureNetFmt "Link()"]')
    ini.sec('MeasureLinkTick', 'Measure=Calc', 'Formula=((MeasureLinkTick + 1) % 300)', 'IfCondition=MeasureLinkTick = 1',
            'IfTrueAction=[!CommandMeasure MeasureLink "Run"]',
            comment='link speed: on the first update after load or refresh, then every 10 minutes (counts its own updates: Counter is not reset by a refresh)')
    ini.sec('MeasurePingIn', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
            f'FontSize={ui.pt(12)}', 'StringAlign=Center', 'InputLimit=64', 'DefaultValue=#PingHost#', 'DynamicVariables=1', 'UpdateDivider=-1', 'X2Box=BtnPing',
            'Command1=[!WriteKeyValue Variables PingHost "$UserInput$" "#@#Variables.inc"][!Refresh]',
            comment='gear > PING HOST: type the address or name to ping (written to Variables.inc)')
    ini.sec('MeasureNetMask', 'Measure=Script', 'ScriptFile=#@#Scripts\\NetMask.lua', 'UpdateDivider=#NetGraphDiv#',
            comment='grid backdrops: rebuilds each graph\'s mask (the part above its curve) when the graphs take a sample')

    ui.title(ini, 'NETWORK', 'MONITORING')
    gear_fix(ini, 'NetW')
    ini.sec('MeterAdapter', 'Meter=String', 'MeterStyle=sLabel', 'Text=#NetHeadTxt#', 'ToolTipText=[MeasureAdapter]', 'DynamicVariables=1',
            'InlinePattern3=  ·  (.*)$', 'InlineSetting3=Color | #ValueColor#', 'StringAlign=RightCenter',
            f'X={F("#NetW#-18-26-14")}', f'Y={S(21)}', f'FontSize={ui.pt(11)}', 'FontColor=#HeaderColor#',
            'InlinePattern2=^\\S+ (\\S+)', 'InlineSetting2=Color | #UnitColor#')
    for j, (lab, meas, unitm, peakm, col, fill, tri) in enumerate([
            ('DOWN', 'MeasureIn', 'MeasureInU', 'MeasurePeakInU', '#NetDownCol#', '#NetDownCol#,46', 'down'),
            ('UP', 'MeasureOut', 'MeasureOutU', 'MeasurePeakOutU', '#NetUpCol#', '#NetUpCol#,41', 'up')]):
        x0 = f'(18+{j}*(#GW#+16))'
        if tri == 'up':
            pts = f'0,{S(8)} | LineTo {S(10)},{S(8)} | LineTo {S(5)},0 | ClosePath 1'
        else:
            pts = f'0,0 | LineTo {S(10)},0 | LineTo {S(5)},{S(8)} | ClosePath 1'
        ini.sec(f'MeterTri{lab}', 'Meter=Shape', f'X={F(x0)}', f'Y={S(54)}', f'Shape=Path T | Fill Color {col} | StrokeWidth 0', f'T={pts}', 'DynamicVariables=1')
        ini.sec(f'MeterLab{lab}', 'Meter=String', 'MeterStyle=sLabel', f'Text={lab}', f'X={F(f"{x0}+16")}', f'Y={S(58)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(11)}')
        ini.sec(f'MeterVal{lab}', 'Meter=String', 'MeterStyle=sValue', f'Text=#Net{lab}Txt#',
                f'X={F(f"{x0}+#GW#")}', f'Y={S(42)}', 'StringAlign=Right', f'FontSize={ui.pt(24)}', f'FontColor={col}',
                'InlinePattern2=  \\S+$', f'InlineSetting2=Size | {ui.pt(11)}', 'InlinePattern3=  \\S+$', 'InlineSetting3=Color | #UnitColor#',
                'InlinePattern4=  \\S+$', 'InlineSetting4=Weight | 400', 'DynamicVariables=1')
        boxf(ini, f'MeterGraphBox{lab}', x0, '#GY#', '#GW#', '#GH#')
        ui.grid_backdrop(ini, f'MeterG{lab}', meas, F(f"{x0}+1"), F("#GY#+1"), F("#GW#-2"), F("#GH#-2"), path=True)
        ini.sec(f'MeterHist{lab}', 'Meter=Histogram', f'MeasureName={meas}', f'X={F(f"{x0}+1")}', f'Y={F("#GY#+1")}', f'W={F("#GW#-2")}', f'H={F("#GH#-2")}',
                f'PrimaryColor={fill}', 'AutoScale=1', 'AntiAlias=1', 'DynamicVariables=1')
        ini.sec(f'MeterLine{lab}', 'Meter=Line', f'MeasureName={meas}', f'X={F(f"{x0}+1")}', f'Y={F("#GY#+1")}', f'W={F("#GW#-2")}', f'H={F("#GH#-2")}',
                f'LineColor={col}', f'LineWidth={S(1.3)}', 'AutoScale=1', 'AntiAlias=1', 'DynamicVariables=1')
        stat_pair(ini, lab, x0, 'PEAK', f'#NetPeak{lab}Txt#', 'SESSION', f'#NetSess{lab}Txt#')
    # ---------------- LATENCY (wide panels): ping now, its graph, jitter and loss over the last 150 pings (5 minutes)
    lat = '(#Lat#=0)'
    # hidden meters still widen the skin to their X, so the column sits at 0 while it is hidden (narrow panels)
    x0 = '(#Lat#*(18+2*(#GW#+16)))'
    ini.sec('MeterLatDot', 'Meter=Shape', f'X={F(x0)}', f'Y={S(53)}', f'Shape=Ellipse {S(5)},{S(5)},{S(4)} | Fill Color #NetLatCol# | StrokeWidth 0',
            'DynamicVariables=1', f'Hidden={lat}')
    ini.sec('MeterLabLAT', 'Meter=String', 'MeterStyle=sLabel', 'Text=LATENCY', f'X={F(f"{x0}+16")}', f'Y={S(58)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(11)}', 'DynamicVariables=1', f'Hidden={lat}', 'ToolTipText=Ping to #PingHost# (gear > PING HOST)')
    ini.sec('MeterValLAT', 'Meter=String', 'MeterStyle=sValue', 'Text=#NetLatTxt#', f'X={F(f"{x0}+#GW#")}', f'Y={S(42)}', 'StringAlign=Right',
            f'FontSize={ui.pt(24)}', 'FontColor=#NetLatCol#', 'InlinePattern2=  \\S+$', f'InlineSetting2=Size | {ui.pt(11)}', 'InlinePattern3=  \\S+$',
            'InlineSetting3=Color | #UnitColor#', 'InlinePattern4=  \\S+$', 'InlineSetting4=Weight | 400', 'InlinePattern5=TIMEOUT$',
            'InlineSetting5=Color | #ThemePrimary2#', 'DynamicVariables=1', f'Hidden={lat}')
    boxf(ini, 'MeterGraphBoxLAT', x0, '#GY#', '#GW#', '#GH#', extra=[f'Hidden={lat}'])
    ui.grid_backdrop(ini, 'MeterGLAT', 'MeasurePingGraph', F(f"{x0}+1"), F("#GY#+1"), F("#GW#-2"), F("#GH#-2"), extra=[f'Hidden={lat}'],
                     path=True)
    # line over a faint histogram, like DOWN and UP (4.0.6)
    ini.sec('MeterHistLAT', 'Meter=Histogram', 'MeasureName=MeasurePingGraph', f'X={F(f"{x0}+1")}', f'Y={F("#GY#+1")}', f'W={F("#GW#-2")}',
            f'H={F("#GH#-2")}', 'PrimaryColor=#NetLatCol#,46', 'AutoScale=1', 'AntiAlias=1', 'DynamicVariables=1', f'Hidden={lat}')
    ini.sec('MeterLineLAT', 'Meter=Line', 'MeasureName=MeasurePingGraph', f'X={F(f"{x0}+1")}', f'Y={F("#GY#+1")}', f'W={F("#GW#-2")}', f'H={F("#GH#-2")}',
            'LineColor=#NetLatCol#', f'LineWidth={S(1.3)}', 'AutoScale=1', 'AntiAlias=1', 'DynamicVariables=1', f'Hidden={lat}')
    stat_pair(ini, 'LAT', x0, 'JITTER', '#NetJitTxt#', 'LOSS', '#NetLossTxt#', extra=[f'Hidden={lat}'])
    items = [('TYPE', 'MeasureType', ''), ('LAN', 'MeasureLAN', ''), ('INTERNET', 'MeasureNet', ''), ('NET MASK', 'MeasureMask', ''),
             ('LAN IP', 'MeasureIP', ''), ('WAN IP', 'MeasureWANMasked', 'wan'), ('DNS', 'MeasureDNS', ''), ('PING', '', 'ping'),
             ('GATEWAY', 'MeasureGateway', 'gw')]
    for j, (lab, meas, kind) in enumerate(items):
        r, c = divmod(min(j, 7), 4)
        # cell 8: PING on a narrow panel, GATEWAY where LATENCY has a column of its own
        cell = {'ping': ['Hidden=(#Lat#=1)'], 'gw': ['Hidden=(#Lat#=0)']}.get(kind, [])
        x0 = f'(18+{c}*(#IW#+20))'
        y0 = f'(#NetH#-12-86+{r}*47)'
        ini.sec(f'MeterILab{j}', 'Meter=String', 'MeterStyle=sLabel', f'Text={lab}', f'X={F(x0)}', f'Y={F(y0)}', f'FontSize={ui.pt(11)}', *cell)
        if kind != 'gw':
            ini.sec(f'MeterIRule{j}', 'Meter=Shape', f'X={F(x0)}', f'Y={F(f"{y0}+17")}',
                    f'Shape=Line 0,0,{F("#IW#")},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#', 'DynamicVariables=1')
        extra = list(cell)
        txt = '%1'
        if kind == 'wan':
            extra = [f'LeftMouseUpAction=[!SetOption MeterIVal{j} MeasureName "[#WanNext]"][!SetVariable WanNext "[#WanNow]"][!SetVariable WanNow "[#WanNext]"][!UpdateMeter MeterIVal{j}][!Redraw]',
                     'ToolTipText=Click to show / hide']
        if kind == 'ping':
            txt = '#NetPingTxt#'        # from NetFormat.lua, so a lost ping reads TIMEOUT here too (it read 0 MS up to 4.0.7)
        ini.sec(f'MeterIVal{j}', 'Meter=String', 'MeterStyle=sValue', *([f'MeasureName={meas}'] if meas else []), f'Text={txt}', f'X={F(x0)}', f'Y={F(f"{y0}+20")}',
                f'FontSize={ui.pt(15)}', f'W={F("#IW#")}', f'H={S(22)}', 'ClipString=1', 'StringCase=Upper',
                f'InlinePattern2=^{"TIMEOUT" if kind == "ping" else "DISCONNECTED"}$', 'InlineSetting2=Color | #ThemePrimary2#', *extra)
    v = gear_menu_var(ini, 'NetW', [
        ('BtnUnits', 'UNITS: #NetUnit#', '[!CommandMeasure MeasureNetFmt "Toggle()"]'),
        ('BtnGraph', 'GRAPH: #NetGraphText#', '[!WriteKeyValue Variables NetGraphDiv (5-#NetGraphDiv#) "#@#Variables.inc"][!Refresh]'),
        ('BtnPing', 'PING HOST: #PingHost#', '[!CommandMeasure MeasurePingIn "ExecuteBatch 1"]'),
    ], W0)
    add_vars(ini, v + ['NetUnit=BITS', 'NetGraphText=--', 'NetDOWNTxt=0  KBIT/S', 'NetUPTxt=0  KBIT/S', 'NetPeakDOWNTxt=0 KBIT/S', 'NetPeakUPTxt=0 KBIT/S',
                       'NetSessDOWNTxt=0 B', 'NetSessUPTxt=0 B', 'NetLatTxt=--  MS', 'NetPingTxt=-- MS', 'NetJitTxt=-- MS', 'NetLossTxt=-- %', 'NetLinkTxt=', 'NetHeadTxt=', 'NetLatCol=#TitleColor#',
                       'WanNow=MeasureWANMasked', 'WanNext=MeasureWAN', 'NetDownCol=#GraphDown#', 'NetUpCol=#GraphUp#'])
    ini.write('Skins/Network Monitoring/Network Monitoring.ini')
    write_text('@Resources/Scripts/NetFormat.lua', NETFMT_LUA)
    write_text('@Resources/Scripts/NetLink.ps1', NETLINK_PS1)
    write_text('@Resources/Scripts/NetMask.lua', NETMASK_LUA)


NETFMT_LUA = r'''-- NetFormat.lua (X2UI 4): network speeds with the unit scaled to the value (bits: KBIT/S MBIT/S GBIT/S, bytes: KB/S MB/S GB/S).
-- NetUnitIdx in Variables.inc: 0 or 1 = bits, 2 or 3 = bytes.
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local bits = true

local function fmt(bytes, gap)
    local x, base, u
    if bits then x, base, u = (bytes or 0) * 8, 1000, { 'BIT/S', 'KBIT/S', 'MBIT/S', 'GBIT/S' }
    else x, base, u = bytes or 0, 1024, { 'B/S', 'KB/S', 'MB/S', 'GB/S' } end
    local i = 1
    while x >= base and i < #u do x = x / base; i = i + 1 end
    local n = (i == 1) and string.format('%d', math.floor(x + 0.5)) or string.format(x < 100 and '%.1f' or '%.0f', x)
    return n .. gap .. u[i]
end

-- totals in bytes (B, KB, MB, GB, TB; 1024), three figures like the speeds, so SESSION fits narrow panels
local function size(b)
    local x, u, i = b or 0, { 'B', 'KB', 'MB', 'GB', 'TB' }, 1
    while x >= 1024 and i < #u do x = x / 1024; i = i + 1 end
    return (i == 1 and string.format('%d', math.floor(x + 0.5)) or string.format(x < 100 and '%.1f' or '%.0f', x)) .. ' ' .. u[i]
end

-- LATENCY: the last WINDOW pings (a lost one is -1, MeasurePing's TimeoutValue). Jitter is the mean change between
-- consecutive answered pings; loss is the share of pings with no answer.
local WINDOW, pings, updates = 150, {}, 0
local function latency(ms)
    -- the plugin reads 0 until its first ping is answered or given up (1.8 s, so by the second update). After that 0 is a real
    -- answer: under 1 ms, a router for example (up to 4.0.7 such a host never showed a value)
    updates = updates + 1
    if ms == 0 and updates < 3 then return end
    pings[#pings + 1] = ms
    if #pings > WINDOW then table.remove(pings, 1) end
    local lost, sum, n, prev = 0, 0, 0, nil
    for _, p in ipairs(pings) do
        if p < 0 then lost = lost + 1
        else
            if prev then sum = sum + math.abs(p - prev); n = n + 1 end
            prev = p
        end
    end
    -- a lost ping reads TIMEOUT where MS sits. The first space stays at the number's size, which keeps the line's height, so
    -- the word lands on the number's baseline; the unit's patterns (two spaces, then a word) give it the unit's size and weight
    local n0 = string.format('%d', math.floor(math.max(ms, 0) + 0.5))
    set('NetLatTxt', ms < 0 and '   TIMEOUT' or (n0 .. '  MS'))
    set('NetPingTxt', ms < 0 and 'TIMEOUT' or (n0 .. ' MS'))       -- the PING cell of a narrow panel
    set('NetJitTxt', n > 0 and string.format('%.1f MS', sum / n) or '-- MS')
    local loss = lost / #pings * 100
    set('NetLossTxt', string.format(loss > 0 and loss < 10 and '%.1f %%' or '%d %%', loss > 0 and loss < 10 and loss or math.floor(loss + 0.5)))
end

function Initialize()
    bits = (tonumber(SKIN:GetVariable('NetUnitIdx', '0')) or 0) < 2
    set('NetUnit', bits and 'BITS' or 'BYTES')
end

-- link speed from NetLink.ps1 (e.g. "2.5 Gbps"), shown after the adapter's name in the unit the speeds use
-- header: the adapter's name and link speed, right-aligned before the icons. On a narrow panel it would run into the
-- title, so leading words of the name go first (REALTEK GAMING 2.5GBE > GAMING 2.5GBE > 2.5GBE), then the name; the full
-- name stays in the tooltip. Measured on the meter itself, so any font, scale or width fits.
local fitKey, adapter = nil, nil
local function fit()
    local am, t, a = SKIN:GetMeasure('MeasureAdapter'), SKIN:GetMeter('MeterTitle'), SKIN:GetMeter('MeterAdapter')
    if not (am and t and a) or t:GetW() == 0 then return end
    local name, link = am:GetStringValue() or '', SKIN:GetVariable('NetLinkTxt') or ''
    -- another adapter, none, or the connection back: the old link speed goes, and the new one is read now (the regular read
    -- is every 10 minutes)
    if adapter and name ~= adapter then
        set('NetLinkTxt', ''); link = ''
        if name ~= '' then SKIN:Bang('!CommandMeasure', 'MeasureLink', 'Run') end
    end
    adapter = name
    local key = name .. '|' .. link
    if key == fitKey then return end
    fitKey = key
    local right = a:GetX() + a:GetW()
    local limit = t:GetX() + t:GetW() + 14 * (tonumber(SKIN:GetVariable('Scale')) or 1)
    local words = {}
    for w in name:gmatch('%S+') do words[#words + 1] = w end
    for first = 1, #words + 1 do
        local txt = table.concat(words, ' ', first)
        if link ~= '' then txt = (txt ~= '') and (txt .. '  ·  ' .. link) or link end
        set('NetHeadTxt', txt)
        SKIN:Bang('!UpdateMeter', 'MeterAdapter')
        if right - a:GetW() >= limit then break end
    end
    SKIN:Bang('!Redraw')
end

function Link()
    local m = SKIN:GetMeasure('MeasureLink')
    local t = m and m:GetStringValue() or ''
    local n, u = t:match('([%d%.]+)%s*([KMG]?)bps')
    if not n then set('NetLinkTxt', ''); fitKey = nil; fit(); return end
    local bps = tonumber(n) * ({ [''] = 1, K = 1e3, M = 1e6, G = 1e9 })[u]
    set('NetLinkTxt', fmt(bps / 8, ' '))
    fitKey = nil; fit()
end

function Update()
    local v = function(m) local x = SKIN:GetMeasure(m); return x and x:GetValue() or 0 end
    fit()
    set('NetDOWNTxt', fmt(v('MeasureIn'), '  ')); set('NetUPTxt', fmt(v('MeasureOut'), '  '))
    set('NetPeakDOWNTxt', fmt(v('MeasurePeakIn'), ' ')); set('NetPeakUPTxt', fmt(v('MeasurePeakOut'), ' '))
    set('NetSessDOWNTxt', size(math.max(0, v('MeasureInTotal') - v('MeasureInBase'))))
    set('NetSessUPTxt', size(math.max(0, v('MeasureOutTotal') - v('MeasureOutBase'))))
    -- a new ping each update (the plugin answers on its own thread: a repeated value is still a new ping)
    local pm = SKIN:GetMeasure('MeasurePing')
    if pm then latency(pm:GetValue()) end
    -- graph span: one pixel per sample, a sample every Update x NetGraphDiv
    local px = tonumber(SKIN:ParseFormula(SKIN:ReplaceVariables('((#GW#-2)*#Scale#)'))) or 470
    local secs = px * 2 * (tonumber(SKIN:GetVariable('NetGraphDiv', '1')) or 1)
    set('NetGraphText', secs >= 5400 and string.format('%.1f H', secs / 3600) or string.format('%d MIN', math.floor(secs / 60 + 0.5)))
    return 0
end

function Toggle()
    bits = not bits
    set('NetUnit', bits and 'BITS' or 'BYTES')
    SKIN:Bang('!WriteKeyValue', 'Variables', 'NetUnitIdx', bits and '0' or '2', SKIN:ReplaceVariables('#@#Variables.inc'))
    Update(); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end
'''

NETMASK_LUA = r'''-- NetMask.lua (X2UI 4.0.5): masks for the grid backdrops of Network's AutoScale graphs (DOWN, UP, LATENCY).
-- Rainmeter scales both series of an AutoScale histogram together, so a histogram cannot mask these graphs. This script keeps
-- the same samples as each histogram (one per pixel, newest at the right; it updates with them, UpdateDivider=NetGraphDiv)
-- and the same scale (the highest sample, rounded up to a power of two from 2), and writes the part of the cell above the
-- curve as a Shape path (GridPath of MeterG<name>GridArea, the grid's container). Columns with no sample yet stay open.

local graphs = {}

function Initialize()
    graphs = {}
    for _, g in ipairs({ { 'DOWN', 'MeasureIn' }, { 'UP', 'MeasureOut' }, { 'LAT', 'MeasurePingGraph' } }) do
        local m, h = SKIN:GetMeasure(g[2]), SKIN:GetMeter('MeterHist' .. g[1])
        if m and h then graphs[#graphs + 1] = { mask = 'MeterG' .. g[1] .. 'GridArea', measure = m, hist = h, v = {} } end
    end
end

local function path(v, w, h)
    local top = 0
    for i = 1, #v do if v[i] > top then top = v[i] end end
    local scale = 2
    while scale < top and scale < 1e300 do scale = scale * 2 end
    local p, last = { '0,0', 'LineTo ' .. w .. ',0' }, nil
    for i = 1, w do
        local x = w - i
        local y = h - math.floor(h * (v[i] or 0) / scale)
        if y < 0 then y = 0 end
        if last == nil then
            p[#p + 1] = 'LineTo ' .. w .. ',' .. y
        elseif y ~= last then
            p[#p + 1] = 'LineTo ' .. (x + 1) .. ',' .. last
            p[#p + 1] = 'LineTo ' .. (x + 1) .. ',' .. y
        end
        last = y
    end
    p[#p + 1] = 'LineTo 0,' .. last
    p[#p + 1] = 'ClosePath 1'
    return table.concat(p, ' | ')
end

function Update()
    for _, g in ipairs(graphs) do
        local w, h = math.floor(g.hist:GetW()), math.floor(g.hist:GetH())
        if w > 0 and h > 0 then
            local val = g.measure:GetValue()
            table.insert(g.v, 1, (val > 0) and val or 0)
            while #g.v > w do table.remove(g.v) end
            SKIN:Bang('!SetOption', g.mask, 'GridPath', path(g.v, w, h))
        end
    end
    return 0
end
'''

NETLINK_PS1 = r'''# NetLink.ps1 (X2UI 4): the link speed of the adapter that carries the default route (e.g. "2.5 Gbps"), for Network
# Monitoring's header. Nothing is printed when it cannot be read.
try {
    $route = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction Stop | Sort-Object RouteMetric, InterfaceMetric | Select-Object -First 1
    $a = Get-NetAdapter -InterfaceIndex $route.ifIndex -ErrorAction Stop
    if ($a.Status -eq 'Up' -and $a.LinkSpeed) { $a.LinkSpeed }
} catch { }
'''


# ============================================================================ SYSTEM INFO
def info():
    W0, H0 = 1575, 190
    ini = Ini('X2UI System Info (titled SESSION INFO)\nOne strip for who/what/where: user, host, uptime, Windows edition and build, BIOS, board,\n'
              'GPU driver, memory and the Rainmeter version, plus the X2UI mark. Replaces System Config, OS Info and Version.')
    skin_head(ini, 'System Info', W0, H0,
              extra_vars=['CW=((#InfoW#-470)/5)', 'Acc=#UnitColor#'])
    frame_var(ini, 'InfoW', 'InfoH')
    hk = ['Measure=Registry', 'RegHKey=HKEY_LOCAL_MACHINE']
    cv = 'RegKey=SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion'
    bios = 'RegKey=HARDWARE\\DESCRIPTION\\System\\BIOS'
    ini.sec('MeasureUser', 'Measure=Plugin', 'Plugin=SysInfo', 'SysInfoType=USER_NAME', 'UpdateDivider=-1')
    ini.sec('MeasureHost', 'Measure=Plugin', 'Plugin=SysInfo', 'SysInfoType=COMPUTER_NAME', 'UpdateDivider=-1')
    ini.sec('MeasureUptime', 'Measure=Uptime', 'Format="%3!02i!:%2!02i!"', 'UpdateDivider=30')
    ini.sec('MeasureBuild', *hk, cv, 'RegValue=CurrentBuildNumber', 'UpdateDivider=-1', 'IfCondition=MeasureBuild >= 22000',
            'IfTrueAction=[!SetVariable WinVer "11"]', 'IfFalseAction=[!SetVariable WinVer "10"]')
    ini.sec('MeasureEdition', *hk, cv, 'RegValue=EditionID', 'UpdateDivider=-1',
            'Substitute="ProfessionalWorkstation":"Pro for Workstations","ProfessionalEducation":"Pro Education","Professional":"Pro","CoreSingleLanguage":"Home Single Language","CoreCountrySpecific":"Home China","Core":"Home"')
    ini.sec('MeasureOS', 'Measure=String', 'String=Windows #WinVer# [MeasureEdition]', 'DynamicVariables=1', 'UpdateDivider=-1')
    ini.sec('MeasureBuildLab', *hk, cv, 'RegValue=BuildLab', 'UpdateDivider=-1')
    ini.sec('MeasureBIOS', *hk, bios, 'RegValue=BIOSVersion', 'UpdateDivider=-1')
    ini.sec('MeasureBoardMfr', *hk, bios, 'RegValue=BaseBoardManufacturer', 'UpdateDivider=-1', 'RegExpSubstitute=1',
            'Substitute="(?i)ASUSTeK COMPUTER INC\\.?":"ASUS","(?i)Micro-Star International Co\\., Ltd\\.?":"MSI","(?i)Gigabyte Technology Co\\., Ltd\\.?":"Gigabyte","(?i)\\s*(Co\\.|Inc\\.|Corporation|Ltd\\.?)":""')
    ini.sec('MeasureBoard', *hk, bios, 'RegValue=BaseBoardProduct', 'UpdateDivider=-1', 'RegExpSubstitute=1', 'Substitute="\\s*\\(.*\\)":""')
    ini.sec('MeasureGPUDesc', *hk, 'RegKey=SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}\\0000',
            'RegValue=DriverDesc', 'UpdateDivider=-1', 'IfMatch=(?i)NVIDIA', 'IfMatchAction=[!SetOption MeterVal8 MeasureName MeasureDriverNV]')
    ini.sec('MeasureDriverNV', *hk, 'RegKey=SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}\\0000',
            'RegValue=DriverVersion', 'UpdateDivider=-1', 'RegExpSubstitute=1', 'Substitute="^.*(\\d)\\.(\\d\\d)(\\d\\d)$":"\\1\\2.\\3"',
            comment='NVIDIA: 32.0.15.6094 -> 560.94')
    ini.sec('MeasureDriver', *hk, 'RegKey=SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}\\0000',
            'RegValue=DriverVersion', 'UpdateDivider=-1', 'RegExpSubstitute=1')
    ini.sec('MeasureUBR', *hk, cv, 'RegValue=UBR', 'UpdateDivider=-1', comment='the build\'s update revision: 26100 + .4652')
    # Rainmeter's own version, from Rainmeter.exe (portable installs have no registry entry): read once at load
    ini.sec('MeasureRMVer', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -Command "(Get-Item -LiteralPath \'#PROGRAMPATH#Rainmeter.exe\').VersionInfo.FileVersion"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=20000', 'RegExpSubstitute=1', 'Substitute="^\\s+|\\s+$":"","^$":"--"',
            'FinishAction=[!UpdateMeterGroup Cells][!Redraw]', comment='Rainmeter version (System Info, beside the OS)')
    ini.sec('MeasureRMVerRun', 'Measure=Calc', 'Formula=1', 'UpdateDivider=-1', 'OnUpdateAction=[!CommandMeasure MeasureRMVer "Run"]')
    ini.sec('MeasureRAM', 'Measure=PhysicalMemory', 'Total=1', 'UpdateDivider=-1')
    ini.sec('MeasureRAMGB', 'Measure=Calc', 'Formula=Round(MeasureRAM / 1073741824)', 'UpdateDivider=-1')

    # (label, span, measures, text, accent pattern)
    # two rows of five equal columns, each column one subject, so the rules line up from row to row:
    #   who (user / host), running (uptime / memory), platform (Windows / board), its version (build / BIOS),
    #   software versions (Rainmeter / GPU driver)
    cells = [
        ('USER', 1, ['MeasureUser'], '%1', None),
        ('UPTIME', 1, ['MeasureUptime'], '%1 H', ' H$'),
        ('OS', 1, ['MeasureOS'], '%1', '(?<=WINDOWS \\d\\d ).*$'),
        ('BUILD', 1, ['MeasureBuild', 'MeasureUBR'], '%1.%2', '\\..*$'),
        ('RAINMETER', 1, ['MeasureRMVer'], '%1', '\\.\\d+$'),
        ('HOST', 1, ['MeasureHost'], '%1', None),
        ('MEMORY', 1, ['MeasureRAMGB'], '%1 GB', ' GB$'),
        ('BOARD', 1, ['MeasureBoardMfr', 'MeasureBoard'], '%1 %2', '^\\S+'),
        ('BIOS', 1, ['MeasureBIOS'], 'REV %1', '^REV'),
        ('GPU DRIVER', 1, ['MeasureDriver'], '%1', None),
    ]
    gpu_meter = f"MeterVal{[c[0] for c in cells].index('GPU DRIVER')}"
    fix_key(ini, 'MeasureGPUDesc', 'IfMatchAction', f'[!SetOption {gpu_meter} MeasureName MeasureDriverNV]')
    col = 0; row = 0
    for j, (lab, span, ms, txt, pat) in enumerate(cells):
        if col + span > 5:
            col = 0; row += 1
        # the same cell spacing as Network Monitoring's: 18 in from the edge, 20 between cells, the last cell ending 18 short of
        # the divider; the two rows centred under the title (34 high), 58 apart
        x0 = f'(18+{col}*(#CW#+20))'
        w = f'({span}*#CW#+{span - 1}*20)'
        y0 = f'(34+(#InfoH#-34-107)/2+{row}*58)'
        ini.sec(f'MeterLab{j}', 'Meter=String', 'MeterStyle=sLabel', f'Text={lab}', f'X={F(x0)}', f'Y={F(y0)}', f'FontSize={ui.pt(11)}', 'Group=Cells')
        ini.sec(f'MeterRule{j}', 'Meter=Shape', f'X={F(x0)}', f'Y={F(f"{y0}+17")}', f'Shape=Line 0,0,{F(w)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
                'DynamicVariables=1', 'Group=Cells')
        mopts = [f'MeasureName{"" if q == 0 else q + 1}={m}' for q, m in enumerate(ms)]
        ini.sec(f'MeterVal{j}', 'Meter=String', 'MeterStyle=sValue', *mopts, f'Text={txt}', f'X={F(x0)}', f'Y={F(f"{y0}+21")}',
                f'FontSize={ui.pt(20)}', f'W={F(w)}', f'H={S(28)}', 'ClipString=1', 'StringCase=Upper', 'Group=Cells',
                *([f'InlinePattern2={pat}', 'InlineSetting2=Color | #Acc#'] if pat else []))
        col += span
    ui.title(ini, 'SESSION', 'INFO')
    # identity block
    ini.sec('MeterDivider', 'Meter=Shape', f'X={F("#InfoW#-24-330")}', f'Y={S(16)}',
            f'Shape=Line 0,0,0,{F("#InfoH#-32")} | StrokeWidth {S(1)} | Stroke Color #RuleColor#', 'DynamicVariables=1')
    # X2UI and TELEMETRY DASHBOARD, one width, centred (both ways) between the divider and the right edge. Version in the bottom-right corner.
    cx = '(#InfoW#-177)'
    # Sizes from Oxanium's glyph metrics (checked against a screenshot: both within 1.4 px): with UI half the size of X2
    # (half as tall), the logo's ink is exactly as wide as DASHBOARD's below it at the tagline's fixed spacing.
    # 85.05 px logo / 42.52 px UI, 140.9 px wide each; the baseline stays where the 80 px logo had it (Y moves up 4).
    # +5.2: the tagline's letter spacing comes before each letter, so its ink sits 4.6 right of its box centre (the logo's
    # 0.55 left): this centres the logo's ink over the tagline's (measured on a screenshot: 5.0)
    ini.sec('MeterLogo', 'Meter=String', 'MeterStyle=sText', 'Text=X2UI', f'X={F(cx + "+5.2")}', f'Y={F("#InfoH#/2-61")}', f'FontSize={ui.pt(85.05)}',
            'StringAlign=Center', 'FontWeight=700', 'FontColor=#HeaderColor#',
            'InlinePattern2=2', 'InlineSetting2=Color | #TitleColor#', 'InlinePattern3=UI$', f'InlineSetting3=Size | {ui.pt(42.52)}',
            'InlinePattern4=UI$', 'InlineSetting4=Color | #TertiaryColor#', 'InlinePattern5=2', 'InlineSetting5=Weight | 200')   # thin 2 (Oxanium ExtraLight)
    ini.sec('MeterTag', 'Meter=String', 'MeterStyle=sLabel', 'Text=TELEMETRY#CRLF#DASHBOARD', f'X={F(cx)}', f'Y={F("#InfoH#/2+16")}',
            'StringAlign=Center', f'FontSize={ui.pt(12)}', 'FontColor=#HeaderColor#', 'InlineSetting=CharacterSpacing | (6.772*#Scale#) | 0',
            'DynamicVariables=1', comment='the spacing the tagline has always had (InfoMark.lua used to set it at load); the logo is sized to it')
    ini.sec('MeterVersion', 'Meter=String', 'MeterStyle=sLabel', 'Text=V#Version#', f'X={F("#InfoW#-18")}', f'Y={F("#InfoH#-12")}',
            'StringAlign=RightBottom', f'FontSize={ui.pt(11)}', 'FontColor=#TitleColor#')
    # no settings here: close and resize in the top-right corner, standard size
    for name, svg, var, act, tip, off in (('IconClose', ui.CLOSESVG, 'CClose', '[!DeactivateConfig]', 'Close', 0),
                                          ('IconResize', ui.RESIZESVG, 'CResize', ui.resize_act(), 'Resize', 34)):
        ui.header_icon(ini, name, svg, 0, 0, var, act, tip, size=16, box=26)
        fix_x(ini, name, F(f'#InfoW#-18-26-{off}'))
        fix_key(ini, name, 'Y', S(8))
    add_vars(ini, ['WinVer=11', 'CClose=#ControlColor#', 'CResize=#ControlColor#'])
    ini.write('Skins/System Info/System Info.ini')


INFOMARK_LUA = r'''-- InfoMark.lua (X2UI 4): spaces the two-line TELEMETRY / DASHBOARD tagline out so it is exactly as wide as the X2UI logo above it.
local done = 0
function Update()
    if done >= 2 then return 0 end
    local logo, tag = SKIN:GetMeter('MeterLogo'), SKIN:GetMeter('MeterTag')
    if not (logo and tag) then return 0 end
    local lw = logo:GetW()
    if lw <= 0 then return 0 end
    if done == 0 then
        -- measure the tagline with no extra spacing first
        SKIN:Bang('!SetOption', 'MeterTag', 'InlineSetting', 'CharacterSpacing | 0 | 0')
        SKIN:Bang('!UpdateMeter', 'MeterTag')
        local tw = tag:GetW()
        local n = 9                         -- characters per line (TELEMETRY / DASHBOARD)
        local sp = math.max(0, (lw - tw) / n)
        SKIN:Bang('!SetOption', 'MeterTag', 'InlineSetting', string.format('CharacterSpacing | %.2f | 0', sp))
        SKIN:Bang('!UpdateMeter', 'MeterTag'); SKIN:Bang('!Redraw')
    end
    done = done + 1
    return 0
end
'''


def build():
    fans(); voltage(); drives(); network(); info()
    write_text('@Resources/Scripts/Reorder.lua', REORDER_LUA)
    write_text('@Resources/Scripts/DrivesView.lua', caps.lua(DRV_LUA))
    write_text('@Resources/Scripts/SlotView.lua', SLOTVIEW_LUA)
    write_text('@Resources/Scripts/InfoMark.lua', INFOMARK_LUA)
    write_text('@Resources/Scripts/Get-DriveHealth.ps1', HEALTH_PS1)
