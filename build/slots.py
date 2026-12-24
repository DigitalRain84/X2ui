"""Slot skins (591 x 508): Clock, Alarm Clock, Calendar, Process Monitoring; plus the alarm / reminder popup over Master Control."""
import math, re
import os
from paths import ASSETS
from rm import Ini, S, write_text
from common import skin_head, ICON, ROOT, CLOSE, BELL, GEARSVG
from svg2rm import icon_shapes
import ui
from crit import add_vars
from panels import F, fix_key

W, H = 591, 508
DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
OLD = os.path.join(ASSETS, 'LegacyAlarms.inc')


def frame(ini, w=W, h=H, border='#FrameColor#', fill_alpha=120):
    ini.sec('MeasureFrostedGlass', 'Measure=Plugin', 'Plugin=FrostedGlass', 'Type=#Effect#', 'Corner=Round', 'BorderVisible=0', 'DarkMode=1', 'UpdateDivider=-1')
    ini.sec('MeterFrame', 'Meter=Shape',
            f'Shape=Rectangle {S(1)},{S(1)},{S(w - 2)},{S(h - 2)},{S(8)} | Fill Color #BGColor#,#Opacity# | StrokeWidth 0',
            f'Shape2=Rectangle {S(1)},{S(1)},{S(w - 2)},{S(h - 2)},{S(8)} | Fill Color #PanelColor#,{fill_alpha} | StrokeWidth {S(2)} | Stroke Color {border}',
            'DynamicVariables=1', 'UpdateDivider=-1')


def head(ini, first, rest, icons=(), close=True, w=W, resize=False):
    """slim header: two-tone title, header icons from the right: (name, svg, action, tip). resize: the standard resize
    icon goes next to the gear (or next to close when there is no gear), with the send-to-back icon (a minus) beside it.
    The minus only shows while the panel overlaps another X2UI panel (X2uiStack.lua sets StackHide); while it is hidden the
    icons further left close the gap."""
    ui.title(ini, first, rest, extra=['X2Pin=left'])
    icons = list(icons)
    if resize:
        at = next((i + 1 for i, ic in enumerate(icons) if ic[0] == 'Gear'), 0)
        icons.insert(at, ('IconResize', ui.RESIZESVG, ui.resize_act(), 'Resize'))
        icons.insert(at + 1, ('IconBack', BACKSVG, '[!CommandMeasure MeasureStack "Back()"]', 'Send to back'))
    x = w - 18 - 13
    if close:
        ui.header_icon(ini, 'IconClose', CLOSE, x, 21, 'CClose', '[!DeactivateConfig]', 'Close', size=16, extra=['X2Pin=right'])
        x -= 34
    past = False
    for name, svg, act, tip in icons:
        var = 'CResize' if name == 'IconResize' else 'C' + name
        extra = ['X2Pin=right']
        if name == 'IconBack':
            extra.append('Hidden=#StackHide#')
        ui.header_icon(ini, name, svg, x, 21, var, act, tip, size=16, extra=extra)
        if past:   # left of the minus: one icon width further right while the minus is hidden
            fix_key(ini, name, 'X', f'({S(x - 13)}+(34*#StackHide#)*#Scale#)')
        past = past or name == 'IconBack'
        x -= 34
    if resize:
        add_vars(ini, ['StackHide=1', 'CIconBack=#ControlColor#'])
        ini.sec('MeasureStack', 'Measure=Script', 'ScriptFile=#@#Scripts\\X2uiStack.lua',
                comment='shows the send-to-back minus while this panel overlaps another X2UI panel')


BACKSVG = '<path d="M5 12h14"></path>'


def icon_vars(names):
    return [f'C{n}=#ControlColor#' for n in names] + ['CClose=#ControlColor#', 'CResize=#ControlColor#']


def slot_toggle(name, ini_name=None):
    from front import open_front
    return f'{open_front(name)}[!ToggleConfig "{ROOT}\\{name}" "{ini_name or name}.ini"]'


def alarm_page_open():
    """from another skin: open Clock on its alarm page (the old Alarm Clock skin lives inside Clock now). The page flag is
    written first so a Clock that is not running opens on it; a running one is switched over."""
    from front import open_front
    cfg = f'{ROOT}\\Clock'
    return (f'{open_front("Clock")}[!WriteKeyValue Variables PageAlarm 1 "#ROOTCONFIGPATH#Skins\\Clock\\Clock.ini"][!ActivateConfig "{cfg}" "Clock.ini"]'
            f'[!SetVariable PageAlarm 1 "{cfg}"][!UpdateMeasureGroup PageAlarm "{cfg}"][!UpdateMeter * "{cfg}"][!Redraw "{cfg}"]')


# ================================================================================ shared data files
def old_vars():
    b = open(OLD, 'rb').read()
    t = (b.decode('utf-16') if b[:2] == b'\xff\xfe' else b.decode('utf-8-sig')).replace('\r', '')
    return dict(l.split('=', 1) for l in t.split('\n') if '=' in l and not l.startswith(';'))


