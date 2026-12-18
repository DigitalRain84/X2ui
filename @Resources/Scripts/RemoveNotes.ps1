# RemoveNotes.ps1 (X2UI 4): Master Control runs this when the Patch Notes window closes. It waits a moment (the skin has
# just been unloaded) and removes Skins\Patch Notes; the next update brings a new one.
param([Parameter(Mandatory = $true)][string]$Root)
$Root = [IO.Path]::GetFullPath($Root.Trim().Trim('"')).TrimEnd('\')
$dir = Join-Path $Root 'Skins\Patch Notes'
Start-Sleep -Seconds 2
if ((Split-Path $dir -Leaf) -eq 'Patch Notes' -and (Test-Path -LiteralPath (Join-Path $dir 'Patch Notes.ini'))) {
    Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction SilentlyContinue
}
