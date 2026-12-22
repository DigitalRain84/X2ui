"""Pages inside X2ui Settings that replace hand-edited text files:
  GAME LIST          (XSPage=1)  auto game mode's list, @Resources\\GameList.txt
  QUICK LAUNCH APPS  (XSPage=2)  the Quick Launch buttons, Skins\\Quick Launch\\Apps.inc
Each covers the whole skin while open. Quick Launch's gear > EDIT APPS opens X2ui Settings straight on its page."""
import ui
from rm import S, write_text
from common import CLOSE

GROWS, AROWS = 12, 9
W = 575                       # X2ui Settings width (settings.W; not imported: settings imports this module)
COUNTS = (6, 9, 18, 27, 36)   # Quick Launch buttons (rows of nine); the rows below show nine at a time


def add(ini, F, fix_key, add_vars, ql_options, icon_names):
    v = []
    for page, name in ((1, 'XG'), (2, 'XA')):
        hid = f'(#XSPage#<>{page})'
        ini.sec(f'{name}Cover', 'Meter=Shape',
                f'Shape=Rectangle {S(1)},{S(1)},{F("#SetW#-2")},{F("#CritH#-2")},{S(8)} | Fill Color #BGColor#,255 | StrokeWidth 0',
                f'Shape2=Rectangle {S(1)},{S(1)},{F("#SetW#-2")},{F("#CritH#-2")},{S(8)} | Fill Color #PanelColor#,235 | StrokeWidth {S(2)} | Stroke Color #FrameColor#',
                'DynamicVariables=1', f'Hidden={hid}', 'LeftMouseUpAction=[]', 'MouseOverAction=[]',
                'MouseScrollUpAction=[!CommandMeasure MeasureXS "Scroll(-1)"]', 'MouseScrollDownAction=[!CommandMeasure MeasureXS "Scroll(1)"]',
                comment=f'---------- page {page}: covers the settings while open')
        title = 'GAME LIST' if page == 1 else 'QUICK LAUNCH APPS'
        ini.sec(f'{name}Title', 'Meter=String', 'MeterStyle=sTitle', f'Text={title}', f'X={S(18)}', f'Y={S(21)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(14)}', 'InlinePattern2=^\\S+', 'InlineSetting2=Color | #TitleColor#', 'DynamicVariables=1', f'Hidden={hid}')
        ui.header_icon(ini, f'{name}Close', CLOSE, 544, 21, f'C{name}Close', '[!CommandMeasure MeasureXS "Close()"]', 'Back to X2ui Settings',
                       extra=[f'Hidden={hid}', 'DynamicVariables=1'])
        ui.rule(ini, f'{name}FootRule', 20, 0, 535, hidden=hid)
        fix_key(ini, f'{name}FootRule', 'Y', F('#CritH#-57.5'))
        ini.sec(f'{name}Msg', 'Meter=String', 'MeterStyle=sLabel', f'Text=#{name}Msg#', f'X={S(20)}', f'Y={F("#CritH#-31")}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(10)}', f'W={S(400)}', f'H={S(15)}', 'ClipString=1', 'DynamicVariables=1', f'Hidden={hid}')
        _, a = ui.button(ini, f'{name}Done', 555 - ui.chip_w('DONE'), 0, 'DONE', '[!CommandMeasure MeasureXS "Close()"]', hidden=hid); v.append(a)
        fix_key(ini, f'{name}Done', 'Y', F('#CritH#-46')); fix_key(ini, f'{name}DoneText', 'Y', F('#CritH#-31'))
        v += [f'C{name}Close=#ControlColor#', f'{name}Msg=']

    # ================================================================ GAME LIST
    hid = '(#XSPage#<>1)'
    ini.sec('XGIntro', 'Meter=String', 'MeterStyle=sText',
            'Text=Auto game mode starts when one of these is running. Games installed through Steam, Epic, GOG, EA, Ubisoft or Xbox are found without being listed; NEVER keeps a program out.',
            f'X={S(20)}', f'Y={S(44)}', f'W={S(535)}', f'H={S(54)}', 'ClipString=2', f'FontSize={ui.pt(12)}', 'DynamicVariables=1', f'Hidden={hid}')
    for name, x, txt, act in (('XGTabList', 20, '#XGListText#', 'ListView()'), ('XGTabRun', 20 + 150 + 8, 'RUNNING NOW', 'RunningView()')):
        ini.sec(name, 'Meter=Shape', f'X={S(x)}', f'Y={S(104)}', f'Shape=Rectangle 0,0,{S(150)},{S(30)},{S(3)} | Fill Color [#{name}Fill] | StrokeWidth 0',
                'DynamicVariables=1', f'Hidden={hid}', f'LeftMouseUpAction=[!CommandMeasure MeasureXS "{act}"]',
                'ToolTipText=' + ('The programs in your list' if name == 'XGTabList' else 'Programs with a window open right now: click one to add it'))
        ini.sec(name + 'Text', 'Meter=String', 'MeterStyle=sText', f'Text={txt}', f'X={S(x + 75)}', f'Y={S(119)}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(12)}', 'FontWeight=600', f'FontColor=[#{name}Col]', f'InlineSetting=CharacterSpacing | {S(.75)} | {S(.75)}',
                'DynamicVariables=1', f'Hidden={hid}')
        v += [f'{name}Fill=#ChipOffFill#', f'{name}Col=#ChipOffText#']
    v.append('XGListText=YOUR LIST')
    ui.rule(ini, 'XGHeadRule', 20, 142.5, 535, hidden=hid)
    rh = f'((#CritH#-148-112)/{GROWS})'
    for i in range(GROWS):
        y0 = f'(148+{i}*{rh})'
        h = f'((#XG{i}Show#=0)||{hid})'
        sc = ['MouseScrollUpAction=[!CommandMeasure MeasureXS "Scroll(-1)"]', 'MouseScrollDownAction=[!CommandMeasure MeasureXS "Scroll(1)"]']
        ini.sec(f'XG{i}Box', 'Meter=Shape', f'X={S(20)}', f'Y={F(y0)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(534)},({rh}*#Scale#-{S(5)}),{S(3)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color [#XG{i}Line]',
                'DynamicVariables=1', f'Hidden={h}', f'LeftMouseUpAction=[!CommandMeasure MeasureXS "GameRow({i})"]', f'ToolTipText=[#XG{i}Tip]',
                f'MouseOverAction=[!SetVariable XG{i}Line "#BoxColor#"][!UpdateMeter XG{i}Box][!Redraw]',
                f'MouseLeaveAction=[!SetVariable XG{i}Line "#BoxColor#,60"][!UpdateMeter XG{i}Box][!Redraw]', *sc, comment=f'game row {i}')
        ini.sec(f'XG{i}Name', 'Meter=String', 'MeterStyle=sValue', f'Text=[#XG{i}Name]', f'X={S(32)}', f'Y={F(f"{y0}+({rh}-5)/2")}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(13)}', f'W={S(250)}', f'H={S(18)}', 'ClipString=1', 'DynamicVariables=1', f'Hidden={h}')
        ini.sec(f'XG{i}Sub', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#XG{i}Sub]', f'X={S(290)}', f'Y={F(f"{y0}+({rh}-5)/2")}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(10)}', f'W={S(80)}', f'H={S(15)}', 'ClipString=1', 'DynamicVariables=1', f'Hidden={h}')
        ini.sec(f'XG{i}Kind', 'Meter=String', 'MeterStyle=sText', f'Text=[#XG{i}Kind]', f'X={S(405)}', f'Y={F(f"{y0}+({rh}-5)/2")}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(10)}', 'FontWeight=600', f'FontColor=[#XG{i}KindCol]', 'SolidColor=0,0,0,1', f'Padding={S(8)},{S(6)},{S(8)},{S(6)}',
                'DynamicVariables=1', f'Hidden={h}', f'LeftMouseUpAction=[!CommandMeasure MeasureXS "GameKind({i})"]',
                'ToolTipText=GAME: starts game mode. NEVER: never counts as a game. Click to switch.')
        ini.sec(f'XG{i}Del', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#XG{i}Del]', f'X={S(543)}', f'Y={F(f"{y0}+({rh}-5)/2")}', 'StringAlign=RightCenter',
                f'FontSize={ui.pt(10)}', f'FontColor=[#XG{i}DelCol]', 'SolidColor=0,0,0,1', f'Padding={S(6)},{S(6)},0,{S(6)}', 'DynamicVariables=1', f'Hidden={h}',
                f'LeftMouseUpAction=[!CommandMeasure MeasureXS "GameDel({i})"]')
        v += [f'XG{i}Show=0', f'XG{i}Name=', f'XG{i}Sub=', f'XG{i}Kind=', f'XG{i}KindCol=#ChipOnText#', f'XG{i}Del=', f'XG{i}DelCol=#LabelColor#',
              f'XG{i}Line=#BoxColor#,60', f'XG{i}Tip=']
    hadd = '((#XSPage#<>1)||(#XGRun#=1))'
    ini.sec('XGAddBox', 'Meter=Shape', f'X={S(20)}', f'Y={F("#CritH#-100")}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{S(419)},{S(29)},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'DynamicVariables=1', f'Hidden={hadd}', 'LeftMouseUpAction=[!CommandMeasure MeasureXGIn "ExecuteBatch 1"]',
            'ToolTipText=The program\'s file name, e.g. eldenring.exe (or pick it under RUNNING NOW while it runs)')
    ini.sec('XGNewText', 'Meter=String', 'MeterStyle=sText', 'Text=[#XGNewShown]', f'X={S(32)}', f'Y={F("#CritH#-85")}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(12)}', 'FontColor=[#XGNewCol]', f'W={S(400)}', f'H={S(17)}', 'ClipString=1', 'DynamicVariables=1', f'Hidden={hadd}')
    ini.sec('MeasureXGIn', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
            f'FontSize={ui.pt(12)}', 'DefaultValue=[#XGNew]', 'InputLimit=120', 'DynamicVariables=1', 'UpdateDivider=-1', 'X2Box=XGAddBox',
            'Command1=[!CommandMeasure MeasureXS "SetGame([[$UserInput$]])"]')
    _, a = ui.button(ini, 'XGAdd', 451, 0, 'ADD', '[!CommandMeasure MeasureXS "AddGame()"]', w=104, hidden=hadd); v.append(a)
    fix_key(ini, 'XGAdd', 'Y', F('#CritH#-100')); fix_key(ini, 'XGAddText', 'Y', F('#CritH#-85'))
    v += ['XSPage=0', 'XGRun=0', 'XGNew=', 'XGNewShown=TYPE A PROGRAM, E.G. ELDENRING.EXE', 'XGNewCol=#DimColor#']
    ini.sec('MeasureXGRun', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\RunningApps.ps1"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=20000', 'FinishAction=[!CommandMeasure MeasureXS "Running()"]')

    # ================================================================ QUICK LAUNCH APPS
    hid = '(#XSPage#<>2)'
    rows = '((#XSPage#<>2)||(#XAPick#=1))'
    # how many buttons there are now (any number up to 36), then the chips that set it; a chip is lit when the count is its number
    ini.sec('XACountLab', 'Meter=String', 'MeterStyle=sLabel', 'Text=BUTTONS  #XANow#', f'X={S(20)}', f'Y={S(60)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}',
            f'W={S(112)}', f'H={S(20)}', 'ClipString=1', 'InlinePattern=(\\d+)$', 'InlineSetting=Color | #ValueColor#', 'InlinePattern2=(\\d+)$',
            'InlineSetting2=Weight | 600', 'DynamicVariables=1', f'Hidden={hid}')
    v.append('XANow=')
    x = 136
    for n in COUNTS:
        ini.sec(f'XACount{n}', 'Meter=Shape', f'X={S(x)}', f'Y={S(45)}', f'Shape=Rectangle 0,0,{S(42)},{S(30)},{S(3)} | Fill Color [#XACount{n}Fill] | StrokeWidth 0',
                'DynamicVariables=1', f'Hidden={hid}', f'LeftMouseUpAction=[!CommandMeasure MeasureXS "SetCount({n})"]')
        ini.sec(f'XACount{n}Text', 'Meter=String', 'MeterStyle=sText', f'Text={n}', f'X={S(x + 21)}', f'Y={S(60)}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(12)}',
                'FontWeight=600', f'FontColor=[#XACount{n}Col]', 'DynamicVariables=1', f'Hidden={hid}')
        v += [f'XACount{n}Fill=#ChipOffFill#', f'XACount{n}Col=#ChipOffText#']
        x += 50
    # more than nine buttons: the rows show nine at a time, this steps to the next nine
    _, a = ui.button(ini, 'XAPage', 400, 45, '#XAPageText#', '[!CommandMeasure MeasureXS "AppPage(1)"]', w=155, lit=True,
                     hidden=f'(({hid})||(#XAPaged#=0)||(#XAPick#=1))', extra=['MouseScrollUpAction=[!CommandMeasure MeasureXS "AppPage(-1)"]',
                                                                        'MouseScrollDownAction=[!CommandMeasure MeasureXS "AppPage(1)"]',
                                                                        'ToolTipText=The next nine buttons (scroll to go back)'])
    v += [a, 'XAPageText=', 'XAPaged=0']
    for t, xx in (('ICON', 44), ('NAME', 174), ('OPENS', 334)):
        ini.sec(f'XAHead{t}', 'Meter=String', 'MeterStyle=sLabel', f'Text={t}', f'X={S(xx)}', f'Y={S(92)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(10)}',
                'DynamicVariables=1', f'Hidden={rows}')
    ini.sec('XAPickHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=#XAPickHead#', f'X={S(20)}', f'Y={S(92)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(10)}',
            'DynamicVariables=1', 'Hidden=((#XSPage#<>2)||(#XAPick#=0))')
    ui.rule(ini, 'XAHeadRule', 20, 102.5, 535, hidden=hid)
    rh = f'((#CritH#-108-100)/{AROWS})'
    for k in range(1, AROWS + 1):
        y0 = f'(108+{k - 1}*{rh})'
        h = f'(({rows})||({k}>#XACount#))'
        cy = f'{y0}+({rh}-4)/2'
        ini.sec(f'XA{k}Num', 'Meter=String', 'MeterStyle=sValue', f'Text=[#XA{k}No]', f'X={S(28)}', f'Y={F(cy)}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(13)}',
                'DynamicVariables=1', f'Hidden={h}', comment=f'---------- app {k}')
        for part, x0, w, act, tip in (('Icon', 42, 124, f'[!CommandMeasure MeasureXS "PickFor({k})"]', 'Choose from the 36 built-in apps (icon, name and what it opens)'),
                                      ('Name', 172, 154, f'[!CommandMeasure MeasureXAName{k} "ExecuteBatch 1"]', 'The name shown when you hover the button'),
                                      ('Path', 332, 186, f'[!CommandMeasure MeasureXAPath{k} "ExecuteBatch 1"]', 'A program, file, folder, web address or link (steam:, spotify:)')):
            ini.sec(f'XA{k}{part}Box', 'Meter=Shape', f'X={S(x0)}', f'Y={F(f"{cy}-15")}',
                    f'Shape=Rectangle {S(.5)},{S(.5)},{S(w - 1)},{S(29)},{S(3)} | Fill Color [#XA{k}{part}Fill] | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
                    'DynamicVariables=1', f'Hidden={h}', f'LeftMouseUpAction={act}', f'ToolTipText={tip}',
                    f'MouseOverAction=[!SetVariable XA{k}{part}Fill "#ChipOnFill#"][!UpdateMeter XA{k}{part}Box][!Redraw]',
                    f'MouseLeaveAction=[!SetVariable XA{k}{part}Fill "0,0,0,1"][!UpdateMeter XA{k}{part}Box][!Redraw]')
            ini.sec(f'XA{k}{part}', 'Meter=String', 'MeterStyle=sText', f'Text=[#XA{k}{part}]', f'X={S(x0 + 10)}', f'Y={F(cy)}', 'StringAlign=LeftCenter',
                    f'FontSize={ui.pt(11 if part != "Icon" else 10)}', 'FontColor=' + ('#HeaderColor#' if part == 'Icon' else '#ValueColor#'),
                    'FontWeight=600' if part == 'Icon' else 'FontWeight=400', f'W={S(w - 20)}', f'H={S(16)}', 'ClipString=1', 'DynamicVariables=1', f'Hidden={h}')
            v += [f'XA{k}{part}Fill=0,0,0,1', f'XA{k}{part}=']
            if part != 'Icon':
                ini.sec(f'MeasureXA{part}{k}', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
                        f'FontSize={ui.pt(11)}', f'DefaultValue=[#XA{k}{part}]', 'InputLimit=400', 'DynamicVariables=1', 'UpdateDivider=-1', f'X2Box=XA{k}{part}Box',
                        f'Command1=[!CommandMeasure MeasureXS "Set{part}({k}, [[$UserInput$]])"]')
        v.append(f'XA{k}No={k}')
        _, a = ui.button(ini, f'XA{k}Browse', 0, 0, '...', f'[!CommandMeasure MeasureXS "Browse({k})"]', w=31, lit=False, hidden=h); v.append(a)
        fix_key(ini, f'XA{k}Browse', 'X', S(524)); fix_key(ini, f'XA{k}Browse', 'Y', F(f'{cy}-15'))
        fix_key(ini, f'XA{k}BrowseText', 'X', S(539.5)); fix_key(ini, f'XA{k}BrowseText', 'Y', F(cy))
        ini.lines.insert(ini.lines.index(f'[XA{k}Browse]') + 1, 'ToolTipText=Pick a program or file')
    # the 36 built-in apps, shown instead of the rows while choosing
    pick = '((#XSPage#<>2)||(#XAPick#=0))'
    ow = (W - 40 - 3 * 8) / 4          # four columns of nine: the same height the list of nine rows takes
    for i, (icon, name, path) in enumerate(ql_options):
        c, r = i % 4, i // 4
        x, y = 20 + c * (ow + 8), 112 + r * 36
        ini.sec(f'XAOpt{i}', 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}', f'Shape=Rectangle 0,0,{S(ow)},{S(30)},{S(3)} | Fill Color [#XAOpt{i}Fill] | StrokeWidth 0',
                'DynamicVariables=1', f'Hidden={pick}', f'LeftMouseUpAction=[!CommandMeasure MeasureXS "Preset({i + 1})"]', f'ToolTipText=Opens {path}',
                f'MouseOverAction=[!SetVariable XAOpt{i}Fill "#BoxColor#"][!UpdateMeter XAOpt{i}][!Redraw]',
                f'MouseLeaveAction=[!SetVariable XAOpt{i}Fill "#ChipOffFill#"][!UpdateMeter XAOpt{i}][!Redraw]', comment=f'built-in app {i + 1}' if i == 0 else None)
        ini.sec(f'XAOpt{i}Text', 'Meter=String', 'MeterStyle=sText', f'Text={name.upper()}', f'X={S(x + ow / 2)}', f'Y={S(y + 15)}', 'StringAlign=CenterCenter',
                f'W={S(ow - 8)}', f'H={S(18)}', 'ClipString=1', f'FontSize={ui.pt(10)}', 'FontWeight=600', 'FontColor=#ChipOnText#', 'DynamicVariables=1',
                f'Hidden={pick}')
        v.append(f'XAOpt{i}Fill=#ChipOffFill#')
    _, a = ui.button(ini, 'XAPickCancel', 20, 0, 'KEEP IT AS IT IS', '[!CommandMeasure MeasureXS "PickFor(0)"]', lit=False, hidden=pick); v.append(a)
    fix_key(ini, 'XAPickCancel', 'Y', S(112 + 9 * 36 + 8)); fix_key(ini, 'XAPickCancelText', 'Y', S(112 + 9 * 36 + 23))
    ini.sec('MeasureXABrowse', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -STA -File "#@#Scripts\\BrowseFile.ps1"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=600000', 'FinishAction=[!CommandMeasure MeasureXS "Browsed()"]')
    v += ['XAPick=0', 'XAPickHead=', 'XACount=9']
    ini.sec('MeasureXS', 'Measure=Script', 'ScriptFile=#@#Scripts\\XSPages.lua', 'UpdateDivider=-1',
            'Presets=' + '|'.join(f'{ic};{nm};{icon_names.index(ic)};{p}' for ic, nm, p in ql_options))
    add_vars(ini, v)
    write_text('@Resources/Scripts/XSPages.lua', XS_LUA)
    write_text('@Resources/Scripts/RunningApps.ps1', RUNNING_PS1)
    write_text('@Resources/Scripts/BrowseFile.ps1', BROWSE_PS1)


RUNNING_PS1 = r"""# RunningApps.ps1 (X2UI 4): programs with a window open right now, for X2ui Settings > GAME LIST > RUNNING NOW.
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
"""

BROWSE_PS1 = r"""# BrowseFile.ps1 (X2UI 4): a Windows file picker for X2ui Settings > QUICK LAUNCH APPS. Prints the chosen path (nothing if cancelled).
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Windows.Forms
$owner = New-Object System.Windows.Forms.Form -Property @{ TopMost = $true; ShowInTaskbar = $false; WindowState = 'Minimized' }
$d = New-Object System.Windows.Forms.OpenFileDialog
$d.Title = 'Quick Launch: pick a program or file'
$d.Filter = 'Programs and shortcuts|*.exe;*.lnk;*.url;*.bat;*.cmd|All files|*.*'
$d.InitialDirectory = [Environment]::GetFolderPath('ProgramFiles')
if ($d.ShowDialog($owner) -eq [System.Windows.Forms.DialogResult]::OK) { $d.FileName }
$owner.Dispose()
"""

XS_LUA = r"""-- XSPages.lua (X2UI 4): the GAME LIST and QUICK LAUNCH APPS pages in X2ui Settings.
-- XSPage: 0 none, 1 game list, 2 quick launch apps. Everything is saved as you go; DONE / X close the page.
local GAMEFILE, APPSFILE, QLCONFIG, SELFFILE
local GROWS, AROWS = 12, 9
local COUNTS = { 6, 9, 18, 27, 36 }
local atop = 0          -- the first Quick Launch button the rows show (they show nine at a time)
local games, running = {}, {}
local view, top, del = 'list', 0, nil
local newGame = ''
local pickFor, browseFor = 0, 0
local presets = {}

local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local function trim(s) return ((s or ''):gsub('^%s+', ''):gsub('%s+$', '')) end   -- one value (gsub also returns a count)
local function redraw() SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw') end
local function msg(page, t) set(page .. 'Msg', t) end

-- ------------------------------------------------------------------ game list file
local function readLines(p)
    local out, f = {}, io.open(p, 'r')
    if f then for l in f:lines() do out[#out + 1] = l end f:close() end
    return out
end
local function writeLines(p, lines)
    local f = io.open(p, 'w'); if not f then return false end
    f:write(table.concat(lines, '\n') .. '\n'); f:close(); return true
end

local function loadGames()
    games = {}
    for _, l in ipairs(readLines(GAMEFILE)) do
        local t = trim(l)
        if t ~= '' and t:sub(1, 1) ~= ';' then
            local never = t:sub(1, 1) == '!'
            games[#games + 1] = { name = never and t:sub(2) or t, never = never, raw = l }
        end
    end
end

local function exe(n)
    n = trim(n):gsub('^.*[\\/]', '')
    if n == '' then return '' end
    if not n:lower():match('%.exe$') then n = n .. '.exe' end
    return n
end

local function listed(n)
    for _, g in ipairs(games) do if g.name:lower() == n:lower() then return g end end
end

local function drawGames()
    local rows = (view == 'list') and games or running
    set('XGRun', view == 'run' and 1 or 0)
    set('XGTabListFill', view == 'list' and '#ChipOnFill#' or '#ChipOffFill#'); set('XGTabListCol', view == 'list' and '#ChipOnText#' or '#ChipOffText#')
    set('XGTabRunFill', view == 'run' and '#ChipOnFill#' or '#ChipOffFill#'); set('XGTabRunCol', view == 'run' and '#ChipOnText#' or '#ChipOffText#')
    set('XGListText', 'YOUR LIST (' .. #games .. ')')
    top = math.max(0, math.min(top, #rows - GROWS))
    for i = 0, GROWS - 1 do
        local r = rows[top + i + 1]
        if r then
            set('XG' .. i .. 'Show', 1); set('XG' .. i .. 'Name', r.name)
            if view == 'list' then
                set('XG' .. i .. 'Sub', ''); set('XG' .. i .. 'Tip', '')
                set('XG' .. i .. 'Kind', r.never and 'NEVER' or 'GAME'); set('XG' .. i .. 'KindCol', r.never and '#ChipOffText#' or '#ChipOnText#')
                set('XG' .. i .. 'Del', del == r and 'CLICK AGAIN' or 'REMOVE'); set('XG' .. i .. 'DelCol', del == r and '#AlertColor#' or '#LabelColor#')
            else
                local g = listed(r.name)
                set('XG' .. i .. 'Sub', r.title); set('XG' .. i .. 'Tip', r.title)
                set('XG' .. i .. 'Kind', g and (g.never and 'NEVER' or 'GAME') or ''); set('XG' .. i .. 'KindCol', '#DimColor#')
                set('XG' .. i .. 'Del', g and 'IN YOUR LIST' or 'ADD'); set('XG' .. i .. 'DelCol', g and '#DimColor#' or '#HeaderColor#')
            end
        else
            set('XG' .. i .. 'Show', 0)
        end
    end
    set('XGNew', newGame); set('XGNewShown', newGame ~= '' and newGame or 'TYPE A PROGRAM, E.G. ELDENRING.EXE')
    set('XGNewCol', newGame ~= '' and '#ValueColor#' or '#DimColor#')
    redraw()
end

local function saveGames()
    -- keep the comments, rewrite the programs
    local out = {}
    for _, l in ipairs(readLines(GAMEFILE)) do
        local t = trim(l)
        if t == '' or t:sub(1, 1) == ';' then out[#out + 1] = l end
    end
    for _, g in ipairs(games) do g.raw = (g.never and '!' or '') .. g.name; out[#out + 1] = g.raw end
    return writeLines(GAMEFILE, out)
end

function ListView() view, top = 'list', 0; drawGames() end
function RunningView()
    view, top, running = 'run', 0, {}
    msg('XG', 'LOOKING AT WHAT IS RUNNING...'); drawGames()
    SKIN:Bang('!CommandMeasure', 'MeasureXGRun', 'Run')
end
function Running()
    local m = SKIN:GetMeasure('MeasureXGRun')
    running = {}
    for line in ((m and m:GetStringValue()) or ''):gmatch('[^\r\n]+') do
        local n, t = line:match('^(.-)|(.*)$')
        if n and n ~= '' then running[#running + 1] = { name = n, title = t } end
    end
    msg('XG', #running == 0 and 'NOTHING WITH A WINDOW IS RUNNING' or 'CLICK A PROGRAM TO ADD IT AS A GAME')
    drawGames()
end

function GameRow(i)
    if view ~= 'run' then return end
    local r = running[top + i + 1]
    if not r or listed(r.name) then return end
    games[#games + 1] = { name = r.name, never = false }
    if saveGames() then msg('XG', 'ADDED ' .. r.name:upper()) end
    drawGames()
end
function GameKind(i)
    if view ~= 'list' then return end
    local g = games[top + i + 1]; if not g then return end
    g.never = not g.never; saveGames(); drawGames()
end
function GameDel(i)
    if view == 'run' then return GameRow(i) end
    local g = games[top + i + 1]; if not g then return end
    if del ~= g then del = g; drawGames(); return end
    del = nil
    for k, x in ipairs(games) do if x == g then table.remove(games, k); break end end
    if saveGames() then msg('XG', 'REMOVED ' .. g.name:upper()) end
    drawGames()
end
function SetGame(t) newGame = exe(t); drawGames() end
function AddGame()
    if newGame == '' then msg('XG', 'TYPE THE PROGRAM FIRST'); drawGames(); return end
    if listed(newGame) then msg('XG', 'ALREADY IN YOUR LIST'); drawGames(); return end
    games[#games + 1] = { name = newGame, never = false }
    if saveGames() then msg('XG', 'ADDED ' .. newGame:upper()) end
    newGame = ''; view = 'list'; top = math.max(0, #games - GROWS)
    drawGames()
end

-- ------------------------------------------------------------------ quick launch apps
local function appVar(k, part) return SKIN:GetVariable('QL' .. k .. part, '') end
local function writeApp(k, part, val)
    SKIN:Bang('!WriteKeyValue', 'Variables', 'QL' .. k .. part, val, APPSFILE)
    set('QL' .. k .. part, val)
end

local function drawApps()
    local count = math.min(36, tonumber(SKIN:GetVariable('QLCount', '9')) or 9)
    if atop >= count then atop = 0 end
    set('XACount', math.min(AROWS, count - atop))
    set('XANow', tostring(count))
    for _, n in ipairs(COUNTS) do
        set('XACount' .. n .. 'Fill', n == count and '#ChipOnFill#' or '#ChipOffFill#'); set('XACount' .. n .. 'Col', n == count and '#ChipOnText#' or '#ChipOffText#')
    end
    for k = 1, AROWS do
        local i = atop + k
        set('XA' .. k .. 'No', i)
        set('XA' .. k .. 'Icon', appVar(i, 'Icon'):upper()); set('XA' .. k .. 'Name', appVar(i, 'Name')); set('XA' .. k .. 'Path', appVar(i, 'Path'))
    end
    set('XAPaged', count > AROWS and 1 or 0)
    set('XAPageText', 'BUTTONS ' .. (atop + 1) .. '–' .. math.min(count, atop + AROWS) .. '  ▸')
    set('XAPick', pickFor > 0 and 1 or 0)
    set('XAPickHead', pickFor > 0 and ('CHOOSE WHAT BUTTON ' .. pickFor .. ' OPENS') or '')
    redraw()
end

function SetCount(n) SKIN:Bang('!WriteKeyValue', 'Variables', 'QLCount', n, APPSFILE); set('QLCount', n); msg('XA', 'SAVED'); drawApps() end
function AppPage(d)
    local count = math.min(36, tonumber(SKIN:GetVariable('QLCount', '9')) or 9)
    local pages = math.max(1, math.ceil(count / AROWS))
    atop = ((math.floor(atop / AROWS) + (tonumber(d) or 1)) % pages) * AROWS
    pickFor = 0; drawApps()
end
-- the rows are numbered on the page (1-9); the buttons they stand for are atop + row
function PickFor(k) k = tonumber(k) or 0; pickFor = k > 0 and (atop + k) or 0; drawApps() end
function Preset(i)
    local p = presets[i]; if not p or pickFor == 0 then return end
    writeApp(pickFor, 'Icon', p.icon); writeApp(pickFor, 'IconN', p.index); writeApp(pickFor, 'Name', p.name); writeApp(pickFor, 'Path', p.path)
    msg('XA', 'BUTTON ' .. pickFor .. ' IS NOW ' .. p.name:upper())
    pickFor = 0; drawApps()
end
function SetName(k, t) k = atop + k; t = trim(t); if t ~= '' then writeApp(k, 'Name', t); msg('XA', 'SAVED') end; drawApps() end
function SetPath(k, t) k = atop + k; t = trim(t):gsub('^"(.*)"$', '%1'); if t ~= '' then writeApp(k, 'Path', t); msg('XA', 'SAVED') end; drawApps() end
function Browse(k)
    browseFor = atop + k
    msg('XA', 'PICK A FILE IN THE WINDOW THAT OPENED...'); redraw()
    SKIN:Bang('!CommandMeasure', 'MeasureXABrowse', 'Run')
end
function Browsed()
    local m = SKIN:GetMeasure('MeasureXABrowse')
    local p = trim((m and m:GetStringValue()) or ''):match('[^\r\n]+')
    if p and p ~= '' and browseFor > 0 then
        writeApp(browseFor, 'Path', p)
        local nm = p:match('([^\\]+)%.[^%.\\]+$')
        if nm and appVar(browseFor, 'Name') == '' then writeApp(browseFor, 'Name', nm) end
        msg('XA', 'SAVED')
    else
        msg('XA', '')
    end
    browseFor = 0
    drawApps()
end

-- ------------------------------------------------------------------ pages
function Open(page)
    page = tonumber(page) or 0
    set('XSPage', page)
    SKIN:Bang('!WriteKeyValue', 'Variables', 'XSPage', page, SELFFILE)   -- a refresh (or opening from Quick Launch) keeps the page
    if page == 1 then loadGames(); view, top, del = 'list', 0, nil; msg('XG', ''); drawGames()
    elseif page == 2 then pickFor = 0; atop = 0; msg('XA', ''); drawApps()
    else redraw() end
end

function Close()
    local was = tonumber(SKIN:GetVariable('XSPage', '0')) or 0
    Open(0)
    if was == 2 then SKIN:Bang('!Refresh', QLCONFIG) end    -- Quick Launch picks up its new buttons
end

function Scroll(n)
    if tonumber(SKIN:GetVariable('XSPage', '0')) == 1 then top = math.max(0, top + n); drawGames() end
end

function Initialize()
    GAMEFILE = SKIN:ReplaceVariables('#@#GameList.txt')
    APPSFILE = SKIN:ReplaceVariables('#ROOTCONFIGPATH#Skins\\Quick Launch\\Apps.inc')
    QLCONFIG = SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\Quick Launch'
    SELFFILE = SKIN:ReplaceVariables('#CURRENTPATH##CURRENTFILE#')
    local i = 0
    for item in (SELF:GetOption('Presets', '') .. '|'):gmatch('([^|]*)|') do
        local ic, nm, n, p = item:match('^([^;]*);([^;]*);(%d+);(.*)$')
        if ic then i = i + 1; presets[i] = { icon = ic, name = nm, path = p, index = n } end
    end
    local page = tonumber(SKIN:GetVariable('XSPage', '0')) or 0
    if page > 0 then Open(page) end
end
"""
