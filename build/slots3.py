"""News, Music, Weather (+ Weather Settings) slot skins."""
import os, shutil
from paths import ASSETS
from rm import Ini, S, E, OUT, write_text
from common import skin_head, ICON, ROOT, GEARSVG, vars_first
from svg2rm import icon_shapes
import ui
from crit import add_vars
from panels import F, fix_key, resize_action
from slots import frame, head, icon_vars, slot_toggle, W, H

SRC = ASSETS
REFRESH = '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"></path><path d="M21 3v5h-5"></path>'
IMG = '<rect x="3" y="3" width="18" height="18" rx="2"></rect><circle cx="9" cy="9" r="2"></circle><path d="M21 15l-3.1-3.1a2 2 0 0 0-2.8 0L6 21"></path>'


def icon(ini, name, svg, x, y, size, color, sw=1.6, extra=()):
    shapes, paths = icon_shapes(svg, 0, 0, size, color, sw=sw, name=name)
    ini.sec(name, 'Meter=Shape', f'X={S(x)}' if not isinstance(x, str) else f'X={x}', f'Y={S(y)}' if not isinstance(y, str) else f'Y={y}',
            *[f'Shape{"" if i == 0 else i + 1}={s}' for i, s in enumerate(shapes)], *[f'{a}={b}' for a, b in paths.items()], 'DynamicVariables=1', *extra)


