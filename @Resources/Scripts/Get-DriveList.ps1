# Get-DriveList.ps1 (X2UI 4): the drives with a letter and a disk in them - local disks (internal or USB) and
# removable ones (USB sticks, SD / microSD cards; an empty card-reader slot has no size, so it stays out) - as C:|D:|E:.
# Network drives stay out: one that is offline stalls the space readings.
$ErrorActionPreference = 'SilentlyContinue'
$d = @(Get-CimInstance Win32_LogicalDisk | Where-Object { ($_.DriveType -eq 3 -or $_.DriveType -eq 2) -and $_.Size -gt 0 } |
       ForEach-Object { $_.DeviceID } | Sort-Object)
Write-Output ($d -join '|')