def write_alarms():
    """@Resources\\Alarms.inc: 7 alarms for each day. Seeded from the two alarms per day in X2ui 3's Variables.inc."""
    ov = old_vars()
    full = {'Sun': 'Sunday', 'Mon': 'Monday', 'Tue': 'Tuesday', 'Wed': 'Wednesday', 'Thu': 'Thursday', 'Fri': 'Friday', 'Sat': 'Saturday'}
    lines = ['; X2UI alarms. Alarm Clock writes this file; Master Control reads it and rings.',
             '; Alarm<Day><n>H / M / P (AM/PM) / On (1 = on)', 'AlarmSound=#@#Sounds\\UI\\Chimes\\Modern\\Alarm.wav', 'Snooze=9']
    for d in DAYS:
        for n in range(1, 8):
            h, m, p, on = '7', '00', 'AM', '0'
            if n <= 2:
                f = full[d]
                h = ov.get(f'{f}Alarm{n}Hour', h).strip() or h
                m = ov.get(f'{f}Alarm{n}Minute', m).strip() or m
                p = ov.get(f'{f}Alarm{n}AMPM', p).strip() or p
                on = ov.get(f'{f}Alarm{n}Enabled', on).strip() or on
            lines += [f'Alarm{d}{n}H={int(h):02d}', f'Alarm{d}{n}M={int(m):02d}', f'Alarm{d}{n}P={p.upper()}', f'Alarm{d}{n}On={on}']
    Ini().sec('Variables', *lines).write('@Resources/Alarms.inc')
    Ini('Popup state: Master Control writes this before it opens the alarm / reminder popup.').sec(
        'Variables', 'PopKind=alarm', 'PopTitle=', 'PopSub=', 'PopMeta=', 'PopBig=', 'PopKey=', 'SnoozeUntil=0', 'SnoozeKind=', 'SnoozeTitle=',
        'SnoozeSub=', 'SnoozeBig=', 'SnoozeKey=').write('@Resources/PopupState.inc')


# ================================================================================ CLOCK
CX, CY, R = 295.5, 244, 190


def clock():
    ini = Ini('X2UI Clock\nAnalogue face: elapsed seconds light the minute ticks; the second hand ticks once a second (Update=1000, the only skin above 2000 ms).\n'
              'The chip shows your next alarm; it and the bell open the alarm page (the old Alarm Clock skin, now inside Clock).')
    skin_head(ini, 'Clock', W, H, update=1000,
              extra_vars=['@Include5=#@#Alarms.inc', *icon_vars(['Bell', 'Cal']), 'HA=0', 'MA=0', 'SA=0', 'SecN=0', 'NextAlarm=ALARMS OFF'])
    frame(ini)
    ini.sec('MeasureFace', 'Measure=Script', 'ScriptFile=#@#Scripts\\ClockFace.lua', comment='hand angles, next alarm')
    head(ini, 'CLOCK', '', [('Cal', ICON['calendar'], slot_toggle('Calendar'), 'Calendar'),
                           ('Bell', BELL, slot_toggle('Alarm Clock'), 'Alarm clock')], resize=True)
    # static ticks: 60 minute ticks (grey), hour ticks drawn after the lit arc so they stay rust
    sh = ['Meter=Shape', 'UpdateDivider=-1', f'Shape=Rectangle 0,0,{S(W)},{S(H - 60)} | Fill Color 0,0,0,1 | StrokeWidth 0']
    k = 2
    for i in range(60):
        if i % 5 == 0:
            continue
        a = math.radians(i * 6)
        x0, y0 = CX + (R - 9) * math.sin(a), CY - (R - 9) * math.cos(a)
        x1, y1 = CX + R * math.sin(a), CY - R * math.cos(a)
        sh.append(f'Shape{k}=Line {S(x0)},{S(y0)},{S(x1)},{S(y1)} | StrokeWidth {S(3)} | Stroke Color #BarZone1# | StrokeStartCap Flat | StrokeEndCap Flat')
        k += 1
    ini.sec('MeterTicks', *sh, 'DynamicVariables=1')
    # elapsed seconds: a dashed arc over the minute ticks, from 12 to the second hand
    r = R - 4.5
    dash_w = 3
    period = 2 * math.pi * r / 60
    delta = math.degrees((dash_w / 2) / r)
    pt = lambda th: (F(f'{CX}+{r}*Sin(({th})*PI/180)'), F(f'{CY}-{r}*Cos(({th})*PI/180)'))
    a0 = -delta
    span = f'(#SecN#*6+{2 * delta})'
    x0, y0 = pt(a0); x1, y1 = pt(f'{a0}+{span}')
    ini.sec('MeterElapsed', 'Meter=Shape',
            f'Shape=Arc {x0},{y0},{x1},{y1},{S(r)},{S(r)},0,0,({span}>180?1:0) | Fill Color 0,0,0,0 | StrokeWidth {S(9)} | Stroke Color #BarZone2# | '
            f'StrokeDashes {dash_w / 9:.4f},{(period - dash_w) / 9:.4f} | StrokeDashCap Flat | StrokeStartCap Flat | StrokeEndCap Flat',
            'DynamicVariables=1')
    # the current second tick
    ini.sec('MeterNowTick', 'Meter=Shape',
            f'Shape=Line {F(f"{CX}+{R - 9}*Sin(#SecN#*6*PI/180)")},{F(f"{CY}-{R - 9}*Cos(#SecN#*6*PI/180)")},'
            f'{F(f"{CX}+{R}*Sin(#SecN#*6*PI/180)")},{F(f"{CY}-{R}*Cos(#SecN#*6*PI/180)")} | StrokeWidth {S(3)} | Stroke Color #TertiaryColor# | StrokeStartCap Flat | StrokeEndCap Flat',
            'DynamicVariables=1')
    sh = ['Meter=Shape', 'UpdateDivider=-1']
    for j, i in enumerate(range(0, 60, 5)):
        a = math.radians(i * 6)
        x0, y0 = CX + (R - 18) * math.sin(a), CY - (R - 18) * math.cos(a)
        x1, y1 = CX + R * math.sin(a), CY - R * math.cos(a)
        sh.append(f'Shape{"" if j == 0 else j + 1}=Line {S(x0)},{S(y0)},{S(x1)},{S(y1)} | StrokeWidth {S(4.5)} | Stroke Color #TitleColor# | StrokeStartCap Flat | StrokeEndCap Flat')
    ini.sec('MeterHourTicks', *sh, 'DynamicVariables=1')

    def hand(name, var, length, tail, width, color, cap='Round'):
        ini.sec(name, 'Meter=Shape',
                f'Shape=Line {F(f"{CX}-{tail}*Sin([#{var}]*PI/180)")},{F(f"{CY}+{tail}*Cos([#{var}]*PI/180)")},'
                f'{F(f"{CX}+{length}*Sin([#{var}]*PI/180)")},{F(f"{CY}-{length}*Cos([#{var}]*PI/180)")} | StrokeWidth {S(width)} | Stroke Color {color} | '
                f'StrokeStartCap {cap} | StrokeEndCap {cap}', 'DynamicVariables=1')
    hand('MeterHourHand', 'HA', 95, 0, 5, '#TertiaryColor#')
    hand('MeterMinuteHand', 'MA', 160, 0, 4, '#GraphDown#')
    hand('MeterSecondHand', 'SA', 172, 24, 1.6, '#TitleColor#', 'Flat')
    ini.sec('MeterHub', 'Meter=Shape', f'Shape=Ellipse {S(CX)},{S(CY)},{S(7)} | Fill Color #PanelColor# | StrokeWidth {S(2)} | Stroke Color #TitleColor#',
            'UpdateDivider=-1', 'DynamicVariables=1')
    ui.rule(ini, 'MeterFootRule', 20, 452.5, 551)
    ini.sec('MeterAlarmChip', 'Meter=String', 'MeterStyle=sText', 'Text=#NextAlarm#', f'X={S(557)}', f'Y={S(477)}', 'StringAlign=RightCenter',
            f'FontSize={ui.pt(12)}', 'FontWeight=600', 'FontColor=#ChipOnText#', 'SolidColor=#ChipOnFill#', 'Padding=(14*#Scale#),(8*#Scale#),(14*#Scale#),(8*#Scale#)',
            f'InlineSetting=CharacterSpacing | {S(0.75)} | {S(0.75)}', 'StringCase=Upper', 'UpdateDivider=10',
            f'LeftMouseUpAction={slot_toggle("Alarm Clock")}', 'ToolTipText=Alarm clock')
    ini.write('Skins/Clock/Clock.ini')
    write_text('@Resources/Scripts/ClockFace.lua', CLOCK_LUA)


