"""Critical Monitoring: 13 HWiNFO temperatures, each with a segmented bar, a trend arrow and an over-limit alert."""
from rm import Ini, S, E
from common import skin_head, frame, ICON, ROOT, vars_first
import ui
import idpage

W0 = 575                       # designed width; CritW (Resize mode) adds to it
XW = E('#XW#')
W = W0 + XW
N = 13
CFG = f'{ROOT}\\Critical Monitoring'
ALERT = f'{ROOT}\\Critical Monitoring\\Alert'
ALERTSET = f'{ROOT}\\Critical Monitoring\\Alert Settings'
TOP = 40          # first row
BOTTOM_PAD = 10
BAR_X, BAR_W, BAR_H = 120, 403 + XW, 22     # the bars take the extra width
ARROW_X = 539 + XW

UP = 'M3 9l6-5 6 5M3 17l6-5 6 5M3 25l6-5 6 5'
DOWN = 'M3 5l6 5 6-5M3 13l6 5 6-5M3 21l6 5 6-5'


def ry(i, off):
    """row i top + off, as a scaled formula that follows #CritH# (the deployer can make the panel taller)"""
    return f'(({TOP}+{i}*(#CritH#-{TOP + BOTTOM_PAD})/{N}+{off})*#Scale#)'


def chevrons(points_list):
    """three open polylines in an 18x30 box -> Shape options"""
    out = []
    for k, pts in enumerate(points_list):
        p = ' | '.join([f'{S(pts[0][0])},{S(pts[0][1])}'] + [f'LineTo {S(x)},{S(y)}' for x, y in pts[1:]])
        out.append(p)
    return out


UP_PTS = [[(3, 9), (9, 4), (15, 9)], [(3, 17), (9, 12), (15, 17)], [(3, 25), (9, 20), (15, 25)]]
DOWN_PTS = [[(3, 5), (9, 10), (15, 5)], [(3, 13), (9, 18), (15, 13)], [(3, 21), (9, 26), (15, 21)]]
FLAT_PTS = [[(3, 9), (15, 9)], [(3, 15), (15, 15)], [(3, 21), (15, 21)]]


def arrow(ini, name, pts, color, i, n, hidden):
    opts = ['Meter=Shape', f'X={S(ARROW_X)}', f'Y={ry(i, 14.8)}', f'Shape=Rectangle 0,0,{S(18)},{S(30)} | Fill Color 0,0,0,1 | StrokeWidth 0']
    for k, p in enumerate(chevrons(pts)):
        opts.append(f'Shape{k + 2}=Path P{k} | Fill Color 0,0,0,0 | StrokeWidth {S(2)} | Stroke Color {color} | StrokeStartCap Round | StrokeEndCap Round | StrokeLineJoin Round')
        opts.append(f'P{k}={p}')
    ini.sec(name, *opts, 'DynamicVariables=1', f'Group=Row{n}', f'Hidden={hidden}')


ID_SLOTS = [(f'CritTemp{k}', f'TEMP {k}') for k in range(1, 14)]


