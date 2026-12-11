# Get-Ics.ps1 (X2UI 4): downloads the ICS calendars listed in Calendar\Subscriptions.txt to Calendar\ics\subN.ics.
param([Parameter(Mandatory = $true)][string]$Folder)
$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$subs = Join-Path $Folder 'Subscriptions.txt'
$out = Join-Path $Folder 'ics'
New-Item -ItemType Directory -Force -Path $out | Out-Null
if (-not (Test-Path -LiteralPath $subs)) { 'no subscriptions'; exit 0 }
$n = 0
foreach ($line in Get-Content -LiteralPath $subs) {
    $u = $line.Trim()
    if ($u -eq '' -or $u.StartsWith(';')) { continue }
    $u = $u -replace '^webcal://', 'https://'
    $n++
    try {
        Invoke-WebRequest -Uri $u -UseBasicParsing -TimeoutSec 30 -OutFile (Join-Path $out "sub$n.ics")
        "ok $n"
    } catch { "failed $n : $($_.Exception.Message)" }
}
# a calendar that was removed from the list: drop its old download
Get-ChildItem -LiteralPath $out -Filter 'sub*.ics' -ErrorAction SilentlyContinue | Where-Object {
    $num = 0; [int]::TryParse(($_.BaseName -replace '^sub', ''), [ref]$num) -and $num -gt $n } | Remove-Item -Force -ErrorAction SilentlyContinue