CLOCK_LUA = r'''-- ClockFace.lua (X2UI 4): hand angles for the Clock skin (Update=50).
-- The second hand jumps on each new second, overshoots a little and settles, like a quartz movement.
local lastSec, frames = -1, 0
local DAYS = { 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat' }
local FULL = { 'Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' }
local alarmTimer = 0

local function v(name) return SKIN:GetVariable(name) or '' end

local function nextAlarm()
    local now = os.date('*t')
    local nowMin = now.hour * 60 + now.min
    for d = 0, 7 do
        local wd = ((now.wday - 1 + d) % 7) + 1
        local best = nil
        for n = 1, 7 do
            local key = 'Alarm' .. DAYS[wd] .. n
            if v(key .. 'On') == '1' then
                local h = tonumber(v(key .. 'H')) or 0
                local m = tonumber(v(key .. 'M')) or 0
                local p = v(key .. 'P'):upper()
                local h24 = h % 12 + ((p == 'PM') and 12 or 0)
                local t = h24 * 60 + m
                if (d > 0 or t > nowMin) and (best == nil or t < best.t) then best = { t = t, h = h, m = m, p = p } end
            end
        end
        if best then
            local when = string.format('%d:%02d %s', (best.h == 0) and 12 or best.h, best.m, best.p)
            if d == 0 then return 'ALARM: ' .. when end
            if d == 1 then return 'ALARM: ' .. when .. ' TOMORROW' end
            return 'ALARM: ' .. FULL[wd]:sub(1, 3):upper() .. ' ' .. when
        end
    end
    return 'ALARMS OFF'
end

function Update()
    local t = os.date('*t')
    local s = t.sec
    local sa = s * 6
    local ma = (t.min + s / 60) * 6
    local ha = ((t.hour % 12) + t.min / 60) * 30
    SKIN:Bang('!SetVariable', 'SA', string.format('%.2f', sa))
    SKIN:Bang('!SetVariable', 'MA', string.format('%.2f', ma))
    SKIN:Bang('!SetVariable', 'HA', string.format('%.2f', ha))
    SKIN:Bang('!SetVariable', 'SecN', tostring(s))
    alarmTimer = alarmTimer - 1
    if alarmTimer <= 0 then
        alarmTimer = 10
        SKIN:Bang('!SetVariable', 'NextAlarm', nextAlarm())
    end
    return sa
end
'''


