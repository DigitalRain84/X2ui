# GameWatch.ps1 (X2UI 4): is a game running? Prints GAME|<exe>|<path> or NONE.
# A game = a program with a window, started from a Steam, Epic, GOG, EA, Ubisoft or Xbox games folder, or any program
# named in @Resources\GameList.txt. A line starting with ! in GameList.txt is never a game (e.g. !wallpaper64.exe).
param([string]$List = '')
$ErrorActionPreference = 'SilentlyContinue'
$names = @(); $never = @()
if ($List -and (Test-Path -LiteralPath $List)) {
    foreach ($l in Get-Content -LiteralPath $List) {
        $l = $l.Trim(); if (-not $l -or $l.StartsWith(';')) { continue }
        $n = ($l -replace '^!', '' -replace '\.exe$', '').ToLower()
        if ($l.StartsWith('!')) { $never += $n } else { $names += $n }
    }
}
# tools that live in game folders but are not games
$skip = '^(steam|steamwebhelper|steamservice|gameoverlayui|crashhandler|unitycrashhandler(32|64)?|easyanticheat.*|beservice|epicwebhelper|.*launcher.*|' +
        'wallpaper(32|64)|wallpaperservice32|webwallpaper32|ui32|vrserver|vrmonitor|vrcompositor|vrdashboard|vrwebhelper|vrstartup|' +
        'redistributable|vc_redist.*|dxsetup|dotnet.*|uninstall.*|unins\d+|setup|installer|dxwebsetup|cefsharp.*|qtwebengineprocess)$'
$pat = '\\steamapps\\common\\|\\Epic Games\\|\\GOG Galaxy\\Games\\|\\GOG Games\\|\\EA Games\\|\\Ubisoft Game Launcher\\games\\|\\XboxGames\\'
$procs = Get-Process
foreach ($p in $procs) {
    $n = $p.ProcessName.ToLower()
    if ($names -contains $n -and $never -notcontains $n) { "GAME|$($p.ProcessName).exe|list"; exit 0 }
}
foreach ($p in $procs) {
    if ($p.MainWindowHandle -eq 0) { continue }
    $n = $p.ProcessName.ToLower()
    if ($never -contains $n -or $n -match $skip) { continue }
    $path = $p.Path
    if ($path -and $path -match $pat -and $path -notmatch '\\Steamworks Shared\\|\\_CommonRedist\\|\\wallpaper_engine\\') { "GAME|$($p.ProcessName).exe|$path"; exit 0 }
}
'NONE'
