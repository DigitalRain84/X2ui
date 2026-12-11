# SoundList.ps1 (X2UI 4): every .wav the alert can use, for the ALERT SOUND picker in Alert Settings.
# Prints X|<path> for X2UI's own sounds (@Resources\Sounds, all folders) and W|<path> for Windows' sounds (Windows\Media).
param([string]$Root = '')
[Console]::OutputEncoding = [Text.Encoding]::UTF8
if ($Root -and (Test-Path -LiteralPath $Root)) {
    Get-ChildItem -LiteralPath $Root -Recurse -File -Filter *.wav -ErrorAction SilentlyContinue | Sort-Object FullName | ForEach-Object { 'X|' + $_.FullName }
}
$media = Join-Path $env:windir 'Media'
Get-ChildItem -LiteralPath $media -File -Filter *.wav -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object { 'W|' + $_.FullName }
