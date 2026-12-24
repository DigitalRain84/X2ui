"""Setup, Resize, Voltage Ranges, History, Frames and Local AI."""
import idpage
import math
from rm import Ini, S, write_text
from common import skin_head, ICON, ROOT, CLOSE, GEARSVG
from svg2rm import icon_shapes
import ui
from crit import add_vars
from panels import F, fix_key, frame_var, gear_fix, gear_menu_var, resize_action, fill_bar_shapes, rowify, secs_since
import caps
from slots import frame, head, icon_vars
from settings import QL_ICONS, QL_OPTIONS
from cpugpu import CHIP_VARS

REG = ['Measure=Registry', 'RegHKey=HKEY_CURRENT_USER', 'RegKey=SOFTWARE\\HWiNFO64\\VSB']
CHECK = '<path d="M20 6L9 17l-5-5"></path>'
WARN = '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"></path><path d="M12 9v4M12 17h.01"></path>'


def shape_icon(ini, name, svg, x, y, size, color, sw=1.6, extra=()):
    sh, pa = icon_shapes(svg, 0, 0, size, color, sw=sw, name=name)
    ini.sec(name, 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}', *[f'Shape{"" if i == 0 else i + 1}={s}' for i, s in enumerate(sh)],
            *[f'{a}={b}' for a, b in pa.items()], 'DynamicVariables=1', *extra)


# ======================================================================================= SETUP
SW, SH = 990, 504
STEPS = ['SYSTEM CHECK', 'LAYOUT', 'SENSORS', 'APPS', 'FINISH']