# ================================================================================ NEWS
def news():
    ini = Ini('X2UI News\nHeadlines with pictures from RSS (sources in News\\Feeds.inc). The script (Scripts\\NewsFeed.ps1) fetches every\n'
              '15 minutes or on REFRESH and saves the stories and images in News\\Cache. Scroll the list; click a story to open it.')
    skin_head(ini, 'News', W, H,
              extra_vars=['@Include5=#CURRENTPATH#Feeds.inc', '@Include6=#CURRENTPATH#Cache\\News.inc', *icon_vars(['Refresh']), 'Dot=·',
                          'LeadT=', 'LeadM=', 'LeadI=', 'LeadCount=', *[f'R{r}{k}=' for r in (1, 2, 3) for k in ('T', 'M', 'I')],
                          *[f'R{r}Col=#HeaderColor#' for r in (1, 2, 3)], 'LeadCol=#TertiaryColor#', 'ThumbY=0', 'ThumbH=196'])
    frame(ini)
    ini.sec('MeasureFetch', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#CURRENTPATH#Scripts\\NewsFeed.ps1" -Folder "#CURRENTPATH#Cache" '
            '-Url "[#Source[#NewsSource]Url]" -Name "[#Source[#NewsSource]Name]" -Max 30',
            'State=Hide', 'OutputType=UTF8', 'Timeout=120000', 'DynamicVariables=1', 'FinishAction=[!CommandMeasure MeasureNews "Fetched()"]')
    # checks once a minute whether the stories are due (older than NewsEvery minutes); fetching itself stays rare
    ini.sec('MeasureFetchClock', 'Measure=Calc', 'Formula=1', 'UpdateDivider=30', 'OnUpdateAction=[!CommandMeasure MeasureNews "MaybeFetch()"]')
    ini.sec('MeasureNews', 'Measure=Script', 'ScriptFile=#@#Scripts\\NewsView.lua', 'UpdateDivider=60')
    head(ini, 'NEWS', 'HEADLINES', [('Refresh', REFRESH, '[!CommandMeasure MeasureNews "Refresh()"][!SetVariable Updated "LOADING"][!UpdateMeter *][!Redraw]',
                                    'Refresh')], resize=True)
    v = []
    x = 20
    for n in range(1, 5):
        name = f'#Source{n}Name#'
        _, a = ui.button(ini, f'BtnSrc{n}', x, 46, 'GUARDIAN', f'[!WriteKeyValue Variables NewsSource {n} "#CURRENTPATH#Feeds.inc"][!WriteKeyValue Variables Count 0 "#CURRENTPATH#Cache\\News.inc"][!Refresh]',
                         w=None, text_var=name)
        w = ui.chip_w('GUARDIAN') - (0 if n != 1 else 0)
        v.append(a)
        fix_key(ini, f'BtnSrc{n}Text', 'FontColor', f'[#SrcText{n}]')
        v.append(f'SrcText{n}=#ChipOffText#')
        x += w + 10
    # in the header, right-aligned 10 px left of the refresh icon (its 26 px box is centred 99 px from the right edge), so
    # it follows the icons when the panel is resized and never runs into the source chips
    ini.sec('MeterUpdated', 'Meter=String', 'MeterStyle=sLabel', 'Text=UPDATED #Updated#', f'X=({S(W - 99 - 13 - 10 - 34)}+(34*#StackHide#)*#Scale#)',   # left of the refresh icon, which moves left while the send-to-back minus shows
            f'Y={S(21)}', 'StringAlign=RightCenter',
            f'FontSize={ui.pt(10)}', 'InlinePattern2=(?<=UPDATED ).*$', 'InlineSetting2=Color | #TertiaryColor#', 'InlinePattern3=(AM|PM)$',
            'InlineSetting3=Color | #UnitColor#', 'X2Pin=right')
    # lead story
    ini.sec('LeadPlace', 'Meter=Shape', f'X={S(20)}', f'Y={S(86)}',
            f'Shape=Rectangle 0,0,{S(551)},{S(197)},{S(4)} | Fill LinearGradient G | StrokeWidth 0',
            'G=20 | #PanelColor# ; 0.0 | #BoxColor# ; 1.0', 'DynamicVariables=1', 'LeftMouseUpAction=[!CommandMeasure MeasureNews "Open(0)"]')
    icon(ini, 'LeadPlaceIcon', IMG, 284, 160, 24, '#LabelColor#', extra=['Group=LeadNoImg'])
    ini.sec('LeadImage', 'Meter=Image', 'ImageName=[#LeadI]', f'X={S(20)}', f'Y={S(86)}', f'W={S(551)}', f'H={S(197)}', 'PreserveAspectRatio=2',
            'DynamicVariables=1', 'LeftMouseUpAction=[!CommandMeasure MeasureNews "Open(0)"]', 'MouseScrollUpAction=[!CommandMeasure MeasureNews "Scroll(-1)"]',
            'MouseScrollDownAction=[!CommandMeasure MeasureNews "Scroll(1)"]')
    ini.sec('LeadShade', 'Meter=Shape', f'X={S(20)}', f'Y={S(86)}',
            f'Shape=Rectangle 0,0,{S(551)},{S(197)},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#', 'DynamicVariables=1',
            'LeftMouseUpAction=[!CommandMeasure MeasureNews "Open(0)"]', 'MouseScrollUpAction=[!CommandMeasure MeasureNews "Scroll(-1)"]',
            'MouseScrollDownAction=[!CommandMeasure MeasureNews "Scroll(1)"]')
    # headline and source on their own backdrop (the picture itself is left untouched)
    pad = f'Padding={S(8)},{S(5)},{S(8)},{S(5)}'
    ini.sec('LeadTitle', 'Meter=String', 'MeterStyle=sValue', 'Text=[#LeadT]', f'X={S(35)}', f'Y={S(198)}', f'W={S(505)}', f'H={S(46)}', 'ClipString=2',
            f'FontSize={ui.pt(17)}', 'FontColor=[#LeadCol]', 'SolidColor=#BGColor#,128', pad)
    ini.sec('LeadMeta', 'Meter=String', 'MeterStyle=sLabel', 'Text=[#LeadM]', f'X={S(35)}', f'Y={S(259)}', f'FontSize={ui.pt(10)}',
            'SolidColor=#BGColor#,128', pad)
    ini.sec('LeadCounter', 'Meter=String', 'MeterStyle=sText', 'Text=[#LeadCount]', f'X={S(558)}', f'Y={S(110)}', 'StringAlign=RightCenter',
            f'FontSize={ui.pt(11)}', 'SolidColor=#PanelColor#,220', 'Padding=(9*#Scale#),(5*#Scale#),(9*#Scale#),(5*#Scale#)')
    for r in (1, 2, 3):
        y = 296 + (r - 1) * 70
        act = [f'LeftMouseUpAction=[!CommandMeasure MeasureNews "Open({r})"]', 'MouseScrollUpAction=[!CommandMeasure MeasureNews "Scroll(-1)"]',
               'MouseScrollDownAction=[!CommandMeasure MeasureNews "Scroll(1)"]']
        ini.sec(f'Row{r}Back', 'Meter=Shape', f'X={S(20)}', f'Y={S(y)}', f'Shape=Rectangle 0,0,{S(539)},{S(62)},{S(3)} | Fill Color [#R{r}Fill] | StrokeWidth 0',
                f'Shape2=Line 0,{S(66)},{S(539)},{S(66)} | StrokeWidth {S(1)} | Stroke Color #RuleColor#,{0 if r == 3 else 160}', 'DynamicVariables=1',
                f'MouseOverAction=[!SetVariable R{r}Fill "#ChipOnFill#"][!UpdateMeterGroup Row{r}][!Redraw]',
                f'MouseLeaveAction=[!SetVariable R{r}Fill "0,0,0,1"][!UpdateMeterGroup Row{r}][!Redraw]', *act, f'Group=Row{r}', comment=f'---------- list row {r}')
        ini.sec(f'Row{r}Place', 'Meter=Shape', f'X={S(26)}', f'Y={S(y + 5)}', f'Shape=Rectangle 0,0,{S(92)},{S(52)},{S(3)} | Fill LinearGradient G | StrokeWidth 0',
                'G=20 | #PanelColor# ; 0.0 | #BoxColor# ; 1.0', 'DynamicVariables=1', f'Group=Row{r}')
        ini.sec(f'Row{r}Image', 'Meter=Image', f'ImageName=[#R{r}I]', f'X={S(26)}', f'Y={S(y + 5)}', f'W={S(92)}', f'H={S(52)}', 'PreserveAspectRatio=2',
                'DynamicVariables=1', f'Group=Row{r}', *act)
        ini.sec(f'Row{r}Title', 'Meter=String', 'MeterStyle=sText', f'Text=[#R{r}T]', f'X={S(130)}', f'Y={S(y + 6)}', f'W={S(415)}', f'H={S(38)}', 'ClipString=2',
                f'FontSize={ui.pt(14)}', f'FontColor=[#R{r}Col]', f'Group=Row{r}', *act)
        ini.sec(f'Row{r}Meta', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#R{r}M]', f'X={S(130)}', f'Y={S(y + 44)}', f'FontSize={ui.pt(10)}', f'Group=Row{r}')
        v.append(f'R{r}Fill=0,0,0,1')
    ini.sec('Scroll', 'Meter=Shape', f'X={S(565)}', f'Y={S(296)}',
            f'Shape=Rectangle 0,0,{S(4)},{S(196)},{S(2)} | Fill Color #RuleColor# | StrokeWidth 0',
            f'Shape2=Rectangle 0,([#ThumbY]*#Scale#),{S(4)},([#ThumbH]*#Scale#),{S(2)} | Fill Color #ControlColor# | StrokeWidth 0', 'DynamicVariables=1')
    add_vars(ini, v)
    ini.write('Skins/News/News.ini')
    write_text('Skins/News/Feeds.inc', '''[Variables]
; X2UI News sources (up to 4). Reuters and AP have no dependable public RSS, so they use Bing News searches of their sites.
NewsSource=1
Source1Name=REUTERS
Source1Url=https://www.bing.com/news/search?q=site%3Areuters.com&format=rss
Source2Name=AP
Source2Url=https://www.bing.com/news/search?q=site%3Aapnews.com&format=rss
Source3Name=NPR
Source3Url=https://feeds.npr.org/1001/rss.xml
Source4Name=GUARDIAN
Source4Url=https://www.theguardian.com/world/rss
''')
    os.makedirs(f'{OUT}/Skins/News/Cache', exist_ok=True)
    Ini('Written by Scripts\\NewsFeed.ps1.').sec('Variables', 'Count=0', 'Updated=--', 'Stamp=0').write('Skins/News/Cache/News.inc')
    write_text('Skins/News/Scripts/NewsFeed.ps1', NEWS_PS1)
    write_text('@Resources/Scripts/NewsView.lua', NEWS_LUA)


NEWS_PS1 = r'''# NewsFeed.ps1 (X2UI 4): reads one RSS feed, saves up to -Max stories and their pictures for the News skin.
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
'''

NEWS_LUA = r'''-- NewsView.lua (X2UI 4): lead story + three list rows over the cached feed; read stories are dimmed.
local top, count, READ, read = 0, 0, nil, {}

local function v(k) return SKIN:GetVariable(k) or '' end
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end

local function age(e)
    e = tonumber(e) or 0
    if e <= 0 then return '' end
    local m = math.floor((os.time() - e) / 60)
    if m < 1 then return 'NOW' elseif m < 60 then return m .. ' MIN' elseif m < 1440 then return math.floor(m / 60) .. ' H' end
    return math.floor(m / 1440) .. ' D'
end

local function meta(i)
    local a = age(v('N' .. i .. 'E'))
    return v('N' .. i .. 'S') .. ((a ~= '') and ('  ' .. v('Dot') .. '  ' .. a) or '')
end

local function show()
    local i = top + 1
    set('LeadT', v('N' .. i .. 'T')); set('LeadM', meta(i)); set('LeadI', v('N' .. i .. 'I'))
    -- the stories on screen (the lead plus the three rows under it), e.g. 9–12 / 12 at the end of the list
    local last = math.min(count, i + 3)
    set('LeadCount', count > 0 and (((last > i) and (i .. '–' .. last) or tostring(i)) .. ' / ' .. count) or 'NO STORIES')
    set('LeadCol', read[v('N' .. i .. 'L')] and '#DimColor#' or '#TertiaryColor#')
    for r = 1, 3 do
        local j = i + r
        if j <= count then
            set('R' .. r .. 'T', v('N' .. j .. 'T')); set('R' .. r .. 'M', meta(j)); set('R' .. r .. 'I', v('N' .. j .. 'I'))
            set('R' .. r .. 'Col', read[v('N' .. j .. 'L')] and '#DimColor#' or '#HeaderColor#')
            SKIN:Bang('!ShowMeterGroup', 'Row' .. r)
        else
            SKIN:Bang('!HideMeterGroup', 'Row' .. r)
        end
    end
    local span = 196
    local h = (count > 4) and math.max(20, span * 4 / count) or span
    local pos = (count > 4) and (top / (count - 4)) * (span - h) or 0
    set('ThumbH', string.format('%.1f', h)); set('ThumbY', string.format('%.1f', pos))
    local src = tonumber(v('NewsSource')) or 1
    for n = 1, 4 do
        set('BtnSrc' .. n .. 'Fill', n == src and '#ChipOnFill#' or '#ChipOffFill#')
        set('SrcText' .. n, n == src and '#ChipOnText#' or '#ChipOffText#')
    end
    SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

-- fetching: only when the cache is older than 15 minutes (or empty), never more than one try a minute,
-- and the skin refreshes only after a fetch that worked (a refresh never starts the next fetch by itself)
local TRY, busy, busyAt = nil, false, 0
local function lastTry()
    local f = io.open(TRY, 'r'); if not f then return 0, '' end
    local t, src = (f:read('*l') or ''):match('^(%d+)|?(.*)$'); f:close()
    return tonumber(t) or 0, src or ''
end
local function fetch(force)
    -- a fetch that never reported back (PowerShell killed, PC asleep) stops counting as busy after 3 minutes
    if busy and os.time() - busyAt < 180 then return end
    local t, src = lastTry()
    local cur = v('NewsSource')
    if not force and src == cur and os.time() - t < 60 then return end
    local f = io.open(TRY, 'w'); if f then f:write(os.time() .. '|' .. cur); f:close() end
    busy, busyAt = true, os.time()
    SKIN:Bang('!CommandMeasure', 'MeasureFetch', 'Run')
end
local function due() return count == 0 or os.time() - (tonumber(v('Stamp')) or 0) > 900 end

function Initialize()
    count = tonumber(v('Count')) or 0
    READ = SKIN:ReplaceVariables('#CURRENTPATH#Cache\\Read.txt')
    TRY = SKIN:ReplaceVariables('#CURRENTPATH#Cache\\LastTry.txt')
    local f, lines = io.open(READ, 'r'), {}
    if f then for l in f:lines() do if l ~= '' then read[l] = true; lines[#lines + 1] = l end end f:close() end
    -- keep the list of read stories short: the newest 300 once it passes 400 (feeds only hold the last day or so)
    if #lines > 400 then
        local w = io.open(READ, 'w')
        if w then w:write(table.concat(lines, '\n', #lines - 299, #lines) .. '\n'); w:close() end
    end
    show()
end

function Update() show(); return 0 end

function MaybeFetch() if due() then fetch(false) end end
function Refresh() fetch(true) end

function Fetched()
    busy = false
    local out = SKIN:GetMeasure('MeasureFetch'):GetStringValue() or ''
    if out:match('^OK') then SKIN:Bang('!Refresh')
    else set('Updated', 'FETCH FAILED'); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw') end
end

function Scroll(d)
    top = math.max(0, math.min(math.max(0, count - 4), top + d))
    show()
end

function Open(r)
    local link = v('N' .. (top + 1 + r) .. 'L')
    if link == '' then return end
    if not read[link] then
        read[link] = true
        local f = io.open(READ, 'a'); if f then f:write(link .. '\n'); f:close() end
    end
    SKIN:Bang('"' .. link .. '"')
    show()
end
'''


# ================================================================================ MUSIC
SHUF = '<path d="M2 18h1.4c1.3 0 2.5-.6 3.3-1.7l6.1-8.6c.7-1.1 2-1.7 3.3-1.7H22"></path><path d="M18 2l4 4-4 4"></path><path d="M2 6h1.9c1.5 0 2.9.9 3.6 2.2"></path><path d="M22 18h-5.9c-1.3 0-2.6-.7-3.3-1.8l-.5-.8"></path><path d="M18 14l4 4-4 4"></path>'
PREV = '<path d="M19 20L9 12l10-8v16z"></path><path d="M5 19V5"></path>'
NEXT = '<path d="M5 4l10 8-10 8V4z"></path><path d="M19 5v14"></path>'
REPEAT = '<path d="M17 2l4 4-4 4"></path><path d="M3 11v-1a4 4 0 0 1 4-4h14"></path><path d="M7 22l-4-4 4-4"></path><path d="M21 13v1a4 4 0 0 1-4 4H3"></path>'
VOL = '<path d="M11 5L6 9H2v6h4l5 4V5z"></path><path d="M15.5 8.5a5 5 0 0 1 0 7"></path>'
NOTE = '<path d="M9 18V5l12-2v13"></path><circle cx="6" cy="18" r="3"></circle><circle cx="18" cy="16" r="3"></circle>'
PLAY = '<path d="M7 4l13 8-13 8V4z"></path>'
PAUSE = '<path d="M8 5v14M16 5v14"></path>'
BANDS = 48


def music():
    ini = Ini('X2UI Music\nNow playing from any app that shows Windows media controls (Spotify, browsers, foobar2000, Windows Media Player ...).\n'
              'Scripts\\MediaBridge.ps1 runs while this skin is open and talks to Windows; volume is the system volume; the spectrum\n'
              'is your audio output (AudioLevel plugin).')
    skin_head(ini, 'Music', W, H, update='#MusicUpdate#',
              extra_vars=[*icon_vars(['Shuf', 'Prev', 'Play', 'Next', 'Rep', 'Vol']), 'Track=Nothing playing', 'Artist=', 'Album=', 'Art=', 'PosText=0:00',
                          'DurText=0:00', 'PosF=0', 'Playing=0', 'ShufText=SHUFFLE: OFF', 'RepText=REPEAT: OFF', 'ShufFill=#ChipOffFill#', 'RepFill=#ChipOffFill#',
                          'ShufCol=#ChipOffText#', 'RepCol=#ChipOffText#', 'PlayHidden=0', 'PauseHidden=1', 'App='])
    frame(ini)
    ini.sec('MeasureBridge', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File "#@#Scripts\\MediaBridge.ps1" -Folder "#CURRENTPATH#Data"',
            'State=Hide', 'Timeout=-1', comment='Windows media session bridge: writes Data\\Now.txt, reads Data\\Cmd.txt')
    ini.sec('MeasureMusic', 'Measure=Script', 'ScriptFile=#@#Scripts\\MusicView.lua', 'UpdateDivider=#MusicDiv#')
    ini.sec('MeasureVolume', 'Measure=Plugin', 'Plugin=Win7AudioPlugin', 'UpdateDivider=#MusicDiv#')
    ini.sec('MeasureAudio', 'Measure=Plugin', 'Plugin=AudioLevel', 'Port=Output', 'FFTSize=1024', 'FFTOverlap=512', 'FFTAttack=15', 'FFTDecay=250',
            f'Bands={BANDS}', 'FreqMin=40', 'FreqMax=16000', 'Sensitivity=40', 'Disabled=#MusicSpecOff#')
    for b in range(BANDS):
        ini.sec(f'MeasureBand{b}', 'Measure=Plugin', 'Plugin=AudioLevel', 'Parent=MeasureAudio', 'Type=Band', f'BandIdx={b}', 'Disabled=#MusicSpecOff#')
    head(ini, 'MUSIC', 'NOW PLAYING', resize=True)
    # art
    ini.sec('ArtPlace', 'Meter=Shape', f'X={S(20)}', f'Y={S(48)}', f'Shape=Rectangle 0,0,{S(198)},{S(198)},{S(3)} | Fill LinearGradient G | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'G=30 | #TitleColor#,40 ; 0.0 | #PanelColor# ; 0.5 | #GraphDown#,40 ; 1.0', 'DynamicVariables=1')
    icon(ini, 'ArtNote', NOTE, 84, 112, 70, '#LabelColor#', sw=1.4)
    ini.sec('ArtImage', 'Meter=Image', 'ImageName=#Art#', f'X={S(20)}', f'Y={S(48)}', f'W={S(198)}', f'H={S(198)}', 'PreserveAspectRatio=2', 'DynamicVariables=1')
    ini.sec('LabTrack', 'Meter=String', 'MeterStyle=sLabel', 'Text=TRACK', f'X={S(236)}', f'Y={S(47)}', f'FontSize={ui.pt(11)}')
    ui.rule(ini, 'RuleTrack', 236, 64.5, 335)
    ini.sec('Track', 'Meter=String', 'MeterStyle=sValue', 'Text=#Track#', f'X={S(236)}', f'Y={S(73)}', f'W={S(335)}', f'H={S(56)}', 'ClipString=2',
            f'FontSize={ui.pt(21)}')
    ini.sec('Artist', 'Meter=String', 'MeterStyle=sText', 'Text=#Artist#', f'X={S(236)}', f'Y={S(136)}', f'W={S(335)}', f'H={S(20)}', 'ClipString=1',
            f'FontSize={ui.pt(14)}', 'FontColor=#TertiaryColor#')
    ini.sec('Album', 'Meter=String', 'MeterStyle=sText', 'Text=#Album#', f'X={S(236)}', f'Y={S(158)}', f'W={S(335)}', f'H={S(20)}', 'ClipString=1',
            f'FontSize={ui.pt(14)}')
    v = []
    _, a = ui.button(ini, 'BtnShuf', 236, 216, 'SHUFFLE: OFF', '[!CommandMeasure MeasureMusic "Cmd(\'shuffle\')"]', text_var='#ShufText#'); v.append(a)
    fix_key(ini, 'BtnShufText', 'FontColor', '#ShufCol#')
    _, a = ui.button(ini, 'BtnRep', 236 + ui.chip_w('SHUFFLE: OFF') + 8, 216, 'REPEAT: ALL', '[!CommandMeasure MeasureMusic "Cmd(\'repeat\')"]', w=ui.chip_w('REPEAT: ALL') + 10,
                     text_var='#RepText#'); v.append(a)
    fix_key(ini, 'BtnRepText', 'FontColor', '#RepCol#')
    # progress (click to seek)
    ini.sec('Progress', 'Meter=Shape', f'X={S(20)}', f'Y={S(258)}', *_fill(551, 10, '#PosF#'), 'DynamicVariables=1',
            'LeftMouseUpAction=[!CommandMeasure MeasureMusic "Seek($MouseX:%$)"]')
    ini.sec('PosText', 'Meter=String', 'MeterStyle=sText', 'Text=#PosText#', f'X={S(20)}', f'Y={S(273)}', f'FontSize={ui.pt(11)}')
    ini.sec('DurText', 'Meter=String', 'MeterStyle=sLabel', 'Text=#DurText#', f'X={S(571)}', f'Y={S(273)}', 'StringAlign=Right', f'FontSize={ui.pt(11)}')
    # transport
    ini.sec('PlayBox', 'Meter=Shape', f'X={S(109)}', f'Y={S(301)}', f'Shape=Rectangle 0,0,{S(48)},{S(48)},{S(3)} | Fill Color #ChipOnFill# | StrokeWidth 0',
            'DynamicVariables=1', 'LeftMouseUpAction=[!CommandMeasure MeasureMusic "Cmd(\'play\')"]')
    for name, svg, cx, cmd in (('Shuf', SHUF, 39, 'shuffle'), ('Prev', PREV, 83, 'prev'), ('Next', NEXT, 183, 'next'), ('Rep', REPEAT, 227, 'repeat')):
        ui.header_icon(ini, f'Icon{name}', svg, cx, 325, f'C{name}', f'[!CommandMeasure MeasureMusic "Cmd(\'{cmd}\')"]', name, size=18, box=40)
    ui.header_icon(ini, 'IconPlay', PLAY, 133, 325, 'CPlay', '[!CommandMeasure MeasureMusic "Cmd(\'play\')"]', 'Play', size=18, box=48,
                   extra=['Hidden=#PlayHidden#'])
    ui.header_icon(ini, 'IconPause', PAUSE, 133, 325, 'CPlay', '[!CommandMeasure MeasureMusic "Cmd(\'play\')"]', 'Pause', size=18, box=48, sw=2.4,
                   extra=['Hidden=#PauseHidden#'])
    ui.header_icon(ini, 'IconVol', VOL, 970 - 601, 325, 'CVol', '[!CommandMeasure MeasureVolume "ToggleMute"]', 'Mute', size=16, box=30)
    ini.sec('VolBar', 'Meter=Shape', f'X={S(387)}', f'Y={S(320)}', *_fill(146, 9, '([MeasureVolume:]/100)'), 'DynamicVariables=1',
            'MouseScrollUpAction=[!CommandMeasure MeasureVolume "ChangeVolume 2"][!UpdateMeasure MeasureVolume][!UpdateMeasure MeasureVolNum][!UpdateMeter VolBar][!UpdateMeter VolText][!Redraw]',
            'MouseScrollDownAction=[!CommandMeasure MeasureVolume "ChangeVolume -2"][!UpdateMeasure MeasureVolume][!UpdateMeasure MeasureVolNum][!UpdateMeter VolBar][!UpdateMeter VolText][!Redraw]',
            'LeftMouseUpAction=[!CommandMeasure MeasureVolume "SetVolume $MouseX:%$"][!UpdateMeasure MeasureVolume][!UpdateMeasure MeasureVolNum][!UpdateMeter *][!Redraw]', 'ToolTipText=Click or scroll')
    # the volume as a number beside the bar; the output device's name (Win7AudioPlugin's text) as a quiet label above the
    # bar, clipped to the space it has, so a long name never runs into the bar
    ini.sec('MeasureVolNum', 'Measure=Calc', 'Formula=MeasureVolume', 'UpdateDivider=#MusicDiv#')
    ini.sec('VolText', 'Meter=String', 'MeterStyle=sText', 'MeasureName=MeasureVolNum', 'NumOfDecimals=0', 'Text=%1%', f'X={S(571)}', f'Y={S(325)}', 'StringAlign=RightCenter',
            f'FontSize={ui.pt(12)}', 'FontColor=#ValueColor#')
    ini.sec('VolDevice', 'Meter=String', 'MeterStyle=sLabel', 'MeasureName=MeasureVolume', f'X={S(387)}', f'Y={S(306)}', 'StringAlign=LeftCenter',
            f'W={S(184)}', f'H={S(16)}', 'ClipString=1', f'FontSize={ui.pt(9)}')
    # spectrum
    ini.sec('LabSpec', 'Meter=String', 'MeterStyle=sLabel', 'Text=SPECTRUM', f'X={S(20)}', f'Y={S(361)}', f'FontSize={ui.pt(11)}')
    ui.rule(ini, 'RuleSpec', 20, 378.5, 551)
    colw = 551 / BANDS
    bw = colw - 2
    top, bot = 388, 492
    hh = bot - top
    seg, gap = 4.5, 2.5
    period = seg + gap
    split = round(hh * 0.62 / period) * period
    for b in range(BANDS):
        x = 20 + b * colw + 1 + bw / 2
        lit = f'(Clamp([MeasureBand{b}:],0,1)*{hh})'   # [Measure:] = the raw number (plain [Measure] is its rounded text)
        dash = f'StrokeWidth {S(bw)} | StrokeDashes {seg / bw:.4f},{gap / bw:.4f} | StrokeDashCap Flat | StrokeStartCap Flat | StrokeEndCap Flat'
        ini.sec(f'Band{b}', 'Meter=Shape', f'X={S(x)}', f'Y={S(top)}',
                f'Shape=Line 0,{S(hh)},0,{S(hh - 3 * period + gap)} | Stroke Color #BarOff# | {dash}',
                f'Shape2=Line 0,{S(hh)},0,(({hh}-Min({lit},{split}))*#Scale#) | Stroke Color #BarZone2# | {dash}',
                f'Shape3=Line 0,{S(hh - split)},0,(({hh}-Max({lit},{split}))*#Scale#) | Stroke Color #BarZone3# | {dash}',
                'DynamicVariables=1', 'Hidden=#MusicSpecOff#', comment='spectrum bands: grey base, teal, amber above 62 %' if b == 0 else None)
    tog = ('[!WriteKeyValue Variables MusicSpectrum (1-#MusicSpectrum#) "#@#Variables.inc"][!WriteKeyValue Variables MusicSpecOff #MusicSpectrum# "#@#Variables.inc"]'
           '[!WriteKeyValue Variables MusicUpdate (#MusicSpectrum#=1?1000:50) "#@#Variables.inc"][!WriteKeyValue Variables MusicDiv (#MusicSpectrum#=1?1:20) "#@#Variables.inc"][!Refresh]')
    _, a = ui.button(ini, 'BtnSpec', 571 - ui.chip_w('LIVE: OFF'), 352, 'LIVE: OFF', tog, h=22, text_var='#SpecText#', lit=False); v.append(a)
    v += ['SpecText=LIVE: OFF']
    ini.sec('MeasureSpecText', 'Measure=Calc', 'Formula=#MusicSpectrum#', 'UpdateDivider=-1', 'IfCondition=MeasureSpecText=1',
            'IfTrueAction=[!SetVariable SpecText "LIVE: ON"][!SetVariable BtnSpecFill "#ChipOnFill#"][!SetOption BtnSpecText FontColor "#ChipOnText#"]')
    ini.sec('SpecNote', 'Meter=String', 'MeterStyle=sLabel', 'Text=SPECTRUM OFF  ·  LIVE REDRAWS 20 TIMES A SECOND', f'X={S(295.5)}', f'Y={S(440)}',
            'StringAlign=CenterCenter', f'FontSize={ui.pt(10)}', 'FontColor=#DimColor#', 'Hidden=#MusicSpectrum#')
    add_vars(ini, v)
    ini.write('Skins/Music/Music.ini')
    os.makedirs(f'{OUT}/Skins/Music/Data', exist_ok=True)
    write_text('Skins/Music/Data/Now.txt', 'Track=Nothing playing\n')
    write_text('@Resources/Scripts/MediaBridge.ps1', MEDIA_PS1)
    write_text('@Resources/Scripts/MusicView.lua', MUSIC_LUA)


def _fill(w, h, frac):
    from panels import fill_bar_shapes
    return fill_bar_shapes(str(w), h, frac)


MEDIA_PS1 = r'''# MediaBridge.ps1 (X2UI 4): Windows media session (SMTC) <-> the Music skin.
# Writes Data\Now.txt every half second; runs commands from Data\Cmd.txt (play, next, prev, shuffle, repeat, seek <0-1>).
# Exits when the skin stops touching Data\Alive.txt (closed / Rainmeter quit). One copy at a time (named mutex).
# Album art: the cover Windows already has for the track (SMTC thumbnail; nothing is fetched from the internet) is saved as
# Data\art_<n>.jpg (a new name per track so Rainmeter shows the new picture). A replaced cover is deleted 3 s later, once the skin
# has read the new Now.txt (it reads it about once a second, but redraws up to every 50 ms with LIVE spectrum on, and a
# picture deleted under it logs 'Unable to open' on every redraw). All of them are deleted when the bridge exits and again
# when it next starts, each time after Now.txt has stopped naming them.
param([Parameter(Mandatory = $true)][string]$Folder)
$ErrorActionPreference = 'SilentlyContinue'
$created = $false
$mutex = New-Object System.Threading.Mutex($true, 'X2UI_MediaBridge', [ref]$created)
if (-not $created) { exit 0 }
New-Item -ItemType Directory -Force -Path $Folder | Out-Null
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, [Type]$type) { $t = $asTaskGeneric.MakeGenericMethod($type).Invoke($null, @($op)); $t.Wait(-1) | Out-Null; $t.Result }
[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.Streams.IRandomAccessStreamWithContentType, Windows.Storage.Streams, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.Streams.IInputStream, Windows.Storage.Streams, ContentType = WindowsRuntime] | Out-Null
$mgr = Await ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
$now = Join-Path $Folder 'Now.txt'; $cmd = Join-Path $Folder 'Cmd.txt'; $alive = Join-Path $Folder 'Alive.txt'; $art = ''; $artN = 0
function ClearArt { Get-ChildItem -LiteralPath $Folder -Filter 'art*.jpg' | Remove-Item -Force }
# covers that have been replaced, deleted once Now.txt has stopped naming them for 3 s
$retire = New-Object System.Collections.Generic.List[object]
function RetireArt { $cut = (Get-Date).AddSeconds(-3); foreach ($r in @($retire)) { if ($r.T -lt $cut) { Remove-Item -LiteralPath $r.F -Force; [void]$retire.Remove($r) } } }
# a cover left by an earlier bridge may still be named in Now.txt: stop naming it, give the skin time to read that, then clear
if (Get-ChildItem -LiteralPath $Folder -Filter 'art*.jpg') {
    [System.IO.File]::WriteAllLines($now, [string[]]@('Track=Nothing playing', ('Stamp=' + [DateTimeOffset]::UtcNow.ToUnixTimeSeconds())), (New-Object System.Text.UTF8Encoding($false)))
    Start-Sleep -Milliseconds 2500
}
ClearArt
$lastKey = ''; $artTries = 0
$log = Join-Path $Folder 'MediaBridge.log'
if ((Test-Path -LiteralPath $log) -and (Get-Item -LiteralPath $log).Length -gt 256KB) { Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue }
# the cover image: a stream from Windows, copied to Data\art_<n>.jpg. PowerShell 5 cannot call methods on WinRT stream
# objects directly, so the .NET helpers are called through reflection (as Await does); DataReader in chunks as a fallback.
$asStreamForRead = [System.IO.WindowsRuntimeStreamExtensions].GetMethod('AsStreamForRead', [Type[]]@([Windows.Storage.Streams.IInputStream]))
$lastErr = ''
function LogOnce([string]$m) { if ($m -ne $script:lastErr) { $script:lastErr = $m; Add-Content -LiteralPath $log -Value ((Get-Date -Format s) + ' cover: ' + $m) } }
function SaveArt($thumb) {
    $script:artN++; $file = Join-Path $Folder ('art_' + $script:artN + '.jpg')
    try { $st = Await ($thumb.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType]) } catch { LogOnce ('open: ' + $_.Exception.Message); return '' }
    if (-not $st) { return '' }
    $ok = $false
    try {
        $ns = $asStreamForRead.Invoke($null, @($st))
        $fs = [System.IO.File]::Create($file); $ns.CopyTo($fs); $fs.Close(); $ns.Close(); $ok = $true
    } catch { LogOnce ('stream copy: ' + $_.Exception.InnerException.Message + $_.Exception.Message) }
    if (-not $ok) {
        try {
            $dr = [Windows.Storage.Streams.DataReader]::new($st)
            $ms = New-Object System.IO.MemoryStream
            while ($true) {
                $n = [uint32](Await ($dr.LoadAsync([uint32]65536)) ([uint32]))
                if ($n -eq 0) { break }
                $buf = New-Object byte[] $n; $dr.ReadBytes($buf); $ms.Write($buf, 0, $n)
            }
            [System.IO.File]::WriteAllBytes($file, $ms.ToArray()); $ok = $ms.Length -gt 0
        } catch { LogOnce ('reader: ' + $_.Exception.Message) }
    }
    if ($ok -and (Test-Path -LiteralPath $file) -and (Get-Item -LiteralPath $file).Length -gt 0) { return $file }
    Remove-Item -LiteralPath $file -Force
    return ''
}
function Fmt([TimeSpan]$t) { if ($t.TotalHours -ge 1) { '{0}:{1:00}:{2:00}' -f [int][math]::Floor($t.TotalHours), $t.Minutes, $t.Seconds } else { '{0}:{1:00}' -f [int][math]::Floor($t.TotalMinutes), $t.Seconds } }
function Clean([string]$s) { if ($null -eq $s) { '' } else { ($s -replace '[\r\n]+', ' ' -replace '#', '').Trim() } }
$selfTime = (Get-Item -LiteralPath $PSCommandPath).LastWriteTime
while ($true) {
    if ((Test-Path $alive) -and ((Get-Date) - (Get-Item $alive).LastWriteTime).TotalSeconds -gt 20) { break }
    # updated script: exit so the skin starts the new one
    if ((Get-Item -LiteralPath $PSCommandPath).LastWriteTime -ne $selfTime) { break }
    $s = $mgr.GetCurrentSession()
    if (Test-Path $cmd) {
        $lines = Get-Content $cmd; Remove-Item $cmd -Force
        if ($s) {
            foreach ($c in $lines) {
                $c = $c.Trim()
                if ($c -eq 'play') { [void]$s.TryTogglePlayPauseAsync() }
                elseif ($c -eq 'next') { [void]$s.TrySkipNextAsync() }
                elseif ($c -eq 'prev') { [void]$s.TrySkipPreviousAsync() }
                elseif ($c -eq 'shuffle') { $pi = $s.GetPlaybackInfo(); [void]$s.TryChangeShuffleActiveAsync(-not [bool]$pi.IsShuffleActive) }
                elseif ($c -eq 'repeat') { $pi = $s.GetPlaybackInfo(); $m = [int]$pi.AutoRepeatMode; [void]$s.TryChangeAutoRepeatModeAsync([Windows.Media.MediaPlaybackAutoRepeatMode](($m + 1) % 3)) }
                elseif ($c -match '^seek ([\d.]+)') {
                    $tl = $s.GetTimelineProperties(); $pos = [TimeSpan]::FromTicks([int64]($tl.EndTime.Ticks * [double]$Matches[1]))
                    [void]$s.TryChangePlaybackPositionAsync($pos.Ticks)
                }
            }
        }
    }
    $o = New-Object System.Collections.Generic.List[string]
    if ($s) {
        $p = Await ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
        $tl = $s.GetTimelineProperties(); $pi = $s.GetPlaybackInfo()
        $key = "$($p.Title)|$($p.Artist)"
        if ($key -ne $lastKey) {
            $lastKey = $key
            if ($art) { $retire.Add([pscustomobject]@{ F = $art; T = (Get-Date) }) }
            $art = ''; $artTries = 0
        }
        # players such as Spotify hand Windows the cover a moment after the title, so keep trying (every half second,
        # up to 10 s) until it arrives
        if (-not $art -and $artTries -lt 20) {
            $artTries++
            if ($artTries -gt 1) { $p = Await ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties]) }
            if ($p.Thumbnail) { $art = SaveArt $p.Thumbnail }
        }
        $pos = $tl.Position
        if ($pi.PlaybackStatus -eq 'Playing' -and $tl.LastUpdatedTime) { $pos = $pos + ((Get-Date).ToUniversalTime() - $tl.LastUpdatedTime.UtcDateTime) }
        if ($tl.EndTime.Ticks -gt 0 -and $pos -gt $tl.EndTime) { $pos = $tl.EndTime }
        $f = 0; if ($tl.EndTime.Ticks -gt 0) { $f = $pos.Ticks / $tl.EndTime.Ticks }
        $album = Clean $p.AlbumTitle
        $o.Add('Track=' + (Clean $p.Title)); $o.Add('Artist=' + (Clean $p.Artist)); $o.Add('Album=' + $album)
        $o.Add('Pos=' + (Fmt $pos)); $o.Add('Dur=' + (Fmt $tl.EndTime)); $o.Add('PosF=' + ([string]([math]::Round($f, 4))).Replace(',', '.'))
        $o.Add('Playing=' + [int]($pi.PlaybackStatus -eq 'Playing')); $o.Add('Shuffle=' + [int][bool]$pi.IsShuffleActive); $o.Add('Repeat=' + [int]$pi.AutoRepeatMode)
        $o.Add('Art=' + $(if ($art -and (Test-Path -LiteralPath $art)) { $art } else { '' })); $o.Add('App=' + $s.SourceAppUserModelId)
    } else { $o.Add('Track=Nothing playing') }
    $o.Add('Stamp=' + [DateTimeOffset]::UtcNow.ToUnixTimeSeconds())
    [System.IO.File]::WriteAllLines($now, $o, (New-Object System.Text.UTF8Encoding($false)))
    RetireArt
    Start-Sleep -Milliseconds 500
}
# stop naming the cover first, then delete it once the skin has had time to read that
[System.IO.File]::WriteAllLines($now, [string[]]@('Track=Nothing playing', 'Stamp=0'), (New-Object System.Text.UTF8Encoding($false)))
Start-Sleep -Milliseconds 2500
ClearArt
$mutex.ReleaseMutex()
'''

MUSIC_LUA = r'''-- MusicView.lua (X2UI 4): reads Data\Now.txt from MediaBridge.ps1, sends commands through Data\Cmd.txt.
local DIR, beat, lastRun = nil, 0, 0
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end

function Initialize()
    DIR = SKIN:ReplaceVariables('#CURRENTPATH#Data\\')
    local f = io.open(DIR .. 'Alive.txt', 'w'); if f then f:write(os.time()); f:close() end
    SKIN:Bang('!CommandMeasure', 'MeasureBridge', 'Run')
end

function Update()
    beat = beat + 1
    if beat % 5 == 0 then local f = io.open(DIR .. 'Alive.txt', 'w'); if f then f:write(os.time()); f:close() end end
    local f = io.open(DIR .. 'Now.txt', 'r')
    if not f then return 0 end
    local t = {}
    for l in f:lines() do local k, v = l:match('^(%w+)=(.*)$'); if k then t[k] = v end end
    f:close()
    -- the bridge stamps Now.txt every half second; if it has gone quiet (it restarts itself after an update), start it again
    local stamp = tonumber(t.Stamp or '')
    if stamp and os.time() - stamp > 6 and os.time() - (lastRun or 0) > 15 then
        lastRun = os.time(); SKIN:Bang('!CommandMeasure', 'MeasureBridge', 'Run')
    end
    set('Track', t.Track or 'Nothing playing'); set('Artist', t.Artist or ''); set('Album', t.Album or '')
    -- only a cover that is really there: a missing picture would log 'Unable to open' on every redraw
    local art = t.Art or ''
    if art ~= '' then local a = io.open(DIR .. (art:match('[^\\/]+$') or ''), 'rb'); if a then a:close() else art = '' end end
    set('PosText', t.Pos or '0:00'); set('DurText', t.Dur or '0:00'); set('PosF', t.PosF or '0'); set('Art', art)
    local playing = t.Playing == '1'
    set('PlayHidden', playing and '1' or '0'); set('PauseHidden', playing and '0' or '1')
    local sh = t.Shuffle == '1'
    set('ShufText', sh and 'SHUFFLE: ON' or 'SHUFFLE: OFF'); set('BtnShufFill', sh and '#ChipOnFill#' or '#ChipOffFill#'); set('ShufCol', sh and '#ChipOnText#' or '#ChipOffText#')
    local r = tonumber(t.Repeat or '0') or 0
    set('RepText', r == 0 and 'REPEAT: OFF' or (r == 1 and 'REPEAT: ONE' or 'REPEAT: ALL'))
    set('BtnRepFill', r > 0 and '#ChipOnFill#' or '#ChipOffFill#'); set('RepCol', r > 0 and '#ChipOnText#' or '#ChipOffText#')
    SKIN:Bang('!UpdateMeter', '*')
    return 0
end

function Cmd(c)
    local f = io.open(DIR .. 'Cmd.txt', 'a'); if f then f:write(c .. '\n'); f:close() end
end

function Seek(pct) Cmd('seek ' .. string.format('%.4f', (tonumber(pct) or 0) / 100)) end
'''


# ================================================================================ WEATHER
WX = {
    'sun': '<circle cx="12" cy="12" r="4"></circle><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"></path>',
    'moon': '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9z"></path>',
    'partly': '<path d="M12 2v2M4.93 4.93l1.41 1.41M20 12h2M19.07 4.93l-1.41 1.41"></path><path d="M15.95 12.65a4 4 0 0 0-5.93-4.13"></path><path d="M13 22H7a5 5 0 1 1 4.9-6H13a3 3 0 0 1 0 6Z"></path>',
    'cloud': '<path d="M17.5 20H8.5a7.5 7.5 0 1 1 7.2-9.6h1.8a4.8 4.8 0 1 1 0 9.6Z"></path>',
    'rain': '<path d="M4 14.9A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.24"></path><path d="M16 14v6M8 14v6M12 16v6"></path>',
    'snow': '<path d="M4 14.9A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.24"></path><path d="M8 15h.01M8 19h.01M12 17h.01M12 21h.01M16 15h.01M16 19h.01"></path>',
    'storm': '<path d="M6 16.33A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.24 8.4"></path><path d="M13 12l-3 5h4l-3 5"></path>',
    'fog': '<path d="M4 14.9A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.24"></path><path d="M16 17H7M17 21H9"></path>',
}
LOCATE = '<circle cx="12" cy="12" r="7"></circle><path d="M12 2v4M12 18v4M2 12h4M18 12h4"></path><circle cx="12" cy="12" r="1.5"></circle>'
WIND = '<path d="M17.7 7.7A2.5 2.5 0 1 1 19.5 12H2"></path><path d="M9.6 4.6A2 2 0 1 1 11 8H2"></path><path d="M12.6 19.4A2 2 0 1 0 14 16H2"></path>'
PALETTE = '<circle cx="13.5" cy="6.5" r="1"></circle><circle cx="17.5" cy="10.5" r="1"></circle><circle cx="8.5" cy="7.5" r="1"></circle><circle cx="6.5" cy="12.5" r="1"></circle><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.93 0 1.65-.75 1.65-1.69 0-.44-.18-.84-.44-1.13-.29-.29-.44-.65-.44-1.13a1.64 1.64 0 0 1 1.67-1.67h2c3.05 0 5.56-2.5 5.56-5.55C21.97 6.01 17.46 2 12 2z"></path>'
DROP = '<path d="M12 2.7l5.7 5.7a8 8 0 1 1-11.3 0z"></path>'
MX, MY, MW, MH = 18, 42, 555, 452
# wind dial geometry (base pixels): canvas, backing disc, tick ring, segment ring (inner, outer), hub, pointer and marker radii
WIND_DIAL = {'box': 146, 'tick': 52, 'ring': (38.6, 50), 'hub': 9.9, 'halo': 11.8, 'wedge': (38.6, 67, 42), 'sections': 50,
             'lead': 30}   # lead: degrees the lit arc starts before the pointer (the reference has the pointer near its start)


def wx_icon_set(ini, prefix, x, y, size, group_extra=''):
    for k, svg in WX.items():
        icon(ini, f'{prefix}{k}', svg, x, y, size, '#BarZone3#', sw=1.6, extra=[f'Group={prefix} | {prefix}{k}', 'Hidden=1'])


RESIZESVG = '<path d="M21 3 3 21"></path><path d="M15 3h6v6"></path><path d="M9 21H3v-6"></path>'


def weather():
    ini = Ini('X2UI Weather\nRadar (RainViewer, imported unchanged from X2ui 3: Weather\\RainViewer) with a forecast card on top.\n'
              'Forecast: Open-Meteo, no API key. Location, units and radar options: the gear (Weather Settings).')
    # the panel follows WxW x WxH (Resize mode): the radar map takes the extra space, the forecast card stays on its right
    WE, HE = E('#WxW#'), E('#WxH#')
    MW, MH = WE - 36, HE - 56
    pan = [('Up', 'M0,9 L10,9 L5,1 Z', 0, -1, 1, 0), ('Left', 'M9,0 L9,10 L1,5 Z', -1, 0, 0, 1), ('Right', 'M1,0 L1,10 L9,5 Z', 1, 0, 2, 1),
           ('Down', 'M0,1 L10,1 L5,9 Z', 0, 1, 1, 2)]
    skin_head(ini, 'Weather', W, H,
              extra_vars=['@Include5=#@#WeatherVariables.inc', '@Include6=#CURRENTPATH#RainViewer\\RainViewerSettings.inc', 'WeatherCity=',
                          '@Include7=#CURRENTPATH#RainViewer\\IPLocation.inc', *icon_vars(['Gear', 'Resize', 'Min', 'Refresh', 'Locate', 'Palette', 'Wind']),
                          *[f'CPan{p[0]}=#ControlColor#' for p in pan], 'CZoomOut=#ControlColor#', 'CZoomIn=#ControlColor#',
                          'RadarMapTint=#ControlColor#', 'RadarRoadAlpha=70', 'White=255,255,255', 'CurrentMapColor=255,255,255',
                          'RVCanvasW=1536', 'RVCanvasH=1536', f'RVViewportW=({MW - 2}*#Scale#)', f'RVViewportH=({MH - 2}*#Scale#)',
                          f'BaseX=({MX + 1}*#Scale#)', f'BaseY=({MY + 1}*#Scale#)', 'RVFrameCount=5', 'RVFrameHold=1', 'RVMinZoom=3', 'RVMaxZoom=18', 'RVZoomStep=0.25',
                          'RVBuffer=A', 'RVRenderBuffer=B', 'RVRequestId=', 'RVCenterLat=0', 'RVCenterLon=0', 'RVRenderedZoom=7', 'RVViewZoom=7', 'RVCropX=0',
                          'RVCropY=0', 'RVCropW=553', 'RVCropH=450', *[f'RVTime{i}=--' for i in range(5)], 'RVStatusText=', 'RVPaletteName=Map Highlights',
                          'RVGreyscale=1', 'RVTint=#RadarMapTint#', 'RVRadarAlpha=209', 'RVZoomLabel=Z7.00', f'RVForecastPanelX=(({MW - 265})*#Scale#)',
                          'Deg=°', 'WxTemp=--', 'WxHi=--', 'WxLo=--', 'WxPop=--', 'WxCity=LOCAL', 'Card=1',
                          *[f'D{i}Name=' for i in range(6)], *[f'D{i}Hi=' for i in range(6)], *[f'D{i}Lo=' for i in range(6)],
                          'HoverDay=0', 'HCTitle=', 'HCCond=', 'HCTemp=', 'HCRain=', 'HCWind=', 'HCUV=', 'HCFeel=', 'HCRise=', 'HCSet=', 'HCDay=', *[f'HCL{j}=' for j in range(7)],
                          *[f'WSec{k}=0,0 | LineTo 0,0' for k in range(WIND_DIAL['sections'])], *[f'WSecA{k}=0' for k in range(WIND_DIAL['sections'])],
                          'WindRGB=130,209,222', 'WindDot=#AccentColor#', 'WWedge=0,0 | LineTo 0,0', 'WGx=0', 'WGy=0', 'WSx=0', 'WSy=0', 'WindTip='])
    vars_first(ini, ['; panel size (Resize mode writes WxW / WxH to Variables.inc; these are the defaults)', 'WxW=591', 'WxH=508',
                     '; wind dial shown (its map button writes it to WeatherVariables.inc)', 'WindVisible=1'])
    frame(ini, WE, HE)
    # ----- radar (from X2ui 3, unchanged apart from position and colours)
    ini.sec('RVController', 'Measure=Script', 'ScriptFile=#CURRENTPATH#RainViewer\\RainViewer.lua', 'DynamicVariables=1', 'UpdateDivider=-1',
            comment='---------- radar: RainViewer (unchanged from X2ui 3)')
    ini.sec('RVRenderer', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -ExecutionPolicy Bypass -File "#CURRENTPATH#RainViewer\\RenderRainViewer.ps1" -Latitude "#RVCenterLat#" -Longitude "#RVCenterLon#" '
            '-UserLatitude "#Lat#" -UserLongitude "#Long#" -Zoom "#RVRenderedZoom#" -Buffer "#RVRenderBuffer#" -RequestId "#RVRequestId#" -CanvasWidth "#RVCanvasW#" '
            '-CanvasHeight "#RVCanvasH#" -Frames "#RVFrameCount#" -PaletteIndex "#RVPaletteIndex#" -RadarOpacity "#RVRadarOpacity#" -CartoApiKey "#CartoApiKey#" '
            '-Root "#CURRENTPATH#RainViewer"', 'State=Hide', 'OutputType=UTF8', 'DynamicVariables=1', 'FinishAction=[!CommandMeasure RVController "RenderComplete()"]')
    ini.sec('RVRenderDebounce', 'Measure=Plugin', 'Plugin=ActionTimer', 'ActionList1=Wait 175 | CommitRender', 'Wait=175',
            'CommitRender=[!CommandMeasure RVController "CommitPendingRender()"]', 'UpdateDivider=-1', 'DynamicVariables=1')
    ini.sec('RVAutoRefresh', 'Measure=Calc', 'Formula=1', 'UpdateDivider=600', 'OnUpdateAction=[!CommandMeasure RVController "RefreshData()"]')
    ini.sec('RadarAnimation', 'Measure=Calc', 'Formula=(Floor(Counter / #RVFrameHold#) % #RVFrameCount#)', 'DynamicVariables=1')
    ini.sec('MeasureRadarIndex', 'Measure=Calc', 'Formula=RadarAnimation', 'DynamicVariables=1')
    ini.sec('MeasureRadarTimestampSwitcher', 'Measure=Calc', 'Formula=MeasureRadarIndex', 'DynamicVariables=1',
            *[x for i in range(5) for x in (f'IfCondition{"" if i == 0 else i + 1}=(MeasureRadarIndex={i})',
                                            f'IfTrueAction{"" if i == 0 else i + 1}=[!SetOption MeterRadarTimestamp Text "#RVTime{i}#"][!UpdateMeter MeterRadarTimestamp]')])
    ini.sec('SubZ', 'Measure=String', 'String=#RVZoomLabel#', 'Substitute="z":"","Z":""', 'DynamicVariables=1')
    # ----- forecast data (Open-Meteo, no key)
    unit = '[&MeasureUnits]'
    ini.sec('MeasureUnits', 'Measure=String', 'String=#Units#', 'RegExpSubstitute=1', 'Substitute="^\\s*e\\s*$":"fahrenheit","^\\s*[mhs]\\s*$":"celsius"', 'UpdateDivider=-1',
            comment='---------- forecast: Open-Meteo')
    ini.sec('MeasureForecast', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\WeatherFetch.ps1" -Lat "#Lat#" -Long "#Long#" -Units "[MeasureUnits]" -Out "#CURRENTPATH#Forecast.txt"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=60000', 'DynamicVariables=1', 'FinishAction=[!CommandMeasure MeasureWx "Parse()"]',
            comment='Open-Meteo forecast (no key) -> Weather\\Forecast.txt')
    ini.sec('MeasureForecastTimer', 'Measure=Calc', 'Formula=1', 'UpdateDivider=900', 'OnUpdateAction=[!CommandMeasure MeasureForecast "Run"]',
            comment='at load, then every 30 minutes')
    ini.sec('MeasureWx', 'Measure=Script', 'ScriptFile=#@#Scripts\\WeatherView.lua', 'UpdateDivider=-1')
    ini.sec('MeasureAutoIP', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#CURRENTPATH#RainViewer\\Set-WeatherLocation.ps1" '
            '-VariablesFile "#@#WeatherVariables.inc" -StateFile "#CURRENTPATH#RainViewer\\IPLocation.inc" -Action IP',
            'State=Hide', 'OutputType=UTF8', 'Timeout=30000', 'IfMatch=^OK', 'IfMatchAction=[!Refresh]',
            comment='no location yet (fresh install): use the IP address location; refreshes only when it worked, so no loop')
    ini.sec('MeasureNeedLocation', 'Measure=String', 'String=#Lat#|#Long#', 'UpdateDivider=-1',
            'IfMatch=^\\s*-?\\d+(\\.\\d+)?\\s*\\|\\s*-?\\d+(\\.\\d+)?\\s*$', 'IfNotMatchAction=[!CommandMeasure MeasureAutoIP "Run"]')

    head(ini, 'WEATHER', 'RADAR', [('Gear', GEARSVG, f'[!ToggleConfig "{ROOT}\\Weather\\Settings" "Weather Settings.ini"]', 'Weather settings')], w=WE, resize=True)
    ui.box(ini, 'MapBox', MX, MY, MW, MH, fill='#PanelColor#')
    for name, img in (('RVBaseMap', 'BaseMap.png'), ('DisplayRadar', 'Radar_[RadarAnimation].png'), ('RVRoadOverlay', 'RoadOverlay.png'),
                      ('RVLabels', 'Labels.png'), ('RVUserLocation', 'UserLocation.png')):
        extra = {'RVBaseMap': ['ImageTint=#CurrentMapColor#', 'ImageAlpha=100'],
                 'DisplayRadar': ['ImageAlpha=#RVRadarAlpha#', 'Greyscale=#RVGreyscale#', 'ImageTint=#RVTint#'],
                 'RVRoadOverlay': ['Greyscale=1', 'ImageTint=#RadarMapTint#', 'ImageAlpha=#RadarRoadAlpha#'],
                 'RVLabels': ['Greyscale=1', 'ImageTint=#White#'],
                 'RVUserLocation': ['Greyscale=1', 'ImageTint=#ThemePrimary2#', 'ImageAlpha=255']}[name]   # the marker is a white PNG: it takes the theme's second primary
        ini.sec(name, 'Group=RadarMap', 'Meter=Image', f'ImageName=#CURRENTPATH#RainViewer\\Generated\\#RVBuffer#\\{img}', 'ImageCrop=#RVCropX#,#RVCropY#,#RVCropW#,#RVCropH#',
                'X=#BaseX#', 'Y=#BaseY#', 'W=#RVViewportW#', 'H=#RVViewportH#', 'PreserveAspectRatio=0', 'AntiAlias=1', *extra, 'DynamicVariables=1')
    ini.sec('RVInteraction', 'Meter=Shape', 'Shape=Rectangle 0,0,#RVViewportW#,#RVViewportH# | Fill Color 0,0,0,1 | StrokeWidth 0', 'X=#BaseX#', 'Y=#BaseY#',
            'MouseScrollUpAction=[!CommandMeasure RVController "ZoomIn($MouseX$,$MouseY$)"]', 'MouseScrollDownAction=[!CommandMeasure RVController "ZoomOut($MouseX$,$MouseY$)"]',
            'DynamicVariables=1')
    # map controls
    bg = '#PanelColor#,220'

    def mbtn(name, x, y, w, var, act, tip, inner=()):
        ini.sec(name, 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(w - 1)},{S(27)},{S(3)} | Fill Color {bg} | StrokeWidth {S(1)} | Stroke Color #BoxColor#', *inner,
                'DynamicVariables=1', f'LeftMouseUpAction={act}', f'ToolTipText={tip}', 'Group=MapControls',
                f'MouseOverAction=[!SetVariable {var} "#ControlActive#"][!UpdateMeterGroup MapControls][!Redraw]',
                f'MouseLeaveAction=[!SetVariable {var} "#ControlColor#"][!UpdateMeterGroup MapControls][!Redraw]')
    for nm, d, dx, dy, gx, gy in pan:
        pts = d.replace('M', '').replace(' Z', '').split(' L')
        p = ' | '.join([f'{S(float(pts[0].split(",")[0]) + 9)},{S(float(pts[0].split(",")[1]) + 9)}'] +
                       [f'LineTo {S(float(q.split(",")[0]) + 9)},{S(float(q.split(",")[1]) + 9)}' for q in pts[1:]] + ['ClosePath 1'])
        mbtn(f'RVPan{nm}', MX + 12 + gx * 31, MY + 12 + gy * 31, 28, f'CPan{nm}', f'[!CommandMeasure RVController "Pan({dx},{dy})"]', f'Pan {nm.lower()}',
             [f'Shape2=Path T | Fill Color #CPan{nm}# | StrokeWidth 0', f'T={p}'])
    by = MY + MH - 12 - 28
    x = MX + 12
    for nm, svg, act, tip in (('Refresh', REFRESH, '[!CommandMeasure RVController "RefreshData()"]', 'Refresh radar'),
                              ('Locate', LOCATE, '[!CommandMeasure RVController "ResetView()"]', 'Centre on your location')):
        sh, pa = icon_shapes(svg, 7, 6, 16, f'#C{nm}#', sw=1.6, name=f'I{nm}')
        mbtn(f'RV{nm}', x, by, 30, f'C{nm}', act, tip, [f'Shape{i + 2}={s}' for i, s in enumerate(sh)] + [f'{a}={b}' for a, b in pa.items()])
        x += 35
    mbtn('RVZoomOut', x, by, 28, 'CZoomOut', '[!CommandMeasure RVController "ZoomButton(-0.25)"]', 'Zoom out',
         [f'Shape2=Line {S(9)},{S(14)},{S(19)},{S(14)} | StrokeWidth {S(1.8)} | Stroke Color #CZoomOut#'])
    x += 33
    ini.sec('RVZoomTextCenter', 'Meter=Shape', f'X={S(x)}', f'Y={S(by)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{S(57)},{S(27)},{S(3)} | Fill Color {bg} | StrokeWidth {S(1)} | Stroke Color #BoxColor#', 'DynamicVariables=1')
    ini.sec('RVZoomText', 'Group=MapControls', 'Meter=String', 'MeterStyle=sText', 'Text=[SubZ]', f'X={S(x + 29)}', f'Y={S(by + 14)}',
            'StringAlign=CenterCenter', f'FontSize={ui.pt(12)}', 'DynamicVariables=1')
    x += 63
    mbtn('RVZoomIn', x, by, 28, 'CZoomIn', '[!CommandMeasure RVController "ZoomButton(0.25)"]', 'Zoom in',
         [f'Shape2=Line {S(9)},{S(14)},{S(19)},{S(14)} | StrokeWidth {S(1.8)} | Stroke Color #CZoomIn#',
          f'Shape3=Line {S(14)},{S(9)},{S(14)},{S(19)} | StrokeWidth {S(1.8)} | Stroke Color #CZoomIn#'])
    x += 33
    sh, pa = icon_shapes(PALETTE, 7, 6, 16, '#CPalette#', sw=1.6, name='IPal')
    mbtn('RVPaletteButton', x, by, 30, 'CPalette', '[!CommandMeasure RVController "CyclePalette()"]', 'Radar colours',
         [f'Shape{i + 2}={s}' for i, s in enumerate(sh)] + [f'{a}={b}' for a, b in pa.items()])
    x += 35
    sh, pa = icon_shapes(WIND, 7, 6, 16, '#CWind#', sw=1.6, name='IWind')
    mbtn('RVWindButton', x, by, 30, 'CWind', '[!CommandMeasure MeasureWx "ToggleWind()"]', 'Show or hide the wind dial',
         [f'Shape{i + 2}={s}' for i, s in enumerate(sh)] + [f'{a}={b}' for a, b in pa.items()])
    ini.sec('MeterRadarTimestamp', 'Group=MapControls', 'Meter=String', 'MeterStyle=sText', 'Text=#RVTime0#', f'X={S(MX + MW - 12)}', f'Y={S(by + 14)}',
            'StringAlign=RightCenter', f'FontSize={ui.pt(12)}', 'SolidColor=#PanelColor#,220', 'Padding=(10*#Scale#),(6*#Scale#),(10*#Scale#),(6*#Scale#)',
            f'InlineSetting=CharacterSpacing | {S(1)} | {S(1)}', 'InlinePattern2=(AM|PM)$', 'InlineSetting2=Color | #UnitColor#', 'DynamicVariables=1')
    # map credit, required by CARTO's basemap terms (the tiles are OpenStreetMap data drawn by CARTO); click for the OSM licence
    ini.sec('RVAttribution', 'Group=MapControls', 'Meter=String', 'MeterStyle=sLabel', 'Text=© OPENSTREETMAP CONTRIBUTORS  ·  © CARTO',
            f'X={S(MX + MW - 12)}', f'Y={S(by - 12)}', 'StringAlign=RightCenter', f'FontSize={ui.pt(8)}', 'FontColor=#DimColor#',
            'SolidColor=#PanelColor#,200', 'Padding=(6*#Scale#),(2*#Scale#),(6*#Scale#),(2*#Scale#)', 'DynamicVariables=1',
            'LeftMouseUpAction=["https://www.openstreetmap.org/copyright"]', 'ToolTipText=Map data © OpenStreetMap contributors, map tiles © CARTO')
    ini.sec('RVStatus', 'Meter=String', 'MeterStyle=sLabel', 'StringAlign=Center', f'FontSize={ui.pt(11)}', f'X={S(MX + MW / 2)}', f'Y={S(MY + 12)}',
            'Text=#RVStatusText#', 'FontColor=#ControlActive#', 'SolidColor=#PanelColor#,220', 'Padding=(6*#Scale#),(3*#Scale#),(6*#Scale#),(3*#Scale#)',
            'DynamicVariables=1', 'Hidden=1')
    # ----- wind dial, lower left above the map buttons (after the user's reference): one continuous ring whose lit arc is a
    # gradient in sections, lit clockwise for the wind speed from just before the pointer, with amber dots at both ends; a wide
    # translucent pointer that overlaps the ring and points the way the wind is blowing (away from where it comes from); a dot
    # ring; a hub. Everything is translucent, so the map shows through; the opacities are measured from the reference.
    # WeatherView.lua sets the ring sections (path and opacity), the pointer and the two dots. The reading is in the tooltip.
    WD = WIND_DIAL
    wx0, wy0 = MX + 12, by - 10 - WD['box']
    cx, cy = WD['box'] / 2, WD['box'] / 2
    import math as _m
    def pt(r, deg): return cx + r * _m.sin(_m.radians(deg)), cy - r * _m.cos(_m.radians(deg))
    sh, opts = [], []
    # backdrop: a rounded square in the forecast card's own fill, border and corners (CardBack)
    sh.append(f'Rectangle {S(.5)},{S(.5)},{S(WD["box"] - 1)},{S(WD["box"] - 1)},{S(4)} | Fill Color #PanelColor#,225 | StrokeWidth {S(1)} | Stroke Color #BoxColor#')
    for k in range(24):                                   # dot ring
        x, y = pt(WD['tick'], k * 15)
        sh.append(f'Ellipse {S(x)},{S(y)},{S(0.7)} | Fill Color [#WindRGB],75 | StrokeWidth 0')
    r1, r2 = WD['ring']
    # the ring: up to 25 lit and 25 dark sections of 15 degrees, each with its own opacity (the gradient along the ring)
    for k in range(WD['sections']):
        opts.append(f'WSecP{k}=[#WSec{k}]')
        sh.append(f'Path WSecP{k} | Fill Color [#WindRGB],[#WSecA{k}] | StrokeWidth 0')
    sh.append(f'Ellipse {S(cx)},{S(cy)},{S(r2 - 0.5)} | Fill Color 0,0,0,0 | StrokeWidth {S(0.8)} | Stroke Color [#WindRGB],60')   # rim
    sh.append('Path WWedgeP | Fill Color [#WindRGB],161 | StrokeWidth 0')     # the pointer lies over the ring and brightens it
    sh.append(f'Ellipse {S(cx)},{S(cy)},{S(WD["halo"])} | Fill Color [#WindRGB],14 | StrokeWidth 0')
    sh.append(f'Ellipse {S(cx)},{S(cy)},{S(WD["hub"])} | Fill Color [#WindRGB],28 | StrokeWidth 0')
    sh.append(f'Ellipse {S(cx)},{S(cy)},{S(0.9)} | Fill Color [#WindDot] | StrokeWidth 0')
    sh.append(f'Ellipse [#WSx],[#WSy],{S(0.75)} | Fill Color [#WindDot],130 | StrokeWidth 0')
    sh.append(f'Ellipse [#WGx],[#WGy],{S(0.75)} | Fill Color [#WindDot],130 | StrokeWidth 0')
    ini.sec('WindDial', 'Meter=Shape', f'X={S(wx0)}', f'Y={S(wy0)}', *[f'Shape{"" if i == 0 else i + 1}={x}' for i, x in enumerate(sh)], *opts,
            'WWedgeP=[#WWedge]', 'DynamicVariables=1', 'UpdateDivider=-1', 'Group=WindDial', 'Hidden=1', 'ToolTipText=[#WindTip]',
            comment='wind dial: the pointer shows where the wind is blowing to; the lit arc is the speed')
    # ----- forecast card (minimise to a small chip)
    px, pw = MX + MW - 12 - 252, 252
    py, ph = MY + (MH - 326) / 2, 326
    g = ['Group=Card']
    ini.sec('CardBack', 'Meter=Shape', f'X={S(px)}', f'Y={S(py)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{S(pw - 1)},{S(ph - 1)},{S(4)} | Fill Color #PanelColor#,225 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'DynamicVariables=1', *g, 'Hidden=(1-#ForecastVisible#)', comment='---------- forecast card')
    ini.sec('CardCity', 'Meter=String', 'MeterStyle=sTitle', 'Text=#WxCity#', f'X={S(px + 14)}', f'Y={S(py + 24)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(13)}',
            'FontWeight=400', 'InlinePattern2= \\S+$', 'InlineSetting2=Color | #UnitColor#', f'W={S(pw - 58)}', f'H={S(20)}', 'ClipString=1', *g,
            'Hidden=(1-#ForecastVisible#)')
    ui.header_icon(ini, 'IconMin', '<path d="M18 6 6 18"></path><path d="m6 6 12 12"></path>', px + pw - 24, py + 24, 'CMin',
                   '[!WriteKeyValue Variables ForecastVisible 0 "#@#WeatherVariables.inc"][!SetVariable ForecastVisible 0][!HideMeterGroup Card][!ShowMeterGroup CardMini][!CommandMeasure MeasureWx "Icons()"][!Redraw]'
                   '[!CommandMeasure RVController "SetForecastExpanded(0)"][!CommandMeasure RVController "ResetView()"]',
                   'Hide forecast', size=14, box=24, sw=2.2, extra=[*g, 'Hidden=(1-#ForecastVisible#)'])
    ini.sec('CardTemp', 'Meter=String', 'MeterStyle=sValue', 'Text=#WxTemp##Deg#', f'X={S(px + 14)}', f'Y={S(py + 44)}', f'FontSize={ui.pt(52)}',
            'InlinePattern2=°', 'InlineSetting2=Color | #UnitColor#', *g, 'Hidden=(1-#ForecastVisible#)')
    # current-conditions icon: centred on the temperature's digits (they sit at about py + 63) and over the rain-chance
    # group below it (drop + %, about px + 156 to px + 220), so it belongs to that column instead of hanging off the edge
    wx_icon_set(ini, 'Now', px + 188 - 24, py + 39, 48)
    NOWHOVER = (px + 188 - 24, py + 39)   # its hover area goes in after the day hovers (same timer, HoverDay -1)
    ini.sec('CardStats', 'Meter=String', 'MeterStyle=sText', 'Text=▲ #WxHi#°   ▼ #WxLo#°', f'X={S(px + 14)}', f'Y={S(py + 115)}', f'FontSize={ui.pt(15.5)}',
            'InlinePattern2=▼.*$', 'InlineSetting2=Color | #UnitColor#', 'InlinePattern3=[▲▼]', f'InlineSetting3=Size | {ui.pt(9)}', *g, 'Hidden=(1-#ForecastVisible#)')
    icon(ini, 'CardDrop', DROP, px + 156, py + 117, 15, '#HeaderColor#', extra=[*g, 'Hidden=(1-#ForecastVisible#)'])
    ini.sec('CardPop', 'Meter=String', 'MeterStyle=sText', 'Text=#WxPop#%', f'X={S(px + 175)}', f'Y={S(py + 115)}', f'FontSize={ui.pt(15.5)}', *g,
            'Hidden=(1-#ForecastVisible#)')
    ini.sec('CardRule', 'Meter=Shape', f'X={S(px + 14)}', f'Y={S(py + 146)}', f'Shape=Line 0,0,{S(pw - 28)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
            'DynamicVariables=1', *g, 'Hidden=(1-#ForecastVisible#)')
    cw = (pw - 28 - 16) / 3
    for i in range(6):
        r, c = divmod(i, 3)
        cx = px + 14 + c * (cw + 8) + cw / 2
        cy = py + 160 + r * 80
        wx_icon_set(ini, f'Day{i}', cx - 18, cy, 36)
        ini.sec(f'Day{i}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text=#D{i}Name#', f'X={S(cx)}', f'Y={S(cy + 39)}', 'StringAlign=Center', f'FontSize={ui.pt(11)}',
                *g, 'Hidden=(1-#ForecastVisible#)')
        ini.sec(f'Day{i}HiLo', 'Meter=String', 'MeterStyle=sText', f'Text=▲#D{i}Hi#° ▼#D{i}Lo#°', f'X={S(cx)}', f'Y={S(cy + 55)}', 'StringAlign=Center',
                f'FontSize={ui.pt(13.5)}', 'FontWeight=500', 'InlinePattern2=▼.*$', 'InlineSetting2=Color | #UnitColor#', 'InlinePattern3=[▲▼]', f'InlineSetting3=Size | {ui.pt(8)}',
                *g, 'Hidden=(1-#ForecastVisible#)')
    # hover areas over the six days (on top of their icons and text): resting 700 ms opens the day card
    ini.sec('MeasureDayHover', 'Measure=Plugin', 'Plugin=ActionTimer', 'ActionList1=Wait 700 | Show', 'Show=[!CommandMeasure MeasureWx "ShowDay()"]',
            'UpdateDivider=-1', comment='the day card opens after the pointer rests on a day for 700 ms')
    for i in range(6):
        r, c = divmod(i, 3)
        x0 = px + 14 + c * (cw + 8)
        y0 = py + 156 + r * 80
        ini.sec(f'Day{i}Hover', 'Meter=Shape', f'X={S(x0)}', f'Y={S(y0)}', f'Shape=Rectangle 0,0,{S(cw)},{S(76)} | Fill Color 0,0,0,1 | StrokeWidth 0',
                *g, 'Hidden=(1-#ForecastVisible#)',
                f'MouseOverAction=[!SetVariable HoverDay {i}][!CommandMeasure MeasureDayHover "Stop 1"][!CommandMeasure MeasureDayHover "Execute 1"]',
                'MouseLeaveAction=[!CommandMeasure MeasureDayHover "Stop 1"][!CommandMeasure MeasureWx "HideDay()"]')
    ini.sec('NowHover', 'Meter=Shape', f'X={S(NOWHOVER[0])}', f'Y={S(NOWHOVER[1])}', f'Shape=Rectangle 0,0,{S(48)},{S(48)} | Fill Color 0,0,0,1 | StrokeWidth 0',
            *g, 'Hidden=(1-#ForecastVisible#)',
            'MouseOverAction=[!SetVariable HoverDay -1][!CommandMeasure MeasureDayHover "Stop 1"][!CommandMeasure MeasureDayHover "Execute 1"]',
            'MouseLeaveAction=[!CommandMeasure MeasureDayHover "Stop 1"][!CommandMeasure MeasureWx "HideDay()"]',
            comment='resting on the current-conditions icon opens the same card with the current details')
    # the day card: the forecast card's size, to its left (inside the map; on a narrow panel it slides over the forecast card)
    HW, HH = pw, ph
    hx, hy = E(f'Max({MX + 8},{E._n(px - 8 - HW)})'), py
    dg = ['Group=DayCard', 'Hidden=1']
    ini.sec('DayCardBack', 'Meter=Shape', f'X={S(hx)}', f'Y={S(hy)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{S(HW - 1)},{S(HH - 1)},{S(4)} | Fill Color #PanelColor#,240 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'DynamicVariables=1', *dg, comment='---------- day card (hover a day): the forecast card\'s size')
    ini.sec('DayCardTitle', 'Meter=String', 'MeterStyle=sTitle', 'Text=#HCTitle#', f'X={S(hx + 14)}', f'Y={S(hy + 24)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(13)}', 'FontWeight=400', 'InlinePattern2=  .*$', 'InlineSetting2=Color | #UnitColor#', *dg)
    ini.sec('DayCardTemp', 'Meter=String', 'MeterStyle=sValue', 'Text=#HCTemp#', f'X={S(hx + 14)}', f'Y={S(hy + 48)}', f'FontSize={ui.pt(30)}',
            'InlinePattern2=▼.*$', 'InlineSetting2=Color | #UnitColor#', 'InlinePattern3=[▲▼]', f'InlineSetting3=Size | {ui.pt(12)}', *dg)
    wx_icon_set(ini, 'HDay', hx + HW - 14 - 52, hy + 42, 52)
    ini.sec('DayCardCond', 'Meter=String', 'MeterStyle=sText', 'Text=#HCCond#', f'X={S(hx + 14)}', f'Y={S(hy + 112)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(14)}', 'FontColor=#HeaderColor#', f'W={S(HW - 28)}', f'H={S(20)}', 'ClipString=1', *dg)
    ini.sec('DayCardRule', 'Meter=Shape', f'X={S(hx + 14)}', f'Y={S(hy + 132)}', f'Shape=Line 0,0,{S(HW - 28)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
            'DynamicVariables=1', *dg)
    rows = (('FEELS LIKE', 'HCFeel'), ('PRECIP', 'HCRain'), ('WIND', 'HCWind'), ('UV INDEX', 'HCUV'), ('SUNRISE', 'HCRise'), ('SUNSET', 'HCSet'),
            ('DAYLIGHT', 'HCDay'))
    for j, (lab, var) in enumerate(rows):
        y = hy + 152 + j * 25
        ini.sec(f'DayCardL{j}', 'Meter=String', 'MeterStyle=sLabel', f'Text=#HCL{j}#', 'DynamicVariables=1', f'X={S(hx + 14)}', f'Y={S(y)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(10.5)}', *dg)
        ini.sec(f'DayCardV{j}', 'Meter=String', 'MeterStyle=sText', f'Text=#{var}#', f'X={S(hx + HW - 14)}', f'Y={S(y)}', 'StringAlign=RightCenter',
                f'FontSize={ui.pt(13)}', 'FontColor=#ValueColor#', f'W={S(HW - 28 - 64)}', f'H={S(20)}', 'ClipString=1', *dg,
                *(['InlinePattern2=▼.*$', 'InlineSetting2=Color | #UnitColor#'] if j == 0 else []))
    # minimised chip
    # minimised chip: the temperature, then the current-conditions icon (MiniDay group; WeatherView shows the right one)
    show = ('[!WriteKeyValue Variables ForecastVisible 1 "#@#WeatherVariables.inc"][!SetVariable ForecastVisible 1][!ShowMeterGroup Card][!HideMeterGroup CardMini]'
            '[!CommandMeasure MeasureWx "Icons()"][!Redraw][!CommandMeasure RVController "SetForecastExpanded(1)"][!CommandMeasure RVController "ResetView()"]')
    ini.sec('CardMini', 'Meter=String', 'MeterStyle=sValue', 'Text=#WxTemp##Deg#', f'X={S(MX + MW - 12)}', f'Y={S(MY + 12)}', 'StringAlign=Right',
            f'FontSize={ui.pt(32)}', 'SolidColor=#PanelColor#,225', 'Padding=(20*#Scale#),(8*#Scale#),(66*#Scale#),(8*#Scale#)', 'InlinePattern2=[°]',
            'InlineSetting2=Color | #UnitColor#', 'Group=CardMini', 'Hidden=#ForecastVisible#', 'ToolTipText=Show forecast',
            'LeftMouseUpAction=[!WriteKeyValue Variables ForecastVisible 1 "#@#WeatherVariables.inc"][!SetVariable ForecastVisible 1][!ShowMeterGroup Card][!HideMeterGroup CardMini][!CommandMeasure MeasureWx "Icons()"][!Redraw]'
            '[!CommandMeasure RVController "SetForecastExpanded(1)"][!CommandMeasure RVController "ResetView()"]')
    for k, svg in WX.items():
        icon(ini, f'Mini{k}', svg, MX + MW - 12 - 20 - 34, MY + 12 + 35 - 17, 34, '#BarZone3#', sw=1.6,
             extra=[f'Group=Mini | Mini{k}', 'Hidden=1', 'ToolTipText=Show forecast', f'LeftMouseUpAction={show}'])
    ini.write('Skins/Weather/Weather.ini')
    wd = WIND_DIAL
    write_text('@Resources/Scripts/WeatherView.lua', WX_LUA.replace('@WDC@', str(wd['box'] / 2)).replace('@WDW@', ', '.join(map(str, wd['wedge'])))
               .replace('@WDR@', ', '.join(map(str, wd['ring']))).replace('@WDL@', str(wd['lead'])).replace('@WDS@', str(wd['sections'])))
    write_text('@Resources/Scripts/WeatherFetch.ps1', WXFETCH_PS1)
    # radar files, as they were
    src = f'{SRC}/RainViewer'
    dst = f'{OUT}/Skins/Weather/RainViewer'
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(src):
        if os.path.isfile(f'{src}/{f}'):
            shutil.copy(f'{src}/{f}', f'{dst}/{f}')
    shutil.copy(f'{SRC}/Resources/WeatherVariables.inc', f'{OUT}/@Resources/WeatherVariables.inc')
    # the location scripts' "replace this key" pattern ended in '.*$', which in .NET multiline mode swallows the '\r' of the
    # line: Lat / Long came back with bare LF endings. '[^\r\n]*' stops before it.
    for ps in ('Set-WeatherLocation.ps1', 'Set-IpLocation.ps1'):
        p = f'{dst}/{ps}'
        raw = open(p, 'rb').read(); bom = raw.startswith(b'\xef\xbb\xbf')
        t = raw.decode('utf-8-sig')
        old = "'\\s*=.*$'"
        assert old in t, ps
        open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace(old, "'\\s*=[^\\r\\n]*'").encode('utf-8'))
    # a fresh install has no Lat / Long yet. IP location used to stop at "Latitude must be a number" while saving the old
    # coordinates as the manual fallback; it now keeps that fallback blank. Typing one coordinate before the other works the
    # same way, and choosing MANUAL with nothing typed says what is missing.
    p = f'{dst}/Set-WeatherLocation.ps1'
    raw = open(p, 'rb').read(); bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    for v, rng, name in (('Lat', '-85.05112878 -Maximum 85.05112878', 'Latitude'), ('Long', '-180.0 -Maximum 180.0', 'Longitude')):
        line = f"            $manual{v} = Resolve-SavedCoordinate -Saved $manual{v} -Current $current{v} -Minimum {rng} -Name '{name}'\n"
        n = t.count(line)
        assert n == 3, (v, n)        # IP, Manual, and the other coordinate's Set action
        parts = t.split(line)
        # keep Manual (the second use) strict; the IP and Set actions keep a missing fallback blank
        t = (parts[0] + line.replace(f'$manual{v} = Resolve', f'try {{ $manual{v} = Resolve').rstrip('\n') + f" }} catch {{ $manual{v} = '' }}\n"
             + parts[1] + line + parts[2] + line.replace(f'$manual{v} = Resolve', f'try {{ $manual{v} = Resolve').rstrip('\n')
             + f" }} catch {{ $manual{v} = '' }}\n" + parts[3])
    old_c = '''    [double]$number = 0.0
    if (-not'''
    assert t.count(old_c) == 1
    t = t.replace(old_c, '''    [double]$number = 0.0
    if ([string]::IsNullOrWhiteSpace($Text)) {
        throw "no $Name yet: type latitude and longitude, or choose IP location."
    }
    if (-not''')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', '\r\n').encode('utf-8'))
    # radar: never centre on 0,0. If the saved Lat / Long can't be read, say so in the Rainmeter log and use the location
    # Weather Settings last set (manual or IP) instead. The script came with one fixed place as its fallback; that is 0 now
    # (nobody's location is built in), which this check turns into the saved location.
    p = f'{dst}/RainViewer.lua'
    raw = open(p, 'rb').read(); bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    old = '''    viewLat = numberVariable('Lat', 0)
    viewLon = numberVariable('Long', 0)
'''
    assert old in t
    t = t.replace(old, '''    viewLat = numberVariable('Lat', 0)
    viewLon = numberVariable('Long', 0)
    if viewLat == 0 and viewLon == 0 then
        local manual = (SKIN:GetVariable('LocationMode', '') or ''):lower() == 'manual'
        local la = numberVariable(manual and 'ManualLat' or 'IPLat', 0)
        local lo = numberVariable(manual and 'ManualLong' or 'IPLong', 0)
        SKIN:Bang('!Log', 'X2UI radar: Lat / Long read as 0 (Lat="' .. tostring(SKIN:GetVariable('Lat', '?')) .. '", Long="' ..
            tostring(SKIN:GetVariable('Long', '?')) .. '"); using the ' .. (manual and 'manual' or 'IP') .. ' location instead', 'Warning')
        if la ~= 0 or lo ~= 0 then viewLat, viewLon = la, lo end
    end
''')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))