# ================================================================================ ALARM CLOCK
def alarmclock():
    ini = Ini('X2UI Alarm Clock\nSeven alarms for each day of the week, the alarm sound and the snooze length. Changes save to\n'
              '@Resources\\Alarms.inc as you make them; Master Control rings the alarms (popup over Master Control).')
    skin_head(ini, 'Alarm Clock', W, H,
              extra_vars=['@Include5=#@#Alarms.inc', *icon_vars([]), 'Day=Wed', 'DayName=WEDNESDAY', 'SoundName=Alarm.wav'])
    frame(ini)
    # Pick= names the file-picker measure for the script (the name gets a prefix when this skin becomes Clock's alarm page)
    ini.sec('MeasureAlarms', 'Measure=Script', 'ScriptFile=#@#Scripts\\AlarmClock.lua', 'Pick=MeasureSoundPick', 'UpdateDivider=-1')
    ini.sec('MeasureSoundPick', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -STA -NonInteractive -Command "Add-Type -AssemblyName System.Windows.Forms; $d=New-Object System.Windows.Forms.OpenFileDialog; '
            '$d.Filter=\'Sounds (*.wav)|*.wav\'; $d.InitialDirectory=\'#@#Sounds\\UI\\Chimes\'; if($d.ShowDialog() -eq \'OK\'){$d.FileName}"',
            'State=Hide', 'OutputType=UTF8', 'RegExpSubstitute=1', 'Substitute="[\\r\\n]+":""', 'FinishAction=[!CommandMeasure MeasureAlarms "Picked()"]',
            comment='BROWSE: a Windows file picker for the alarm sound (.wav, what Rainmeter can play)')
    for n in range(1, 8):
        for part, x, w in (('H', 281, 48), ('M', 345, 48)):
            ini.sec(f'MeasureIn{part}{n}', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
                    f'FontSize={ui.pt(16)}', 'StringAlign=Center', 'InputNumber=1', 'InputLimit=2', 'DefaultValue=[#R' + str(n) + part + ']',
                    f'X={S(x)}', f'Y={S(136 + (n - 1) * 38)}', f'W={S(w)}', f'H={S(30)}', 'DynamicVariables=1', 'UpdateDivider=-1',
                    f'Command1=[!CommandMeasure MeasureAlarms "SetTime({n},\'{part}\',\'$UserInput$\')"]')
    head(ini, 'ALARM', 'CLOCK', close=True, resize=True)
    ini.lines += []
    ini.sec('MeterDayHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=SELECT A DAY', f'X={S(20)}', f'Y={S(44)}', f'FontSize={ui.pt(11)}')
    ui.rule(ini, 'MeterDayRule', 20, 60.5, 551)
    dw = (551 - 60) / 7
    v = []
    for i, d in enumerate(DAYS):
        _, a = ui.button(ini, f'BtnDay{d}', 20 + i * (dw + 10), 70, d.upper(), f'[!CommandMeasure MeasureAlarms "SelectDay(\'{d}\')"]', w=dw)
        v.append(a)
        fix_key(ini, f'BtnDay{d}Text', 'FontColor', f'#Day{d}Text#')
        v += [f'Day{d}Text=#ChipOffText#']
    ini.sec('MeterRowsHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=ALARMS  ·  #DayName#', f'X={S(20)}', f'Y={S(110)}', f'FontSize={ui.pt(11)}')
    ui.rule(ini, 'MeterRowsRule', 20, 126.5, 551)
    for n in range(1, 8):
        y = 136 + (n - 1) * 38
        ini.sec(f'Row{n}Label', 'Meter=String', 'MeterStyle=sLabel', f'Text=ALARM {n}', f'X={S(20)}', f'Y={S(y + 15)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(12)}', comment=f'---------- alarm {n}')
        for part, x in (('H', 281), ('M', 345)):
            ui.box(ini, f'Row{n}{part}Box', x, y, 48, 30, extra=[f'LeftMouseUpAction=[!CommandMeasure MeasureIn{part}{n} "ExecuteBatch 1"]',
                                                               'ToolTipText=Click to type'])
            ini.sec(f'Row{n}{part}', 'Meter=String', 'MeterStyle=sValue', f'Text=[#R{n}{part}]', f'X={S(x + 24)}', f'Y={S(y + 15)}', 'StringAlign=CenterCenter',
                    f'FontSize={ui.pt(18)}')
        ini.sec(f'Row{n}Colon', 'Meter=String', 'MeterStyle=sValue', 'Text=:', f'X={S(337)}', f'Y={S(y + 15)}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(18)}', 'FontColor=#UnitColor#')
        for ap, x in (('AM', 401), ('PM', 459)):
            ini.sec(f'Row{n}{ap}', 'Meter=String', 'MeterStyle=sText', f'Text={ap}', f'X={S(x + 25)}', f'Y={S(y + 15)}', 'StringAlign=CenterCenter',
                    f'FontSize={ui.pt(12)}', 'FontWeight=600', f'FontColor=[#R{n}{ap}Text]', f'SolidColor=[#R{n}{ap}Fill]', f'W={S(50)}', f'H={S(30)}',
                    f'LeftMouseUpAction=[!CommandMeasure MeasureAlarms "SetAP({n},\'{ap}\')"]')
        ini.sec(f'Row{n}OnBox', 'Meter=Shape', f'X={S(517)}', f'Y={S(y)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(55)},{S(29)},{S(3)} | Fill Color [#R{n}OnFill] | StrokeWidth {S(1)} | Stroke Color [#R{n}OnStroke]',
                'DynamicVariables=1', f'LeftMouseUpAction=[!CommandMeasure MeasureAlarms "Toggle({n})"]')
        ini.sec(f'Row{n}On', 'Meter=String', 'MeterStyle=sText', f'Text=[#R{n}OnText]', f'X={S(545)}', f'Y={S(y + 15)}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(12)}', 'FontWeight=600', f'FontColor=[#R{n}OnCol]')
        v += [f'R{n}H=00', f'R{n}M=00', f'R{n}AMText=#ChipOffText#', f'R{n}PMText=#ChipOffText#', f'R{n}AMFill=#ChipOffFill#', f'R{n}PMFill=#ChipOffFill#',
              f'R{n}OnFill=#ChipOffFill#', f'R{n}OnStroke=0,0,0,0', f'R{n}OnText=OFF', f'R{n}OnCol=#ChipOffText#']
    ini.sec('MeterSoundHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=ALARM SOUND', f'X={S(20)}', f'Y={S(402)}', f'FontSize={ui.pt(11)}')
    ui.rule(ini, 'MeterSoundRule', 20, 418.5, 551)
    ini.sec('MeterSoundLab', 'Meter=String', 'MeterStyle=sLabel', 'Text=SOUND', f'X={S(20)}', f'Y={S(443)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(12)}')
    ui.box(ini, 'MeterSoundBox', 208, 428, 230, 30)
    ini.sec('MeterSoundName', 'Meter=String', 'MeterStyle=sText', 'Text=#SoundName#', f'X={S(218)}', f'Y={S(443)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(13)}', 'FontColor=#ValueColor#', f'W={S(212)}', f'H={S(18)}', 'ClipString=1')
    ini.sec('MeterPlay', 'Meter=Shape', f'X={S(446)}', f'Y={S(428)}',
            f'Shape=Rectangle 0,0,{S(34)},{S(30)},{S(3)} | Fill Color #ChipOnFill# | StrokeWidth 0',
            f'Shape2=Path P | Fill Color #TertiaryColor# | StrokeWidth 0', f'P={S(12)},{S(8)} | LineTo {S(24)},{S(15)} | LineTo {S(12)},{S(22)} | ClosePath 1',
            'DynamicVariables=1', '[PlayStop]', 'LeftMouseUpAction=[Play "#AlarmSound#"]', 'RightMouseUpAction=[PlayStop]', 'ToolTipText=Play (right-click to stop)')
    _, a = ui.button(ini, 'BtnBrowse', 488, 428, 'BROWSE', '[!CommandMeasure MeasureAlarms "Browse()"]', w=85, lit=False); v.append(a)
    ini.sec('MeterSnoozeLab', 'Meter=String', 'MeterStyle=sLabel', 'Text=SNOOZE', f'X={S(20)}', f'Y={S(481)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(12)}')
    _, a = ui.button(ini, 'BtnSnzDown', 324, 466, '−', '[!CommandMeasure MeasureAlarms "Snooze(-1)"]', w=30, lit=False); v.append(a)
    ui.box(ini, 'MeterSnoozeBox', 362, 466, 80, 30)
    ini.sec('MeterSnooze', 'Meter=String', 'MeterStyle=sValue', 'Text=#Snooze# MIN', f'X={S(402)}', f'Y={S(481)}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(13)}')
    _, a = ui.button(ini, 'BtnSnzUp', 450, 466, '+', '[!CommandMeasure MeasureAlarms "Snooze(1)"]', w=30, lit=False); v.append(a)
    _, a = ui.button(ini, 'BtnSave', 500, 466, 'SAVE', f'[!Refresh "{ROOT}\\Master Control"][!Refresh "{ROOT}\\Clock"][!DeactivateConfig]', w=73); v.append(a)
    # the play button line above has a stray option; drop it
    ini.lines = [l for l in ini.lines if l != '[PlayStop]']
    add_vars(ini, v)
    ini.write('Skins/Alarm Clock/Alarm Clock.ini')
    write_text('@Resources/Scripts/AlarmClock.lua', ALARMCLOCK_LUA)


