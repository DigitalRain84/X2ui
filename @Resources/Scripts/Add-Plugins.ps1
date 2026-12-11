# Add-Plugins.ps1 (X2UI 4): puts FrostedGlass and AppVolume in Rainmeter's plugin folder when they are missing, in the
# build (64-bit or 32-bit) that matches Rainmeter.exe. Prints ADDED when it copied any (Setup then reloads Rainmeter).
param([Parameter(Mandatory = $true)][string]$Source, [Parameter(Mandatory = $true)][string]$Dest, [string]$Rainmeter = '')
$ErrorActionPreference = 'SilentlyContinue'
function Get-Arch([string]$exe) {
    # the PE header says which build Rainmeter is; without it, a 64-bit Windows most likely runs 64-bit Rainmeter
    try {
        $fs = [IO.File]::OpenRead($exe); $h = New-Object byte[] 4096; [void]$fs.Read($h, 0, 4096); $fs.Close()
        $pe = [BitConverter]::ToInt32($h, 60)
        if ($pe -gt 0 -and $pe -lt 4090) { switch ([BitConverter]::ToUInt16($h, $pe + 4)) { 0x8664 { return 'x64' } 0x14c { return 'x86' } } }
    } catch { }
    if ([Environment]::Is64BitOperatingSystem) { 'x64' } else { 'x86' }
}
$arch = Get-Arch $Rainmeter
New-Item -ItemType Directory -Force -Path $Dest | Out-Null
$added = 0
foreach ($n in @('FrostedGlass', 'AppVolume')) {
    $to = Join-Path $Dest "$n.dll"
    $from = Join-Path $Source "$n\$arch\$n.dll"
    if (-not (Test-Path -LiteralPath $to) -and (Test-Path -LiteralPath $from)) {
        try { Copy-Item -LiteralPath $from -Destination $to -ErrorAction Stop; $added++ } catch { }
    }
}
if ($added) { 'ADDED' } else { 'OK' }
