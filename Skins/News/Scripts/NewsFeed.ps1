# NewsFeed.ps1 (X2UI 4): reads one RSS feed, saves up to -Max stories and their pictures for the News skin.
#   Cache\News.inc : Count, Updated, N<i>T (title), N<i>L (link), N<i>S (source), N<i>E (unix time), N<i>I (image file)
param([Parameter(Mandatory = $true)][string]$Folder, [Parameter(Mandatory = $true)][string]$Url, [string]$Name = 'NEWS', [int]$Max = 30)
$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Web
$UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) X2UI-News/4.0'
New-Item -ItemType Directory -Force -Path $Folder | Out-Null

function Clean([string]$s) {
    if ($null -eq $s) { return '' }
    $s = [System.Web.HttpUtility]::HtmlDecode(($s -replace '<[^>]+>', ''))
    $s = $s -replace '[\r\n\t]+', ' ' -replace '\s{2,}', ' '
    # Rainmeter variable syntax characters
    $s = $s -replace '#', '' -replace '\[', '(' -replace '\]', ')'
    return $s.Trim()
}

try {
    $resp = Invoke-WebRequest -Uri $Url -UseBasicParsing -Headers @{ 'User-Agent' = $UA } -TimeoutSec 30
    [xml]$xml = $resp.Content
} catch { "ERROR fetching feed: $($_.Exception.Message)"; exit 1 }

$items = @($xml.rss.channel.item)
if ($items.Count -eq 0 -and $xml.feed) { $items = @($xml.feed.entry) }
$out = New-Object System.Collections.Generic.List[string]
$out.Add('[Variables]')
$n = 0
# the Unix epoch as a plain 1970-01-01 00:00 (Utc). [datetime]'...Z' would convert it to local time, and since
# DateTime subtraction ignores time zones every stamp came out off by the UTC offset (6 hours ahead at UTC-6:
# the stories then looked fresh for 6 hours and never refreshed)
$epoch = New-Object DateTime 1970, 1, 1, 0, 0, 0, ([DateTimeKind]::Utc)
foreach ($it in $items) {
    if ($n -ge $Max) { break }
    $title = Clean ([string]$it.title.InnerText); if ($title -eq '') { $title = Clean ([string]$it.title) }
    if ($title -eq '') { continue }
    $n++
    $link = [string]$it.link; if ($it.link.href) { $link = [string]$it.link.href }
    if ($link -match 'apiclick\.aspx.*[?&]url=([^&]+)') { $link = [System.Web.HttpUtility]::UrlDecode($Matches[1]) }
    $src = $Name
    if ($it.Source) { $src = Clean ([string]$it.Source.InnerText) }
    $date = [string]$it.pubDate; if ($date -eq '') { $date = [string]$it.updated }
    $e = 0
    try { $e = [int64](([datetime]::Parse(($date -replace ' (GMT|UT|Z)$', ' +0000'))).ToUniversalTime() - $epoch).TotalSeconds } catch { }
    $raw = $it.OuterXml
    $img = ''
    foreach ($p in @('<(?:media:content|media:thumbnail)[^>]+url="([^"]+)"', '<enclosure[^>]+url="([^"]+)"[^>]+type="image/', '<News:Image[^>]*>([^<]+)</News:Image>', '<img[^>]+src="([^"]+)"')) {
        if ($raw -match $p) { $img = [System.Web.HttpUtility]::HtmlDecode($Matches[1]); break }
    }
    if ($img -eq '' -and $n -le 8 -and $link -ne '') {
        try {
            $page = (Invoke-WebRequest -Uri $link -UseBasicParsing -Headers @{ 'User-Agent' = $UA } -TimeoutSec 6).Content
            if ($page -match '<meta[^>]+(?:property|name)="(?:og:image|twitter:image)"[^>]+content="([^"]+)"') { $img = $Matches[1] }
            elseif ($page -match '<meta[^>]+content="([^"]+)"[^>]+(?:property|name)="(?:og:image|twitter:image)"') { $img = $Matches[1] }
        } catch { }
    }
    if ($img -match '^//') { $img = 'https:' + $img }
    if ($img -match 'bing\.com/th\?') { $img = $img -replace '&w=\d+', '' -replace '&h=\d+', ''; $img += '&w=600&h=340&c=7' }
    $file = ''
    if ($img -ne '') {
        $file = Join-Path $Folder ("img$n.jpg")
        try { Invoke-WebRequest -Uri $img -UseBasicParsing -Headers @{ 'User-Agent' = $UA } -TimeoutSec 15 -OutFile ($file + '.tmp'); Move-Item -Force ($file + '.tmp') $file }
        catch { $file = '' }
    }
    $out.Add("N${n}T=$title"); $out.Add("N${n}L=$link"); $out.Add("N${n}S=$($src.ToUpper())"); $out.Add("N${n}E=$e"); $out.Add("N${n}I=$file")
}
$out.Insert(1, "Count=$n")
$out.Insert(2, ('Updated=' + (Get-Date).ToString('h:mm tt', [Globalization.CultureInfo]::InvariantCulture)))
$out.Insert(3, ('Stamp=' + [int64]((Get-Date).ToUniversalTime() - $epoch).TotalSeconds))
if ($n -eq 0) { 'ERROR no stories in feed'; exit 1 }
[System.IO.File]::WriteAllText((Join-Path $Folder 'News.inc'), ($out -join "`r`n") + "`r`n", [System.Text.Encoding]::Unicode)
"OK $n"