def build():
    ini = Ini('X2UI Critical Monitoring\n13 temperatures from HWiNFO (Gadget/Rainmeter reporting). Sensors, limits and alerts live in\n'
              '@Resources\\UserSensorInput.inc (CritTemp1-13, CritTempNMin/Max, SensorNAlarmEnabled).\n'
              'A reading above its max for 3 updates in a row opens the alert popup over this panel.')
    skin_head(ini, 'Critical Monitoring', W0, 826,
              extra_vars=[*[f'CritTemp{k}{m}=' for k in range(1, N + 1) for m in ('', 'Min', 'Max')],
                          *[f'Sensor{k}AlarmEnabled=0' for k in range(1, N + 1)], '@Include5=#@#UserSensorInput.inc', 'CGear=#ControlColor#', 'CBars=#ControlColor#', 'CHist=#ControlColor#',
                          'PeakAlpha=#CritPeakAlpha#', 'XW=(Max(#CritW#,575)-575)'])
    vars_first(ini, ['; panel size (Resize mode writes CritW / CritH to Variables.inc; these are the defaults)', 'CritW=575', 'CritH=826'])
    ini.sec('MeterFrameSize', 'Meter=Shape', f'Shape=Rectangle 0,0,{S(W)},(#CritH#*#Scale#) | Fill Color 0,0,0,1 | StrokeWidth 0',
            'DynamicVariables=1', comment='keeps the window at the panel size')
    frame_h(ini)

    # ------------------------------------------------------------------ measures
    ui.importer_measure(ini, 'crit', once='CritNoGpu406')   # once: GPU temperatures out of the panel (4.0.6)
    ini.sec('MeasurePeakWrite', 'Measure=Calc', 'Formula=#PeakAlpha#', 'DynamicVariables=1', 'UpdateDivider=-1',
            'OnUpdateAction=[!WriteKeyValue Variables CritPeakAlpha [MeasurePeakWrite] "#@#Variables.inc"]')
    reg = ['Measure=Registry', 'RegHKey=HKEY_CURRENT_USER', 'RegKey=SOFTWARE\\HWiNFO64\\VSB']
    ini.sec('MeasureWarm', 'Measure=Calc', 'Formula=Min(MeasureWarm + 1, 1000)',
            comment='updates since loading: no alert for the first 60 s (HWiNFO is still building its sensor list right after boot)')
    for n in range(1, N + 1):
        i = n - 1
        ini.sec(f'MeasureSlot{n}', 'Measure=String', f'String=#CritTemp{n}#', 'IfMatch=^\\s*$',
                f'IfMatchAction=[!HideMeterGroup Row{n}][!DisableMeasureGroup Sensor{n}]',
                f'IfNotMatchAction=[!ShowMeterGroup Row{n}][!EnableMeasureGroup Sensor{n}][!UpdateMeasure MeasureTrend{n}]',
                'UpdateDivider=-1', comment=f'---------- sensor {n}: hidden when CritTemp{n} is blank')
        ini.sec(f'MeasureMin{n}', 'Measure=String', f'String=#CritTemp{n}Min#', 'UpdateDivider=-1')
        ini.sec(f'MeasureMaxRaw{n}', 'Measure=String', f'String=#CritTemp{n}Max#', 'UpdateDivider=-1')
        ini.sec(f'MeasureAlarm{n}', 'Measure=String', f'String=#Sensor{n}AlarmEnabled#', 'UpdateDivider=-1')
        ini.sec(f'MeasureMax{n}', 'Measure=Calc', f'Formula=(MeasureMaxRaw{n} > MeasureMin{n}) ? MeasureMaxRaw{n} : (MeasureMin{n} + 100)')
        ini.sec(f'MeasureTemp{n}', *reg, f'RegValue=ValueRaw#CritTemp{n}#', f'Group=Sensor{n}',
                f'IfCondition=MeasureTemp{n} >= 99.95', f'IfTrueAction=[!SetOption MeterValue{n} NumOfDecimals 0]',
                f'IfFalseAction=[!SetOption MeterValue{n} NumOfDecimals 1]')
        ini.sec(f'MeasureName{n}', *reg, f'RegValue=Label#CritTemp{n}#', 'Substitute="(":"",")":"","_":" "', f'Group=Sensor{n}', 'UpdateDivider=30')
        ini.sec(f'MeasureAvg{n}', 'Measure=Calc', f'Formula=MeasureTemp{n}', 'AverageSize=10', f'Group=Sensor{n}')
        ini.sec(f'MeasureTrend{n}', 'Measure=Calc', f'Formula=MeasureTemp{n} - MeasureAvg{n}', f'Group=Sensor{n}',
                f'IfCondition=MeasureTrend{n} > 0.25', f'IfTrueAction=[!ShowMeter ArrowUp{n}][!HideMeter ArrowDown{n}][!HideMeter ArrowFlat{n}]',
                f'IfCondition2=MeasureTrend{n} < -0.25', f'IfTrueAction2=[!HideMeter ArrowUp{n}][!ShowMeter ArrowDown{n}][!HideMeter ArrowFlat{n}]',
                f'IfCondition3=(MeasureTrend{n} >= -0.25) && (MeasureTrend{n} <= 0.25)',
                f'IfTrueAction3=[!HideMeter ArrowUp{n}][!HideMeter ArrowDown{n}][!ShowMeter ArrowFlat{n}]')
        ini.sec(f'MeasureW{n}', 'Measure=Calc', f'Formula=Clamp((MeasureTemp{n} - MeasureMin{n}) / Max(MeasureMax{n} - MeasureMin{n}, 1), 0.03, 1) * {BAR_W} * #Scale#',
                'DynamicVariables=1', f'Group=Sensor{n}')
        ini.sec(f'MeasurePeak{n}', 'Measure=Calc', f'Formula=Max(MeasurePeak{n}, MeasureTemp{n})', f'Group=Sensor{n}')
        ini.sec(f'MeasurePeakX{n}', 'Measure=Calc', f'Formula=Clamp((MeasurePeak{n} - MeasureMin{n}) / Max(MeasureMax{n} - MeasureMin{n}, 1), 0, 1) * ({BAR_W} - 2) * #Scale# + #Scale#',
                'DynamicVariables=1', f'Group=Sensor{n}')
        ini.sec(f'MeasureOver{n}', 'Measure=Calc', f'Formula=((MeasureTemp{n} > MeasureMax{n}) && (MeasureAlarm{n} = 1) && (MeasureWarm > 30)) ? (MeasureOver{n} + 1) : 0',
                f'Group=Sensor{n}', f'IfCondition=MeasureOver{n} = 3',
                f'IfTrueAction=[!WriteKeyValue Alert Why "C{n}|[MeasureTemp{n}:1]" "#@#AlertTrigger.inc"][!WriteKeyValue Alert Last "C{n} | [MeasureName{n}] | [MeasureTemp{n}:1] over [MeasureMax{n}]" "#@#AlertTrigger.inc"][!ActivateConfig "{ALERT}" "Alert.ini"][!ZPos "2" "{ALERT}"]',
                comment='3 updates in a row over the max (and the alert on) -> alert popup')

    # ------------------------------------------------------------------ header
    ui.title(ini, 'CRITICAL', 'TEMP MONITORING')
    ui.header_icon(ini, 'IconPeaks', ICON['bars'], 476 + XW, 21, 'CBars',
                   '[!SetVariable PeakAlpha (255-#PeakAlpha#)][!UpdateMeasure MeasurePeakWrite][!UpdateMeter *][!Redraw]',
                   'Show session peaks', size=18)
    ui.header_icon(ini, 'IconHistory', ICON['chart'], 510 + XW, 21, 'CHist',
                   f'[!WriteKeyValue Variables OpenFront "#ROOTCONFIG#\\Skins\\History" "#@#X2uiOpen.inc"][!ToggleConfig "{ROOT}\\History" "History.ini"]', 'Sensor history (1 h / 24 h, CSV export)', size=18)
    ui.gear(ini, W)

    # ------------------------------------------------------------------ rows
    for n in range(1, N + 1):
        i = n - 1
        g = f'Group=Row{n}'
        ini.sec(f'MeterValue{n}', 'Meter=String', 'MeterStyle=sValue', f'MeasureName=MeasureTemp{n}', 'NumOfDecimals=1', 'Text=%1°',
                f'X={S(18)}', f'Y={ry(i, 5)}', f'FontSize={ui.pt(26)}', 'InlinePattern=°', 'InlineSetting=Color | #UnitColor#', g,
                comment=f'---------- row {n}')
        ui.tickbar(ini, f'MeterBar{n}', BAR_X, ry(i, 10.4), BAR_W, BAR_H, f'[MeasureW{n}]', group=f'Row{n}', peak=f'[MeasurePeakX{n}]')
        arrow(ini, f'ArrowUp{n}', UP_PTS, '#BarZone4#', i, n, 1)
        arrow(ini, f'ArrowDown{n}', DOWN_PTS, '#BarZone2#', i, n, 1)
        arrow(ini, f'ArrowFlat{n}', FLAT_PTS, '#BarZone3#', i, n, 0)
        # the name sits 3 px below midway (by its capitals) between the reading's baseline above and the row's rule below,
        # whatever the row height: dead centre reads as crowding the big reading. Oxanium's ascent is 0.79 and cap height 0.69
        # of the size, so the reading's baseline is 5 + 26 x 0.79 and the name's capitals are centred 12 x (0.79 - 0.69 / 2) =
        # 5.34 below its top; the rule is at the row height - 0.5
        ini.sec(f'MeterName{n}', 'Meter=String', 'MeterStyle=sLabel', f'MeasureName=MeasureName{n}', f'X={S(18)}',
                f'Y={ry(i, f"((5+26*0.79)+(#CritH#-{TOP + BOTTOM_PAD})/{N}-0.5)/2-12*(0.79-0.69/2)+3")}',
                f'FontSize={ui.pt(12)}', f'W={S(505 + XW)}', f'H={S(16)}', 'ClipString=1', g,
                f'ToolTipText=[MeasureName{n}]#CRLF#Limit [MeasureMin{n}]-[MeasureMaxRaw{n}]°  |  Peak [MeasurePeak{n}:1]°')
        if n < N:
            ini.sec(f'MeterRule{n}', 'Meter=Shape', f'X=0', f'Y={ry(i + 1, -0.5)}',
                    f'Shape=Line {S(18)},0,{S(W - 18)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#,110', 'DynamicVariables=1', g)

    ini.sec('MeasureHistoryLog', 'Measure=Script', 'ScriptFile=#@#Scripts\\HistoryLog.lua', 'UpdateDivider=15',
            comment='one CSV row a minute to @Resources\\History (read by the History skin)')
    # ------------------------------------------------------------------ gear menu
    v = ui.gear_menu(ini, W0, [
        ('BtnDetect', 'AUTO-DETECT', '[!CommandMeasure MeasureImport "Run"][!SetOption BtnDetectText Text "DETECTING..."][!UpdateMeter BtnDetectText][!Redraw]'),
        ('BtnAlerts', 'ALERTS', f'[!ActivateConfig "{ALERTSET}" "Alert Settings.ini"][!SnapEdges 0 "{ALERTSET}"][!Move "#CURRENTCONFIGX#" "#CURRENTCONFIGY#" "{ALERTSET}"][!ZPos "2" "{ALERTSET}"][!HideMeterGroup Menu][!Redraw]'),
        ('BtnFile', 'EDIT SENSOR IDS', idpage.open_action(ID_SLOTS)),
    ], wexpr='#CritW#', hexpr='#CritH#', h0=826)
    add_vars(ini, v)
    idpage.add(ini, ID_SLOTS, 'CritW', 'CritH', 575, 826)
    return ini