WXFETCH_PS1 = r"""# WeatherFetch.ps1 (X2UI 4): Open-Meteo forecast (no API key) -> a small text file for WeatherView.lua.
#   Temp, Code, IsDay, Units=<rain>|<wind>, Now=<current details>, VisUnit  then  Day=date|code|max|min|rain%|rain amount|wind|gusts|uv|sunrise|sunset
#   for today and the next six days.  On failure: Error=<reason>
param([string]$Lat, [string]$Long, [string]$Units = 'fahrenheit', [Parameter(Mandatory = $true)][string]$Out)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$inv = [Globalization.CultureInfo]::InvariantCulture
$lines = New-Object System.Collections.Generic.List[string]
try {
    $la = [double]::Parse($Lat.Trim(), $inv); $lo = [double]::Parse($Long.Trim(), $inv)
    if ($Units -notin @('fahrenheit', 'celsius')) { $Units = 'fahrenheit' }
    $url = 'https://api.open-meteo.com/v1/forecast?latitude=' + $la.ToString('0.####', $inv) + '&longitude=' + $lo.ToString('0.####', $inv) +
           '&current=temperature_2m,weather_code,is_day,apparent_temperature,relative_humidity_2m,dew_point_2m,precipitation,cloud_cover' +
           ',pressure_msl,wind_speed_10m,wind_direction_10m,wind_gusts_10m,visibility,uv_index&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max' +
           ',precipitation_sum,wind_speed_10m_max,wind_gusts_10m_max,uv_index_max,sunrise,sunset' +
           ',apparent_temperature_max,apparent_temperature_min,precipitation_hours,wind_direction_10m_dominant,daylight_duration' +
           '&temperature_unit=' + $Units + $(if ($Units -eq 'fahrenheit') { '&wind_speed_unit=mph&precipitation_unit=inch' } else { '&wind_speed_unit=kmh' }) +
           '&timezone=auto&forecast_days=7'
    $r = Invoke-RestMethod -Uri $url -Headers @{ 'User-Agent' = 'X2UI-Weather/4.0' } -TimeoutSec 25
    $lines.Add('Temp=' + ([double]$r.current.temperature_2m).ToString('0.0', $inv))
    $lines.Add('Code=' + $r.current.weather_code)
    $lines.Add('IsDay=' + $r.current.is_day)
    $lines.Add('Units=' + $(if ($Units -eq 'fahrenheit') { 'in|mph' } else { 'mm|km/h' }))
    # current details for the current-conditions card: feels|humidity|dew point|precip|cloud|pressure hPa|wind|dir|gusts|visibility|uv|time|interval
    # (interval: how many seconds the precipitation covers, 900 from Open-Meteo)
    $c = $r.current
    function C($v, $fmt) { if ($null -eq $v) { return '' }; return ([double]$v).ToString($fmt, $inv) }
    $lines.Add('Now=' + (@((C $c.apparent_temperature '0.0'), (C $c.relative_humidity_2m '0'), (C $c.dew_point_2m '0.0'), (C $c.precipitation '0.00'),
                           (C $c.cloud_cover '0'), (C $c.pressure_msl '0.0'), (C $c.wind_speed_10m '0'), (C $c.wind_direction_10m '0'),
                           (C $c.wind_gusts_10m '0'), (C $c.visibility '0'), (C $c.uv_index '0.0'), [string]$c.time, (C $c.interval '0')) -join '|'))
    $lines.Add('VisUnit=' + [string]$r.current_units.visibility)
    # a reading the service leaves out stays blank
    function D($arr, $i, $fmt) { if ($null -eq $arr -or $i -ge @($arr).Count -or $null -eq $arr[$i]) { return '' }; if ($fmt) { return ([double]$arr[$i]).ToString($fmt, $inv) }; return [string]$arr[$i] }
    $dl = $r.daily
    for ($i = 0; $i -lt $dl.time.Count; $i++) {
        $lines.Add('Day=' + (@($dl.time[$i], $dl.weather_code[$i], (D $dl.temperature_2m_max $i '0.0'), (D $dl.temperature_2m_min $i '0.0'),
                               (D $dl.precipitation_probability_max $i ''), (D $dl.precipitation_sum $i '0.00'), (D $dl.wind_speed_10m_max $i '0'),
                               (D $dl.wind_gusts_10m_max $i '0'), (D $dl.uv_index_max $i '0.0'), (D $dl.sunrise $i ''), (D $dl.sunset $i ''),
                               (D $dl.apparent_temperature_max $i '0.0'), (D $dl.apparent_temperature_min $i '0.0'), (D $dl.precipitation_hours $i '0'),
                               (D $dl.wind_direction_10m_dominant $i '0'), (D $dl.daylight_duration $i '0')) -join '|'))
    }
    # the place name for the card: reverse geocoding (BigDataCloud, free, no key)
    try {
        $g = Invoke-RestMethod -Uri ('https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=' + $la.ToString('0.####', $inv) +
                                     '&longitude=' + $lo.ToString('0.####', $inv) + '&localityLanguage=en') -TimeoutSec 15
        $c = [string]$g.city; if (-not $c) { $c = [string]$g.locality }
        if ($c) { $lines.Add('City=' + ($c -replace '[\r\n#]', '')) }
    } catch { }
    'OK'
} catch {
    $lines.Clear(); $lines.Add('Error=' + ($_.Exception.Message -replace '[\r\n]+', ' '))
    'ERROR'
}
[IO.File]::WriteAllLines($Out, [string[]]$lines, (New-Object Text.UTF8Encoding($false)))
"""


