# Get-DriveList.ps1 (X2UI 4): the fixed drives (local disks, internal or USB), as C:|D:|E:
$ErrorActionPreference = 'SilentlyContinue'
$d = @(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | Where-Object { $_.Size -gt 0 } | ForEach-Object { $_.DeviceID } | Sort-Object)
Write-Output ($d -join '|')