ALARMCLOCK_LUA = r'''-- AlarmClock.lua (X2UI 4): the Alarm Clock editor. Every change is written to @Resources\Alarms.inc at once.
local DAYS = { 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat' }
local FULL = { Sun = 'SUNDAY', Mon = 'MONDAY', Tue = 'TUESDAY', Wed = 'WEDNESDAY', Thu = 'THURSDAY', Fri = 'FRIDAY', Sat = 'SATURDAY' }
local FILE, day

local function v(name) return SKIN:GetVariable(name) or '' end
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local function save(k, val) set(k, val); SKIN:Bang('!WriteKeyValue', 'Variables', k, val, FILE) end

local function show()
    set('Day', day); set('DayName', FULL[day])
    for _, d in ipairs(DAYS) do
        set('BtnDay' .. d .. 'Fill', d == day and '#ChipOnFill#' or '#ChipOffFill#')
        set('Day' .. d .. 'Text', d == day and '#ChipOnText#' or '#ChipOffText#')
    end
    for n = 1, 7 do
        local k = 'Alarm' .. day .. n
        set('R' .. n .. 'H', v(k .. 'H')); set('R' .. n .. 'M', v(k .. 'M'))
        local pm = v(k .. 'P'):upper() == 'PM'
        set('R' .. n .. 'AMFill', pm and '#ChipOffFill#' or '#ChipOnFill#'); set('R' .. n .. 'AMText', pm and '#ChipOffText#' or '#ChipOnText#')
        set('R' .. n .. 'PMFill', pm and '#ChipOnFill#' or '#ChipOffFill#'); set('R' .. n .. 'PMText', pm and '#ChipOnText#' or '#ChipOffText#')
        local on = v(k .. 'On') == '1'
        -- ON/OFF uses the toggle colour so it reads differently from the AM/PM pair
        set('R' .. n .. 'OnFill', on and '#ToggleOnColor#,40' or '#ChipOffFill#')
        set('R' .. n .. 'OnStroke', on and '#ToggleOnColor#' or '0,0,0,0')
        set('R' .. n .. 'OnText', on and 'ON' or 'OFF')
        set('R' .. n .. 'OnCol', on and '#ValueColor#' or '#ChipOffText#')
    end
    local snd = SKIN:ReplaceVariables('#AlarmSound#')
    set('SoundName', snd:match('([^\\]+)$') or snd)
    SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

function Initialize()
    FILE = SKIN:ReplaceVariables('#@#Alarms.inc')
    day = DAYS[tonumber(os.date('%w')) + 1]
    show()
end

function SelectDay(d) day = d; show() end

function SetTime(n, part, value)
    local x = tonumber(value)
    if not x then return end
    if part == 'H' then x = math.max(1, math.min(12, math.floor(x))) else x = math.max(0, math.min(59, math.floor(x))) end
    save('Alarm' .. day .. n .. part, string.format('%02d', x)); show()
end

function SetAP(n, ap) save('Alarm' .. day .. n .. 'P', ap); show() end

function Toggle(n)
    local k = 'Alarm' .. day .. n .. 'On'
    save(k, v(k) == '1' and '0' or '1'); show()
end

function Snooze(d)
    local s = math.max(1, math.min(60, (tonumber(v('Snooze')) or 9) + d))
    save('Snooze', tostring(s)); show()
end

-- opens the sounds folder: put a .wav there, then type its name with the right-click menu entry or in Alarms.inc
-- BROWSE: a Windows file picker (no text file to edit); the chosen .wav becomes the alarm sound
function Browse()
    SKIN:Bang('!CommandMeasure', SELF:GetOption('Pick', 'MeasureSoundPick'), 'Run')
end

function Picked()
    local m = SKIN:GetMeasure(SELF:GetOption('Pick', 'MeasureSoundPick'))
    local path = m and ((m:GetStringValue() or ''):gsub('^%s+', ''):gsub('%s+$', '')) or ''
    if path ~= '' then save('AlarmSound', path); show() end
end
'''