WX_LUA = r'''-- WeatherView.lua (X2UI 4): Open-Meteo JSON -> the forecast card (current, today hi/lo/rain, next six days).
local DAYS = { 'SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT' }
local KINDS = { 'sun', 'moon', 'partly', 'cloud', 'rain', 'snow', 'storm', 'fog' }
local icons = {}

local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end

local function kind(code, day)
    code = tonumber(code) or 3
    if code == 0 then return day and 'sun' or 'moon' end
    if code <= 2 then return day and 'partly' or 'moon' end
    if code == 3 then return 'cloud' end
    if code == 45 or code == 48 then return 'fog' end
    if (code >= 71 and code <= 77) or code == 85 or code == 86 then return 'snow' end
    if code >= 95 then return 'storm' end
    if code >= 51 then return 'rain' end
    return 'cloud'
end

local function arr(json, key)
    local block = json:match('"daily"%s*:%s*{(.-)}')
    local s = block and block:match('"' .. key .. '"%s*:%s*%[(.-)%]') or ''
    local t = {}
    for v in s:gmatch('[^,]+') do t[#t + 1] = v:gsub('"', ''):gsub('%s', '') end
    return t
end

local function showIcon(prefix, k)
    for _, n in ipairs(KINDS) do SKIN:Bang('!HideMeterGroup', prefix .. n) end
    -- Now: on the forecast card; Mini: on the minimised chip (shown when the card is hidden)
    local open = tonumber(SKIN:GetVariable('ForecastVisible', '1')) == 1
    if (prefix == 'Mini') ~= open then SKIN:Bang('!ShowMeterGroup', prefix .. k) end
    icons[prefix] = k
end

function Icons() for p, k in pairs(icons) do showIcon(p, k) end end

function Parse()
    local f = io.open(SKIN:ReplaceVariables('#CURRENTPATH#Forecast.txt'), 'r')
    if not f then return end
    local d, days = {}, {}
    for l in f:lines() do
        l = l:gsub('^\239\187\191', '')
        local k, val = l:match('^(%w+)=(.*)$')
        if k == 'Day' then days[#days + 1] = val elseif k then d[k] = val end
    end
    f:close()
    if d.Error and d.Error ~= '' then
        set('WxCity', 'NO FORECAST')
        SKIN:Bang('!SetOption', 'CardCity', 'ToolTipText', '#CRLF#' .. d.Error)   -- the lead line: see screen.tips_clear
        SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
        return
    end
    Initialize()
    if (SKIN:GetVariable('WeatherCity', '') or '') == '' and d.City and d.City ~= '' then set('WxCity', d.City:upper()) end
    local r = function(x) local n = tonumber(x); return n and string.format('%d', math.floor(n + 0.5)) or '--' end
    set('WxTemp', r(d.Temp))
    showIcon('Now', kind(d.Code, d.IsDay == '1'))
    showIcon('Mini', kind(d.Code, d.IsDay == '1'))
    NOW = { temp = d.Temp, code = d.Code, day = d.IsDay == '1', vis = d.VisUnit or '', f = {} }
    for x in ((d.Now or '') .. '|'):gmatch('([^|]*)|') do NOW.f[#NOW.f + 1] = x end
    local ru, wu = (d.Units or ''):match('^([^|]*)|(.*)$')
    UNITS = { rain = ru or '', wind = wu or '' }
    WindDial()
    -- Day lines: date|code|hi|lo|pop|rain amount|wind|gusts|uv|sunrise|sunset ; the first is today
    for j, line in ipairs(days) do
        local f = {}
        for x in (line .. '|'):gmatch('([^|]*)|') do f[#f + 1] = x end
        local date, code, hi, lo, pop = f[1], f[2], f[3], f[4], f[5] or ''
        if j >= 2 and j <= 7 then INFO[j - 2] = f end
        if j == 1 then set('WxHi', r(hi)); set('WxLo', r(lo)); set('WxPop', (pop ~= '' and pop) or '--')
        elseif j <= 7 then
            local i = j - 2
            local y, m, dd = (date or ''):match('(%d+)%-(%d+)%-(%d+)')
            if y then
                local wd = os.date('*t', os.time({ year = tonumber(y), month = tonumber(m), day = tonumber(dd), hour = 12 })).wday
                set('D' .. i .. 'Name', DAYS[wd])
            end
            set('D' .. i .. 'Hi', r(hi)); set('D' .. i .. 'Lo', r(lo))
            showIcon('Day' .. i, kind(code, true))
        end
    end
    SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

-- ---- day hover card: the forecast for one of the six days, shown after the pointer rests on it for 700 ms
-- (MeasureDayHover, an ActionTimer). INFO[i] holds that day's fields from Forecast.txt.
INFO, UNITS, NOW = {}, { rain = '', wind = '' }, nil
local CODES = { [0] = 'CLEAR', [1] = 'MAINLY CLEAR', [2] = 'PARTLY CLOUDY', [3] = 'OVERCAST', [45] = 'FOG', [48] = 'FREEZING FOG',
    [51] = 'LIGHT DRIZZLE', [53] = 'DRIZZLE', [55] = 'HEAVY DRIZZLE', [56] = 'FREEZING DRIZZLE', [57] = 'FREEZING DRIZZLE',
    [61] = 'LIGHT RAIN', [63] = 'RAIN', [65] = 'HEAVY RAIN', [66] = 'FREEZING RAIN', [67] = 'FREEZING RAIN', [71] = 'LIGHT SNOW',
    [73] = 'SNOW', [75] = 'HEAVY SNOW', [77] = 'SNOW GRAINS', [80] = 'RAIN SHOWERS', [81] = 'RAIN SHOWERS', [82] = 'HEAVY SHOWERS',
    [85] = 'SNOW SHOWERS', [86] = 'HEAVY SNOW SHOWERS', [95] = 'THUNDERSTORMS', [96] = 'STORMS WITH HAIL', [99] = 'STORMS WITH HAIL' }
local MONTHS = { 'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC' }
local function clock(iso)
    local h, m = (iso or ''):match('T(%d+):(%d+)')
    if not h then return '--' end
    h = tonumber(h)
    if SKIN:GetVariable('Hour24', '0') == '1' then return string.format('%02d:%s', h, m) end
    return string.format('%d:%s %s', (h + 11) % 12 + 1, m, h < 12 and 'AM' or 'PM')
end
local function uv(x)
    local n = tonumber(x)
    if not n then return '--' end
    local w = n < 3 and 'LOW' or n < 6 and 'MODERATE' or n < 8 and 'HIGH' or n < 11 and 'VERY HIGH' or 'EXTREME'
    return string.format('%.1f  %s', n, w)
end
local function labels(t) for j = 1, 7 do set('HCL' .. (j - 1), t[j] or '') end end
local function compass(dir) local pts = { 'N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW' }; return pts[math.floor((dir % 360) / 45 + 0.5) % 8 + 1] end
local function showCard(code, isDay)
    for _, n in ipairs(KINDS) do SKIN:Bang('!HideMeterGroup', 'HDay' .. n) end
    SKIN:Bang('!UpdateMeterGroup', 'DayCard'); SKIN:Bang('!ShowMeterGroup', 'DayCard')
    SKIN:Bang('!ShowMeterGroup', 'HDay' .. kind(code, isDay)); SKIN:Bang('!Redraw')
end

-- wind dial: the pointer shows where the wind is blowing to (the bearing it comes from + 180); the ring lights clockwise for the
-- speed from just before the pointer (full ring = 60 mph or 100 km/h). Both the lit and the dark part are translucent gradients in
-- 15-degree sections; LIT and DARK give the opacity along each part (0 = its start, 1 = its end), measured from the reference
local LIT = { { 0, 0.45 }, { 0.375, 0.81 }, { 0.46, 0.92 }, { 0.54, 0.91 }, { 1, 0.33 } }
local DARK = { { 0, 0.08 }, { 0.5, 0.26 }, { 1, 0.08 } }
local function along(tab, t)
    for i = 2, #tab do
        local a, b = tab[i - 1], tab[i]
        if t <= b[1] then return a[2] + (b[2] - a[2]) * (t - a[1]) / (b[1] - a[1]) end
    end
    return tab[#tab][2]
end
local WD = { cx = @WDC@, cy = @WDC@, ring = { @WDR@ }, wedge = { @WDW@ }, sections = @WDS@, lead = @WDL@ }   -- from WIND_DIAL in slots3.py
local function wxy(r, deg, sc) local a = math.rad(deg); return (WD.cx + r * math.sin(a)) * sc, (WD.cy - r * math.cos(a)) * sc end
local function wpt(r, deg, sc) return string.format('%.1f,%.1f', wxy(r, deg, sc)) end
function WindDial()
    local f = NOW and NOW.f or {}
    local w, from, g = tonumber(f[7] or ''), tonumber(f[8] or ''), tonumber(f[9] or '')
    if not (w and from) or tonumber(SKIN:GetVariable('WindVisible', '1')) ~= 1 then SKIN:Bang('!HideMeterGroup', 'WindDial'); return end
    -- the colour is WindColor (X2ui Settings > COLOURS); the dial sets its own opacities, so only R,G,B count. The small dots are
    -- the accent colour; when the dial itself is that colour, the title colour (Phosphor), or else the light text colour (Graphite)
    local function rgb(k) return (SKIN:GetVariable(k, ''):gsub('%s', ''):match('^%d+,%d+,%d+')) end
    local col = rgb('WindColor') or '130,209,222'
    set('WindRGB', col)
    set('WindDot', (rgb('AccentColor') ~= col) and '#AccentColor#' or ((rgb('TitleColor') ~= col) and '#TitleColor#' or '#ValueColor#'))
    local to = (from + 180) % 360
    local sc = tonumber(SKIN:GetVariable('Scale', '1')) or 1
    local full = (UNITS.wind == 'mph') and 60 or 100
    local span = (w > 0) and math.max(15, math.min(360, w / full * 360)) or 0
    local start = (to - WD.lead) % 360
    local r1, r2 = WD.ring[1], WD.ring[2]
    local n = 0
    -- one part of the ring in 15-degree sections. Two translucent shapes that only touch leave a hairline where their smoothed
    -- edges meet, so each section runs on under the next by just enough to cancel it (more the more opaque it is)
    local function part(a0, len, tab)
        local pos = 0
        while pos < len - 0.05 and n < WD.sections do
            local e = math.min(len, pos + 15)
            local al = along(tab, (pos + e) / 2 / len)
            local e2 = (e < len) and e + math.deg(math.min(1.5, al / (6 * (1 - al))) / (r2 * sc)) or e
            local p0, p1 = a0 + pos, a0 + e2
            set('WSec' .. n, wpt(r2, p0, sc) .. string.format(' | ArcTo %s,%.1f,%.1f,0,0,0', wpt(r2, p1, sc), r2 * sc, r2 * sc)
                .. ' | LineTo ' .. wpt(r1, p1, sc) .. string.format(' | ArcTo %s,%.1f,%.1f,0,1,0 | ClosePath 1', wpt(r1, p0, sc), r1 * sc, r1 * sc))
            set('WSecA' .. n, math.floor(al * 255 + 0.5))
            n, pos = n + 1, e
        end
    end
    local gap = (span > 0 and span < 358) and 1 or 0      -- the thin dark cut at both ends of the lit arc
    part(start, span, LIT)
    part(start + span + gap, 360 - span - 2 * gap, DARK)
    for k = n, WD.sections - 1 do set('WSec' .. k, '0,0 | LineTo 0,0'); set('WSecA' .. k, 0) end
    local b, t, half = WD.wedge[1], WD.wedge[2], WD.wedge[3]
    -- the base follows the ring's inner edge: an arc back from the second base corner to the first
    set('WWedge', wpt(b, to - half, sc) .. ' | LineTo ' .. wpt(t, to, sc) .. ' | LineTo ' .. wpt(b, to + half, sc)
                  .. string.format(' | ArcTo %s,%.1f,%.1f,0,1,0 | ClosePath 1', wpt(b, to - half, sc), b * sc, b * sc))
    if w <= 0 then set('WWedge', '0,0 | LineTo 0,0') end      -- calm: no direction to point in
    local sx, sy = wxy(WD.ring[1] - 2.5, start, sc)
    local ex, ey = wxy(WD.ring[1] - 2.5, start + span, sc)
    set('WSx', string.format('%.1f', sx)); set('WSy', string.format('%.1f', sy))
    set('WGx', string.format('%.1f', ex)); set('WGy', string.format('%.1f', ey))
    local pts = { 'N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW' }
    local c = pts[math.floor((from % 360) / 45 + 0.5) % 8 + 1]
    local r = function(x) return string.format('%d', math.floor(x + 0.5)) end
    set('WindTip', (w > 0) and ('Wind from the ' .. c .. ' (' .. r(from) .. '\194\176) at ' .. r(w) .. ' ' .. UNITS.wind .. (g and (', gusts ' .. r(g) .. ' ' .. UNITS.wind) or '')) or 'Calm')
    SKIN:Bang('!ShowMeterGroup', 'WindDial'); SKIN:Bang('!UpdateMeterGroup', 'WindDial')
end

-- the wind button beside the radar colours button; the choice is kept
function ToggleWind()
    local v = (tonumber(SKIN:GetVariable('WindVisible', '1')) == 1) and 0 or 1
    SKIN:Bang('!SetVariable', 'WindVisible', v)
    SKIN:Bang('!WriteKeyValue', 'Variables', 'WindVisible', v, SKIN:ReplaceVariables('#@#WeatherVariables.inc'))
    WindDial()
    SKIN:Bang('!Redraw')
end

-- the current-conditions card (hover the current icon): the day card's frame with the current details
local function ShowNow()
    if not NOW then return end
    local f, deg = NOW.f, SKIN:GetVariable('Deg', '')
    local n = function(i) return tonumber(f[i] or '') end
    local r = function(x) return x and string.format('%d', math.floor(x + 0.5)) or '--' end
    local imperial = UNITS.wind == 'mph'
    set('HCTitle', 'NOW  ' .. ((f[12] and f[12] ~= '') and ('UPDATED ' .. clock(f[12])) or ''))
    set('HCTemp', r(tonumber(NOW.temp or '')) .. deg)
    local cond = CODES[tonumber(NOW.code or '') or -1] or '--'
    set('HCCond', n(5) and (cond .. '  \194\183  ' .. r(n(5)) .. '% CLOUD') or cond)
    labels({ 'FEELS LIKE', 'HUMIDITY', 'PRECIP', 'WIND', 'PRESSURE', 'VISIBILITY', 'UV INDEX' })
    set('HCFeel', n(1) and (r(n(1)) .. deg) or '--')
    set('HCRain', n(2) and (r(n(2)) .. '%' .. (n(3) and ('  \194\183  DEW ' .. r(n(3)) .. deg) or '')) or '--')
    -- the current precipitation is a sum over the service's own time step (15 minutes), not an hour
    local mins = n(13) and math.floor(n(13) / 60 + 0.5)
    local span = (mins == 60) and ' LAST HOUR' or (mins and (' LAST ' .. mins .. ' MIN') or '')
    set('HCWind', n(4) and (string.format(UNITS.rain == 'in' and '%.2f' or '%.1f', n(4)) .. ' ' .. UNITS.rain .. span) or '--')
    local w, d, g = n(7), n(8), n(9)
    set('HCUV', w and (((d and w > 0) and (compass(d) .. ' ') or '') .. r(w) .. ' ' .. UNITS.wind .. (g and ('  \194\183  GUSTS ' .. r(g)) or '')) or '--')
    local p = n(6)
    set('HCRise', p and (imperial and string.format('%.2f INHG', p * 0.0295300) or string.format('%d HPA', math.floor(p + 0.5))) or '--')
    local v = n(10)
    if v then
        local km = (NOW.vis == 'ft') and (v * 0.0003048) or (v / 1000)
        set('HCSet', imperial and string.format('%.1f MI', km / 1.609344) or string.format('%.1f KM', km))
    else set('HCSet', '--') end
    set('HCDay', uv(f[11]))
    showCard(NOW.code, NOW.day)
end

function ShowDay(i)
    local which = tonumber(i or SKIN:GetVariable('HoverDay', '')) or -2
    if which == -1 then return ShowNow() end
    local f = INFO[which]
    if not f then return end
    labels({ 'FEELS LIKE', 'PRECIP', 'WIND', 'UV INDEX', 'SUNRISE', 'SUNSET', 'DAYLIGHT' })
    local r = function(x) local n = tonumber(x); return n and string.format('%d', math.floor(n + 0.5)) or '--' end
    local y, m, dd = (f[1] or ''):match('(%d+)%-(%d+)%-(%d+)')
    local title = '--'
    if y then
        local t = os.date('*t', os.time({ year = tonumber(y), month = tonumber(m), day = tonumber(dd), hour = 12 }))
        title = DAYS[t.wday] .. '  ' .. tonumber(dd) .. ' ' .. MONTHS[tonumber(m)]
    end
    local deg = SKIN:GetVariable('Deg', '')
    set('HCTitle', title)
    set('HCCond', CODES[tonumber(f[2]) or -1] or '--')
    set('HCTemp', '\226\150\178' .. r(f[3]) .. deg .. '   \226\150\188' .. r(f[4]) .. deg)
    local pop = (f[5] or '') ~= '' and (f[5] .. '%') or '--'
    local amt = tonumber(f[6] or '')
    set('HCRain', pop .. ((amt and UNITS.rain ~= '') and ('  \194\183  ' .. string.format(UNITS.rain == 'in' and '%.2f' or '%.1f', amt) .. ' ' .. UNITS.rain) or ''))
    local w, g = tonumber(f[7] or ''), tonumber(f[8] or '')
    set('HCWind', w and (string.format('%d', w) .. ' ' .. UNITS.wind .. (g and ('  \194\183  GUSTS ' .. string.format('%d', g)) or '')) or '--')
    set('HCUV', uv(f[9]))
    local fh, fl = tonumber(f[12] or ''), tonumber(f[13] or '')
    set('HCFeel', (fh and fl) and ('\226\150\178' .. r(fh) .. deg .. '   \226\150\188' .. r(fl) .. deg) or '--')
    local hrs = tonumber(f[14] or '')
    if hrs and hrs > 0 then set('HCRain', SKIN:GetVariable('HCRain', '') .. '  \194\183  ' .. string.format('%d', hrs) .. ' H') end
    local dir = tonumber(f[15] or '')
    if dir and w then
        local pts = { 'N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW' }
        set('HCWind', pts[math.floor((dir % 360) / 45 + 0.5) % 8 + 1] .. ' ' .. SKIN:GetVariable('HCWind', ''))
    end
    set('HCRise', (f[10] and f[10] ~= '') and clock(f[10]) or '--')
    set('HCSet', (f[11] and f[11] ~= '') and clock(f[11]) or '--')
    local dl = tonumber(f[16] or '')
    set('HCDay', dl and string.format('%d H %02d MIN', math.floor(dl / 3600), math.floor((dl % 3600) / 60)) or '--')
    for _, n in ipairs(KINDS) do SKIN:Bang('!HideMeterGroup', 'HDay' .. n) end
    SKIN:Bang('!UpdateMeterGroup', 'DayCard'); SKIN:Bang('!ShowMeterGroup', 'DayCard')
    SKIN:Bang('!ShowMeterGroup', 'HDay' .. kind(f[2], true)); SKIN:Bang('!Redraw')
end
function HideDay()
    SKIN:Bang('!HideMeterGroup', 'DayCard'); SKIN:Bang('!HideMeterGroup', 'HDay'); SKIN:Bang('!Redraw')
end

function Initialize()
    local city = SKIN:GetVariable('WeatherCity', '')
    if city == '' then city = 'WEATHER' end
    set('WxCity', city:upper())
end
'''


