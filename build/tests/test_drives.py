"""Drives: the kind Get-DriveInfo.ps1 gives each drive when Windows answers fully, partly or wrongly, that a poor reading never
replaces a good one, and that the panel reads the kinds again after loading. Runs the built script with Windows' answers faked."""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lua import run, script, OUT

FAKE = r'''
function O($h) { [pscustomobject]$h }
$NODISK = $false; $BUS = @{ 0 = 'NVMe'; 1 = 'NVMe'; 2 = 'SATA'; 3 = 'SATA'; 4 = 'USB' }; $PBUS = $BUS; $PNP = 'SCSI\DISK&VEN_WDC'; $LOST = @(); $GADGET = $false; $SPIN = 4294967295
$MODEL = @{ 0 = 'PCIe SSD'; 1 = 'WD_BLACK SN850X 4000GB'; 2 = 'Crucial_CT525MX300SSD1'; 3 = 'WDC  WUH721414ALE6L4'; 4 = 'Portable' }
$MEDIA = @{ 0 = 'SSD'; 1 = 'SSD'; 2 = 'SSD'; 3 = 'HDD'; 4 = 'Unspecified' }; $AT = @{ C = 0; S = 1; G = 2; D = 3; U = 4 }
@@
function Get-Disk { if ($NODISK) { throw 'no' }; 0..4 | % { O @{ Number = $_; BusType = $BUS[$_]; FriendlyName = $MODEL[$_] } } }
function Get-PhysicalDisk { if ($NODISK) { throw 'no' }; 0..4 | % { O @{ DeviceId = "$_"; BusType = $PBUS[$_]; MediaType = $MEDIA[$_]; SpindleSpeed = $SPIN; FriendlyName = $MODEL[$_] } } }
function Get-Partition { param($DriveLetter) if ($LOST -contains $DriveLetter) { throw 'no' }; O @{ DiskNumber = $AT[$DriveLetter] } }
function Get-CimAssociatedInstance { throw 'no' }
function Get-CimInstance { param($ClassName, $Filter)
  if ($ClassName -eq 'Win32_LogicalDisk') { return O @{ DriveType = 3 } }
  0..4 | % { O @{ Index = $_; Model = $MODEL[$_]; PNPDeviceID = $(if ($_ -lt 2) { $PNP } else { 'SCSI\DISK&VEN_ATA' }) } } }
function Get-ItemProperty { param($Path) if (-not $GADGET) { return $null }
  O @{ Sensor0 = 'CPU [#0]'; Label0 = 'x'
       Sensor1 = 'S.M.A.R.T.: WD_BLACK SN850X 4000GB (25A) [S:]'; Label1 = 'Drive Available Spare'
       Sensor2 = 'S.M.A.R.T.: WDC  WUH721414ALE6L4 (Z2J) [D:, E:]'; Label2 = 'Drive Temperature' } }
& '%s' -Drives 'C:|S:|G:|D:|U:|' -OutputFile '%s'
'''
GOOD = ['NVME', 'NVME', 'SATA SSD', 'HDD', 'USB', '']
CASES = [   # what is different, the kinds expected
    ('all answers', '', GOOD),
    ('bus as numbers', '$BUS = @{ 0 = 17; 1 = 17; 2 = 11; 3 = 11; 4 = 7 }', GOOD),
    ('bus hidden by RAID mode, hardware ID says NVMe', "$BUS = @{ 0 = 'RAID'; 1 = 'RAID'; 2 = 'SATA'; 3 = 'SATA'; 4 = 'USB' }; $PBUS = $BUS; $PNP = 'SCSI\\DISK&VEN_NVME&PROD_X'", GOOD),
    ('bus known to Get-PhysicalDisk only', "$BUS = @{}", GOOD),
    ('Windows silent, hardware ID says NVMe', "$NODISK = $true; $PNP = 'SCSI\\DISK&VEN_NVME&PROD_X'", ['NVME', 'NVME', None, None, None, '']),
    ('bus unknown, HWiNFO reports spare', "$BUS = @{ 0 = 'NVMe'; 1 = 'Unknown'; 2 = 'SATA'; 3 = 'SATA'; 4 = 'USB' }; $PBUS = $BUS; $GADGET = $true", GOOD),
    ('letter not on a partition, nothing else knows it', "$LOST = @('D')", ['NVME', 'NVME', 'SATA SSD', 'DISK', 'USB', '']),
    ('spindle speed Unknown, letter found through HWiNFO', "$LOST = @('D'); $GADGET = $true; $SPIN = 'Unknown'", GOOD),
    ('spindle speed Unknown, media unspecified', "$SPIN = 'Unknown'; $MEDIA = @{ 0 = 'SSD'; 1 = 'SSD'; 2 = 'SSD'; 3 = 'Unspecified'; 4 = 'Unspecified' }", ['NVME', 'NVME', 'SATA SSD', 'DISK', 'USB', '']),
    ('letter not on a partition, HWiNFO names the disk', "$LOST = @('D'); $GADGET = $true", GOOD),
]