# ================================================================================ MASTER CONTROL POPUP (alarms and reminders)
def mcpopup():
    w, h = 389, 508
    ini = Ini('X2UI alarm / reminder popup\nOpened by Master Control (Scripts\\MCWatch.lua) over itself when an alarm is due or a calendar reminder comes up.\n'
              'Alarms loop the alarm sound until you snooze or dismiss; reminders chime once.')
    skin_head(ini, 'Alarm', w, h,
              extra_vars=['@Include5=#@#PopupState.inc', '@Include6=#@#Alarms.inc', 'CClose=#ControlColor#', 'Accent=#AlarmColor#', 'Ringing=', 'Dot=·',
                          'SnoozeText=SNOOZE'],
              rain=['; the looping alarm sound belongs to Rainmeter, not the skin: stop it however the popup closes', 'OnCloseAction=[PlayStop]'])
    frame(ini, w, h, border='#Accent#', fill_alpha=235)
    ini.sec('MeasurePopup', 'Measure=Script', 'ScriptFile=#@#Scripts\\MCPopup.lua')
    for kind, svg, size in (('alarm', ICON['alarm'], 18), ('reminder', BELL, 18)):
        shapes, paths = icon_shapes(svg, 0, 0, size, '#Accent#', sw=1.8, name=f'H{kind}')
        ini.sec(f'Head{kind}', 'Meter=Shape', f'X={S(20)}', f'Y={S(12)}', *[f'Shape{"" if i == 0 else i + 1}={s}' for i, s in enumerate(shapes)],
                *[f'{a}={b}' for a, b in paths.items()], 'DynamicVariables=1', f'Group={kind}', 'Hidden=1')
        shapes, paths = icon_shapes(svg, 0, 0, 64, '#Accent#', sw=1.6, name=f'B{kind}')
        ini.sec(f'Big{kind}', 'Meter=Shape', f'X={S(w / 2 - 32)}', f'Y={S(126)}', *[f'Shape{"" if i == 0 else i + 1}={s}' for i, s in enumerate(shapes)],
                *[f'{a}={b}' for a, b in paths.items()], 'DynamicVariables=1', f'Group={kind}', 'Hidden=1')
    ini.sec('MeterKind', 'Meter=String', 'MeterStyle=sTitle', 'Text=#PopTitle#', f'X={S(48)}', f'Y={S(23)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(14)}',
            'FontColor=#Accent#', 'StringCase=Upper')
    ui.header_icon(ini, 'IconClose', CLOSE, w - 31, 23, 'CClose', '[!CommandMeasure MeasurePopup "Dismiss()"]', 'Dismiss', size=16)
    ini.sec('MeterBig', 'Meter=String', 'MeterStyle=sValue', 'Text=#PopBig#', f'X={S(w / 2)}', f'Y={S(206)}', 'StringAlign=Center', f'FontSize={ui.pt(40)}',
            'FontColor=#TertiaryColor#', 'InlinePattern2=(AM|PM)$', 'InlineSetting2=Color | #DimColor#', f'W={S(w - 40)}', f'H={S(56)}', 'ClipString=1',
            'StringCase=Upper')
    # all caps, like the rest of the suite (alarm and reminder text, whatever case it was typed in)
    ini.sec('MeterSub', 'Meter=String', 'MeterStyle=sText', 'Text=#PopSub#', f'X={S(w / 2)}', f'Y={S(266)}', 'StringAlign=Center', f'FontSize={ui.pt(15)}',
            f'W={S(w - 40)}', f'H={S(22)}', 'ClipString=1', 'StringCase=Upper')
    ini.sec('MeterMeta', 'Meter=String', 'MeterStyle=sLabel', 'Text=#PopMeta##Ringing#', f'X={S(w / 2)}', f'Y={S(296)}', 'StringAlign=Center',
            f'FontSize={ui.pt(11)}')
    v = []
    _, a = ui.button(ini, 'BtnSnooze', 20, 402, 'SNOOZE', '[!CommandMeasure MeasurePopup "Snooze()"]', w=w - 40, h=40, lit=False, text_var='#SnoozeText#')
    v.append(a)
    _, a = ui.button(ini, 'BtnDismiss', 20, 450, 'DISMISS', '[!CommandMeasure MeasurePopup "Dismiss()"]', w=w - 40, h=40); v.append(a)
    add_vars(ini, v)
    ini.write('Skins/Master Control/Alarm/Alarm.ini')
    write_text('@Resources/Scripts/MCPopup.lua', MCPOPUP_LUA)
    write_text('@Resources/Scripts/MCWatch.lua', MCWATCH_LUA)