def weather_settings():
    ini = Ini('X2UI Weather Settings\nLocation (from your IP address or typed coordinates), the place name on the card, units and radar options.\n'
              'Saved in @Resources\\WeatherVariables.inc; the radar keeps its own options in Weather\\RainViewer.')
    skin_head(ini, 'Weather Settings', W, H,
              extra_vars=['@Include5=#@#WeatherVariables.inc', '@Include6=#@#..\\Skins\\Weather\\RainViewer\\IPLocation.inc', 'WeatherCity=',
                          '@Include7=#@#..\\Skins\\Weather\\RainViewer\\RainViewerSettings.inc', 'CClose=#ControlColor#', 'Status='])
    frame(ini)
    wx = f'{ROOT}\\Weather'
    loc = ('-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#..\\Skins\\Weather\\RainViewer\\Set-WeatherLocation.ps1" '
           '-VariablesFile "#@#WeatherVariables.inc" -StateFile "#@#..\\Skins\\Weather\\RainViewer\\IPLocation.inc"')
    for name, args in (('IP', '-Action IP'), ('Manual', '-Action Manual'), ('Lat', '-Action SetLat -Value "#NewLat#"'), ('Long', '-Action SetLong -Value "#NewLong#"')):
        ini.sec(f'MeasureLoc{name}', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe', f'Parameter={loc} {args}', 'State=Hide', 'OutputType=UTF8',
                'DynamicVariables=1', f'FinishAction=[!SetVariable Status "[MeasureLoc{name}]"][!Refresh "{wx}"][!Refresh]')
    for var, x, y, w, act in (('NewLat', 210, 120, 160, '[!SetVariable NewLat "$UserInput$"][!CommandMeasure MeasureLocLat "Run"]'),
                              ('NewLong', 380, 120, 160, '[!SetVariable NewLong "$UserInput$"][!CommandMeasure MeasureLocLong "Run"]'),
                              ('City', 210, 166, 330, '[!WriteKeyValue Variables WeatherCity "$UserInput$" "#@#WeatherVariables.inc"][!Refresh "' + wx + '"][!Refresh]'),
                              ('Carto', 210, 382, 330, '[!WriteKeyValue Variables CartoApiKey "$UserInput$" "#@#WeatherVariables.inc"][!Refresh "' + wx + '"][!Refresh]')):
        ini.sec(f'MeasureIn{var}', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
                f'FontSize={ui.pt(13)}', f'X={S(x)}', f'Y={S(y)}', f'W={S(w)}', f'H={S(30)}', 'UpdateDivider=-1', f'Command1={act}')
    head(ini, 'WEATHER', 'SETTINGS')
    v = []

    def section(t, y):
        ini.sec(f'Sec{y}', 'Meter=String', 'MeterStyle=sLabel', f'Text={t}', f'X={S(20)}', f'Y={S(y)}', f'FontSize={ui.pt(11)}')
        ui.rule(ini, f'SecRule{y}', 20, y + 17.5, 551)

    def row(t, y):
        ini.sec(f'Lab{y}', 'Meter=String', 'MeterStyle=sLabel', f'Text={t}', f'X={S(20)}', f'Y={S(y + 15)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(12)}')

    def field(name, x, y, w, text, click):
        ui.box(ini, f'{name}Box', x, y, w, 30, extra=[f'LeftMouseUpAction={click}'])
        ini.sec(f'{name}Text', 'Meter=String', 'MeterStyle=sText', f'Text={text}', f'X={S(x + 10)}', f'Y={S(y + 15)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(13)}', 'FontColor=#ValueColor#', f'W={S(w - 20)}', f'H={S(18)}', 'ClipString=1')
    section('LOCATION', 44)
    row('SOURCE', 72)
    _, a = ui.button(ini, 'BtnIP', 210, 72, 'MY IP ADDRESS', '[!CommandMeasure MeasureLocIP "Run"][!SetVariable Status "LOOKING UP..."][!UpdateMeter *][!Redraw]',
                     lit=False); v.append(a)
    _, a = ui.button(ini, 'BtnManual', 210 + ui.chip_w('MY IP ADDRESS') + 10, 72, 'COORDINATES', '[!CommandMeasure MeasureLocManual "Run"]', lit=False); v.append(a)
    row('LAT / LONG', 120)
    field('Lat', 210, 120, 160, '#Lat#', '[!CommandMeasure MeasureInNewLat "ExecuteBatch 1"]')
    field('Long', 380, 120, 160, '#Long#', '[!CommandMeasure MeasureInNewLong "ExecuteBatch 1"]')
    row('PLACE NAME', 166)
    field('City', 210, 166, 330, '#WeatherCity#', '[!CommandMeasure MeasureInCity "ExecuteBatch 1"]')
    ini.sec('StatusText', 'Meter=String', 'MeterStyle=sLabel', 'Text=#Status# #LocationStatus#', f'X={S(20)}', f'Y={S(206)}', f'FontSize={ui.pt(10)}',
            'FontColor=#TertiaryColor#', f'W={S(551)}', f'H={S(16)}', 'ClipString=1')
    section('UNITS', 232)
    row('TEMPERATURE', 260)
    for i, (t, u) in enumerate((('°F', 'e'), ('°C', 'm'))):
        _, a = ui.button(ini, f'BtnUnit{u}', 210 + i * 70, 260, t, f'[!WriteKeyValue Variables Units {u} "#@#WeatherVariables.inc"][!Refresh "{wx}"][!Refresh]', w=60)
        v.append(a)
    ini.sec('MeasureUnitLit', 'Measure=String', 'String=#Units#', 'UpdateDivider=-1', 'IfMatch=^e$',
            'IfMatchAction=[!SetVariable BtnUnitmFill "#ChipOffFill#"][!SetOption BtnUnitmText FontColor "#ChipOffText#"]',
            'IfNotMatchAction=[!SetVariable BtnUniteFill "#ChipOffFill#"][!SetOption BtnUniteText FontColor "#ChipOffText#"]')
    section('RADAR', 306)
    row('OPACITY', 334)
    for i, (t, dv) in enumerate((('−', -10), ('+', 10))):
        _, a = ui.button(ini, f'BtnOp{i}', 210 + i * 130, 334, t, f'[!WriteKeyValue Variables RVRadarOpacity (Clamp(#RVRadarOpacity#+{dv},10,100)) "#@#WeatherVariables.inc"][!Refresh "{wx}"][!Refresh]',
                         w=30, lit=False); v.append(a)
    ui.box(ini, 'OpBox', 248, 334, 84, 30)
    ini.sec('OpText', 'Meter=String', 'MeterStyle=sValue', 'Text=#RVRadarOpacity#%', f'X={S(290)}', f'Y={S(349)}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(13)}')
    row('CARTO MAP KEY', 382)
    field('Carto', 210, 382, 330, '#CartoApiKey#', '[!CommandMeasure MeasureInCarto "ExecuteBatch 1"]')
    # CARTO's map tiles need a (free) key, else they come back stamped "API key required": say where to get one
    ini.sec('CartoGet', 'Meter=String', 'MeterStyle=sLabel', 'Text=GET A FREE KEY', f'X={S(20)}', f'Y={S(410)}', f'FontSize={ui.pt(9)}',
            'FontColor=#TertiaryColor#', 'SolidColor=0,0,0,1', 'LeftMouseUpAction=["https://carto.com/basemaps/apikey/"]',
            'MouseOverAction=[!SetOption CartoGet FontColor "#ControlActive#"][!UpdateMeter CartoGet][!Redraw]',
            'MouseLeaveAction=[!SetOption CartoGet FontColor "#TertiaryColor#"][!UpdateMeter CartoGet][!Redraw]',
            'ToolTipText=The radar map (CARTO) needs a free key: carto.com/basemaps/apikey (no approval queue). Paste it in the box.')
    row('DEFAULT ZOOM', 428)
    for i, (t, dv) in enumerate((('−', -0.25), ('+', 0.25))):
        _, a = ui.button(ini, f'BtnZm{i}', 210 + i * 130, 428, t, f'[!WriteKeyValue Variables RVDefaultZoom (Clamp(#RVDefaultZoom#+{dv},3,18)) "#@#..\\Skins\\Weather\\RainViewer\\RainViewerSettings.inc"][!Refresh "{wx}"][!Refresh]',
                         w=30, lit=False); v.append(a)
    ui.box(ini, 'ZmBox', 248, 428, 84, 30)
    ini.sec('ZmText', 'Meter=String', 'MeterStyle=sValue', 'Text=#RVDefaultZoom#', f'X={S(290)}', f'Y={S(443)}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(13)}')
    _, a = ui.button(ini, 'BtnDone', 571 - ui.chip_w('DONE'), 468, 'DONE', '[!DeactivateConfig]'); v.append(a)
    add_vars(ini, v + ['NewLat=#Lat#', 'NewLong=#Long#'])
    ini.write('Skins/Weather/Settings/Weather Settings.ini')


def build():
    news(); music(); weather(); weather_settings()