def frame_h(ini):
    """frame() with the height following #CritH#"""
    ini.sec('MeasureFrostedGlass', 'Measure=Plugin', 'Plugin=FrostedGlass', 'Type=#Effect#', 'Corner=Round', 'BorderVisible=0', 'DarkMode=1', 'UpdateDivider=-1')
    ini.sec('MeterFrame', 'Meter=Shape',
            f'Shape=Rectangle {S(1)},{S(1)},{S(W - 2)},((#CritH#-2)*#Scale#),{S(8)} | Fill Color #BGColor#,#Opacity# | StrokeWidth 0',
            f'Shape2=Rectangle {S(1)},{S(1)},{S(W - 2)},((#CritH#-2)*#Scale#),{S(8)} | Fill Color #PanelColor#,120 | StrokeWidth {S(2)} | Stroke Color #FrameColor#',
            'DynamicVariables=1', 'UpdateDivider=-1')


def add_vars(ini, lines):
    """append extra variable lines to the [Variables] section already written"""
    for k, l in enumerate(ini.lines):
        if l == '[Variables]':
            j = k + 1
            while j < len(ini.lines) and ini.lines[j] != '':
                j += 1
            ini.lines[j:j] = lines
            return


def write():
    build().write('Skins/Critical Monitoring/Critical Monitoring.ini')