MCPOPUP_LUA = r'''-- MCPopup.lua (X2UI 4): alarm / reminder popup over Master Control.
local STATE, kind, started

local function v(n) return SKIN:GetVariable(n) or '' end
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end

function Initialize()
    STATE = SKIN:ReplaceVariables('#@#PopupState.inc')
    kind = v('PopKind')
    started = os.time()
    SKIN:Bang('!ShowMeterGroup', kind)
    if kind == 'alarm' then
        set('Accent', '#AlarmColor#')
        set('SnoozeText', 'SNOOZE ' .. v('Snooze') .. ' MIN')
        SKIN:Bang('[PlayLoop "' .. SKIN:ReplaceVariables('#AlarmSound#') .. '"]')   -- Play / PlayLoop / PlayStop take no '!'
    else
        set('Accent', '#ReminderColor#')
        set('SnoozeText', 'SNOOZE 10 MIN')
        SKIN:Bang('[Play "' .. SKIN:ReplaceVariables('#@#Sounds\\UI\\Chimes\\Modern\\Chime.wav') .. '"]')
    end
end

function Update()
    if kind == 'alarm' then
        local s = os.time() - started
        set('Ringing', string.format('  ' .. v('Dot') .. '  %d:%02d', math.floor(s / 60), s % 60))
    end
    return 0
end

local function close()
    SKIN:Bang('[PlayStop]')
    SKIN:Bang('!DeactivateConfig')
end

function Snooze()
    local mins = (kind == 'alarm') and (tonumber(v('Snooze')) or 9) or 10
    local w = function(k, val) SKIN:Bang('!WriteKeyValue', 'Variables', k, val, STATE) end
    w('SnoozeUntil', tostring(os.time() + mins * 60)); w('SnoozeKind', kind); w('SnoozeTitle', v('PopTitle'))
    w('SnoozeSub', v('PopSub')); w('SnoozeBig', v('PopBig')); w('SnoozeKey', v('PopKey'))
    close()
end

function Dismiss() close() end
'''

