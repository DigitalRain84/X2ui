# AIBridge.ps1 (X2UI 4): local model server -> Local AI skin (Data\AI.txt every 2 s).
# LM Studio: http://localhost:1234/api/v0/models when its server is on, and always through its CLI (~\.lmstudio\bin\lms.exe):
#   lms ps --json (loaded model, size, context) and lms log stream --stats (tok/s, first token, tokens) for every reply, chats in the app included.
# Ollama: http://localhost:11434/api/ps (model, VRAM, context).
# Speeds and token counts come from the servers' own logs when they write llama.cpp timing lines
# ("prompt eval time ... tokens per second", "eval time ... tokens per second"); otherwise they show "--".
param([Parameter(Mandatory = $true)][string]$Folder)
$ErrorActionPreference = 'SilentlyContinue'
$created = $false
$mutex = New-Object System.Threading.Mutex($true, 'X2UI_AIBridge', [ref]$created)
if (-not $created) { exit 0 }
New-Item -ItemType Directory -Force -Path $Folder | Out-Null
$alive = Join-Path $Folder 'Alive.txt'; $out = Join-Path $Folder 'AI.txt'
$logs = @((Join-Path $env:LOCALAPPDATA 'Ollama\server.log'), (Join-Path $env:USERPROFILE '.lmstudio\server-logs'), (Join-Path $env:USERPROFILE '.cache\lm-studio\server-logs'))
$pos = @{}; $today = (Get-Date).Date; $tokToday = 0; $reqToday = 0; $gen = ''; $prompt = ''; $first = ''; $ctx = ''; $lastGen = (Get-Date).AddYears(-1)
function K([double]$n) { if ($n -ge 1000000) { '{0:0.0}M' -f ($n / 1e6) } elseif ($n -ge 1000) { '{0:0.0}K' -f ($n / 1e3) } else { [string][int]$n } }
# LM Studio's own CLI: works while the app is open, with or without its HTTP server, and sees chats in the app too
$scriptTime = (Get-Item $PSCommandPath).LastWriteTime
$lms = Join-Path $env:USERPROFILE '.lmstudio\bin\lms.exe'
$hasLms = Test-Path $lms
$streamFile = Join-Path $Folder 'lms-stream.jsonl'; $stream = $null; $streamPos = 0; $tick = 0
$lmsModel = ''; $lmsVram = ''; $lmsCtxMax = ''
function Start-Stream {
    if (Test-Path $streamFile) { Remove-Item $streamFile -Force }
    $psi = New-Object Diagnostics.ProcessStartInfo 'cmd.exe', ('/c ""' + $lms + '" log stream --source model --filter output --stats --json > "' + $streamFile + '" 2>nul"')
    $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
    $script:streamPos = 0
    return [Diagnostics.Process]::Start($psi)
}
function Num($o, [string]$pattern) {
    if ($null -eq $o) { return $null }
    foreach ($p in $o.PSObject.Properties) { if ($p.Name -match $pattern -and $p.Value -is [ValueType]) { return [double]$p.Value } }
    return $null
}
while ($true) {
    if ((Test-Path $alive) -and ((Get-Date) - (Get-Item $alive).LastWriteTime).TotalSeconds -gt 20) { break }
    if ((Get-Item $PSCommandPath).LastWriteTime -ne $scriptTime) { break }    # updated: the skin starts the new version
    if ((Get-Date).Date -ne $today) { $today = (Get-Date).Date; $tokToday = 0; $reqToday = 0 }
    $server = 0; $backend = ''; $model = ''; $vram = ''; $ctxMax = ''
    try {
        $r = Invoke-RestMethod -Uri 'http://localhost:1234/api/v0/models' -TimeoutSec 1
        $server = 1; $backend = 'LM Studio'
        $m = @($r.data | Where-Object { $_.state -eq 'loaded' })[0]
        if ($m) { $model = $m.id; $ctxMax = K $m.max_context_length; if ($m.loaded_context_length) { $ctxMax = K $m.loaded_context_length } }
    } catch { }
    if (-not $server) {
        try {
            $r = Invoke-RestMethod -Uri 'http://localhost:11434/api/ps' -TimeoutSec 1
            $server = 1; $backend = 'Ollama'
            $m = @($r.models)[0]
            if ($m) { $model = $m.name; $vram = '{0:0.0}' -f ($m.size_vram / 1GB); if ($m.context_length) { $ctxMax = K $m.context_length } }
        } catch { }
    }
    # log tailing
    foreach ($l in $logs) {
        $files = @()
        if (Test-Path $l -PathType Leaf) { $files = @(Get-Item $l) } elseif (Test-Path $l) { $files = @(Get-ChildItem $l -Recurse -Filter *.log | Sort-Object LastWriteTime | Select-Object -Last 1) }
        foreach ($f in $files) {
            $p = 0; if ($pos.ContainsKey($f.FullName)) { $p = $pos[$f.FullName] } else { $p = $f.Length }
            if ($f.Length -lt $p) { $p = 0 }
            if ($f.Length -gt $p) {
                $fs = [IO.File]::Open($f.FullName, 'Open', 'Read', 'ReadWrite'); $fs.Seek($p, 'Begin') | Out-Null
                $sr = New-Object IO.StreamReader($fs); $text = $sr.ReadToEnd(); $sr.Close()
                $pos[$f.FullName] = $f.Length
                foreach ($line in $text -split "`n") {
                    if ($line -match 'prompt eval time\s*=\s*([\d.]+)\s*ms\s*/\s*(\d+)\s*tokens.*?([\d.]+)\s*tokens per second') {
                        $prompt = '{0:0}' -f [double]$Matches[3]; $first = '{0:0.00}' -f ([double]$Matches[1] / 1000); $tokToday += [int]$Matches[2]
                    } elseif ($line -match '\beval time\s*=\s*([\d.]+)\s*ms\s*/\s*(\d+)\s*(?:tokens|runs).*?([\d.]+)\s*tokens per second') {
                        $gen = '{0:0.0}' -f [double]$Matches[3]; $tokToday += [int]$Matches[2]; $reqToday++; $lastGen = Get-Date
                    } elseif ($line -match 'n_ctx\w*\s*=\s*(\d+)') { $ctxMax = K ([double]$Matches[1]) }
                    elseif ($line -match 'n_past\s*=\s*(\d+)') { $ctx = K ([double]$Matches[1]) }
                }
            } else { $pos[$f.FullName] = $f.Length }
        }
    }
    # ---- LM Studio through lms: loaded model (every 10 s) and per-reply stats (log stream)
    if ($hasLms) {
        if ($tick % 5 -eq 0) {
            $lmsModel = ''; $lmsVram = ''; $lmsCtxMax = ''
            try {
                $ps = (& $lms ps --json 2>$null | Out-String) | ConvertFrom-Json
                $m = @($ps)[0]
                if ($m) {
                    foreach ($n in 'identifier', 'modelKey', 'displayName', 'path') { if ($m.$n) { $lmsModel = [string]$m.$n; break } }
                    $lmsModel = ($lmsModel -split '[\\/]')[-1] -replace '\.gguf$', ''
                    $b = Num $m '^size(Bytes)?$'; if ($b) { $lmsVram = '{0:0.0}' -f ($b / 1GB) }
                    $c = Num $m '^(contextLength|loadedContextLength|maxContextLength)$'; if ($c) { $lmsCtxMax = K $c }
                }
            } catch { }
            if (-not $stream -or $stream.HasExited) { $stream = Start-Stream }
        }
        if (Test-Path $streamFile) {
            $f = Get-Item $streamFile
            if ($f.Length -lt $streamPos) { $streamPos = 0 }
            if ($f.Length -gt $streamPos) {
                $fs = [IO.File]::Open($f.FullName, 'Open', 'Read', 'ReadWrite'); $fs.Seek($streamPos, 'Begin') | Out-Null
                $sr = New-Object IO.StreamReader($fs); $text = $sr.ReadToEnd(); $sr.Close()
                $nl = $text.LastIndexOf("`n")                       # only whole lines: a reply may still be being written
                if ($nl -lt 0) { $text = '' } else { $text = $text.Substring(0, $nl + 1); $streamPos += [Text.Encoding]::UTF8.GetByteCount($text) }
                foreach ($line in $text -split "`n") {
                    if ($line -notmatch '^\s*\{') { continue }
                    try { $e = $line | ConvertFrom-Json } catch { continue }
                    $st = $e.data.stats; if (-not $st) { $st = $e.stats }
                    if (-not $st) { continue }
                    $tps = Num $st '(?i)tokens?PerSec'; $ttft = Num $st '(?i)timeToFirstToken'
                    $pt = Num $st '(?i)^prompt\w*Tokens?\w*Count|^promptTokens'; $ot = Num $st '(?i)^(predicted|completion|generated)\w*Tokens?'
                    if ($tps) { $gen = '{0:0.0}' -f $tps; $lastGen = Get-Date }
                    if ($ttft) { $first = '{0:0.00}' -f $ttft; if ($pt -and $ttft -gt 0) { $prompt = '{0:0}' -f ($pt / $ttft) } }
                    if ($pt -or $ot) { $tokToday += [int]($pt + $ot); $ctx = K ($pt + $ot) }
                    $reqToday++
                }
            }
        }
        if ($lmsModel) {
            if (-not $model) { $model = $lmsModel; $backend = 'LM Studio' }
            if (-not $vram -and $lmsVram) { $vram = $lmsVram }
            if (-not $ctxMax -and $lmsCtxMax) { $ctxMax = $lmsCtxMax }
        }
    }
    $tick++
    $live = [int](((Get-Date) - $lastGen).TotalSeconds -lt 10)
    $o = @("Server=$server", "Backend=$backend", "Model=$($model -replace '[#\r\n]', '')", "Gen=$gen", "Prompt=$prompt", "First=$first", "Ctx=$ctx", "CtxMax=$ctxMax",
           "Vram=$vram", "Today=$(if ($tokToday) { K $tokToday } else { '' })", "Req=$(if ($reqToday) { $reqToday } else { '' })", "Queue=", "Live=$live",
           "Stamp=$([int64]((Get-Date).ToUniversalTime() - [datetime]'1970-01-01').TotalSeconds)")
    [IO.File]::WriteAllLines($out, $o, (New-Object Text.UTF8Encoding($false)))
    Start-Sleep -Seconds 2
}
if ($stream -and -not $stream.HasExited) { & taskkill.exe /PID $stream.Id /T /F 2>$null | Out-Null }
$mutex.ReleaseMutex()