def read(path):
    v = dict(l.split('=', 1) for l in open(path, encoding='ascii').read().splitlines() if '=' in l)
    return [v[f'Drive{k}Type'] for k in range(1, 7)], [v[f'Drive{k}Model'] for k in range(1, 7)]


def detect(tmp, setup, before=None):
    out = os.path.join(tmp, 'DriveTypes.inc'); ps = os.path.join(tmp, 't.ps1')
    if before is not None: open(out, 'w', newline='').write(before)
    code = FAKE.replace('@@', setup)
    a, b = code.rsplit("& '%s'", 1)
    open(ps, 'w').write(a + "& '" + os.path.join(OUT, '@Resources', 'Scripts', 'Get-DriveInfo.ps1') + "'" + b.replace('%s', out))
    p = subprocess.run(['pwsh', '-NoProfile', '-File', ps], capture_output=True, text=True)
    return p.stdout.strip(), out


PANEL = r'''
local V, runs = { Drive1Letter = 'C:', Drive2Letter = 'S:', Drive1Type = 'SSD', Drive2Type = 'SSD' }, {}
SKIN = { GetVariable = function(_, k, d) return V[k] or d end, ReplaceVariables = function(_, s) return s end,
  GetMeasure = function() return { GetStringValue = function() return 'C:|S:' end } end,
  Bang = function(_, b, m, a) if b == '!CommandMeasure' then runs[#runs + 1] = m end end }
dofile('%s'); Initialize(); Update()
Detected(); Detected(); Redetect(); Detected()
error(table.concat(runs, ' '), 0)
'''


def main():
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        got = run(PANEL % script('DrivesView.lua', tmp))
        if got != 'MeasureDriveTypes MeasureDetect MeasureDriveTypes': bad.append(f'the panel reads the kinds once after loading and once per DETECT DRIVES: {got}')
        # a DISK (HWiNFO not running yet) is read again by the next six detections, then left alone
        late = PANEL.replace("Drive2Type = 'SSD'", "Drive2Type = 'DISK'").replace('Detected(); Detected(); Redetect(); Detected()', 'for i = 1, 20 do Detected() end')
        got = run(late % script('DrivesView.lua', tmp)).split()
        if got != ['MeasureDriveTypes'] * 7: bad.append(f'a drive that stays DISK: read {len(got)} times, not 7')
    if shutil.which('pwsh'):
        with tempfile.TemporaryDirectory() as tmp:
            for name, setup, want in CASES:
                out, path = detect(tmp, setup, '')
                kinds, _ = read(path)
                if out != 'CHANGED' or any(w is not None and w != k for w, k in zip(want, kinds)): bad.append(f'{name}: {out} {kinds}')
            # a full reading, then one with nothing but models: nothing is lost and nothing is written
            detect(tmp, '', ''); first = open(os.path.join(tmp, 'DriveTypes.inc')).read()
            out, path = detect(tmp, "$BUS = @{}; $PBUS = @{}; $MEDIA = @{}")
            if out != 'OK' or open(path).read() != first: bad.append(f'a poor reading replaced a good one: {out} {read(path)[0]}')
            # startup: HWiNFO names the disk only the second time
            out, path = detect(tmp, "$LOST = @('D')", ''); early = read(path)[0][3]
            out, path = detect(tmp, "$LOST = @('D'); $GADGET = $true")
            if (early, out, read(path)[0][3]) != ('DISK', 'CHANGED', 'HDD'): bad.append(f'HWiNFO started late: {early} {out} {read(path)[0]}')
            # the wrong list that stayed for good before
            stale = '[Variables]\r\nDrive1Type=SSD\r\nDrive1Model=PCIe SSD\r\nDrive2Type=SSD\r\nDrive2Model=WD_BLACK SN850X 4000GB\r\nDrive4Type=DISK\r\nDrive4Model=\r\n'
            out, path = detect(tmp, '', stale)
            if out != 'CHANGED' or read(path)[0] != GOOD: bad.append(f'a stale list stayed: {out} {read(path)[0]}')
    if bad: print('FAIL drives:\n     ' + '\n     '.join(bad)); return 1
    print('ok   drives: kinds with full, partial and hidden answers; good readings kept, stale ones replaced' if shutil.which('pwsh') else 'skip drives: needs pwsh')
    return 0


if __name__ == '__main__':
    sys.exit(main())