def setup():
    ini = Ini('X2UI Setup\n1 system check  2 layout and monitor  3 sensors  4 browser and Quick Launch  5 theme and launch.\n'
              'Step 5 also takes the free CARTO key the radar map needs. LAUNCH works out where every skin goes on the chosen monitor\n'
              '(Scripts\\X2uiDeploy.lua) and loads them.')
    skin_head(ini, 'Setup', SW, SH,
              extra_vars=['@Include5=#@#UserSensorInput.inc', '@Include6=#@#WeatherVariables.inc', 'CClose=#ControlColor#', 'Dot=·', 'Deg=°', 'Step=1', 'StepText=1',
                          'Intro=', *[f'Chk{i}{k}=' for i in range(4) for k in ('Title', 'Text', 'Ok')], 'LoadMode=full', 'Monitor=1', 'FitText=', 'ScaleText=1.00',
                          'Detected=', *[f'Sen{i}{k}=' for i in range(8) for k in ('Name', 'Text', 'Count')], 'BrowserText=YOUR DEFAULT BROWSER', 'PickText=0 / 9',
                          *[f'Sum{i}{k}=' for i in range(4) for k in ('Name', 'Val')], 'Theme=2',
                          # Setup's own size, not the suite's (SetupFit is SetupScale, made smaller only where the screen needs it)
                          'Scale=#SetupFit#'],
              rain=['OnCloseAction=[!CommandMeasure MeasureSetup "Closed()"]'])
    frame(ini, SW, SH)
    fix_key(ini, 'MeterFrame', 'Shape', f'Rectangle {S(1)},{S(1)},{S(SW - 2)},{S(SH - 2)},{S(8)} | Fill Color #BGColor#,255 | StrokeWidth 0')
    ini.sec('MeasureSetup', 'Measure=Script', 'ScriptFile=#@#Scripts\\SetupView.lua')
    ini.sec('MeasureRMVersion', 'Measure=Registry', 'RegHKey=HKEY_LOCAL_MACHINE', 'RegKey=SOFTWARE\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Rainmeter',
            'RegValue=DisplayVersion', 'UpdateDivider=-1')
    ini.sec('MeasureRMVersion2', 'Measure=Registry', 'RegHKey=HKEY_LOCAL_MACHINE', 'RegKey=SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Rainmeter',
            'RegValue=DisplayVersion', 'UpdateDivider=-1')
    ini.sec('MeasureHWiNFO', 'Measure=Plugin', 'Plugin=Process', 'ProcessName=HWiNFO64.exe', 'UpdateDivider=5')
    ini.sec('MeasureGadget', *REG, 'RegValue=Label0', 'UpdateDivider=5')
    ini.sec('MeasureList', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\X2ui-SensorList.ps1"', 'State=Hide', 'OutputType=UTF8',
            'Timeout=30000', 'FinishAction=[!CommandMeasure MeasureSetup "ListDone()"]')
    import sensors
    sensors.detector(ini, 'all')      # AUTO-DETECT: every sensor setting from HWiNFO's list (X2uiSensors.lua)
    ini.sec('MeasureBrowser', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -STA -NonInteractive -Command "Add-Type -AssemblyName System.Windows.Forms; $d=New-Object System.Windows.Forms.OpenFileDialog; '
            '$d.Filter=\'Programs (*.exe)|*.exe\'; $d.InitialDirectory=$env:ProgramFiles; if($d.ShowDialog() -eq \'OK\'){$d.FileName}"',
            'State=Hide', 'OutputType=UTF8', 'RegExpSubstitute=1', 'Substitute="[\\r\\n]+":""', 'FinishAction=[!CommandMeasure MeasureSetup "BrowserPicked()"]')
    ini.sec('MeasureMonitors', 'Measure=Plugin', 'Plugin=SysInfo', 'SysInfoType=NUM_MONITORS', 'UpdateDivider=-1')
    # the two plugins X2UI needs that are not part of Rainmeter (FrostedGlass, AppVolume) ship in @Resources\SkinPlugins in
    # 64-bit and 32-bit builds. The .rmskin installs them itself; after a zip install (or if they were removed) Setup puts any
    # that are missing in Rainmeter's plugin folder, in the build that matches Rainmeter.exe, and reloads Rainmeter once
    # (Install-X2ui.ps1 does the same)
    ini.sec('MeasurePlugins', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\Add-Plugins.ps1" -Source "#@#SkinPlugins" '
            '-Dest "#SETTINGSPATH#Plugins" -Rainmeter "#PROGRAMPATH#Rainmeter.exe"',
            'State=Hide', 'OutputType=UTF8', 'UpdateDivider=-1', 'OnUpdateAction=[!CommandMeasure MeasurePlugins "Run"]',
            'IfMatch=ADDED', 'IfMatchAction=[!RefreshApp]', 'DynamicVariables=1')
    # after a .rmskin install over an older X2UI: your own files back from Skins\@Backup (installer.py), once
    ini.sec('MeasureRestore', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\X2ui-Update.ps1" -Root "#ROOTCONFIGPATH#." -Restore',
            'State=Hide', 'OutputType=UTF8', 'Timeout=60000', 'UpdateDivider=-1', 'OnUpdateAction=[!CommandMeasure MeasureSetup "BringBack()"]',
            'FinishAction=[!CommandMeasure MeasureSetup "BroughtBack()"]')
    # header
    ini.sec('MeterTitle', 'Meter=String', 'MeterStyle=sTitle', 'Text=X2UI SETUP', f'X={S(18)}', f'Y={S(22)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(14)}',
            'InlinePattern2=^\\S+', 'InlineSetting2=Color | #TitleColor#', 'InlinePattern3=2', 'InlineSetting3=Color | #TitleColor#')
    ini.sec('MeterStep', 'Meter=String', 'MeterStyle=sLabel', 'Text=STEP #StepText# / 5', f'X={S(SW - 18)}', f'Y={S(22)}', 'StringAlign=RightCenter',
            f'FontSize={ui.pt(10)}', 'InlinePattern2=(?<=STEP )\\d', 'InlineSetting2=Color | #TertiaryColor#')
    ini.sec('NavDivider', 'Meter=Shape', f'X={S(186)}', f'Y={S(44)}', f'Shape=Line 0,0,0,{S(392)} | StrokeWidth {S(1)} | Stroke Color #RuleColor#', 'DynamicVariables=1')
    for i, t in enumerate(STEPS):
        y = 46 + i * 32
        ini.sec(f'Nav{i}', 'Meter=Shape', f'X={S(18)}', f'Y={S(y)}', f'Shape=Rectangle 0,0,{S(152)},{S(28)},{S(3)} | Fill Color [#Nav{i}Fill] | StrokeWidth 0',
                'DynamicVariables=1')
        ini.sec(f'Nav{i}Num', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Nav{i}Mark]', f'X={S(34)}', f'Y={S(y + 14)}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(10)}', f'FontColor=[#Nav{i}MarkCol]')
        ini.sec(f'Nav{i}Text', 'Meter=String', 'MeterStyle=sLabel', f'Text={t}', f'X={S(49)}', f'Y={S(y + 14)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(10.5)}',
                f'FontColor=[#Nav{i}Col]')
    ui.rule(ini, 'FootRule', 18, 452.5, SW - 36)
    ini.sec('FootNote', 'Meter=String', 'MeterStyle=sLabel', 'Text=SETUP CAN BE RUN AGAIN FROM X2UI SETTINGS', f'X={S(18)}', f'Y={S(469)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(9)}')
    v = []
    _, a = ui.button(ini, 'BtnBack', 632, 456, 'BACK', '[!CommandMeasure MeasureSetup "Back()"]', w=70, lit=False); v.append(a)
    _, a = ui.button(ini, 'BtnNext', 710, 456, 'CONTINUE', '[!CommandMeasure MeasureSetup "Next()"]', w=262, text_var='#NextText#'); v.append(a)
    c0 = 204
    cw = SW - 18 - c0
    # ---------------- step 1
    g = 'Group=Step1'
    ini.sec('S1Intro', 'Meter=String', 'MeterStyle=sText', 'Text=Welcome to X2UI. Before anything loads, setup checks that the pieces X2UI reads from are in place.',
            f'X={S(c0)}', f'Y={S(44)}', f'W={S(cw)}', f'H={S(20)}', 'ClipString=1', f'FontSize={ui.pt(13)}', g)
    for i in range(4):
        y = 72 + i * 52
        ui.box(ini, f'S1Card{i}', c0, y, cw, 46, extra=[g])
        shape_icon(ini, f'S1Ok{i}', CHECK, c0 + 12, y + 14, 18, '#BarZone2#', sw=2, extra=['Group=Step1 | S1Ok' + str(i)])
        shape_icon(ini, f'S1Bad{i}', WARN, c0 + 12, y + 14, 18, '#AlertColor#', sw=1.8, extra=['Group=Step1 | S1Bad' + str(i), 'Hidden=1'])
        ini.sec(f'S1Title{i}', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Chk{i}Title]', f'X={S(c0 + 40)}', f'Y={S(y + 8)}', f'FontSize={ui.pt(10)}', g)
        ini.sec(f'S1Text{i}', 'Meter=String', 'MeterStyle=sText', f'Text=[#Chk{i}Text]', f'X={S(c0 + 40)}', f'Y={S(y + 22)}', f'FontSize={ui.pt(13)}',
                'FontColor=#ValueColor#', f'W={S(cw - 150)}', f'H={S(20)}', 'ClipString=1', g)
    _, a = ui.button(ini, 'BtnRecheck', SW - 18 - 12 - 86, 72 + 2 * 52 + 8, 'RECHECK', '[!CommandMeasure MeasureSetup "Check()"]', w=86, group='Step1'); v.append(a)
    ini.sec('S1LangHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=LANGUAGE AND UNITS', f'X={S(c0)}', f'Y={S(286)}', f'FontSize={ui.pt(10)}', g)
    ui.rule(ini, 'S1LangRule', c0, 302.5, cw, group='Step1')
    for t, y in (('LANGUAGE', 312), ('UNITS', 346)):
        ini.sec(f'S1Lab{y}', 'Meter=String', 'MeterStyle=sLabel', f'Text={t}', f'X={S(c0)}', f'Y={S(y + 15)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}', g)
    # English is the only language in 4.0: one chip saying so, right-aligned with the units row under it
    _, a = ui.button(ini, 'BtnEnglish', SW - 18 - 80, 312, 'ENGLISH', '[]', w=80, group='Step1'); v.append(a)
    for i, (t, act) in enumerate((('°F', 'Units(\'e\')'), ('°C', 'Units(\'m\')'), ('12 H', 'Clock(12)'), ('24 H', 'Clock(24)'))):
        x = SW - 18 - 44 - (3 - i) * 52 - (6 if i < 2 else 0)
        _, a = ui.button(ini, f'BtnU{i}', x, 346, t, f'[!CommandMeasure MeasureSetup "{act}"]', w=44, group='Step1'); v.append(a)
        fix_key(ini, f'BtnU{i}Text', 'FontColor', f'[#BtnU{i}Col]'); v.append(f'BtnU{i}Col=#ChipOnText#')
    # ---------------- step 2
    g = 'Group=Step2'
    ini.sec('S2Head1', 'Meter=String', 'MeterStyle=sLabel', 'Text=WHAT TO LOAD', f'X={S(c0)}', f'Y={S(44)}', f'FontSize={ui.pt(10)}', g, 'Hidden=1')
    ui.rule(ini, 'S2Rule1', c0, 60.5, cw, group='Step2', hidden=1)
    for i, (t, m) in enumerate((('FULL SUITE', 'full'), ('GAME MODE', 'game'), ('PICK SKINS', 'pick'))):
        _, a = ui.button(ini, f'BtnLoad{m}', c0 + i * 98, 66, t, f'[!CommandMeasure MeasureSetup "Load(\'{m}\')"]', w=90, group='Step2', hidden=1); v.append(a)
        fix_key(ini, f'BtnLoad{m}Text', 'FontSize', ui.pt(10.5))
        fix_key(ini, f'BtnLoad{m}Text', 'FontColor', f'[#BtnLoad{m}Col]'); v.append(f'BtnLoad{m}Col=#ChipOffText#')
    ini.sec('S2Head2', 'Meter=String', 'MeterStyle=sLabel', 'Text=WHICH MONITOR', f'X={S(c0)}', f'Y={S(104)}', f'FontSize={ui.pt(10)}', g, 'Hidden=1')
    ui.box(ini, 'S2MonArea', c0, 122, cw, 236, extra=[g, 'Hidden=1'])
    for m in range(8):
        ini.sec(f'S2Mon{m}', 'Meter=Shape', f'X=[#Mon{m}X]', f'Y=[#Mon{m}Y]',
                f'Shape=Rectangle 0,0,[#Mon{m}W],[#Mon{m}H],{S(3)} | Fill Color [#Mon{m}Fill] | StrokeWidth {S(1.5)} | Stroke Color [#Mon{m}Stroke]', 'DynamicVariables=1',
                f'LeftMouseUpAction=[!CommandMeasure MeasureSetup "Pick({m + 1})"]', f'Group=Step2 | Mon{m}', 'Hidden=1')
        ini.sec(f'S2MonName{m}', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Mon{m}Name]', f'X=([#Mon{m}X]+{S(8)})', f'Y=([#Mon{m}Y]+{S(6)})', f'FontSize={ui.pt(9)}',
                'FontColor=#HeaderColor#', f'Group=Step2 | Mon{m}', 'Hidden=1')
        ini.sec(f'S2MonRes{m}', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Mon{m}Res]', f'X=([#Mon{m}X]+[#Mon{m}W]-{S(8)})', f'Y=([#Mon{m}Y]+[#Mon{m}H]-{S(18)})',
                'StringAlign=Right', f'FontSize={ui.pt(8)}', f'Group=Step2 | Mon{m}', 'Hidden=1')
        v += [f'Mon{m}{k}=0' for k in ('X', 'Y', 'W', 'H')] + [f'Mon{m}Fill=0,0,0,1', f'Mon{m}Stroke=#BoxColor#', f'Mon{m}Name=', f'Mon{m}Res=']
    ini.sec('S2Head3', 'Meter=String', 'MeterStyle=sLabel', 'Text=FIT', f'X={S(c0)}', f'Y={S(366)}', f'FontSize={ui.pt(10)}', g, 'Hidden=1')
    ini.sec('S2Det', 'Meter=String', 'MeterStyle=sLabel', 'Text=DETECTED', f'X={S(c0)}', f'Y={S(392)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}', g, 'Hidden=1')
    ini.sec('S2DetVal', 'Meter=String', 'MeterStyle=sValue', 'Text=#Detected#', f'X={S(SW - 18)}', f'Y={S(392)}', 'StringAlign=RightCenter', f'FontSize={ui.pt(13)}',
            'FontWeight=400', g, 'Hidden=1')
    ini.sec('S2Fit', 'Meter=String', 'MeterStyle=sLabel', 'Text=LAYOUT', f'X={S(c0)}', f'Y={S(420)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}', g, 'Hidden=1')
    ini.sec('S2FitVal', 'Meter=String', 'MeterStyle=sText', 'Text=#FitText#', f'X={S(SW - 18)}', f'Y={S(420)}', 'StringAlign=RightCenter', f'FontSize={ui.pt(12)}',
            'FontColor=#TertiaryColor#', g, 'Hidden=1')
    # ---------------- step 3
    g = 'Group=Step3'
    ini.sec('S3Intro', 'Meter=String', 'MeterStyle=sText', 'Text=Setup matched your HWiNFO readings to each panel. Check the counts; any reading can be changed later with EDIT SENSOR IDS in each panel\'s gear menu.',
            f'X={S(c0)}', f'Y={S(44)}', f'W={S(cw)}', f'H={S(40)}', 'ClipString=2', f'FontSize={ui.pt(13)}', g, 'Hidden=1')
    for i in range(8):
        y = 92 + i * 33
        ini.sec(f'S3Name{i}', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Sen{i}Name]', f'X={S(c0)}', f'Y={S(y + 15)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(10)}',
                g, 'Hidden=1')
        ini.sec(f'S3Text{i}', 'Meter=String', 'MeterStyle=sText', f'Text=[#Sen{i}Text]', f'X={S(c0 + 130)}', f'Y={S(y + 15)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(12)}', 'FontColor=#ValueColor#', f'W={S(320)}', f'H={S(18)}', 'ClipString=1', g, 'Hidden=1')
        ini.sec(f'S3Count{i}', 'Meter=String', 'MeterStyle=sValue', f'Text=[#Sen{i}Count]', f'X={S(SW - 18 - 80)}', f'Y={S(y + 15)}', 'StringAlign=RightCenter',
                f'FontSize={ui.pt(13)}', g, 'Hidden=1')
        ui.rule(ini, f'S3Rule{i}', c0, y + 32.5, cw, group='Step3', hidden=1)
    _, a = ui.button(ini, 'BtnDetect', c0, 362, 'AUTO-DETECT AGAIN', '[!CommandMeasure MeasureSetup "Detect()"]', group='Step3', hidden=1); v.append(a)
    # ---------------- step 4
    g = 'Group=Step4'
    ini.sec('S4Head1', 'Meter=String', 'MeterStyle=sLabel', 'Text=BROWSER', f'X={S(c0)}', f'Y={S(44)}', f'FontSize={ui.pt(10)}', g, 'Hidden=1')
    ini.sec('S4Lab1', 'Meter=String', 'MeterStyle=sLabel', 'Text=OPEN LINKS WITH', f'X={S(c0)}', f'Y={S(81)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}', g, 'Hidden=1')
    _, a = ui.button(ini, 'BtnBrowserDef', SW - 18 - 160 - 8 - 210, 66, 'YOUR DEFAULT BROWSER', '[!CommandMeasure MeasureSetup "Browser(\'\')"]', w=210, group='Step4', hidden=1)
    v.append(a)
    _, a = ui.button(ini, 'BtnBrowserPick', SW - 18 - 160, 66, 'CHOOSE ANOTHER', '[!CommandMeasure MeasureBrowser "Run"]', w=160, group='Step4', hidden=1); v.append(a)
    for b in ('BtnBrowserDef', 'BtnBrowserPick'):
        fix_key(ini, b + 'Text', 'FontColor', f'[#{b}Col]'); v.append(f'{b}Col=#ChipOffText#')
    ini.sec('S4Head2', 'Meter=String', 'MeterStyle=sLabel', 'Text=QUICK LAUNCH', f'X={S(c0)}', f'Y={S(104)}', f'FontSize={ui.pt(10)}', g, 'Hidden=1')
    ini.sec('S4Pick', 'Meter=String', 'MeterStyle=sLabel', 'Text=PICK IN ORDER  #PickText#', f'X={S(SW - 18)}', f'Y={S(104)}', 'StringAlign=Right', f'FontSize={ui.pt(10)}',
            g, 'Hidden=1')
    # the 36 built-in apps, six by six above the footer
    tw, th = (cw - 5 * 6) / 6, 49
    for k, (ic, nm, _) in enumerate(QL_OPTIONS):
        r, c = divmod(k, 6)
        x, y = c0 + c * (tw + 6), 120 + r * (th + 4)
        ini.sec(f'QL{k}', 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(tw - 1)},{S(th - 1)},{S(3)} | Fill Color [#QL{k}Fill] | StrokeWidth {S(1)} | Stroke Color [#QL{k}Stroke]',
                'DynamicVariables=1', f'LeftMouseUpAction=[!CommandMeasure MeasureSetup "Toggle({k + 1})"]', f'Group=Step4 | QLTile', 'Hidden=1')
        shape_icon(ini, f'QL{k}Icon', QL_ICONS[ic], x + tw / 2 - 9, y + 7, 18, f'[#QL{k}Col]', sw=1.6, extra=['Group=Step4', 'Hidden=1'])
        ini.sec(f'QL{k}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text={nm.upper()}', f'X={S(x + tw / 2)}', f'Y={S(y + 31)}', 'StringAlign=Center',
                f'FontSize={ui.pt(8)}', f'FontColor=[#QL{k}Col]', g, 'Hidden=1')
        ini.sec(f'QL{k}Order', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#QL{k}Ord]', f'X={S(x + tw - 6)}', f'Y={S(y + 4)}', 'StringAlign=Right',
                f'FontSize={ui.pt(8)}', 'FontColor=#TitleColor#', g, 'Hidden=1')
        v += [f'QL{k}Fill=0,0,0,1', f'QL{k}Stroke=#BoxColor#', f'QL{k}Col=#DimColor#', f'QL{k}Ord=']
    # ---------------- step 5
    g = 'Group=Step5'
    ini.sec('S5Intro', 'Meter=String', 'MeterStyle=sText', 'Text=Everything is set. Pick a theme and launch; positions are worked out from your monitor just before the skins load.',
            f'X={S(c0)}', f'Y={S(44)}', f'W={S(cw)}', f'H={S(40)}', 'ClipString=2', f'FontSize={ui.pt(13)}', g, 'Hidden=1')
    ini.sec('S5Head1', 'Meter=String', 'MeterStyle=sLabel', 'Text=THEME', f'X={S(c0)}', f'Y={S(92)}', f'FontSize={ui.pt(10)}', g, 'Hidden=1')
    import foundation
    tcw = (cw - 3 * 10) / 4
    for i, n in enumerate((2, 1, 3, 4)):          # Legacy first, then Patina
        name, c = foundation.THEMES[n]
        x = c0 + i * (tcw + 10)
        sw_ = [c['ThemePrimary1'], c['ThemePrimary2'], c['ThemePrimary3'], c['HeaderColor']]
        shapes = [f'Shape=Rectangle {S(.5)},{S(.5)},{S(tcw - 1)},{S(55)},{S(3)} | Fill Color [#Th{n}Fill] | StrokeWidth {S(1.5)} | Stroke Color [#Th{n}Stroke]']
        bw = (tcw - 20 - 9) / 4
        for j, col in enumerate(sw_):
            shapes.append(f'Shape{j + 2}=Rectangle {S(10 + j * (bw + 3))},{S(8)},{S(bw)},{S(20)} | Fill Color {col} | StrokeWidth 0')
        ini.sec(f'Th{n}', 'Meter=Shape', f'X={S(x)}', f'Y={S(110)}', *shapes, 'DynamicVariables=1', f'LeftMouseUpAction=[!CommandMeasure MeasureSetup "Theme({n})"]',
                g, 'Hidden=1')
        ini.sec(f'Th{n}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text={name.upper()}', f'X={S(x + 10)}', f'Y={S(36 + 110)}', f'FontSize={ui.pt(9)}',
                f'FontColor=[#Th{n}Col]', g, 'Hidden=1')
        v += [f'Th{n}Fill=0,0,0,1', f'Th{n}Stroke=#BoxColor#', f'Th{n}Col=#LabelColor#']
    ini.sec('S5Head2', 'Meter=String', 'MeterStyle=sLabel', 'Text=SUMMARY', f'X={S(c0)}', f'Y={S(180)}', f'FontSize={ui.pt(10)}', g, 'Hidden=1')
    ui.rule(ini, 'S5Rule', c0, 196.5, cw, group='Step5', hidden=1)
    for i in range(4):
        y = 204 + i * 22
        ini.sec(f'S5Lab{i}', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Sum{i}Name]', f'X={S(c0)}', f'Y={S(y + 10)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(10)}',
                g, 'Hidden=1')
        ini.sec(f'S5Val{i}', 'Meter=String', 'MeterStyle=sText', f'Text=[#Sum{i}Val]', f'X={S(SW - 18)}', f'Y={S(y + 10)}', 'StringAlign=RightCenter',
                f'FontSize={ui.pt(12)}', 'FontColor=#ValueColor#', g, 'Hidden=1')
    # radar map key: CARTO's map tiles need a free key, or they come back stamped "API key required"
    ini.sec('S5Head3', 'Meter=String', 'MeterStyle=sLabel', 'Text=RADAR MAP', f'X={S(c0)}', f'Y={S(306)}', f'FontSize={ui.pt(10)}', g, 'Hidden=1')
    ui.rule(ini, 'S5Rule3', c0, 322.5, cw, group='Step5', hidden=1)
    ini.sec('S5KeyLab', 'Meter=String', 'MeterStyle=sLabel', 'Text=CARTO MAP KEY', f'X={S(c0)}', f'Y={S(345)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(10)}',
            g, 'Hidden=1')
    kx, kw = c0 + 130, cw - 130 - 170
    ui.box(ini, 'S5KeyBox', kx, 330, kw, 30, group='Step5', hidden=1, extra=['LeftMouseUpAction=[!CommandMeasure MeasureInCarto "ExecuteBatch 1"]'])
    ini.sec('S5KeyText', 'Meter=String', 'MeterStyle=sText', 'Text=#CartoApiKey#', f'X={S(kx + 10)}', f'Y={S(345)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(12)}', 'FontColor=#ValueColor#', f'W={S(kw - 20)}', f'H={S(18)}', 'ClipString=1', 'DynamicVariables=1', g, 'Hidden=1')
    ini.sec('MeasureInCarto', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
            f'FontSize={ui.pt(12)}', 'UpdateDivider=-1', 'X2Box=S5KeyBox',
            f'Command1=[!WriteKeyValue Variables CartoApiKey "$UserInput$" "#@#WeatherVariables.inc"][!SetVariable CartoApiKey "$UserInput$"]'
            f'[!Refresh "{ROOT}\\Weather"][!UpdateMeter *][!Redraw]', comment='CARTO map key: typed over its box, saved where Weather reads it')
    _, a = ui.button(ini, 'BtnCartoGet', SW - 18 - 160, 330, 'GET A FREE KEY', '["https://carto.com/basemaps/apikey/"]', w=160, lit=False,
                     group='Step5', hidden=1); v.append(a)
    ini.sec('S5KeyHint', 'Meter=String', 'MeterStyle=sLabel', 'Text=FREE, NO APPROVAL WAIT. WITHOUT ONE THE RADAR MAP IS STAMPED "API KEY REQUIRED". CHANGE IT LATER IN WEATHER SETTINGS.',
            f'X={S(c0)}', f'Y={S(370)}', f'FontSize={ui.pt(8)}', f'W={S(cw)}', f'H={S(30)}', 'ClipString=2', g, 'Hidden=1')
    add_vars(ini, v + ['NextText=CONTINUE'] + [f'Nav{i}{k}' for i in range(5) for k in ('Fill=0,0,0,1', 'Mark=', 'MarkCol=#LabelColor#', 'Col=#LabelColor#')])
    ini.write('Skins/Setup/Setup.ini')
    names = [o[0] for o in QL_OPTIONS]
    opts = ',\n    '.join('{ i = "%s", n = "%s", p = [[%s]] }' % (ic, nm, p) for ic, nm, p in QL_OPTIONS)
    write_text('@Resources/Scripts/Add-Plugins.ps1', ADDPLUGINS_PS1)
    write_text('@Resources/Scripts/SetupView.lua', caps.lua(SETUP_LUA).replace('--OPTS--', opts).replace('--NAMES--', ', '.join(f'"{n}"' for n in names)))


ADDPLUGINS_PS1 = r'''# Add-Plugins.ps1 (X2UI 4): puts FrostedGlass and AppVolume in Rainmeter's plugin folder when they are missing, in the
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
'''

SETUP_LUA = r'''-- SetupView.lua (X2UI 4): the five setup steps.
local OPTS = {
    --OPTS--
}
local NAMES = { --NAMES-- }
local VARS, QLFILE, WX
local step, mode, monitor, theme, browser = 1, 'full', 1, 2, ''
local appsTouched, done = false, false   -- Apps step changed this run; LAUNCH ran (or Setup is only refreshing itself)
local RETURN                             -- the X2UI panels that were open when Setup opened (Closed() brings them back)
-- done with the list: deleted, or emptied where the delete fails (a cloud-synced folder can hold a new file open while it uploads it);
-- an empty list counts as none
local function dropReturn()
    if not os.remove(RETURN) then local f = io.open(RETURN, 'w'); if f then f:close() end end
end
local picks = { 1, 6, 2, 14, 16, 4, 3, 9, 7, 26 }   -- ... notepad, Module Bay
local sensors = 0
local STEPNAMES = { 'SYSTEM CHECK', 'LAYOUT', 'SENSORS', 'APPS', 'FINISH' }

local function v(k) return SKIN:GetVariable(k) or '' end
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local function str(m) local x = SKIN:GetMeasure(m); return x and x:GetStringValue() or '' end
-- monitor geometry in the units skins are placed in (Rainmeter 4.5 and 5.0, X2uiScreen.lua)
local function SCR() if not X2Screen then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiScreen.lua'))) end return X2Screen end
local function scr(k) return SCR().get(k) end
local function num(m) local x = SKIN:GetMeasure(m); return x and x:GetValue() or 0 end
local function chip(name, lit) set(name .. 'Fill', lit and '#ChipOnFill#' or '#ChipOffFill#'); set(name .. 'Col', lit and '#ChipOnText#' or '#ChipOffText#') end
local function wv(k, val, file) SKIN:Bang('!WriteKeyValue', 'Variables', k, tostring(val), file or VARS) end

local function save() wv('SetupStep', step); wv('SetupMode', mode); wv('SetupMonitor', monitor); wv('SetupPicks', table.concat(picks, ',')) end

local function maxPicks() return 36 end   -- Quick Launch holds up to 36, in rows (perRow below)
local function perRow() return (scr('WORKAREAWIDTH@' .. monitor) or 1920) < 1400 and 6 or 9 end

-- ---------------------------------------------------------------- step 1
function Check()
    local ver = str('MeasureRMVersion'); if ver == '' then ver = str('MeasureRMVersion2') end
    local okRM = true
    local maj, mi = ver:match('^(%d+)%.(%d+)')
    if maj then okRM = tonumber(maj) > 4 or (tonumber(maj) == 4 and tonumber(mi) >= 5) end
    set('Chk0Title', 'RAINMETER'); set('Chk0Text', (ver ~= '' and ('Version ' .. ver) or 'Installed') .. (okRM and '' or ': 4.5 or later is needed'))
    local hw = num('MeasureHWiNFO') > 0
    set('Chk1Title', 'HWINFO64'); set('Chk1Text', hw and 'Running' or 'Not running. Start HWiNFO64 (sensors-only mode is fine)')
    local gadget = str('MeasureGadget') ~= ''
    set('Chk2Title', 'HWINFO GADGET OUTPUT')
    set('Chk2Text', gadget and 'On' or 'Not turned on. In HWiNFO open Sensor Settings, HWiNFO Gadget, tick Enable reporting to Gadget')
    set('Chk3Title', 'SENSORS FOUND'); set('Chk3Text', sensors > 0 and (sensors .. ' readings available') or (gadget and 'Counting...' or 'None yet'))
    for i, ok in ipairs({ okRM, hw, gadget, sensors > 0 }) do
        SKIN:Bang(ok and '!ShowMeterGroup' or '!HideMeterGroup', 'S1Ok' .. (i - 1))
        SKIN:Bang(ok and '!HideMeterGroup' or '!ShowMeterGroup', 'S1Bad' .. (i - 1))
        if step ~= 1 then SKIN:Bang('!HideMeterGroup', 'S1Ok' .. (i - 1)); SKIN:Bang('!HideMeterGroup', 'S1Bad' .. (i - 1)) end
    end
    if gadget and sensors == 0 then SKIN:Bang('!CommandMeasure', 'MeasureList', 'Run') end
end

function ListDone()
    local out = str('MeasureList'); sensors = 0
    for line in out:gmatch('[^\r\n]+') do if line:match('^%d+\t') then sensors = sensors + 1 end end
    Check(); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

function Units(u) wv('Units', u, WX); set('Units', u); show() end
function Clock(h)
    if h == 24 then wv('ClockFmt', '%H:%M'); wv('AmPmFmt', '') else wv('ClockFmt', '%#I:%M'); wv('AmPmFmt', '%p') end
    set('Hour24', h == 24 and '1' or '0'); show()
end

-- ---------------------------------------------------------------- step 2
local function monitors()
    -- every monitor once (the numbering can have gaps), in placement units, with its physical size: X2uiScreen.lua
    return SCR().monitors()
end

local function layoutStep()
    local ms = monitors()
    local x0, y0, x1, y1 = 1e9, 1e9, -1e9, -1e9
    for _, m in ipairs(ms) do x0 = math.min(x0, m.x); y0 = math.min(y0, m.y); x1 = math.max(x1, m.x + m.w); y1 = math.max(y1, m.y + m.h) end
    local aw, ah, ax, ay = 568 - 40, 236 - 40, 204 + 20, 122 + 20
    local k = math.min(aw / math.max(1, x1 - x0), ah / math.max(1, y1 - y0))
    local ox = ax + (aw - (x1 - x0) * k) / 2
    local oy = ay + (ah - (y1 - y0) * k) / 2
    for i = 0, 7 do
        local m = ms[i + 1]
        if m and step == 2 then
            set('Mon' .. i .. 'X', string.format('(%.1f*#Scale#)', ox + (m.x - x0) * k)); set('Mon' .. i .. 'Y', string.format('(%.1f*#Scale#)', oy + (m.y - y0) * k))
            set('Mon' .. i .. 'W', string.format('(%.1f*#Scale#)', m.w * k - 4)); set('Mon' .. i .. 'H', string.format('(%.1f*#Scale#)', m.h * k - 4))
            set('Mon' .. i .. 'Name', m.idx .. ((m.x == 0 and m.y == 0) and '  PRIMARY' or ''))
            set('Mon' .. i .. 'Res', m.pw .. ' ' .. string.char(120) .. ' ' .. m.ph)       -- the monitor's real resolution
            set('Mon' .. i .. 'Fill', (m.idx == monitor) and '#TitleColor#,30' or '#BoxColor#,25')
            set('Mon' .. i .. 'Stroke', (m.idx == monitor) and '#TitleColor#' or '#BoxColor#')
            SKIN:Bang('!ShowMeterGroup', 'Mon' .. i)
        else
            SKIN:Bang('!HideMeterGroup', 'Mon' .. i)
        end
    end
    local W = scr('WORKAREAWIDTH@' .. monitor) or 1920
    local H = scr('WORKAREAHEIGHT@' .. monitor) or 1080
    -- shown as the monitor's real resolution, and the scale panels will really have on it (Rainmeter 5.0 enlarges skins
    -- by the Windows display scaling: k physical pixels per placement unit)
    local k, sw, sh = SCR().k(monitor)
    sw = sw or scr('SCREENAREAWIDTH@' .. monitor) or W
    sh = sh or scr('SCREENAREAHEIGHT@' .. monitor) or H
    local g = function(a, b) while b ~= 0 do a, b = b, a % b end return a end
    local d = g(sw, sh)
    local r = (sw / d) .. ':' .. (sh / d)
    if math.abs(sw / sh - 32 / 9) < 0.05 then r = '32:9' elseif math.abs(sw / sh - 21 / 9) < 0.08 then r = '21:9' elseif math.abs(sw / sh - 16 / 9) < 0.02 then r = '16:9' end
    set('Detected', sw .. ' x ' .. sh .. '  ' .. v('Dot') .. '  ' .. r)
    local best, s = X2Deploy.plan(W, H)
    local nice = { WIDE = 'WIDE', COLUMNS = 'COLUMNS', S1536 = 'COMPACT', S1366 = 'COMPACT', S1280 = 'COMPACT', S800 = 'MINIMAL' }
    set('FitText', (nice[best] or best) .. '  ' .. v('Dot') .. '  SCALE ' .. string.format('%.2f', s * k) .. ((best:sub(1, 1) == 'S') and '  ' .. v('Dot') .. '  SOME PANELS LEFT OFF' or ''))
    chip('BtnLoadfull', mode == 'full'); chip('BtnLoadgame', mode == 'game'); chip('BtnLoadpick', mode == 'pick')
end

function Load(m) mode = m; save(); show() end
function Pick(n) local m = monitors()[n]; if m then monitor = m.idx end; save(); show() end

-- ---------------------------------------------------------------- step 3

local function count(ids)
    local c = 0
    for _, k in ipairs(ids) do if v(k) ~= '' then c = c + 1 end end
    return c
end

local function sensorsStep()
    local rows = {}
    local cpu = { 'CPUTempID', 'CPUTemp2ID', 'CPUTemp3ID', 'CPUStat1ID', 'CPUStat2ID', 'CPUStat3ID', 'CPUMultID', 'CPUiGPUID' }
    local gpu = { 'GPUTempID', 'GPUTemp2ID', 'GPUTemp3ID' }
    for s = 1, 10 do gpu[#gpu + 1] = 'GPUStat' .. s .. 'ID' end
    local crit, fans, volts = {}, {}, {}
    for k = 1, 13 do crit[#crit + 1] = 'CritTemp' .. k end
    for k = 1, @FANS@ do fans[#fans + 1] = 'FanSlot' .. k end
    for k = 1, @RAILS@ do volts[#volts + 1] = 'VoltSlot' .. k end
    local frames = { 'FrFpsID', 'FrLowID', 'FrFtID', 'FrGpuBusyID', 'FrDispID', 'FrPresID', 'FrCpuBusyID', 'FrLatID' }
    local drives = 0
    for k = 1, @DRIVES@ do if v('Drive' .. k .. 'Letter') ~= '' then drives = drives + 1 end end
    rows = {
        { 'CPU', 'Load, clock, power, voltage and chips', count(cpu) .. ' / ' .. #cpu },
        { 'GPU', 'Load, temperatures, clocks, power, VRAM', count(gpu) .. ' / ' .. #gpu },
        { 'CRITICAL TEMPS', 'CPU, GPU, coolant, board, VRM, drives ...', count(crit) .. ' / 13' },
        { 'FANS', 'Every fan, pump and flow sensor (turning ones first)', tostring(count(fans)) },
        { 'VOLTAGES', 'Every rail: Vcore, +12V, +5V, +3.3V, VBAT ...', tostring(count(volts)) },
        { 'DRIVES', drives > 0 and 'Every fixed drive, found by the Drives panel' or 'Found when the Drives panel opens', drives > 0 and tostring(drives) or '-' },
        { 'NETWORK', 'Best adapter (Windows)', '1' },
        { 'FRAMES', count(frames) > 0 and 'PresentMon readings found' or 'No PresentMon readings (HWiNFO: enable PresentMon)', count(frames) .. ' / ' .. #frames },
    }
    for i, r in ipairs(rows) do set('Sen' .. (i - 1) .. 'Name', r[1]); set('Sen' .. (i - 1) .. 'Text', r[2]); set('Sen' .. (i - 1) .. 'Count', r[3]) end
end

function Detect()
    save(); wv('SetupDetected', 1); set('SetupDetected', '1')
    SKIN:Bang('!SetOption', 'BtnDetectText', 'Text', 'DETECTING...'); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
    SKIN:Bang('!CommandMeasure', 'MeasureImport', 'Run')
end
-- X2uiDetect.lua has written every sensor setting (the same rules the panels' AUTO-DETECT uses): show them
function Detected() SKIN:Bang('!Refresh') end

-- ---------------------------------------------------------------- step 4
local function appsStep()
    local order = {}
    for i, k in ipairs(picks) do order[k] = i end
    for k = 1, #OPTS do
        local o = order[k]
        set('QL' .. (k - 1) .. 'Fill', o and '#TitleColor#,30' or '0,0,0,1')
        set('QL' .. (k - 1) .. 'Stroke', o and '#TitleColor#' or '#BoxColor#')
        set('QL' .. (k - 1) .. 'Col', o and '#ControlColor#' or '#DimColor#')
        set('QL' .. (k - 1) .. 'Ord', o and tostring(o) or '')
    end
    set('PickText', #picks .. ' / ' .. maxPicks())
    chip('BtnBrowserDef', browser == ''); chip('BtnBrowserPick', browser ~= '')
end

function Toggle(k)
    appsTouched = true
    for i, p in ipairs(picks) do if p == k then table.remove(picks, i); save(); show(); return end end
    if #picks < maxPicks() then picks[#picks + 1] = k end
    save(); show()
end

function Browser(path) appsTouched = true; browser = path or ''; wv('BrowserPath', browser); show() end
function BrowserPicked() local p = str('MeasureBrowser'); if p ~= '' then Browser(p) end end

-- UTF-8 (this script runs in Unicode mode) -> UTF-16 LE, so a program path with accented letters stays intact in Apps.inc
local function utf16(s)
    local o, i, n = {}, 1, #s
    while i <= n do
        local c, cp, len = s:byte(i), 0, 1
        local function cont(j) return (s:byte(i + j) or 128) % 64 end
        if c < 128 then cp = c
        elseif c >= 240 then cp, len = (c % 8) * 262144 + cont(1) * 4096 + cont(2) * 64 + cont(3), 4
        elseif c >= 224 then cp, len = (c % 16) * 4096 + cont(1) * 64 + cont(2), 3
        elseif c >= 192 then cp, len = (c % 32) * 64 + cont(1), 2
        else cp = 65533 end
        if cp >= 65536 then
            cp = cp - 65536
            local hi, lo = 55296 + math.floor(cp / 1024), 56320 + cp % 1024
            o[#o + 1] = string.char(hi % 256, math.floor(hi / 256), lo % 256, math.floor(lo / 256))
        else
            o[#o + 1] = string.char(cp % 256, math.floor(cp / 256))
        end
        i = i + len
    end
    return table.concat(o)
end

local function writeApps()
    local f = io.open(QLFILE, 'wb')
    if not f then return end
    local lines = { '[Variables]', '; X2UI Quick Launch apps (written by setup). QL<n>Icon: ' .. table.concat(NAMES, ', '), 'QLCount=' .. #picks,
                    'QLPerRow=' .. perRow(), 'QLBayAdded=1' }
    for i, k in ipairs(picks) do
        local o = OPTS[k]
        local p = o.p
        if o.i == 'browser' and browser ~= '' then p = browser end
        if o.i == 'fan' then p = '#CURRENTPATH#Apps.inc' end
        lines[#lines + 1] = 'QL' .. i .. 'Icon=' .. o.i
        lines[#lines + 1] = 'QL' .. i .. 'IconN=' .. (k - 1)
        lines[#lines + 1] = 'QL' .. i .. 'Name=' .. o.n
        lines[#lines + 1] = 'QL' .. i .. 'Path=' .. p
    end
    local text = table.concat(lines, '\r\n') .. '\r\n'
    f:write('\255\254' .. utf16(text)); f:close()
end

-- ---------------------------------------------------------------- step 5
local THEMES = { 'Patina', 'Legacy', 'Graphite', 'Phosphor' }   -- by theme number
local function finishStep()
    for n = 1, 4 do
        set('Th' .. n .. 'Fill', n == theme and '#TitleColor#,30' or '0,0,0,1'); set('Th' .. n .. 'Stroke', n == theme and '#TitleColor#' or '#BoxColor#')
        set('Th' .. n .. 'Col', n == theme and '#TitleColor#' or '#LabelColor#')
    end
    local W = scr('WORKAREAWIDTH@' .. monitor) or 1920
    local H = scr('WORKAREAHEIGHT@' .. monitor) or 1080
    local _, s = X2Deploy.plan(W, H)
    local what = (mode == 'full') and 'Full suite' or ((mode == 'game') and 'Game mode' or 'Master Control (pick the rest yourself)')
    set('Sum0Name', 'LOAD'); set('Sum0Val', what .. ' on monitor ' .. monitor .. '  ' .. v('Dot') .. '  scale ' .. string.format('%.2f', s))
    set('Sum1Name', 'SENSORS'); set('Sum1Val', sensors .. ' HWiNFO readings')
    set('Sum2Name', 'APPS'); set('Sum2Val', ((browser == '') and 'Default browser' or 'Chosen browser') .. '  ' .. v('Dot') .. '  ' .. #picks .. ' Quick Launch buttons')
    set('Sum3Name', 'UNITS'); set('Sum3Val', 'English  ' .. v('Dot') .. '  ' .. ((v('Units') == 'm') and (v('Deg') .. 'C') or (v('Deg') .. 'F')) .. '  ' .. v('Dot') .. '  ' .. ((v('Hour24') == '1') and '24 h' or '12 h'))
end

function Theme(n) theme = n; wv('Theme', n); wv('UserTheme', 0); show() end

-- ---------------------------------------------------------------- navigation
-- a fresh install reaching step 3: detect once by itself (HWiNFO has to be running)
function autoDetect()
    if v('SetupDetected') ~= '1' and v('CPUTempID') == '' and v('GPUTempID') == '' and num('MeasureHWiNFO') > 0 then Detect() end
end

function show()
    for i = 1, 5 do
        SKIN:Bang(i == step and '!ShowMeterGroup' or '!HideMeterGroup', 'Step' .. i)
        local p = 'Nav' .. (i - 1)
        set(p .. 'Fill', i == step and '#ChipOnFill#' or '0,0,0,1')
        set(p .. 'Mark', i < step and 'OK' or tostring(i))
        set(p .. 'MarkCol', i == step and '#TitleColor#' or (i < step and '#BarZone2#' or '#LabelColor#'))
        set(p .. 'Col', i == step and '#ChipOnText#' or (i < step and '#HeaderColor#' or '#LabelColor#'))
    end
    set('StepText', tostring(step))
    set('NextText', step == 5 and 'LAUNCH X2UI' or 'CONTINUE')
    chip('BtnBack', step > 1); chip('BtnNext', true)
    chip('BtnEnglish', true); chip('BtnRecheck', true); chip('BtnDetect', true)
    chip('BtnU0', v('Units') ~= 'm'); chip('BtnU1', v('Units') == 'm'); chip('BtnU2', v('Hour24') ~= '1'); chip('BtnU3', v('Hour24') == '1')
    if step == 1 then Check() end
    layoutStep()
    if step == 3 then sensorsStep(); autoDetect() end
    if step == 4 then appsStep() end
    if step == 5 then finishStep() end
    SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

function Back() if step > 1 then step = step - 1; save(); show() end end

function Next()
    if step < 5 then step = step + 1; save(); show(); return end
    local first = v('SetupDone') ~= '1'   -- a first setup lays every panel out as designed (ROWS: DEFAULT)
    -- Quick Launch's apps: written on a first setup, or when the Apps step was changed; otherwise Apps.inc (and every name
    -- and path edited in X2ui Settings since) stays as it is
    if first or appsTouched then writeApps() end
    done = true; dropReturn()
    wv('SetupStep', 1); wv('SetupDone', 1)
    if mode == 'pick' then
        SKIN:Bang('!ActivateConfig', SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\Master Control', 'Master Control.ini')
        SKIN:Bang('!Manage', 'Skins')
    else
        X2Deploy.launch(monitor, mode, v('ModuleChoice'), first)
    end
    SKIN:Bang('!DeactivateConfig')
end

-- the X2UI panels open when Setup opens, from Rainmeter.ini (Active=n: the n-th .ini in the folder). Written once: when Setup
-- reloads itself to fit the screen they are already closed, and the list from the first load is kept
local function remember()
    local f = io.open(RETURN, 'r'); if f then local t = f:read('*a'); f:close(); if t:match('%S') then return end end
    local h = io.open(SKIN:ReplaceVariables('#SETTINGSPATH#Rainmeter.ini'), 'rb'); if not h then return end
    local t = h:read('*a'); h:close()
    if t:sub(1, 2) == '\255\254' then t = t:sub(3):gsub('(.)%z', '%1') end
    local root = (SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\'):lower()
    local me = SKIN:ReplaceVariables('#CURRENTCONFIG#'):lower()
    local list, sec = {}, nil
    for line in t:gmatch('[^\r\n]+') do
        local s = line:match('^%[(.+)%]%s*$')
        if s then sec = s
        elseif sec and sec:lower():sub(1, #root) == root and sec:lower() ~= me then
            local a = tonumber(line:match('^%s*Active%s*=%s*(%d+)'))
            if a and a > 0 then
                -- only panels that exist (Rainmeter.ini can still list configs of an older X2UI that are gone)
                local file = SKIN:ReplaceVariables('#SKINSPATH#') .. sec .. '\\' .. (sec:match('([^\\]+)$') or sec) .. '.ini'
                local e = io.open(file, 'rb')
                if e then e:close(); list[#list + 1] = sec end
            end
        end
    end
    if #list == 0 then return end
    local w = io.open(RETURN, 'w'); if not w then return end
    w:write(table.concat(list, '\n'), '\n'); w:close()
end

-- Setup closed without LAUNCH (its close button, Rainmeter's menu): the panels it closed come back, each where it was
function Closed()
    if done then return end
    local f = io.open(RETURN, 'r'); if not f then return end
    for c in f:lines() do
        if c ~= '' then SKIN:Bang('!ActivateConfig', c, (c:match('([^\\]+)$') or c) .. '.ini') end
    end
    f:close(); dropReturn()
end

-- The .rmskin leaves Rmskin.txt behind (installer.py): Rainmeter's installer has just moved the X2UI that was here to
-- Skins\@Backup. X2ui-Update.ps1 -Restore brings your own files back from there and deletes the note; Setup loads again
-- with them if there were any. While the note is still there it does not, so this cannot loop.
local function justInstalled()
    local f = io.open(SKIN:ReplaceVariables('#@#Rmskin.txt'), 'rb'); if not f then return false end
    f:close(); return true
end
function BringBack()
    if done then return end     -- Setup is about to reload to fit the screen, which would stop it halfway: the next load does it
    if justInstalled() then SKIN:Bang('!CommandMeasure', 'MeasureRestore', 'Run') end
end
function BroughtBack()
    if not done and not justInstalled() and str('MeasureRestore'):find('RESTORED', 1, true) then done = true; SKIN:Bang('!Refresh') end
end

function Initialize()
    -- Setup runs on its own: X2UI's other skins close (after a reinstall Rainmeter brings back the ones that were open), and
    -- the last step opens the chosen layout. Skins that are not X2UI's are left alone.
    RETURN = SKIN:ReplaceVariables('#@#SetupReturn.txt')
    remember()
    SKIN:Bang('!DeactivateConfigGroup', 'X2ui')
    dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiDeploy.lua')))
    VARS = SKIN:ReplaceVariables('#@#Variables.inc')
    WX = SKIN:ReplaceVariables('#@#WeatherVariables.inc')
    QLFILE = SKIN:ReplaceVariables('#ROOTCONFIGPATH#Skins\\Quick Launch\\Apps.inc')
    step = tonumber(v('SetupStep')) or 1; if step < 1 or step > 5 then step = 1 end
    mode = (v('SetupMode') ~= '') and v('SetupMode') or 'full'
    monitor = tonumber(v('SetupMonitor')) or 1
    theme = tonumber(v('Theme')) or 2
    browser = v('BrowserPath')
    if v('SetupPicks') ~= '' then picks = {}; for n in v('SetupPicks'):gmatch('%d+') do picks[#picks + 1] = tonumber(n) end end
    -- centre on the primary monitor
    local W, H = scr('WORKAREAWIDTH') or 1920, scr('WORKAREAHEIGHT') or 1080
    -- Setup's size: SetupScale, or smaller where the screen needs it (written to SetupFit, then Setup reloads once)
    local want = tonumber(v('SetupScale')) or 1.25
    want = math.floor(math.min(want, 0.96 * W / 990, 0.92 * H / 504) * 100) / 100
    if math.abs((tonumber(v('SetupFit')) or 0) - want) > 0.005 then
        SKIN:Bang('!WriteKeyValue', 'Variables', 'SetupFit', string.format('%.2f', want), VARS)
        done = true                       -- a refresh, not a close: the panels stay closed
        SKIN:Bang('!Refresh')
        return
    end
    local s = tonumber(SKIN:ReplaceVariables('#Scale#')) or 1
    SKIN:Bang('!SnapEdges', '0')
    SKIN:Bang('!Move', tostring(math.floor((scr('WORKAREAX') or 0) + (W - 990 * s) / 2)),
        tostring(math.floor((scr('WORKAREAY') or 0) + (H - 504 * s) / 2)))
    show()
end

function Update() if step == 1 then Check() end; if step == 3 then autoDetect() end return 0 end
'''


# ======================================================================================= RESIZE
RESIZABLE = {   # config: (width var or None, height var or None, min w, min h)
    'Master Control': ('MCW', 'MCH', 260, 300), 'Critical Monitoring': ('CritW', 'CritH', 575, 600), 'CPU': ('CPUW', 'CPUH', 1500, 508), 'GPU': ('GPUW', 'GPUH', 1500, 508), 'Fan Monitoring': ('FansW', 'FansH', 900, 140), 'Voltage Monitoring': ('VoltW', 'VoltH', 900, 140),
    'Drives': ('DrivesW', 'DrivesH', 900, 166), 'Network Monitoring': ('NetW', 'NetH', 591, 300), 'System Info': ('InfoW', 'InfoH', 1300, 170),
    'Quick Launch': ('QLW', 'QLH', 389, 120), 'Weather': ('WxW', 'WxH', 591, 450),
    'Clock': ('ClockW', 'ClockH', 300, 300), 'Calendar': ('CalW', 'CalH', 300, 300), 'News': ('NewsW', 'NewsH', 300, 300),
    'Music': ('MusicW', 'MusicH', 300, 300), 'Process Monitoring': ('ProcW', 'ProcH', 300, 300),
    'History': ('HistW', 'HistH', 300, 300), 'Frames': ('FramesW', 'FramesH', 900, 300), 'Local AI': ('FramesW', 'FramesH', 900, 300),
}


ZOOMABLE = {   # panels resized by a zoom (aspect ratio locked) instead of width / height; none at the moment
}


def resize():
    ini = Ini('X2UI resize mode\nOpened from a panel\'s gear menu (ResizeTarget in Variables.inc). It covers the panel\'s monitor (dimmed) and shows the\n'
              'panel\'s outline. Click an edge to select it, then click anywhere on the screen to move that edge there (or just click\n'
              'outside the panel: the nearest edge moves to the click). The numbers in the middle change it in 10 px steps or by typing.\n'
              'CPU and GPU keep their shape: they are resized by their own zoom (CPUZoom / GPUZoom). Right-click or CANCEL leaves without saving.')
    skin_head(ini, 'Resize', 600, 400,
              extra_vars=['MonW=600', 'MonH=400', 'PX=0', 'PY=0', 'PW=600', 'PH=400', 'BW=600', 'BH=400', 'WVal=0', 'HVal=0', 'WLab=WIDTH', 'ShowW=1', 'ShowH=1',
                          'WX=0', 'WY=0', 'HX=0', 'HY=0', 'BX=0', 'BY=0', 'Target=', 'Hint=', 'HintX=0', 'HintY=0', 'HintAlign=Center',
                          'EL=0,0,0,1', 'ER=0,0,0,1', 'ET=0,0,0,1', 'EB=0,0,0,1', 'HideLR=0', 'HideTB=0', 'EG=7', 'CMinusW=#ControlColor#'])
    ini.sec('MeasureResize', 'Measure=Script', 'ScriptFile=#@#Scripts\\ResizeMode.lua')
    for k in ('W', 'H'):
        ini.sec(f'MeasureIn{k}', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
                f'FontSize={ui.pt(14)}', 'StringAlign=Center', 'InputNumber=1', 'InputLimit=5', f'DefaultValue=#{k}Val#', 'DynamicVariables=1',
                'UpdateDivider=-1', f'X2Box=Val{k}Box', f'Command1=[!CommandMeasure MeasureResize "Set(\'{k}\', $UserInput$)"]')
    # the whole monitor, dimmed: clicks here move the selected edge
    ini.sec('MeterCatch', 'Meter=Shape', 'Shape=Rectangle 0,0,#MonW#,#MonH# | Fill Color 0,0,0,120 | StrokeWidth 0', 'DynamicVariables=1',
            'LeftMouseUpAction=[!CommandMeasure MeasureResize "Click($MouseX$, $MouseY$)"]', 'RightMouseUpAction=[!CommandMeasure MeasureResize "Cancel()"]',
            'MouseActionCursorName=Cross')
    # the panel's footprint at its new size, opaque, outlined in the title colour
    ini.sec('MeterBack', 'Meter=Shape', 'X=#PX#', 'Y=#PY#',
            f'Shape=Rectangle 0,0,#PW#,#PH#,{S(8)} | Fill Color #BGColor#,255 | StrokeWidth 0',
            f'Shape2=Rectangle {S(1)},{S(1)},(#PW#-{S(2)}),(#PH#-{S(2)}),{S(8)} | Fill Color #PanelColor#,120 | StrokeWidth {S(2)} | Stroke Color #TitleColor#',
            'DynamicVariables=1', 'RightMouseUpAction=[!CommandMeasure MeasureResize "Cancel()"]',
            # mouse variables are relative to the meter: add the panel's position to get overlay coordinates
            'LeftMouseUpAction=[!CommandMeasure MeasureResize "Click($MouseX$ + #PX#, $MouseY$ + #PY#)"]', 'MouseActionCursorName=Cross')
    # edges: click to select (lit), then click anywhere
    eg = '(#EG#*#Scale#)'
    for e, x, y, w, h, hid, cur, tip in (
            ('L', f'(#PX#-{eg})', '#PY#', f'(2*{eg})', '#PH#', 'HideLR', 'SizeWE', 'left'),
            ('R', f'(#PX#+#PW#-{eg})', '#PY#', f'(2*{eg})', '#PH#', 'HideLR', 'SizeWE', 'right'),
            ('T', '#PX#', f'(#PY#-{eg})', '#PW#', f'(2*{eg})', 'HideTB', 'SizeNS', 'top'),
            ('B', '#PX#', f'(#PY#+#PH#-{eg})', '#PW#', f'(2*{eg})', 'HideTB', 'SizeNS', 'bottom')):
        ini.sec(f'Edge{e}', 'Meter=Shape', f'X={x}', f'Y={y}', f'Shape=Rectangle 0,0,{w},{h},{S(3)} | Fill Color #E{e}# | StrokeWidth 0',
                'DynamicVariables=1', f'Hidden=#{hid}#', f'MouseActionCursorName={cur}.cur',   # @Resources\\Cursors (cursors.py)
                f'LeftMouseUpAction=[!CommandMeasure MeasureResize "Select(\'{e}\')"]', f'ToolTipText=Select the {tip} edge, then click where it should go')
    ini.sec('MeterTarget', 'Meter=String', 'MeterStyle=sLabel', 'Text=RESIZE  ·  #Target#', f'X=(#PX#+{S(18)})', f'Y=(#PY#+{S(14)})', f'FontSize={ui.pt(10)}',
            'InlinePattern2=(?<=  ·  ).*$', 'InlineSetting2=Color | #TitleColor#', 'DynamicVariables=1')
    ini.sec('MeterHint', 'Meter=String', 'MeterStyle=sLabel', 'Text=#Hint#', 'X=#HintX#', 'Y=#HintY#', 'StringAlign=#HintAlign#', f'FontSize={ui.pt(10)}',
            'FontColor=#ValueColor#', 'AntiAlias=1', 'DynamicVariables=1',
            'InlinePattern2=(LEFT|RIGHT|TOP|BOTTOM) EDGE', 'InlineSetting2=Color | #TitleColor#')
    v = []
    for k, lab in (('W', '#WLab#'), ('H', 'HEIGHT')):
        hid = f'(#Show{k}#=0)'
        X = lambda off: f'(#PX#+(#{k}X#+{off})*#Scale#)'
        Y = lambda off: f'(#PY#+(#{k}Y#+{off})*#Scale#)'
        ini.sec(f'Lab{k}', 'Meter=String', 'MeterStyle=sLabel', f'Text={lab}', f'X={X(0)}', f'Y={Y(15)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}',
                f'Hidden={hid}', 'DynamicVariables=1')
        for nm, off, t, d in ((f'Minus{k}', 60, '−', -10), (f'Plus{k}', 182, '+', 10)):
            _, a = ui.button(ini, nm, 0, 0, t, f'[!CommandMeasure MeasureResize "Step(\'{k}\', {d})"]', w=30, hidden=hid, lit=False); v.append(a)
            fix_key(ini, nm, 'X', X(off)); fix_key(ini, nm, 'Y', Y(0)); fix_key(ini, nm + 'Text', 'X', X(off + 15)); fix_key(ini, nm + 'Text', 'Y', Y(15))
        sc = [f'MouseScrollUpAction=[!CommandMeasure MeasureResize "Step(\'{k}\', 10)"]', f'MouseScrollDownAction=[!CommandMeasure MeasureResize "Step(\'{k}\', -10)"]']
        ini.sec(f'Val{k}Box', 'Meter=Shape', f'X={X(96)}', f'Y={Y(0)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(79)},{S(29)},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#', 'DynamicVariables=1',
                f'Hidden={hid}', f'LeftMouseUpAction=[!UpdateMeasure MeasureIn{k}][!CommandMeasure MeasureIn{k} "ExecuteBatch 1"]', *sc, 'ToolTipText=Click to type, scroll to change')
        ini.sec(f'Val{k}', 'Meter=String', 'MeterStyle=sValue', f'Text=#{k}Val#', f'X={X(136)}', f'Y={Y(15)}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(14)}',
                f'Hidden={hid}', 'DynamicVariables=1')
    for nm, off, t, w, lit, act in (('BtnCancel', 0, 'CANCEL', 84, False, 'Cancel()'), ('BtnDone', 92, 'COMPLETE', 112, True, 'Complete()')):
        _, a = ui.button(ini, nm, 0, 0, t, f'[!CommandMeasure MeasureResize "{act}"]', w=w, lit=lit); v.append(a)
        fix_key(ini, nm, 'X', f'(#PX#+(#BX#+{off})*#Scale#)'); fix_key(ini, nm, 'Y', '(#PY#+(#BY#)*#Scale#)')
        fix_key(ini, nm + 'Text', 'X', f'(#PX#+(#BX#+{off + w / 2})*#Scale#)'); fix_key(ini, nm + 'Text', 'Y', '(#PY#+(#BY#+15)*#Scale#)')
    add_vars(ini, v)
    ini.write('Skins/Resize/Resize.ini')
    table = ',\n    '.join(f'["{k}"] = {{ w = {repr(a) if a else "nil"}, h = {repr(b) if b else "nil"}, minw = {c}, minh = {d} }}'.replace("'", '"')
                           for k, (a, b, c, d) in RESIZABLE.items())
    if ZOOMABLE:
        table += ',\n    ' + ',\n    '.join(f'["{k}"] = {{ zoom = "{z}", bw = {w}, bh = {h} }}' for k, (z, w, h) in ZOOMABLE.items())
    write_text('@Resources/Scripts/ResizeMode.lua', RESIZE_LUA.replace('--TABLE--', table))


RESIZE_LUA = r"""-- ResizeMode.lua (X2UI 4): resize a panel. The overlay covers the panel's monitor; the panel's outline sits where the panel is.
-- Click an edge (it lights up), then click anywhere, inside the panel to shrink or outside to grow: that edge moves there.
-- With no edge picked, a click outside moves the edge on that side out to it, a click inside pulls the nearest edge in to it. The steppers in the middle change the size in 10 px steps (CPU / GPU: 5 % steps of their zoom).
-- COMPLETE writes the size to Variables.inc (and moves the panel if its left or top edge moved), then refreshes it.
-- Positions here are screen pixels; works with Rainmeter 4.5 and 5.0 (5.0's per-skin Zoom from Rainmeter.ini is taken into account).
local T = {
    --TABLE--
}
local name, cfg, spec, s, tz, oz
local mx0, my0, mw, mh           -- the monitor (screen px)
local x0, y0                     -- panel's top-left, relative to the monitor (screen px)
local rw, rh, z                  -- design size (W/H panels) or zoom (CPU / GPU)
local sel = nil

local function set(k, v) SKIN:Bang('!SetVariable', k, tostring(v)) end
local function n(str) return tonumber(SKIN:ReplaceVariables(str)) or 0 end
-- monitor geometry in the units skins are placed in (Rainmeter 4.5 and 5.0, X2uiScreen.lua)
local function SCR() if not X2Screen then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiScreen.lua'))) end return X2Screen end
local function scr(k) return SCR().get(k) end
local function r1(v) return string.format('%.1f', v) end

local function readIni()
    local f = io.open(SKIN:ReplaceVariables('#SETTINGSPATH#Rainmeter.ini'), 'rb'); local text = f and f:read('*all') or ''; if f then f:close() end
    if text:sub(1, 2) == '\255\254' then text = text:sub(3):gsub('(.)%z', '%1') end
    return text
end
local function section(text, sec) return text:match('\n%[' .. sec:gsub('%p', '%%%0') .. '%]([^%[]*)') or '' end

-- a WindowX / WindowY value from Rainmeter.ini -> screen pixels: "1000", "1000@5" (monitor 5), "50%", "20R" (from the right/bottom)
local function screenPos(v, axis)
    local num, pct, r, mon = tostring(v or ''):match('^%s*(%-?[%d%.]+)(%%?)(R?)@?(%d*)')
    num = tonumber(num); if not num then return nil end
    local m = (mon ~= '' and mon ~= '0') and ('@' .. mon) or ''
    local function sv(k) return scr(k .. m) or 0 end
    local size = sv(axis == 'X' and 'SCREENAREAWIDTH' or 'SCREENAREAHEIGHT')
    if pct == '%' then num = size * num / 100 end
    if r == 'R' then num = size - num end
    if m ~= '' or pct == '%' or r == 'R' then num = num + sv('SCREENAREA' .. axis) end
    return math.floor(num + 0.5)
end

-- Rainmeter 5.0 per-skin zoom (Zoom= in the skin's section, or DefaultZoom); 1 in Rainmeter 4.5
local function zoomOf(text, sec)
    local v = section(text, sec):match('\nZoom=[ \t]*([%d%.]+)') or section(text, 'Rainmeter'):match('\nDefaultZoom=[ \t]*([%d%.]+)')
    v = tonumber(v) or 1
    if v > 10 then v = v / 100 end
    if v <= 0 then v = 1 end
    return v
end

-- the monitor holding a point (screen px). Rainmeter's monitor numbers can have gaps (a 32:9 can be @8 with nothing at
-- @2-@7), so every number is tried; stopping at the first missing one fell back to the primary monitor.
local function monitorAt(px, py)
    for i = 1, 32 do
        local x = scr('SCREENAREAX@' .. i)
        local w = scr('SCREENAREAWIDTH@' .. i)
        if x and w and w > 0 then
            local y, h = scr('SCREENAREAY@' .. i) or 0, scr('SCREENAREAHEIGHT@' .. i) or 0
            if px >= x and px < x + w and py >= y and py < y + h then return x, y, w, h end
        end
    end
    return scr('SCREENAREAX') or 0, scr('SCREENAREAY') or 0, scr('SCREENAREAWIDTH') or 0, scr('SCREENAREAHEIGHT') or 0
end

-- the panel's on-screen size
local function pw() if spec.zoom then return spec.bw * s * z * tz end return (spec.w and rw or 575) * s * tz end
local function ph() if spec.zoom then return spec.bh * s * z * tz end return (spec.h and rh or 508) * s * tz end

local EDGE = { L = 'LEFT', R = 'RIGHT', T = 'TOP', B = 'BOTTOM' }

local function layout()
    local W, H = pw(), ph()
    -- overlay px = screen px / the overlay's own zoom
    set('MonW', r1(mw / oz)); set('MonH', r1(mh / oz))
    set('PX', r1(x0 / oz)); set('PY', r1(y0 / oz)); set('PW', r1(W / oz)); set('PH', r1(H / oz))
    -- controls, centred in the panel (design px of the overlay)
    local bw, bh = W / oz / s, H / oz / s
    if spec.zoom then
        set('WVal', math.floor(z * 100 + 0.5)); set('WLab', 'SIZE %'); set('HVal', '')
    else
        set('WVal', math.floor(rw + 0.5)); set('HVal', math.floor(rh + 0.5)); set('WLab', 'WIDTH')
    end
    local groups = {}
    if spec.w or spec.zoom then groups[#groups + 1] = 'W' end
    if spec.h then groups[#groups + 1] = 'H' end
    groups[#groups + 1] = 'B'
    local width = { W = 212, H = 212, B = 204 }
    local total = -24
    for _, g in ipairs(groups) do total = total + width[g] + 24 end
    if total <= bw - 36 then
        local x, y = (bw - total) / 2, (bh - 30) / 2 + 6
        for _, g in ipairs(groups) do set(g .. 'X', r1(x)); set(g .. 'Y', r1(y)); x = x + width[g] + 24 end
    else
        -- stacked rows, centred between the title (top) and the hint (bottom)
        local hgt = #groups * 30 + (#groups - 1) * 10
        local top, bottom = 30, bh - ((bw >= 760) and 12 or 28)
        local y = top + math.max(0, (bottom - top - hgt) / 2)
        for _, g in ipairs(groups) do set(g .. 'X', r1((bw - width[g]) / 2)); set(g .. 'Y', r1(y)); y = y + 40 end
    end
    set('ShowW', (spec.w or spec.zoom) and 1 or 0); set('ShowH', spec.h and 1 or 0)
    set('HideLR', (spec.w or spec.zoom) and 0 or 1); set('HideTB', (spec.h or spec.zoom) and 0 or 1)
    for e in pairs(EDGE) do set('E' .. e, (sel == e) and '#TitleColor#,235' or '#ControlColor#,70') end
    -- hint: always inside the panel (never where the taskbar or the screen edge could hide it).
    -- Wide panels: top right, level with the title. Narrow / tall panels: centred along the bottom, shorter text.
    local dot = SKIN:GetVariable('Dot', '-')
    if bw >= 760 then
        set('Hint', sel and (EDGE[sel] .. ' EDGE SELECTED  ' .. dot .. '  CLICK WHERE IT SHOULD GO')
            or ('CLICK AN EDGE, THEN CLICK WHERE IT SHOULD GO  ' .. dot .. '  RIGHT-CLICK TO CANCEL'))
        set('HintAlign', 'RightCenter'); set('HintX', r1((x0 + W) / oz - 18 * s)); set('HintY', r1(y0 / oz + 21 * s))
    else
        set('Hint', sel and (EDGE[sel] .. ' EDGE: CLICK WHERE IT GOES') or 'CLICK AN EDGE, THEN WHERE IT GOES')
        set('HintAlign', 'CenterCenter'); set('HintX', r1((x0 + W / 2) / oz))
        set('HintY', r1((y0 + H) / oz - ((bh >= 150) and 22 or 12) * s))
    end
    SKIN:Bang('!UpdateMeasure', 'MeasureInW'); SKIN:Bang('!UpdateMeasure', 'MeasureInH')
    SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

function Initialize()
    name = SKIN:GetVariable('ResizeTarget', '')
    name = name:match('([^\\]+)$') or name          -- the icon passes the full config (X2ui\Skins\Drives)
    spec = T[name]
    cfg = SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\' .. name
    s = n('#Scale#'); if s <= 0 then s = 1 end
    if not spec then
        SKIN:Bang('!Log', 'X2UI resize: ' .. name .. ' has a fixed size (it follows the suite Scale)', 'Notice')
        SKIN:Bang('!DeactivateConfig'); return
    end
    local text = readIni()
    local sec = section(text, cfg)
    -- where the panel is: its own live position (ResizeX / ResizeY, written by its resize icon), else Rainmeter.ini
    local lx, ly = tonumber(SKIN:GetVariable('ResizeX', '')), tonumber(SKIN:GetVariable('ResizeY', ''))
    local tx = lx or screenPos(sec:match('\nWindowX=([^\r\n]*)'), 'X') or 0
    local ty = ly or screenPos(sec:match('\nWindowY=([^\r\n]*)'), 'Y') or 0
    tz = zoomOf(text, cfg)
    oz = zoomOf(text, SKIN:ReplaceVariables('#CURRENTCONFIG#'))
    mx0, my0, mw, mh = monitorAt(tx + 1, ty + 1)
    x0, y0 = tx - mx0, ty - my0
    if spec.zoom then z = n('#' .. spec.zoom .. '#'); if z <= 0 then z = 1 end
    else
        rw = spec.w and n('#' .. spec.w .. '#') or 575
        rh = spec.h and n('#' .. spec.h .. '#') or 508
    end
    set('Target', name:upper())
    SKIN:Bang('!Draggable', '0'); SKIN:Bang('!KeepOnScreen', '0'); SKIN:Bang('!SnapEdges', '0')
    SKIN:Bang('!Move', tostring(mx0), tostring(my0))
    -- topmost once (1), not 'stay topmost' (2): stay-topmost re-raises the overlay on every update, which pushes the typing box
    -- behind it and closes it before you can type a size
    SKIN:Bang('!ZPos', '1')
    layout()
end

function Select(e) sel = (sel ~= e) and e or nil; layout() end

-- move the selected edge (screen px, relative to the monitor)
local function moveEdge(e, px, py)
    local W, H = pw(), ph()
    local right, bottom = x0 + W, y0 + H
    if spec.zoom then
        local scaleW, scaleH = spec.bw * s * tz, spec.bh * s * tz
        if e == 'L' then z = (right - px) / scaleW elseif e == 'R' then z = (px - x0) / scaleW
        elseif e == 'T' then z = (bottom - py) / scaleH else z = (py - y0) / scaleH end
        z = math.max(0.4, math.min(2.5, math.floor(z * 100 + 0.5) / 100))
        if e == 'L' then x0 = right - pw() end
        if e == 'T' then y0 = bottom - ph() end
        return
    end
    local k = s * tz
    if (e == 'L' or e == 'R') and spec.w then
        rw = math.max(spec.minw, math.floor(((e == 'L') and (right - px) or (px - x0)) / k + 0.5))
        if e == 'L' then x0 = right - pw() end
    elseif (e == 'T' or e == 'B') and spec.h then
        rh = math.max(spec.minh, math.floor(((e == 'T') and (bottom - py) or (py - y0)) / k + 0.5))
        if e == 'T' then y0 = bottom - ph() end
    end
end

function Click(mx, my)
    local px, py = (tonumber(mx) or 0) * oz, (tonumber(my) or 0) * oz
    local W, H = pw(), ph()
    local e = sel
    local inside = px >= x0 and px <= x0 + W and py >= y0 and py <= y0 + H
    if not e and inside then
        -- inside the panel with no edge picked: the nearest edge comes in to the click
        local d = {}
        if spec.w or spec.zoom then d[#d + 1] = { 'L', px - x0 }; d[#d + 1] = { 'R', x0 + W - px } end
        if spec.h or spec.zoom then d[#d + 1] = { 'T', py - y0 }; d[#d + 1] = { 'B', y0 + H - py } end
        if #d == 0 then return end
        table.sort(d, function(a, b) return a[2] < b[2] end)
        e = d[1][1]
    end
    if not e then
        local d = {}
        if spec.w or spec.zoom then
            if px < x0 then d[#d + 1] = { 'L', x0 - px } elseif px > x0 + W then d[#d + 1] = { 'R', px - x0 - W } end
        end
        if spec.h or spec.zoom then
            if py < y0 then d[#d + 1] = { 'T', y0 - py } elseif py > y0 + H then d[#d + 1] = { 'B', py - y0 - H } end
        end
        if #d == 0 then return end
        table.sort(d, function(a, b) return a[2] > b[2] end)   -- the side the click is furthest out on
        e = d[1][1]
    end
    moveEdge(e, px, py)
    layout()
end

function Step(k, d)
    if spec.zoom then z = math.max(0.4, math.min(2.5, z + d / 200))
    elseif k == 'W' and spec.w then rw = math.max(spec.minw, rw + d)
    elseif k == 'H' and spec.h then rh = math.max(spec.minh, rh + d) end
    layout()
end

function Set(k, v)
    v = tonumber(v); if not v then return end
    if spec.zoom then z = math.max(0.4, math.min(2.5, v / 100))
    elseif k == 'W' and spec.w then rw = math.max(spec.minw, math.floor(v))
    elseif k == 'H' and spec.h then rh = math.max(spec.minh, math.floor(v)) end
    layout()
end

function Cancel() SKIN:Bang('!DeactivateConfig') end

function Complete()
    local file = SKIN:ReplaceVariables('#@#Variables.inc')
    if spec.zoom then SKIN:Bang('!WriteKeyValue', 'Variables', spec.zoom, string.format('%.2f', z), file) end
    if spec.w then SKIN:Bang('!WriteKeyValue', 'Variables', spec.w, tostring(math.floor(rw + 0.5)), file) end
    if spec.h then SKIN:Bang('!WriteKeyValue', 'Variables', spec.h, tostring(math.floor(rh + 0.5)), file) end
    SKIN:Bang('!Refresh', cfg)
    SKIN:Bang('!SnapEdges', '0', cfg)
    SKIN:Bang('!Move', tostring(math.floor(mx0 + x0 + 0.5)), tostring(math.floor(my0 + y0 + 0.5)), cfg)
    -- your resize: the user layout layer records this panel (size and place) on its next look (X2uiUser.lua)
    if n('#GM#') ~= 1 then
        dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiUser.lua')))
        X2User.dirty(name)
    end
    -- in game mode the row is re-centred around the new size (the size is kept for game mode only)
    if n('#GM#') == 1 then
        SKIN:Bang('!CommandMeasure', 'MeasureGameModeScript', 'Settle()', SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\Master Control')
    end
    SKIN:Bang('!DeactivateConfig')
end
"""


# ======================================================================================= VOLTAGE RANGES
def voltage_ranges():
    n, PER = caps.RAILS, caps.RAIL_PER
    W0, H0 = 1700, 166
    ini = Ini('X2UI voltage ranges\nOpens over Voltage Monitoring. Each rail shows how its range was worked out (ATX, LOAD, BAT, AUTO or SET)\n'
              'and its nominal / min / max. Click MIN or MAX to type your own; that rail then uses SET. Click the mode to go back to automatic.\n'
              'It shows the rails on the row(s) Voltage Monitoring is showing: pick the row with the ROW chip first.')
    skin_head(ini, 'Voltage Ranges', W0, H0,
              extra_vars=[*[f'VoltSlot{k}{m}=' for k in range(1, n + 1) for m in ('', 'Min', 'Max')], *[f'VoltSlot{k}Set=0' for k in range(1, n + 1)], '@Include5=#@#UserSensorInput.inc', 'CGear=#ControlColor#',
                          f'CW=((#VoltW#-36-{(PER - 1) * 12})/{PER})', 'Dot=·', 'Dual=(#VoltH#>=300?1:0)', 'HB=(#Dual#=1?((#VoltH#-64)/2+54):#VoltH#)'])
    frame_var(ini, 'VoltW', 'VoltH')
    for k in range(1, n + 1):
        ini.sec(f'MeasureVolt{k}', *REG, f'RegValue=ValueRaw#VoltSlot{k}#')
        ini.sec(f'MeasureVoltName{k}', *REG, f'RegValue=Label#VoltSlot{k}#', 'UpdateDivider=60', 'RegExpSubstitute=1', 'Substitute="[()_]":" ","\\s+":" "')
        for m in ('Min', 'Max'):
            ini.sec(f'MeasureIn{m}{k}', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
                    f'FontSize={ui.pt(11)}', 'StringAlign=Center', 'InputNumber=1', f'DefaultValue=[#R{k}{m}]', 'DynamicVariables=1', 'UpdateDivider=-1',
                    f'X=((18+{(k - 1) % PER}*(#CW#+12)+#CW#-72)*#Scale#)', f'Y=(({S(96 if m == "Min" else 119)})+((({(k - 1) // PER})%(1+#Dual#))*(#HB#-44))*#Scale#)',
                    f'W={S(60)}', f'H={S(20)}',
                    f'Command1=[!WriteKeyValue Variables VoltSlot{k}{m} "$UserInput$" "#@#UserSensorInput.inc"][!WriteKeyValue Variables VoltSlot{k}Set 1 "#@#UserSensorInput.inc"][!Refresh]')
    ini.sec('MeasureRanges', 'Measure=Script', 'ScriptFile=#@#Scripts\\VoltageRanges.lua', f'Rails={n}')
    ui.title(ini, 'VOLTAGE', 'RANGES')
    ini.sec('MeterNote', 'Meter=String', 'MeterStyle=sLabel', 'Text=INFERRED FROM RAIL NAMES  ·  CLICK A VALUE TO OVERRIDE', 'X=((#VoltW#-200)*#Scale#)', f'Y={S(21)}',
            'StringAlign=RightCenter', f'FontSize={ui.pt(9)}', 'DynamicVariables=1')
    v = []
    _, a = ui.button(ini, 'BtnDone', 0, 6, 'DONE', f'[!Refresh "{ROOT}\\Voltage Monitoring"][!DeactivateConfig]', w=80); v.append(a)
    fix_key(ini, 'BtnDone', 'X', '((#VoltW#-18-80)*#Scale#)'); fix_key(ini, 'BtnDoneText', 'X', '((#VoltW#-18-40)*#Scale#)')
    for k in range(1, n + 1):
        c, r = (k - 1) % PER, (k - 1) // PER
        i0 = len(ini.lines)
        x0 = f'(18+{c}*(#CW#+12))'
        g = f'Group=Rail{k}'
        ini.sec(f'NameBox{k}', 'Meter=Shape', f'X={F(x0)}', f'Y={S(42)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{F("#CW#-1")},{S(21)},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#', 'DynamicVariables=1', g)
        ini.sec(f'Name{k}', 'Meter=String', 'MeterStyle=sLabel', f'MeasureName=MeasureVoltName{k}', f'X={F(f"{x0}+8")}', f'Y={S(53)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(10)}', 'StringCase=Upper', f'W={F("#CW#-60")}', f'H={S(14)}', 'ClipString=1', g)
        ini.sec(f'Mode{k}', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#R{k}Mode]', f'X={F(f"{x0}+#CW#-8")}', f'Y={S(53)}', 'StringAlign=RightCenter',
                f'FontSize={ui.pt(9)}', 'FontColor=#UnitColor#', g, f'LeftMouseUpAction=[!WriteKeyValue Variables VoltSlot{k}Set 0 "#@#UserSensorInput.inc"][!Refresh]',
                'ToolTipText=Click to go back to the automatic range')
        ini.sec(f'Box{k}', 'Meter=Shape', f'X={F(x0)}', f'Y={S(69)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{F("#CW#-1")},{F("#VoltH#-82")},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#', 'DynamicVariables=1', g)
        for j, (lab, key) in enumerate((('NOM', 'Nom'), ('MIN', 'Min'), ('MAX', 'Max'))):
            y = 73 + j * 23
            ini.sec(f'L{k}{key}', 'Meter=String', 'MeterStyle=sLabel', f'Text={lab}', f'X={F(f"{x0}+10")}', f'Y={S(y + 10)}', 'StringAlign=LeftCenter',
                    f'FontSize={ui.pt(9)}', g)
            ini.sec(f'B{k}{key}', 'Meter=Shape', f'X={F(f"{x0}+#CW#-72")}', f'Y={S(y)}',
                    f'Shape=Rectangle {S(.5)},{S(.5)},{S(59)},{S(19)},{S(3)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#', 'DynamicVariables=1', g,
                    *([f'LeftMouseUpAction=[!CommandMeasure MeasureIn{key}{k} "ExecuteBatch 1"]'] if key != 'Nom' else []))
            ini.sec(f'V{k}{key}', 'Meter=String', 'MeterStyle=sValue', f'Text=[#R{k}{key}]', f'X={F(f"{x0}+#CW#-42")}', f'Y={S(y + 10)}', 'StringAlign=CenterCenter',
                    f'FontSize={ui.pt(11)}', g)
        rowify(ini, secs_since(ini, i0), f'(({r}%(1+#Dual#))*(#HB#-44))', 'VoltH')
        v += [f'R{k}Mode=', f'R{k}Nom=', f'R{k}Min=', f'R{k}Max=', f'RailOff{k}=0']
    add_vars(ini, v)
    # the page is folded into Voltage Monitoring (pages.py) and shares its RailOff<k>: it shows the rails on the row(s) the
    # panel is on (empty rails and other rows stay hidden, as SlotView.lua sets them there)
    import re
    out = []
    for l in ini.lines:
        out.append(l)
        g = re.match(r'^Group=Rail(\d+)$', l)
        if g: out.append(f'Hidden=#RailOff{g.group(1)}#')
    ini.lines = out
    ini.write('Skins/Voltage Monitoring/Ranges/Ranges.ini')
    write_text('@Resources/Scripts/VoltageRanges.lua', r'''-- VoltageRanges.lua (X2UI 4): shows each rail's range as Voltage Monitoring works it out.
local N
local P = ''
function Initialize()
    dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiRanges.lua')))
    N = tonumber(SELF:GetOption('Rails', '10')) or 10
    P = SELF:GetOption('Prefix', '')   -- section-name prefix when the page is part of Voltage Monitoring
end
function Update()
    local manual = SKIN:GetVariable('VoltRanges', 'AUTO'):upper() == 'MANUAL'
    for k = 1, N do
        if SKIN:GetVariable('VoltSlot' .. k, '') ~= '' then   -- empty rails: hidden by Voltage Monitoring's SlotView.lua (RailOff)
            local v = SKIN:GetMeasure(P .. 'MeasureVolt' .. k):GetValue()
            local set = manual or SKIN:GetVariable('VoltSlot' .. k .. 'Set', '0') == '1'
            local mode, lo, hi, nom = X2Ranges.classify(SKIN:GetMeasure(P .. 'MeasureVoltName' .. k):GetStringValue(), v, v, v, set,
                SKIN:GetVariable('VoltSlot' .. k .. 'Min', ''), SKIN:GetVariable('VoltSlot' .. k .. 'Max', ''))
            SKIN:Bang('!SetVariable', 'R' .. k .. 'Mode', mode)
            SKIN:Bang('!SetVariable', 'R' .. k .. 'Nom', nom and string.format('%.2f', nom) or '-')
            SKIN:Bang('!SetVariable', 'R' .. k .. 'Min', string.format('%.2f', lo))
            SKIN:Bang('!SetVariable', 'R' .. k .. 'Max', string.format('%.2f', hi))
        end
    end
    return 0
end
''')


# ======================================================================================= HISTORY
def history():
    ini = Ini('X2UI sensor history\nCritical Monitoring logs its temperatures every minute to @Resources\\History\\YYYY-MM-DD.csv (kept 30 days).\n'
              'Pick a sensor and 1 H or 24 H; EXPORT opens the folder with the CSV files.')
    skin_head(ini, 'History', 591, 508,
              extra_vars=['CClose=#ControlColor#', 'Dot=·', 'Deg=°', 'Sensor=1', 'Range=60', 'SensorName=', 'Path=0,0 | LineTo 0,0', 'Stats=', 'Axis0=', 'Axis1=', 'Axis2='])
    frame(ini)
    ini.sec('MeasureHistory', 'Measure=Script', 'ScriptFile=#@#Scripts\\HistoryView.lua', 'UpdateDivider=60')
    head(ini, 'SENSOR', 'HISTORY', resize=True)
    v = []
    _, a = ui.button(ini, 'BtnPrev', 20, 44, '◀', '[!CommandMeasure MeasureHistory "Sensor(-1)"]', w=30); v.append(a)
    ini.sec('SensorName', 'Meter=String', 'MeterStyle=sValue', 'Text=#SensorName#', f'X={S(60)}', f'Y={S(59)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(14)}',
            f'W={F("250+#SpareW#")}', f'H={S(20)}', 'ClipString=1')
    _, a = ui.button(ini, 'BtnNext', 318, 44, '▶', '[!CommandMeasure MeasureHistory "Sensor(1)"]', w=30); v.append(a)
    for i, (t, m) in enumerate((('1 H', 60), ('24 H', 1440))):
        _, a = ui.button(ini, f'BtnR{m}', 360 + i * 58, 44, t, f'[!CommandMeasure MeasureHistory "Range({m})"]', w=52); v.append(a)
        fix_key(ini, f'BtnR{m}Text', 'FontColor', f'[#BtnR{m}Col]'); v.append(f'BtnR{m}Col=#ChipOffText#')
    _, a = ui.button(ini, 'BtnExport', 478, 44, 'EXPORT', '["#@#History"]', w=93, lit=False); v.append(a)
    # the panel fills its size (elastic.fit, stretch): the graph takes the spare width and height, the buttons from BtnNext on
    # keep to the right edge, the statistics to the bottom
    for nm, x, w in (('BtnNext', 318, 30), ('BtnR60', 360, 52), ('BtnR1440', 418, 52), ('BtnExport', 478, 93)):
        fix_key(ini, nm, 'X', F(f'{x}+#SpareW#')); fix_key(ini, nm + 'Text', 'X', F(f'{x + w / 2}+#SpareW#'))
    ini.sec('GraphBox', 'Meter=Shape', f'X={S(20)}', f'Y={S(86)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{F("550+#SpareW#")},{F("359+#SpareH#")},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'DynamicVariables=1')
    ini.sec('Graph', 'Meter=Shape', f'X={S(21)}', f'Y={S(87)}', 'Shape=Path Area | Fill Color #GraphDown#,46 | StrokeWidth 0',
            'Shape2=Path Line | Fill Color 0,0,0,0 | StrokeWidth (1.3*#Scale#) | Stroke Color #GraphDown# | StrokeLineJoin Round', 'Area=[#Area]', 'Line=[#Path]',
            'DynamicVariables=1')
    for i in range(3):
        ini.sec(f'Axis{i}', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Axis{i}]', f'X={S(26)}', f'Y={F(f"{92 + i * 170}+{i / 2}*#SpareH#")}', f'FontSize={ui.pt(9)}')
    ini.sec('Stats', 'Meter=String', 'MeterStyle=sText', 'Text=#Stats#', f'X={S(20)}', f'Y={F("470+#SpareH#")}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(12)}',
            'InlinePattern2=(MIN|AVG|MAX)', 'InlineSetting2=Color | #LabelColor#')
    add_vars(ini, v + ['Area=0,0 | LineTo 0,0'])
    ini.write('Skins/History/History.ini')
    write_text('@Resources/Scripts/HistoryView.lua', HISTORY_LUA)
    write_text('@Resources/Scripts/HistoryLog.lua', HISTLOG_LUA)


HISTLOG_LUA = r'''-- HistoryLog.lua (X2UI 4), runs in Critical Monitoring: one CSV row a minute to @Resources\History\YYYY-MM-DD.csv
local DIR, last, made = nil, -1, false
function Initialize()
    DIR = SKIN:ReplaceVariables('#@#History\\')
end
local function exists(p) local h = io.open(p, 'r'); if h then h:close(); return true end return false end
function Update()
    local t = os.date('*t')
    if t.min == last then return 0 end
    last = t.min
    local file = DIR .. os.date('%Y-%m-%d') .. '.csv'
    local new = not exists(file)
    local f = io.open(file, 'a')
    if not f and not made then
        -- first run: the History folder is missing (os.execute flashes a console window, so only when it is needed)
        made = true; os.execute('mkdir "' .. DIR .. '" 2>nul'); f = io.open(file, 'a')
    end
    if not f then return 0 end
    if new then
        local head = { 'time' }
        for k = 1, 13 do local m = SKIN:GetMeasure('MeasureName' .. k); head[#head + 1] = (m and m:GetStringValue() or ''):gsub(',', ' ') end
        f:write(table.concat(head, ','), '\n')
        -- a new day: keep 30 days (days the PC was off are caught up, up to a year back)
        for d = 31, 366 do os.remove(DIR .. os.date('%Y-%m-%d', os.time() - d * 86400) .. '.csv') end
    end
    local row = { os.date('%H:%M') }
    for k = 1, 13 do
        local m = SKIN:GetMeasure('MeasureTemp' .. k)
        row[#row + 1] = (SKIN:GetVariable('CritTemp' .. k, '') ~= '' and m) and string.format('%.1f', m:GetValue()) or ''
    end
    f:write(table.concat(row, ','), '\n'); f:close()
    return 0
end
'''

HISTORY_LUA = r'''-- HistoryView.lua (X2UI 4): graph one Critical Monitoring sensor over the last hour or day from the CSV log.
local DIR, sensor, range = nil, 1, 60
local GW, GH = 549, 358

local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local function split(l) local t = {}; for c in (l .. ','):gmatch('([^,]*),') do t[#t + 1] = c end; return t end

-- Readings that are not temperatures are left out (the CSV keeps them): a row where every sensor reads 0 (HWiNFO was not
-- answering), and a dip of up to 3 minutes far below anything the sensor normally reads (a sensor that drops to 0 or -10 for a
-- minute). Only dips below its normal floor count, so a real one-minute load spike is never dropped.
local function clean(data)
    local v = {}
    for _, r in ipairs(data) do if r.v then v[#v + 1] = r.v end end
    if #v < 30 then return end
    table.sort(v)
    local p10, p90 = v[math.max(1, math.floor(#v * 0.1))], v[math.floor(#v * 0.9)]
    local floor = p10 - math.max(2, 1.5 * (p90 - p10))
    if p10 > 15 then floor = math.max(floor, p10 / 2) end
    local i = 1
    while i <= #data do
        if data[i].v and data[i].v < floor then
            local j = i
            while j < #data and data[j + 1].v and data[j + 1].v < floor do j = j + 1 end
            if j - i < 3 then for k = i, j do data[k].v = nil end end
            i = j
        end
        i = i + 1
    end
end

local function rows()
    local out, names = {}, nil
    for d = 1, 0, -1 do
        local f = io.open(DIR .. os.date('%Y-%m-%d', os.time() - d * 86400) .. '.csv', 'r')
        if f then
            local first = true
            for l in f:lines() do
                local c = split(l)
                if first then names = c; first = false
                else
                    local hh, mm = c[1]:match('(%d+):(%d+)')
                    if hh then
                        local base = os.date('*t', os.time() - d * 86400)
                        local ts = os.time({ year = base.year, month = base.month, day = base.day, hour = tonumber(hh), min = tonumber(mm) })
                        local any = false
                        for k = 2, #c do if (tonumber(c[k]) or 0) ~= 0 then any = true; break end end
                        out[#out + 1] = { t = ts, v = any and tonumber(c[sensor + 1]) or nil }
                    end
                end
            end
            f:close()
        end
    end
    clean(out)
    return out, names
end

local function num(k) return tonumber(SKIN:ParseFormula(SKIN:ReplaceVariables('#' .. k .. '#'))) end
local function draw()
    local data, names = rows()
    GW, GH = 549 + (num('SpareW') or 0), 358 + (num('SpareH') or 0)      -- the graph fills the panel
    set('SensorName', ((names and names[sensor + 1]) or ('SENSOR ' .. sensor)):upper())
    local now, from = os.time(), os.time() - range * 60
    local pts, lo, hi, sum, n = {}, 1e9, -1e9, 0, 0
    for _, r in ipairs(data) do
        if r.t >= from and r.v then pts[#pts + 1] = r; lo = math.min(lo, r.v); hi = math.max(hi, r.v); sum = sum + r.v; n = n + 1 end
    end
    if n < 2 then
        set('Path', '0,0 | LineTo 0,0'); set('Area', '0,0 | LineTo 0,0'); set('Stats', 'NOT ENOUGH DATA YET  ' .. SKIN:GetVariable('Dot') .. '  ONE POINT A MINUTE')
    else
        -- the scale always covers every point: a reading below zero (a delta sensor) lowers the floor instead of being drawn
        -- below the graph and out of the panel (4.0.6 drew dips to -10 past the bottom of the window)
        local top, bot = hi + 2, (lo >= 0) and math.max(0, lo - 2) or (lo - 2)
        local sc = num('ZScale') or tonumber(SKIN:ReplaceVariables('#Scale#')) or 1   -- text and controls scale with the panel
        local function X(t) return string.format('%.1f', (t - from) / (now - from) * GW * sc) end
        local function Y(v) return string.format('%.1f', math.max(0, math.min(GH, GH - (v - bot) / (top - bot) * GH)) * sc) end
        local p = { X(pts[1].t) .. ',' .. Y(pts[1].v) }
        for i = 2, #pts do p[#p + 1] = 'LineTo ' .. X(pts[i].t) .. ',' .. Y(pts[i].v) end
        set('Path', table.concat(p, ' | '))
        set('Area', table.concat(p, ' | ') .. ' | LineTo ' .. X(pts[#pts].t) .. ',' .. string.format('%.1f', GH * sc) .. ' | LineTo ' .. X(pts[1].t) .. ',' .. string.format('%.1f', GH * sc) .. ' | ClosePath 1')
        local D = SKIN:GetVariable('Deg', '')
        set('Stats', string.format('MIN %.1f%s   AVG %.1f%s   MAX %.1f%s', lo, D, sum / n, D, hi, D))
        set('Axis0', string.format('%.0f', top) .. D); set('Axis1', string.format('%.0f', (top + bot) / 2) .. D); set('Axis2', string.format('%.0f', bot) .. D)
    end
    for _, m in ipairs({ 60, 1440 }) do
        set('BtnR' .. m .. 'Fill', m == range and '#ChipOnFill#' or '#ChipOffFill#'); set('BtnR' .. m .. 'Col', m == range and '#ChipOnText#' or '#ChipOffText#')
    end
    SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

function Initialize() DIR = SKIN:ReplaceVariables('#@#History\\'); draw() end
function Update() draw(); return 0 end
function Sensor(d) sensor = ((sensor - 1 + d) % 13) + 1; draw() end
function Range(m) range = m; draw() end
'''


# ======================================================================================= FRAMES / LOCAL AI
def tile_module(ini, tiles, gx=18, gw=760, top=42, bottom_pad=14, hvar='FramesH'):
    """2 x 4 tiles: name box + value box with the unit after the number"""
    cw = (gw - 30) / 4
    for i, (lab, txt, unit) in enumerate(tiles):
        r, c = divmod(i, 4)
        x = gx + c * (cw + 10)
        y = f'({top}+{r}*((#{hvar}#-{top}-{bottom_pad}-10)/2+10))'
        hb = f'((#{hvar}#-{top}-{bottom_pad}-10)/2-28)'
        ini.sec(f'T{i}Name', 'Meter=Shape', f'X={S(x)}', f'Y={F(y)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(cw - 1)},{S(22)},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#', 'DynamicVariables=1')
        ini.sec(f'T{i}Lab', 'Meter=String', 'MeterStyle=sLabel', f'Text={lab}', f'X={S(x + cw / 2)}', f'Y={F(f"{y}+11")}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(11)}')
        ini.sec(f'T{i}Box', 'Meter=Shape', f'X={S(x)}', f'Y={F(f"{y}+28")}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(cw - 1)},{F(f"{hb}-1")},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#', 'DynamicVariables=1')
        ini.sec(f'T{i}Val', 'Meter=String', 'MeterStyle=sValue', f'Text={txt}  {unit}' if unit else f'Text={txt}', f'X={S(x + cw / 2)}', f'Y={F(f"{y}+28+{hb}/2")}',
                'StringAlign=CenterCenter', f'FontSize={ui.pt(32)}', 'InlinePattern2=  .*$', f'InlineSetting2=Size | {ui.pt(15)}', 'InlinePattern3=  .*$',
                'InlineSetting3=Color | #UnitColor#')


def frames():
    ini = Ini('X2UI Frames\nFrame rate and frame times of the running game from HWiNFO\'s PresentMon readings (HWiNFO 8 or later:\n'
              'Settings > enable PresentMon). Readings are found automatically (gear > AUTO-DETECT).')
    keys = ['Fps', 'Low', 'Ft', 'GpuBusy', 'Disp', 'Pres', 'CpuBusy', 'Lat']
    skin_head(ini, 'Frames', 1700, 342,
              extra_vars=[*[f'Fr{k}ID=' for k in keys], '@Include5=#@#UserSensorInput.inc', 'CGear=#ControlColor#', 'GameName=NO GAME', 'ScanStatus='])
    frame_var(ini, 'FramesW', 'FramesH')
    for k in keys:
        ini.sec(f'Measure{k}', *REG, f'RegValue=ValueRaw#Fr{k}ID#')
    ini.sec('MeasureGame', *REG, 'RegValue=Sensor#FrFpsID#', 'RegExpSubstitute=1', 'Substitute="^.*?[:\\-]\\s*":"","\\s*\\[.*\\]":""', 'UpdateDivider=5')
    ini.sec('MeasureFpsPeak', 'Measure=Calc', 'Formula=Max(MeasureFpsPeak,MeasureFps)')
    ini.sec('MeasureList', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\X2ui-SensorList.ps1"', 'State=Hide', 'OutputType=UTF8',
            'Timeout=30000', 'FinishAction=[!CommandMeasure MeasureFrames "ScanDone()"]')
    ini.sec('MeasureFrames', 'Measure=Script', 'ScriptFile=#@#Scripts\\FramesPanel.lua')
    ini.sec('MeterTitle', 'Meter=String', 'MeterStyle=sTitle', 'Text=FRAMES #GameName#', f'X={S(18)}', f'Y={S(21)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(14)}',
            'InlinePattern2=^\\S+', 'InlineSetting2=Color | #TitleColor#', 'StringCase=Upper')
    gear_fix(ini, 'FramesW')
    tiles = [('FPS', '[MeasureFps:0]', 'FPS'), ('1% LOW', '[MeasureLow:0]', 'FPS'), ('FRAME TIME', '[MeasureFt:1]', 'MS'), ('GPU BUSY', '[MeasureGpuBusy:1]', 'MS'),
             ('DISPLAYED', '[MeasureDisp:0]', 'FPS'), ('PRESENTED', '[MeasurePres:0]', 'FPS'), ('CPU BUSY', '[MeasureCpuBusy:1]', 'MS'), ('LATENCY', '[MeasureLat:0]', 'MS')]
    tile_module(ini, tiles)
    gx = 18 + 760 + 16
    ini.sec('GraphLab', 'Meter=String', 'MeterStyle=sLabel', 'Text=FPS  7 MIN', f'X={S(gx)}', f'Y={S(44)}', f'FontSize={ui.pt(10)}', 'InlinePattern2=\\d+ MIN',
            'InlineSetting2=Color | #UnitColor#')
    ini.sec('GraphPeak', 'Meter=String', 'MeterStyle=sLabel', 'MeasureName=MeasureFpsPeak', 'NumOfDecimals=0', 'Text=PEAK %1', f'X={F("#FramesW#-18")}', f'Y={S(44)}',
            'StringAlign=Right', f'FontSize={ui.pt(10)}', 'FontColor=#UnitColor#')
    ini.sec('GraphBox', 'Meter=Shape', f'X={S(gx)}', f'Y={S(62)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{F(f"#FramesW#-18-{gx}-1")},{F("#FramesH#-62-14-1")},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'DynamicVariables=1')
    for kind in ('Histogram', 'Line'):
        ini.sec(f'Graph{kind}', f'Meter={kind}', 'MeasureName=MeasureFps', f'X={S(gx + 1)}', f'Y={S(63)}', f'W={F(f"#FramesW#-18-{gx}-2")}', f'H={F("#FramesH#-62-14-2")}',
                'AutoScale=1', 'AntiAlias=1', 'DynamicVariables=1', *(['PrimaryColor=#GraphDown#,46'] if kind == 'Histogram' else ['LineColor=#GraphDown#', f'LineWidth={S(1.2)}']))
    v = gear_menu_var(ini, 'FramesW', [
        ('BtnDetect', 'AUTO-DETECT', '[!CommandMeasure MeasureList "Run"][!SetOption BtnDetectText Text "SCANNING..."][!UpdateMeter BtnDetectText][!Redraw]'),
        ('BtnSwap', 'SHOW LOCAL AI INSTEAD', f'[!WriteKeyValue Variables ModuleChoice "Local AI" "#@#Variables.inc"][!ActivateConfig "{ROOT}\\Local AI" "Local AI.ini"][!SnapEdges 0 "{ROOT}\\Local AI"][!Move "#CURRENTCONFIGX#" "#CURRENTCONFIGY#" "{ROOT}\\Local AI"][!DeactivateConfig]'),
        ('BtnFile', 'EDIT SENSOR IDS', idpage.open_action([(f'Fr{k}ID', idpage.caption(f'Fr{k}ID')) for k in keys])),
    ], 1700)
    add_vars(ini, v)
    idpage.add(ini, [(f'Fr{k}ID', idpage.caption(f'Fr{k}ID')) for k in keys], 'FramesW', 'FramesH', 1700, 342)
    ini.write('Skins/Frames/Frames.ini')
    write_text('@Resources/Scripts/FramesPanel.lua', FRAMES_LUA)


FRAMES_LUA = r'''-- FramesPanel.lua (X2UI 4): finds HWiNFO's PresentMon readings and shows the running game's name.
-- in this order; each finds its reading by label (HWiNFO 8 'Framerate Presented (avg)', older 'Framerate (Presented)').
-- PRESENTED may show the same reading as FPS.
local RULES = {
    { 'FrFpsID', { 'framerate presented (avg)', 'framerate (presented)', 'framerate presented', 'framerate', 'fps' } },
    { 'FrPresID', { 'framerate presented (avg)', 'framerate (presented)', 'framerate presented', 'presented framerate' }, share = true },
    { 'FrDispID', { 'framerate displayed (avg)', 'framerate (displayed)', 'framerate displayed', 'displayed framerate' } },
    { 'FrLowID', { 'framerate presented (1% low)', 'framerate (1% low)', 'framerate 1% low', '1% low', 'framerate presented (1%)' } },
    { 'FrFtID', { 'frame time presented (avg)', 'frame time (presented)', 'frame time', 'frametime' } },
    { 'FrGpuBusyID', { 'gpu busy (avg)', 'gpu busy', 'gpu wait (avg)', 'gpu wait' } },
    { 'FrCpuBusyID', { 'cpu busy (avg)', 'cpu busy', 'cpu wait (avg)', 'cpu wait' } },
    { 'FrLatID', { 'pc latency', 'click-to-photon latency', 'display latency', 'latency' } },
    { 'GPULimPowerID', { 'performance limit - power' } }, { 'GPULimThermID', { 'performance limit - thermal' } },
    { 'GPULimVoltID', { 'performance limit - reliability voltage', 'performance limit - voltage' } },
    { 'GPULimMaxVID', { 'performance limit - max operating voltage' } },
    { 'GPULimUtilID', { 'performance limit - utilization' } },
    { 'GPULimSLIID', { 'performance limit - sli gpuboost sync', 'performance limit - sli' } },
}
local FILE
local function v(k) return SKIN:GetVariable(k) or '' end
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local function num(m) local x = SKIN:GetMeasure(m); return x and x:GetValue() or 0 end

function Initialize()
    FILE = SKIN:ReplaceVariables('#@#UserSensorInput.inc')
    if v('FrFpsID') == '' then SKIN:Bang('!CommandMeasure', 'MeasureList', 'Run') end
end

function ScanDone()
    local out = SKIN:GetMeasure('MeasureList'):GetStringValue() or ''
    local entries = {}
    for line in out:gmatch('[^\r\n]+') do
        local i, sensor, label = line:match('^(%d+)\t([^\t]*)\t([^\t]*)')
        if i then entries[#entries + 1] = { i = i, s = sensor:lower(), l = label:lower() } end
    end
    local changed, used = false, {}
    for _, rule in ipairs(RULES) do
        local key, labels = rule[1], rule[2]
        for _, want in ipairs(labels) do
            local hit
            for _, e in ipairs(entries) do
                if (rule.share or not used[e.i]) and (e.l == want or e.l:sub(1, #want) == want) and (key:sub(1, 2) ~= 'Fr' or e.s:find('presentmon', 1, true) or e.l:find('fram', 1, true) or e.l:find('busy', 1, true) or e.l:find('latency', 1, true)) then hit = e break end
            end
            if hit then
                used[hit.i] = true
                if v(key) ~= hit.i then SKIN:Bang('!WriteKeyValue', 'Variables', key, hit.i, FILE); changed = true end
                break
            end
        end
    end
    if changed then SKIN:Bang('!Refresh') else SKIN:Bang('!SetOption', 'BtnDetectText', 'Text', 'NO PRESENTMON READINGS'); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw') end
end

function Update()
    local game = SKIN:GetMeasure('MeasureGame'):GetStringValue() or ''
    set('GameName', (num('MeasureFps') > 0 and game ~= '') and game or 'NO GAME')
    return 0
end
'''


def localai():
    ini = Ini('X2UI Local AI\nA local model server at a glance: LM Studio (port 1234) or Ollama (port 11434). Scripts\\AIBridge.ps1 asks the server\n'
              'what is loaded and reads its logs for speeds and token counts (when the server writes them). "--" = not reported.')
    skin_head(ini, 'Local AI', 1700, 342,
              extra_vars=['CGear=#ControlColor#', 'Model=NO MODEL LOADED', *[f'A{k}=--' for k in ('Gen', 'Prompt', 'First', 'Ctx', 'CtxMax', 'Vram', 'Today', 'Req', 'Queue')],
                          'Chip1Text=SERVER: OFF', 'Chip2Text=--', 'Chip1Fill=#ChipOffFill#', 'Chip2Fill=#ChipOffFill#', 'Chip1Col=#ChipOffText#', 'Chip2Col=#ChipOffText#',
                          'TokPeak=0'])
    frame_var(ini, 'FramesW', 'FramesH')
    ini.sec('MeasureBridge', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File "#@#Scripts\\AIBridge.ps1" -Folder "#CURRENTPATH#Data"',
            'State=Hide', 'Timeout=-1')
    ini.sec('MeasureAI', 'Measure=Script', 'ScriptFile=#@#Scripts\\LocalAI.lua')
    ini.sec('MeasureTokGraph', 'Measure=Calc', 'Formula=[#AGenNum]', 'DynamicVariables=1')
    ini.sec('MeterTitle', 'Meter=String', 'MeterStyle=sTitle', 'Text=LOCAL AI · #Model#', f'X={S(18)}', f'Y={S(21)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(14)}',
            'InlinePattern2=^\\S+', 'InlineSetting2=Color | #TitleColor#', 'StringCase=Upper', f'W={S(900)}', 'ClipString=1')
    gear_fix(ini, 'FramesW')
    tiles = [('GENERATION', '#AGen#', 'TOK/S'), ('PROMPT', '#APrompt#', 'TOK/S'), ('FIRST TOKEN', '#AFirst#', 'S'), ('CONTEXT', '#ACtx#', '/ #ACtxMax#'),
             ('MODEL VRAM', '#AVram#', 'GB'), ('TOKENS TODAY', '#AToday#', ''), ('REQUESTS', '#AReq#', 'TODAY'), ('QUEUE', '#AQueue#', '')]
    tile_module(ini, tiles)
    gx = 18 + 760 + 16
    ini.sec('GraphLab', 'Meter=String', 'MeterStyle=sLabel', 'Text=TOKENS / S  15 MIN', f'X={S(gx)}', f'Y={S(44)}', f'FontSize={ui.pt(10)}',
            'InlinePattern2=\\d+ MIN', 'InlineSetting2=Color | #UnitColor#')
    ini.sec('GraphPeak', 'Meter=String', 'MeterStyle=sLabel', 'Text=PEAK #TokPeak#', f'X={F("#FramesW#-18")}', f'Y={S(44)}', 'StringAlign=Right', f'FontSize={ui.pt(10)}',
            'FontColor=#UnitColor#')
    ini.sec('GraphBox', 'Meter=Shape', f'X={S(gx)}', f'Y={S(62)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{F(f"#FramesW#-18-{gx}-1")},{F("#FramesH#-62-14-1")},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'DynamicVariables=1')
    for kind in ('Histogram', 'Line'):
        ini.sec(f'Graph{kind}', f'Meter={kind}', 'MeasureName=MeasureTokGraph', f'X={S(gx + 1)}', f'Y={S(63)}', f'W={F(f"#FramesW#-18-{gx}-2")}', f'H={F("#FramesH#-62-14-2")}',
                'AutoScale=1', 'AntiAlias=1', 'DynamicVariables=1', *(['PrimaryColor=#GraphUp#,41'] if kind == 'Histogram' else ['LineColor=#GraphUp#', f'LineWidth={S(1.2)}']))
    ini.sec('MeterChip2Text', 'Meter=String', 'MeterStyle=sText', 'Text=#Chip2Text#', f'X={F("#FramesW#-18-40-14")}', f'Y={S(21)}', 'StringAlign=RightCenter',
            f'FontSize={ui.pt(11)}', 'FontWeight=600', 'FontColor=#Chip2Col#', f'InlineSetting=CharacterSpacing | {S(.75)} | {S(.75)}')
    ini.sec('MeterChip1Text', 'Meter=String', 'MeterStyle=sText', 'Text=#Chip1Text#', f'X=({F("#FramesW#-18-40-14-28-10")}-[MeterChip2Text:W])', f'Y={S(21)}',
            'StringAlign=RightCenter', f'FontSize={ui.pt(11)}', 'FontWeight=600', 'FontColor=#Chip1Col#', f'InlineSetting=CharacterSpacing | {S(.75)} | {S(.75)}', 'DynamicVariables=1')
    ini.sec('MeterChips', 'Meter=Shape', 'X=0', f'Y={S(9)}',
            f'Shape=Rectangle ({F("#FramesW#-18-40")}-[MeterChip2Text:W]-{S(28)}),0,([MeterChip2Text:W]+{S(28)}),{S(25)},{S(3)} | Fill Color #Chip2Fill# | StrokeWidth 0',
            f'Shape2=Rectangle ({F("#FramesW#-18-40-10-28")}-[MeterChip2Text:W]-[MeterChip1Text:W]-{S(28)}),0,([MeterChip1Text:W]+{S(28)}),{S(25)},{S(3)} | Fill Color #Chip1Fill# | StrokeWidth 0',
            'DynamicVariables=1')
    t = ini.lines.index('[MeterChip2Text]'); k = ini.lines.index('[MeterChips]')
    block = ini.lines[k:]; del ini.lines[k:]; ini.lines[t:t] = block
    v = gear_menu_var(ini, 'FramesW', [
        ('BtnSwap', 'SHOW FRAMES INSTEAD', f'[!WriteKeyValue Variables ModuleChoice "Frames" "#@#Variables.inc"][!ActivateConfig "{ROOT}\\Frames" "Frames.ini"][!SnapEdges 0 "{ROOT}\\Frames"][!Move "#CURRENTCONFIGX#" "#CURRENTCONFIGY#" "{ROOT}\\Frames"][!DeactivateConfig]'),
    ], 1700)
    add_vars(ini, v + ['AGenNum=0'])
    ini.write('Skins/Local AI/Local AI.ini')
    write_text('@Resources/Scripts/LocalAI.lua', LOCALAI_LUA)
    write_text('@Resources/Scripts/AIBridge.ps1', AIBRIDGE_PS1)


LOCALAI_LUA = r'''-- LocalAI.lua (X2UI 4): reads Data\AI.txt from AIBridge.ps1.
local DIR, beat, peak = nil, 0, 0
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local function chip(n, text, lit) set('Chip' .. n .. 'Text', text); set('Chip' .. n .. 'Fill', lit and '#ChipOnFill#' or '#ChipOffFill#'); set('Chip' .. n .. 'Col', lit and '#ChipOnText#' or '#ChipOffText#') end
function Initialize()
    DIR = SKIN:ReplaceVariables('#CURRENTPATH#Data\\')
    local f = io.open(DIR .. 'Alive.txt', 'w')
    if not f then os.execute('mkdir "' .. DIR .. '" 2>nul'); f = io.open(DIR .. 'Alive.txt', 'w') end   -- first run only (os.execute flashes a console)
    if f then f:write(os.time()); f:close() end
    SKIN:Bang('!CommandMeasure', 'MeasureBridge', 'Run')
end
function Update()
    beat = beat + 1
    if beat % 5 == 0 then local f = io.open(DIR .. 'Alive.txt', 'w'); if f then f:write(os.time()); f:close() end end
    local f = io.open(DIR .. 'AI.txt', 'r'); if not f then return 0 end
    local t = {}
    for l in f:lines() do local k, v = l:match('^(%w+)=(.*)$'); if k then t[k] = v end end
    f:close()
    -- the bridge writes every 2 s; if it went quiet (updated, or stopped), start it again (it allows only one copy)
    if beat % 5 == 0 and os.time() - (tonumber(t.Stamp or '') or 0) > 12 then SKIN:Bang('!CommandMeasure', 'MeasureBridge', 'Run') end
    local on = t.Server == '1'
    chip(1, on and 'SERVER: ON' or 'SERVER: OFF', on); chip(2, (t.Backend or '--'):upper(), on)
    set('Model', (t.Model and t.Model ~= '') and t.Model or 'NO MODEL LOADED')
    for _, k in ipairs({ 'Gen', 'Prompt', 'First', 'Ctx', 'CtxMax', 'Vram', 'Today', 'Req', 'Queue' }) do set('A' .. k, (t[k] and t[k] ~= '') and t[k] or '--') end
    local g = tonumber(t.Gen or '') or 0
    set('AGenNum', tostring(t.Live == '1' and g or 0))
    if g > peak then peak = g; set('TokPeak', string.format('%.1f', peak)) end
    return 0
end
'''

AIBRIDGE_PS1 = r'''# AIBridge.ps1 (X2UI 4): local model server -> Local AI skin (Data\AI.txt every 2 s).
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
'''


def build():
    setup(); resize(); voltage_ranges(); history(); frames(); localai()