MCWATCH_LUA = r'''-- MCWatch.lua (X2UI 4), runs in Master Control: rings alarms (Alarms.inc), shows calendar reminders
-- (Calendar\Events.txt entries with a time, ReminderLead minutes before) and repeats snoozed popups.
-- The popup opens over Master Control at its current position.
local DAYS = { 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat' }
local FULL = { 'Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' }
local MONTHS = { 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December' }
local STATE, POPUP, EVENTS, lastMin, fired

local function v(n) return SKIN:GetVariable(n) or '' end

function Initialize()
    STATE = SKIN:ReplaceVariables('#@#PopupState.inc')
    POPUP = SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\Master Control\\Alarm'
    EVENTS = SKIN:ReplaceVariables('#@#Calendar\\Events.txt')
    lastMin = -1
    fired = {}
end

local function readState()
    local t = {}
    local f = io.open(STATE, 'rb')
    if not f then return t end
    local s = f:read('*all'); f:close()
    if s:sub(1, 2) == '\255\254' then s = s:sub(3):gsub('(.)%z', '%1') end
    for k, val in s:gmatch('([%w]+)=([^\r\n]*)') do t[k] = val end
    return t
end

local function open(kindv, title, big, sub, meta, key)
    local w = function(k, val) SKIN:Bang('!WriteKeyValue', 'Variables', k, val, STATE) end
    w('PopKind', kindv); w('PopTitle', title); w('PopBig', big); w('PopSub', sub); w('PopMeta', meta); w('PopKey', key)
    SKIN:Bang('!ActivateConfig', POPUP, 'Alarm.ini')
    SKIN:Bang('!Move', tostring(SKIN:GetX()), tostring(SKIN:GetY()), POPUP)
    SKIN:Bang('!ZPos', '2', POPUP)
end

local function fmt12(h, m)
    local p = (h >= 12) and 'PM' or 'AM'
    local hh = h % 12; if hh == 0 then hh = 12 end
    return string.format('%d:%02d %s', hh, m, p), p
end

local function checkAlarms(t)
    local d = DAYS[t.wday]
    for n = 1, 7 do
        local k = 'Alarm' .. d .. n
        if v(k .. 'On') == '1' then
            local h = (tonumber(v(k .. 'H')) or 0) % 12 + ((v(k .. 'P'):upper() == 'PM') and 12 or 0)
            local m = tonumber(v(k .. 'M')) or 0
            if h == t.hour and m == t.min then
                local key = 'A' .. d .. n .. os.date('%Y%m%d')
                if not fired[key] then
                    fired[key] = true
                    open('alarm', 'ALARM', (fmt12(h, m)), 'Alarm ' .. n .. '  ' .. v('Dot') .. '  ' .. FULL[t.wday], 'RINGING', key)
                    return
                end
            end
        end
    end
end

-- Events.txt (the Calendar writes it): "YYYY-MM-DD HH:MM|Title", and repeating ones with a time:
-- "weekly Fri 18:00|Title", "biweekly 2026-12-26 09:00|Title", "monthly 18 09:00|Title", "yearly 12-24 19:00|Title".
-- Entries without a time don't remind.
local WDAY = { sun = 1, mon = 2, tue = 3, wed = 4, thu = 5, fri = 6, sat = 7 }
-- a day number that counts whole days, from the date alone (CalendarView.lua has the same one)
local function dayNo(y, m, d)
    if m <= 2 then y, m = y - 1, m + 12 end
    return 365 * y + math.floor(y / 4) - math.floor(y / 100) + math.floor(y / 400) + math.floor((153 * (m - 3) + 2) / 5) + d
end

-- when (os.time) does this line happen today or tomorrow? (tomorrow matters when the lead time crosses midnight)
local function occurrences(line)
    local out = {}
    local y, mo, d, h, mi, title = line:match('^%s*(%d%d%d%d)%-(%d%d)%-(%d%d)%s+(%d%d?):(%d%d)%s*|%s*(.-)%s*$')
    if y then
        out[1] = { os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi), sec = 0 }), title }
        return out
    end
    local spec, t2 = line:match('^%s*(.-)%s*|%s*(.-)%s*$')
    if not spec then return out end
    local kind, a1, rh, rm = spec:match('^(%a+)%s+(%S+)%s+(%d%d?):(%d%d)$')
    if not kind then return out end
    kind = kind:lower()
    for off = 0, 1 do
        local base = os.date('*t', os.time() + off * 86400)
        local hit = false
        if kind == 'weekly' then hit = WDAY[a1:sub(1, 3):lower()] == base.wday
        elseif kind == 'biweekly' then
            -- every 14 days from the date in the entry ("biweekly 2026-12-26 09:00|Payday")
            local by, bm, bd = a1:match('^(%d%d%d%d)%-(%d%d)%-(%d%d)$')
            if by then
                local d0, d1 = dayNo(tonumber(by), tonumber(bm), tonumber(bd)), dayNo(base.year, base.month, base.day)
                hit = d1 >= d0 and (d1 - d0) % 14 == 0
            end
        elseif kind == 'monthly' then hit = tonumber(a1) == base.day
        elseif kind == 'yearly' then
            local ym, yd = a1:match('^(%d%d?)%-(%d%d?)$')
            hit = ym and tonumber(ym) == base.month and tonumber(yd) == base.day
        end
        if hit then
            out[#out + 1] = { os.time({ year = base.year, month = base.month, day = base.day, hour = tonumber(rh), min = tonumber(rm), sec = 0 }), t2 }
        end
    end
    return out
end

local function checkReminders(t)
    local lead = tonumber(v('ReminderLead')) or 60
    local f = io.open(EVENTS, 'r')
    if not f then return end
    local now = os.time()
    for line in f:lines() do
        if not line:match('^%s*;') then
            for _, oc in ipairs(occurrences(line)) do
                local at, title = oc[1], oc[2]
                local due = at - lead * 60
                local key = 'R' .. os.date('%Y%m%d%H%M', at) .. title
                if now >= due and now < due + 60 and not fired[key] then
                    fired[key] = true
                    local when = os.date('*t', at)
                    local tt = fmt12(when.hour, when.min)
                    local mins = math.floor((at - now) / 60 + 0.5)
                    local meta = (mins >= 60) and ('IN ' .. math.floor(mins / 60 + 0.5) .. ' HOUR' .. ((mins >= 90) and 'S' or '')) or ('IN ' .. mins .. ' MIN')
                    open('reminder', 'REMINDER', title, FULL[when.wday] .. ', ' .. MONTHS[when.month] .. ' ' .. when.day .. '  ' .. v('Dot') .. '  ' .. tt, meta, key)
                    f:close()
                    return
                end
            end
        end
    end
    f:close()
end

local function checkSnooze()
    local s = readState()
    local untilT = tonumber(s.SnoozeUntil or '0') or 0
    if untilT > 0 and os.time() >= untilT then
        SKIN:Bang('!WriteKeyValue', 'Variables', 'SnoozeUntil', '0', STATE)
        open(s.SnoozeKind or 'alarm', s.SnoozeTitle or 'ALARM', s.SnoozeBig or '', s.SnoozeSub or '', (s.SnoozeKind == 'alarm') and 'RINGING' or 'SNOOZED', s.SnoozeKey or '')
    end
end

function Update()
    local t = os.date('*t')
    if t.min ~= lastMin then
        lastMin = t.min
        checkAlarms(t)
        checkReminders(t)
    end
    if t.sec % 10 == 0 then checkSnooze() end
    return 0
end
'''


def build():
    write_alarms(); clock(); alarmclock(); mcpopup()
