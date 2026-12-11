# RunningApps.ps1 (X2UI 4): programs with a window open right now, for X2ui Settings > GAME LIST > RUNNING NOW.
# Prints name.exe|window title, one per program.
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$seen = @{}
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle } | Sort-Object ProcessName | ForEach-Object {
    $n = $_.ProcessName.ToLower()
    if (-not $seen.ContainsKey($n) -and $n -notmatch '^(rainmeter|explorer|applicationframehost|textinputhost|systemsettings|shellexperiencehost)$') {
        $seen[$n] = 1
        "$($_.ProcessName).exe|$(($_.MainWindowTitle -replace '\|', '/'))"
    }
}
