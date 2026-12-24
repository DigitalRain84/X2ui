import os
"""Calendar and Process Monitoring slot skins."""
from rm import Ini, S, write_text, OUT
from common import skin_head, ICON, ROOT, BELL
import ui
from crit import add_vars
from panels import F, fix_key
from slots import frame, head, icon_vars, slot_toggle, W, H, alarm_page_open

CW, CH, GX, GY, GAP = (551 - 24) / 7, 60, 20, 114, 4


# ================================================================================ CALENDAR
def calendar():
    ini = Ini('X2UI Calendar\nMonth view with holidays, your events and ICS subscriptions.\n'
              '  Click a day: its events, and a form to add one (title, time, once / weekly / biweekly / monthly / yearly). Click one of\n'
              '  your events to change it; DELETE (twice) removes it. EVENTS lists all of yours. Everything is saved to\n'
              '  @Resources\\Calendar\\Events.txt by the skin; you never need to open it. EVENTS > SUBSCRIPTIONS adds ICS calendars.\n'
              '  Timed events remind you (popup over Master Control) ReminderLead minutes before.\n'
              '  ICS: put calendar URLs (one per line) in @Resources\\Calendar\\Subscriptions.txt; they refresh twice a day.')
    skin_head(ini, 'Calendar', W, H,
              extra_vars=[*icon_vars(['Bell']), 'MonthName=', 'YearText=', 'CalHolidays=1', 'TodayFill=#ChipOnFill#',
                          'TodayText=#ChipOnText#'])
    frame(ini)
    ini.sec('MeasureCal', 'Measure=Script', 'ScriptFile=#@#Scripts\\CalendarView.lua', 'UpdateDivider=60')
    ini.sec('MeasureIcs', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\Get-Ics.ps1" -Folder "#@#Calendar"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=60000', 'FinishAction=[!SetVariable DPMsg2 "UPDATED"][!CommandMeasure MeasureCal "Load()"]')
    ini.sec('MeasureIcsTimer', 'Measure=Calc', 'Formula=1', 'UpdateDivider=10800', 'OnUpdateAction=[!CommandMeasure MeasureIcs "Run"]',
            comment='ICS subscriptions: on load and every 6 hours')
    head(ini, 'CALENDAR', '', [('Bell', BELL, alarm_page_open(), 'Alarm clock')], resize=True)
    v = []
    _, a = ui.button(ini, 'BtnToday', 20, 46, 'TODAY', '[!CommandMeasure MeasureCal "Today()"]', w=88); v.append(a)
    fix_key(ini, 'BtnTodayText', 'FontColor', '#TodayText#')
    _, a = ui.button(ini, 'BtnEvents', 116, 46, 'EVENTS', '[!CommandMeasure MeasureCal "OpenList()"]', w=80, lit=False); v.append(a)
    for name, x, pts, act in (('Prev', 321, f'{S(19)},{S(10)} | LineTo {S(19)},{S(20)} | LineTo {S(11)},{S(15)} | ClosePath 1', 'Prev()'),
                              ('Next', 541, f'{S(11)},{S(10)} | LineTo {S(11)},{S(20)} | LineTo {S(19)},{S(15)} | ClosePath 1', 'Next()')):
        ini.sec(f'Btn{name}', 'Meter=Shape', f'X={S(x)}', f'Y={S(46)}', f'Shape=Rectangle 0,0,{S(30)},{S(30)},{S(3)} | Fill Color [#Nav{name}Fill] | StrokeWidth 0',
                f'Shape2=Path P | Fill Color #TertiaryColor# | StrokeWidth 0', f'P={pts}', 'DynamicVariables=1',
                f'MouseOverAction=[!SetVariable Nav{name}Fill "#BoxColor#"][!UpdateMeter Btn{name}][!Redraw]',
                f'MouseLeaveAction=[!SetVariable Nav{name}Fill "#ChipOnFill#"][!UpdateMeter Btn{name}][!Redraw]',
                f'LeftMouseUpAction=[!CommandMeasure MeasureCal "{act}"]')
        v.append(f'Nav{name}Fill=#ChipOnFill#')
    ini.sec('MeterMonth', 'Meter=String', 'MeterStyle=sTitle', 'Text=#MonthName# #YearText#', f'X={S(446)}', f'Y={S(61)}', 'StringAlign=CenterCenter',
            f'FontSize={ui.pt(16)}', 'InlinePattern2=^\\S+', 'InlineSetting2=Color | #TitleColor#', 'InlinePattern3=\\d+$', 'InlineSetting3=Color | #TertiaryColor#',
            'MouseScrollUpAction=[!CommandMeasure MeasureCal "Prev()"]', 'MouseScrollDownAction=[!CommandMeasure MeasureCal "Next()"]')
    # weekday names: they follow CalWeekStart (1 = Sunday ... 7 = Saturday); clicking one starts the week on it
    for i, d in enumerate(['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT']):
        ini.sec(f'MeterDow{i}', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#Dow{i}]', f'X={S(GX + i * (CW + GAP) + CW / 2)}', f'Y={S(92)}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(11)}', 'SolidColor=0,0,0,1', f'Padding={S(10)},{S(4)},{S(10)},{S(4)}', 'DynamicVariables=1', f'ToolTipText=[#DowTip{i}]',
                f'LeftMouseUpAction=[!CommandMeasure MeasureCal "WeekStart({i})"]')
        v += [f'Dow{i}={d}', f'DowTip{i}=']
    ui.rule(ini, 'MeterDowRule', 20, 103.5, 551)
    for c in range(42):
        r, k = divmod(c, 7)
        x, y = GX + k * (CW + GAP), GY + r * (CH + GAP)
        ini.sec(f'Cell{c}', 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(CW - 1)},{S(CH - 1)},{S(3)} | Fill Color [#CF{c}] | StrokeWidth {S(1)} | Stroke Color [#CB{c}]',
                'DynamicVariables=1', f'ToolTipText=[#CT{c}]', 'ToolTipWidth=(320*#Scale#)',
                f'LeftMouseUpAction=[!CommandMeasure MeasureCal "OpenDay({c})"]', comment=f'---------- day cell {c}' if c == 0 else None)
        ini.sec(f'Day{c}', 'Meter=String', 'MeterStyle=sValue', f'Text=[#CD{c}]', f'X={S(x + 8)}', f'Y={S(y + 5)}', f'FontSize={ui.pt(15)}',
                f'FontColor=[#CC{c}]')
        # two entries: the first right under the day number, the second below it (the rest: +N and the tooltip)
        ini.sec(f'TagA{c}', 'Meter=Shape', f'X={S(x + 6)}', f'Y={S(y + 27)}', f'Shape=Line 0,0,0,{S(11)} | StrokeWidth {S(2)} | Stroke Color #BarZone2#',
                'DynamicVariables=1', f'Group=TagA{c}', 'Hidden=1')
        ini.sec(f'EvA{c}', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#CEA{c}]', f'X={S(x + 12)}', f'Y={S(y + 32.5)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(9)}', f'FontColor=[#CECA{c}]', f'W={S(CW - 16)}', f'H={S(13)}', 'ClipString=1', f'Group=TagA{c}', 'Hidden=1')
        ini.sec(f'Tag{c}', 'Meter=Shape', f'X={S(x + 6)}', f'Y={S(y + 42)}', f'Shape=Line 0,0,0,{S(11)} | StrokeWidth {S(2)} | Stroke Color #BarZone2#',
                'DynamicVariables=1', f'Group=Tag{c}', 'Hidden=1')
        ini.sec(f'Ev{c}', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#CE{c}]', f'X={S(x + 12)}', f'Y={S(y + 47.5)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(9)}', f'FontColor=[#CEC{c}]', f'W={S(CW - 16)}', f'H={S(13)}', 'ClipString=1', f'Group=Tag{c}', 'Hidden=1')
        v += [f'CF{c}=0,0,0,1', f'CB{c}=#BoxColor#', f'CD{c}=', f'CC{c}=#ValueColor#', f'CE{c}=', f'CEC{c}=#TertiaryColor#', f'CT{c}=', f'CEA{c}=',
              f'CECA{c}=#TertiaryColor#']
    day_page(ini, v)
    add_vars(ini, v)
    ini.write('Skins/Calendar/Calendar.ini')
    write_text('@Resources/Scripts/CalendarView.lua', CAL_LUA)
    write_text('@Resources/Scripts/Get-Ics.ps1', ICS_PS1)
    write_text('@Resources/Calendar/Events.txt',
               '; X2UI calendar events. One per line; lines starting with ; are ignored.\n'
               ';   2026-12-09 15:00|Dentist      one day, with a time (reminds you ReminderLead minutes before)\n'
               ';   2026-12-31|NYE                one day, all day\n'
               ';   yearly 12-24|Eve             every year\n'
               ';   monthly 18|Payday            every month on that day\n'
               ';   weekly Fri|Pizza             every week on that day\n'
               ';   biweekly 2026-12-26|Payday   every other week, counted from that date\n')
    write_text('@Resources/Calendar/Subscriptions.txt', '; ICS calendar URLs (one per line), e.g. a Google Calendar "secret address in iCal format".\n')


DP_ROWS = 10      # rows on the page (a day shows 6 above its form; EVENTS shows all 10)


def day_page(ini, v):
    """A page over the calendar (below its header): one day's events and the add / change form, or (EVENTS) every event
    of yours. Shown while DPOpen=1; the form while DPForm=1. CalendarView.lua fills it and writes Events.txt."""
    vis = '(#DPOpen#=0)'
    form = '((#DPOpen#=0)||(#DPForm#=0))'
    g = 'Group=DayPage'
    ini.sec('DPCover', 'Meter=Shape', f'X={S(8)}', f'Y={S(40)}',
            f'Shape=Rectangle 0,0,{S(575)},{S(460)},{S(6)} | Fill Color #BGColor#,255 | StrokeWidth 0',
            f'Shape2=Rectangle 0,0,{S(575)},{S(460)},{S(6)} | Fill Color #PanelColor#,235 | StrokeWidth 0',
            'DynamicVariables=1', g, f'Hidden={vis}', 'LeftMouseUpAction=[]', 'MouseOverAction=[]',
            'MouseScrollUpAction=[!CommandMeasure MeasureCal "Scroll(-1)"]', 'MouseScrollDownAction=[!CommandMeasure MeasureCal "Scroll(1)"]',
            comment='---------- day page: covers the month while open')
    ini.sec('DPHead', 'Meter=String', 'MeterStyle=sTitle', 'Text=#DPHead#', f'X={S(20)}', f'Y={S(61)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(14)}',
            'InlinePattern2=^[^,]+', 'InlineSetting2=Color | #TitleColor#', f'W={S(420)}', f'H={S(24)}', 'ClipString=1', 'DynamicVariables=1', g, f'Hidden={vis}')
    _, a = ui.button(ini, 'DPBack', 571 - ui.chip_w('BACK'), 46, 'BACK', '[!CommandMeasure MeasureCal "Back()"]', lit=False, group='DayPage', hidden=vis); v.append(a)
    ui.rule(ini, 'DPHeadRule', 20, 83.5, 551, group='DayPage', hidden=vis)
    ini.sec('DPEmpty', 'Meter=String', 'MeterStyle=sLabel', 'Text=#DPEmpty#', f'X={S(20)}', f'Y={S(106)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(12)}',
            'DynamicVariables=1', g, f'Hidden={vis}')
    for i in range(DP_ROWS):
        y = 88 + i * 36
        gr = f'Group=DayPage | DPRow{i}'
        hid = f'((#DPOpen#=0)||(#DPShow{i}#=0))'
        ini.sec(f'DPRow{i}Box', 'Meter=Shape', f'X={S(20)}', f'Y={S(y)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(550)},{S(31)},{S(3)} | Fill Color [#DPFill{i}] | StrokeWidth {S(1)} | Stroke Color [#DPLine{i}]',
                'DynamicVariables=1', gr, f'Hidden={hid}',
                f'MouseOverAction=[!SetVariable DPLine{i} "#BoxColor#"][!UpdateMeter DPRow{i}Box][!Redraw]',
                f'MouseLeaveAction=[!SetVariable DPLine{i} "#BoxColor#,60"][!UpdateMeter DPRow{i}Box][!Redraw]',
                f'LeftMouseUpAction=[!CommandMeasure MeasureCal "RowClick({i})"]', f'ToolTipText=[#DPTip{i}]',
                'MouseScrollUpAction=[!CommandMeasure MeasureCal "Scroll(-1)"]', 'MouseScrollDownAction=[!CommandMeasure MeasureCal "Scroll(1)"]',
                comment=f'event row {i}')
        ini.sec(f'DPRow{i}When', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#DPWhen{i}]', f'X={S(32)}', f'Y={S(y + 16)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(11)}', 'FontColor=#HeaderColor#', f'W={S(140)}', f'H={S(15)}', 'ClipString=1', 'DynamicVariables=1', gr, f'Hidden={hid}')
        ini.sec(f'DPRow{i}Title', 'Meter=String', 'MeterStyle=sValue', f'Text=[#DPTitle{i}]', f'X={S(180)}', f'Y={S(y + 16)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(13)}', f'W={S(290)}', f'H={S(18)}', 'ClipString=1', 'DynamicVariables=1', gr, f'Hidden={hid}')
        ini.sec(f'DPRow{i}Tag', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#DPTag{i}]', f'X={S(560)}', f'Y={S(y + 16)}', 'StringAlign=RightCenter',
                f'FontSize={ui.pt(10)}', f'FontColor=[#DPTagCol{i}]', 'SolidColor=0,0,0,1', f'Padding={S(6)},{S(6)},0,{S(6)}', 'DynamicVariables=1', gr, f'Hidden={hid}',
                f'LeftMouseUpAction=[!CommandMeasure MeasureCal "TagClick({i})"]',
                comment='DELETE (your events; click twice) or what the entry is (HOLIDAY, SUBSCRIBED)')
        v += [f'DPShow{i}=0', f'DPWhen{i}=', f'DPTitle{i}=', f'DPTag{i}=', f'DPTagCol{i}=#LabelColor#', f'DPFill{i}=0,0,0,1', f'DPLine{i}=#BoxColor#,60', f'DPTip{i}=']
    # ---- form (day view)
    gf = 'Group=DayPage | DPForm'
    ui.rule(ini, 'DPFormRule', 20, 309.5, 551, group='DayPage', hidden=form)
    ini.sec('DPFormHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=#DPFormHead#', f'X={S(20)}', f'Y={S(325)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}',
            'DynamicVariables=1', gf, f'Hidden={form}')
    for name, x, y, w, var, ph, cmd in (('Title', 20, 338, 551, 'DPFTitle', 'CLICK TO TYPE WHAT IT IS', 'SetTitle'),
                                        ('Time', 20, 390, 100, 'DPFTime', 'ALL DAY', 'SetTime')):
        ini.sec(f'DP{name}Box', 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(w - 1)},{S(33)},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
                'DynamicVariables=1', gf, f'Hidden={form}', f'LeftMouseUpAction=[!CommandMeasure MeasureIn{name} "ExecuteBatch 1"]',
                f'ToolTipText={"What the event is" if name == "Title" else "15:00, 3:00 PM or 3pm; empty = all day"}')
        ini.sec(f'DP{name}Text', 'Meter=String', 'MeterStyle=sValue', f'Text=[#{var}Shown]', f'X={S(x + 12)}', f'Y={S(y + 17)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(13)}', f'FontColor=[#{var}Col]', f'W={S(w - 24)}', f'H={S(18)}', 'ClipString=1', 'DynamicVariables=1', gf, f'Hidden={form}')
        ini.sec(f'MeasureIn{name}', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
                f'FontSize={ui.pt(13)}', f'DefaultValue=[#{var}]', 'InputLimit=120' if name == 'Title' else 'InputLimit=8', 'DynamicVariables=1', 'UpdateDivider=-1',
                f'X2Box=DP{name}Box', f'Command1=[!CommandMeasure MeasureCal "{cmd}([[$UserInput$]])"]')
        v += [f'{var}=', f'{var}Shown={ph}', f'{var}Col=#DimColor#']
    x = 136
    for k in ('ONCE', 'WEEKLY', 'BIWEEKLY', 'MONTHLY', 'YEARLY'):
        w = ui.chip_w(k)
        ini.sec(f'DPRep{k}', 'Meter=Shape', f'X={S(x)}', f'Y={S(392)}', f'Shape=Rectangle 0,0,{S(w)},{S(30)},{S(3)} | Fill Color [#DPRep{k}Fill] | StrokeWidth 0',
                'DynamicVariables=1', gf, f'Hidden={form}', f'LeftMouseUpAction=[!CommandMeasure MeasureCal "SetRepeat(\'{k.lower()}\')"]',
                f'ToolTipText=[#DPRep{k}Tip]')
        ini.sec(f'DPRep{k}Text', 'Meter=String', 'MeterStyle=sText', f'Text={k}', f'X={S(x + w / 2)}', f'Y={S(407)}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(12)}', 'FontWeight=600', f'FontColor=[#DPRep{k}Col]', f'InlineSetting=CharacterSpacing | {S(0.75)} | {S(0.75)}',
                'DynamicVariables=1', gf, f'Hidden={form}')
        v += [f'DPRep{k}Fill=#ChipOffFill#', f'DPRep{k}Col=#ChipOffText#', f'DPRep{k}Tip=']
        x += w + 6
    ini.sec('DPMsg', 'Meter=String', 'MeterStyle=sLabel', 'Text=#DPMsg#', f'X={S(20)}', f'Y={S(461)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}',
            f'W={S(300)}', f'H={S(15)}', 'ClipString=1', 'DynamicVariables=1', gf, f'Hidden={form}')
    _, a = ui.button(ini, 'DPCancel', 0, 446, 'CANCEL EDIT', '[!CommandMeasure MeasureCal "ClearForm()"]', lit=False, group='DayPage',
                     hidden='((#DPOpen#=0)||(#DPForm#=0)||(#DPEditing#=0))'); v.append(a)
    fix_key(ini, 'DPCancel', 'X', S(571 - 110 - 8 - ui.chip_w('CANCEL EDIT'))); fix_key(ini, 'DPCancelText', 'X', S(571 - 110 - 8 - ui.chip_w('CANCEL EDIT') / 2))
    _, a = ui.button(ini, 'DPSave', 571 - 110, 446, 'ADD', '[!CommandMeasure MeasureCal "Save()"]', w=110, group='DayPage', hidden=form, text_var='#DPSaveText#'); v.append(a)
    # ---- EVENTS list: a SUBSCRIPTIONS button switches to the subscribed (ICS) calendars
    lst0 = '((#DPOpen#=0)||(#DPForm#=1)||(#DPSubs#=1))'
    _, a = ui.button(ini, 'DPSubsBtn', 571 - ui.chip_w('BACK') - 8 - ui.chip_w('SUBSCRIPTIONS'), 46, 'SUBSCRIPTIONS', '[!CommandMeasure MeasureCal "OpenSubs()"]',
                     lit=False, group='DayPage', hidden=lst0); v.append(a)
    sub = '((#DPOpen#=0)||(#DPSubs#=0))'
    gs = 'Group=DayPage | DPSubs'
    ui.rule(ini, 'DPSubRule', 20, 381.5, 551, group='DayPage', hidden=sub)
    ini.sec('DPSubHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=ADD A CALENDAR (ITS ICS / ICAL WEB ADDRESS)', f'X={S(20)}', f'Y={S(397)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(11)}', gs, f'Hidden={sub}', 'DynamicVariables=1',
            'ToolTipText=Google Calendar: Settings > your calendar > Secret address in iCal format. Outlook: Publish calendar > ICS link.')
    ini.sec('DPSubBox', 'Meter=Shape', f'X={S(20)}', f'Y={S(410)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{S(430)},{S(29)},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'DynamicVariables=1', gs, f'Hidden={sub}', '[!CommandMeasure MeasureInSub "ExecuteBatch 1"]'.join(['LeftMouseUpAction=', '']))
    ini.sec('DPSubText', 'Meter=String', 'MeterStyle=sText', 'Text=[#DPSubShown]', f'X={S(32)}', f'Y={S(425)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(12)}',
            'FontColor=[#DPSubCol]', f'W={S(408)}', f'H={S(17)}', 'ClipString=1', 'DynamicVariables=1', gs, f'Hidden={sub}')
    ini.sec('MeasureInSub', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
            f'FontSize={ui.pt(11)}', 'DefaultValue=[#DPSubURL]', 'InputLimit=600', 'DynamicVariables=1', 'UpdateDivider=-1', 'X2Box=DPSubBox',
            'Command1=[!CommandMeasure MeasureCal "SetSub([[$UserInput$]])"]')
    _, a = ui.button(ini, 'DPSubAdd', 571 - 110, 410, 'ADD', '[!CommandMeasure MeasureCal "AddSub()"]', w=110, group='DayPage', hidden=sub); v.append(a)
    _, a = ui.button(ini, 'DPSubNow', 571 - ui.chip_w('REFRESH NOW'), 446, 'REFRESH NOW', '[!SetVariable DPMsg2 "REFRESHING..."][!UpdateMeter *][!Redraw][!CommandMeasure MeasureIcs "Run"]',
                     lit=False, group='DayPage', hidden=sub); v.append(a)
    ini.sec('DPMsg2', 'Meter=String', 'MeterStyle=sLabel', 'Text=#DPMsg2#', f'X={S(20)}', f'Y={S(461)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}',
            f'W={S(400)}', f'H={S(15)}', 'ClipString=1', 'DynamicVariables=1', gs, f'Hidden={sub}')
    v += ['DPSubs=0', 'DPSubURL=', 'DPSubShown=CLICK TO PASTE OR TYPE THE ADDRESS', 'DPSubCol=#DimColor#', 'DPMsg2=THEY REFRESH EVERY 6 HOURS']
    # ---- list view (EVENTS): paging
    lst = '((#DPOpen#=0)||(#DPForm#=1)||(#DPSubs#=1))'
    ini.sec('DPCount', 'Meter=String', 'MeterStyle=sLabel', 'Text=#DPCount#', f'X={S(20)}', f'Y={S(461)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(11)}',
            'DynamicVariables=1', g, f'Hidden={lst}')
    for name, x, txt, act in (('DPPrev', 571 - ui.chip_w('NEXT') - 8 - ui.chip_w('PREV'), 'PREV', 'Scroll(-10)'), ('DPNext', 571 - ui.chip_w('NEXT'), 'NEXT', 'Scroll(10)')):
        _, a = ui.button(ini, name, x, 446, txt, f'[!CommandMeasure MeasureCal "{act}"]', lit=False, group='DayPage', hidden=lst); v.append(a)
    v += ['DPOpen=0', 'DPForm=0', 'DPEditing=0', 'DPHead=', 'DPEmpty=', 'DPFormHead=ADD AN EVENT', 'DPMsg=', 'DPCount=', 'DPSaveText=ADD']


CAL_LUA = r'''-- CalendarView.lua (X2UI 4): month grid, holidays, Events.txt and ICS subscriptions.
local Y, M
local cellDate = {}
local events = {}         -- list of {kind, y, m, d, wd, title, time}
local DIR
local MONTHS = { 'JANUARY', 'FEBRUARY', 'MARCH', 'APRIL', 'MAY', 'JUNE', 'JULY', 'AUGUST', 'SEPTEMBER', 'OCTOBER', 'NOVEMBER', 'DECEMBER' }
local WD = { sun = 1, mon = 2, tue = 3, wed = 4, thu = 5, fri = 6, sat = 7 }

local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local function trim(s) return ((s or ''):gsub('^%s+', ''):gsub('%s+$', '')) end   -- one value (gsub also returns a count)

local function daysIn(y, m) return os.date('*t', os.time({ year = y, month = m + 1, day = 0, hour = 12 })).day end
-- a day number that counts whole days (biweekly entries: every 14 days from their first date). From the date alone: a clock
-- time shifts by an hour with daylight saving, and near UTC (UK, Portugal, New Zealand) that moved half the year by a day
local function dayNo(y, m, d)
    if m <= 2 then y, m = y - 1, m + 12 end
    return 365 * y + math.floor(y / 4) - math.floor(y / 100) + math.floor(y / 400) + math.floor((153 * (m - 3) + 2) / 5) + d
end
local function weekStart() local n = tonumber(SKIN:GetVariable('CalWeekStart', '1')) or 1; return (n >= 1 and n <= 7) and math.floor(n) or 1 end
local function wday(y, m, d) return os.date('*t', os.time({ year = y, month = m, day = d, hour = 12 })).wday end

-- nth weekday (w: 1=Sun) of a month; n = -1 for the last
local function nth(y, m, w, n)
    if n > 0 then
        local first = wday(y, m, 1)
        return 1 + (w - first) % 7 + (n - 1) * 7
    end
    local last = daysIn(y, m)
    return last - (wday(y, m, last) - w) % 7
end

local function easter(y)
    local a, b, c = y % 19, math.floor(y / 100), y % 100
    local d, e = math.floor(b / 4), b % 4
    local f = math.floor((b + 8) / 25)
    local g = math.floor((b - f + 1) / 3)
    local h = (19 * a + b - d - g + 15) % 30
    local i, k = math.floor(c / 4), c % 4
    local l = (32 + 2 * e + 2 * i - h - k) % 7
    local m = math.floor((a + 11 * h + 22 * l) / 451)
    local mo = math.floor((h + l - 7 * m + 114) / 31)
    local dy = ((h + l - 7 * m + 114) % 31) + 1
    return mo, dy
end

local function holidays(y)
    local em, ed = easter(y)
    return {
        { 1, 1, 'New Year' }, { 1, nth(y, 1, 2, 3), 'MLK Day' }, { 2, 14, 'Valentine' }, { 2, nth(y, 2, 2, 3), 'Presidents' },
        { em, ed, 'Easter' }, { 5, nth(y, 5, 1, 2), "Mother's Day" }, { 5, nth(y, 5, 2, -1), 'Memorial' }, { 6, 19, 'Juneteenth' },
        { 6, nth(y, 6, 1, 3), "Father's Day" }, { 7, 4, 'Independence' }, { 9, nth(y, 9, 2, 1), 'Labor Day' },
        { 10, nth(y, 10, 2, 2), 'Columbus' }, { 10, 31, 'Halloween' }, { 11, 11, 'Veterans' }, { 11, nth(y, 11, 5, 4), 'Thanksgiving' },
        { 12, 24, 'Christmas Eve' }, { 12, 25, 'Christmas' }, { 12, 31, "New Year's Eve" },
    }
end

-- Events.txt (written by this skin):  2026-12-09 15:00|Dentist   2026-12-31|NYE   yearly 12-24|Eve   monthly 18 09:00|Rent
-- weekly Fri 18:00|Pizza  (a time after any form is optional)
local function addLine(raw)
    local line = trim(raw)
    if line == '' or line:sub(1, 1) == ';' then return end
    local spec, title = line:match('^(.-)%s*|%s*(.+)$')
    if not spec then return end
    local function add(e) e.title = title; e.line = raw; e.src = 'file'; e.time = e.time and trim(e.time) or ''; events[#events + 1] = e end
    local y, m, d, t = spec:match('^(%d%d%d%d)%-(%d%d)%-(%d%d)%s*(%d?%d?:?%d?%d?)$')
    if y then add({ kind = 'once', y = tonumber(y), m = tonumber(m), d = tonumber(d), time = t }) return end
    local ym, yd, yt = spec:match('^yearly%s+(%d%d?)%-(%d%d?)%s*(%d?%d?:?%d?%d?)$')
    if ym then add({ kind = 'yearly', m = tonumber(ym), d = tonumber(yd), time = yt }) return end
    local md, mt = spec:match('^monthly%s+(%d%d?)%s*(%d?%d?:?%d?%d?)$')
    if md then add({ kind = 'monthly', d = tonumber(md), time = mt }) return end
    local by, bm, bd, bt = spec:match('^biweekly%s+(%d%d%d%d)%-(%d%d)%-(%d%d)%s*(%d?%d?:?%d?%d?)$')
    if by then
        by, bm, bd = tonumber(by), tonumber(bm), tonumber(bd)
        add({ kind = 'biweekly', y = by, m = bm, d = bd, wd = wday(by, bm, bd), n = dayNo(by, bm, bd), time = bt }) return
    end
    local wd, wt = spec:match('^weekly%s+(%a%a%a)%a*%s*(%d?%d?:?%d?%d?)$')
    if wd and WD[wd:lower()] then add({ kind = 'weekly', wd = WD[wd:lower()], time = wt }) end
end

-- minimal ICS: VEVENT DTSTART + SUMMARY, RRULE FREQ=YEARLY/MONTHLY/WEEKLY
local function loadIcs(path)
    local f = io.open(path, 'r')
    if not f then return end
    local text = f:read('*all'); f:close()
    text = text:gsub('\r\n[ \t]', ''):gsub('\n[ \t]', '')
    for ev in text:gmatch('BEGIN:VEVENT(.-)END:VEVENT') do
        local ds = ev:match('\nDTSTART[^:]*:(%d+T?%d*Z?)')
        local sum = ev:match('\nSUMMARY[^:]*:([^\r\n]*)') or ''
        local freq = ev:match('\nRRULE:[^\r\n]*FREQ=(%u+)')
        local interval = tonumber(ev:match('\nRRULE:[^\r\n]*INTERVAL=(%d+)') or '1')
        if ds then
            local y, m, d = ds:match('^(%d%d%d%d)(%d%d)(%d%d)')
            local hh, mm = ds:match('T(%d%d)(%d%d)')
            sum = sum:gsub('\\,', ','):gsub('\\;', ';'):gsub('\\n', ' ')
            y, m, d = tonumber(y), tonumber(m), tonumber(d)
            local tm = hh and (hh .. ':' .. mm) or ''
            if freq == 'YEARLY' then events[#events + 1] = { kind = 'yearly', m = m, d = d, title = sum, time = tm, src = 'ics' }
            elseif freq == 'MONTHLY' then events[#events + 1] = { kind = 'monthly', d = d, title = sum, time = tm, src = 'ics' }
            elseif freq == 'WEEKLY' and interval == 2 then
                events[#events + 1] = { kind = 'biweekly', y = y, m = m, d = d, wd = wday(y, m, d), n = dayNo(y, m, d), title = sum, time = tm, src = 'ics' }
            elseif freq == 'WEEKLY' then events[#events + 1] = { kind = 'weekly', wd = wday(y, m, d), title = sum, time = tm, src = 'ics' }
            else events[#events + 1] = { kind = 'once', y = y, m = m, d = d, title = sum, time = tm, src = 'ics' } end
        end
    end
end

local refreshPage, buildSubs   -- defined further down; declared here so earlier functions can call them
function Load()
    events = {}
    local f = io.open(DIR .. 'Events.txt', 'r')
    if f then for line in f:lines() do addLine(line) end f:close() end
    for n = 1, 20 do loadIcs(DIR .. 'ics\\sub' .. n .. '.ics') end
    Show()
    if refreshPage then refreshPage() end
end

local function on(y, m, d)
    local list = {}
    if tonumber(SKIN:GetVariable('CalHolidays', '1')) == 1 then
        for _, h in ipairs(holidays(y)) do if h[1] == m and h[2] == d then list[#list + 1] = { title = h[3], holiday = true } end end
    end
    local w = wday(y, m, d)
    local mine = {}
    for _, e in ipairs(events) do
        if (e.kind == 'once' and e.y == y and e.m == m and e.d == d) or (e.kind == 'yearly' and e.m == m and e.d == d)
            or (e.kind == 'monthly' and e.d == d) or (e.kind == 'weekly' and e.wd == w)
            or (e.kind == 'biweekly' and e.wd == w and dayNo(y, m, d) >= e.n and (dayNo(y, m, d) - e.n) % 14 == 0) then
            mine[#mine + 1] = e
        end
    end
    table.sort(mine, function(a, b) return (a.time or '') < (b.time or '') end)   -- all-day first, then by time
    for _, e in ipairs(mine) do
        list[#list + 1] = { title = (e.time and e.time ~= '' and (e.time .. ' ') or '') .. e.title, ev = e }
    end
    return list
end

function Show()
    set('MonthName', MONTHS[M]); set('YearText', tostring(Y))
    local now = os.date('*t')
    local current = (now.year == Y and now.month == M)
    set('TodayFill', current and '#ChipOffFill#' or '#ChipOnFill#')
    set('BtnTodayFill', current and '#ChipOffFill#' or '#ChipOnFill#')
    set('TodayText', current and '#ChipOffText#' or '#ChipOnText#')
    local ws = weekStart()
    local NAMES = { 'SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT' }
    for i = 0, 6 do
        local k = (ws - 1 + i) % 7 + 1
        set('Dow' .. i, NAMES[k])
        local full = ({ 'Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' })[k]
        set('DowTip' .. i, i == 0 and ('Weeks start on ' .. full) or ('Click to start weeks on ' .. full))
    end
    local start = (wday(Y, M, 1) - ws) % 7 + 1      -- the cell (1-based) the 1st falls in
    local dim = daysIn(Y, M)
    local py, pm = Y, M - 1; if pm < 1 then pm, py = 12, Y - 1 end
    local pdim = daysIn(py, pm)
    for c = 0, 41 do
        local n = c - (start - 1) + 1
        local y, m, d, inMonth = Y, M, n, true
        if n < 1 then y, m, d, inMonth = py, pm, pdim + n, false
        elseif n > dim then
            y, m, d, inMonth = Y, M + 1, n - dim, false
            if m > 12 then m, y = 1, Y + 1 end
        end
        cellDate[c] = { y, m, d }
        local today = (y == now.year and m == now.month and d == now.day)
        set('CD' .. c, tostring(d))
        set('CC' .. c, today and '#TitleColor#' or (inMonth and '#ValueColor#' or '#DimColor#'))
        set('CF' .. c, today and '#TitleColor#,30' or (inMonth and '#BoxColor#,30' or '#BoxColor#,12'))
        set('CB' .. c, today and '#TitleColor#' or '#BoxColor#,60')
        local list = on(y, m, d)
        -- the first entry right under the day number, the second below it; more than two: +N on the second, all in the tooltip
        if #list > 0 and inMonth then
            set('CEA' .. c, list[1].title:upper())
            set('CECA' .. c, list[1].holiday and '#TertiaryColor#' or '#HeaderColor#')
            SKIN:Bang('!ShowMeterGroup', 'TagA' .. c)
            if #list > 1 then
                local more = (#list > 2) and (' +' .. (#list - 2)) or ''
                set('CE' .. c, list[2].title:upper() .. more)
                set('CEC' .. c, list[2].holiday and '#TertiaryColor#' or '#HeaderColor#')
                SKIN:Bang('!ShowMeterGroup', 'Tag' .. c)
            else
                SKIN:Bang('!HideMeterGroup', 'Tag' .. c)
            end
            local tips = {}
            for _, e in ipairs(list) do tips[#tips + 1] = e.title end
            set('CT' .. c, table.concat(tips, '#CRLF#'))
        else
            set('CT' .. c, ''); SKIN:Bang('!HideMeterGroup', 'TagA' .. c); SKIN:Bang('!HideMeterGroup', 'Tag' .. c)
        end
    end
    SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

function Initialize()
    DIR = SKIN:ReplaceVariables('#@#Calendar\\')
    local now = os.date('*t')
    Y, M = now.year, now.month
    Load()
end

function Update()
    local now = os.date('*t')
    if now.day ~= lastDay then lastDay = now.day; Show() end
    return 0
end

-- clicking a weekday name starts the week on that day (saved as CalWeekStart in Variables.inc)
function WeekStart(i)
    local k = (weekStart() - 1 + (tonumber(i) or 0)) % 7 + 1
    SKIN:Bang('!SetVariable', 'CalWeekStart', k)
    SKIN:Bang('!WriteKeyValue', 'Variables', 'CalWeekStart', k, SKIN:ReplaceVariables('#@#Variables.inc'))
    Show()
end

function Prev() M = M - 1; if M < 1 then M, Y = 12, Y - 1 end; Show() end
function Next() M = M + 1; if M > 12 then M, Y = 1, Y + 1 end; Show() end
function Today() local n = os.date('*t'); Y, M = n.year, n.month; Show() end
-- ======================================================================= day page / EVENTS list
local FULLM = { 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December' }
local FULLD = { 'SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY' }
local WDN = { 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat' }
local ROWS = 10
local page = { mode = nil, y = 0, m = 0, d = 0, rows = {}, top = 0, del = nil }
local form = { title = '', time = '', rep = 'once', edit = nil }

local function readAll()
    local lines, f = {}, io.open(DIR .. 'Events.txt', 'r')
    if f then for l in f:lines() do lines[#lines + 1] = l end f:close() end
    return lines
end

local function writeAll(lines)
    local f = io.open(DIR .. 'Events.txt', 'w')
    if not f then return false end
    f:write(table.concat(lines, '\n') .. '\n'); f:close()
    return true
end

-- "15:00", "3:00 PM", "3pm", "1530" -> "15:00"; "" -> "" (all day); nil when it is not a time
local function parseTime(t)
    t = trim(t):lower():gsub('%s+', '')
    if t == '' then return '' end
    local h, mi, ap = t:match('^(%d%d?):?(%d%d)([ap]?)m?$')
    if not h then h, ap = t:match('^(%d%d?)([ap])m?$'); mi = '00' end
    h = tonumber(h); mi = tonumber(mi)
    if not h or not mi or mi > 59 then return nil end
    if ap == 'p' and h < 12 then h = h + 12 elseif ap == 'a' and h == 12 then h = 0 end
    if h > 23 then return nil end
    return string.format('%02d:%02d', h, mi)
end

local function fmtTime(t)
    if not t or t == '' then return 'ALL DAY' end
    local h, mi = t:match('^(%d%d?):(%d%d)$')
    if not h then return t end
    h = tonumber(h)
    return string.format('%d:%s %s', (h % 12 == 0) and 12 or h % 12, mi, h < 12 and 'AM' or 'PM')
end

local function repeatText(e)
    if e.kind == 'weekly' then return 'EVERY ' .. FULLD[e.wd]
    elseif e.kind == 'biweekly' then return 'EVERY OTHER ' .. FULLD[e.wd] .. ' FROM ' .. MONTHS[e.m]:sub(1, 3) .. ' ' .. e.d .. ', ' .. e.y
    elseif e.kind == 'monthly' then return 'MONTHLY ON THE ' .. e.d
    elseif e.kind == 'yearly' then return 'EVERY ' .. FULLM[e.m]:upper() .. ' ' .. e.d end
    return ''
end

local function drawForm()
    if page.mode ~= 'day' then return end      -- the form belongs to a day page (page.m is 0 until one is opened)
    local editing = form.edit ~= nil
    set('DPFTitle', form.title); set('DPFTitleShown', form.title ~= '' and form.title or 'CLICK TO TYPE WHAT IT IS')
    set('DPFTitleCol', form.title ~= '' and '#ValueColor#' or '#DimColor#')
    set('DPFTime', form.time); set('DPFTimeShown', fmtTime(form.time)); set('DPFTimeCol', form.time ~= '' and '#ValueColor#' or '#DimColor#')
    local w = wday(page.y, page.m, page.d)
    local tips = { once = 'Only on ' .. FULLM[page.m] .. ' ' .. page.d .. ', ' .. page.y, weekly = 'Every ' .. FULLD[w]:sub(1, 1) .. FULLD[w]:sub(2):lower(),
                   biweekly = 'Every other ' .. FULLD[w]:sub(1, 1) .. FULLD[w]:sub(2):lower() .. ', counted from this day',
                   monthly = 'On the ' .. page.d .. ' of every month', yearly = 'Every ' .. FULLM[page.m] .. ' ' .. page.d }
    for _, k in ipairs({ 'once', 'weekly', 'biweekly', 'monthly', 'yearly' }) do
        local on = form.rep == k
        set('DPRep' .. k:upper() .. 'Fill', on and '#ChipOnFill#' or '#ChipOffFill#')
        set('DPRep' .. k:upper() .. 'Col', on and '#ChipOnText#' or '#ChipOffText#')
        set('DPRep' .. k:upper() .. 'Tip', tips[k])
    end
    set('DPEditing', editing and 1 or 0)
    set('DPFormHead', editing and 'CHANGE THIS EVENT' or 'ADD AN EVENT')
    set('DPSaveText', editing and 'SAVE' or 'ADD')
end

local function drawRows()
    local n = #page.rows
    local shown = (page.mode == 'day') and math.min(6, ROWS) or ((page.mode == 'subs') and 8 or ROWS)
    for i = 0, ROWS - 1 do
        local r = (i < shown) and page.rows[page.top + i + 1] or nil
        if r then
            set('DPShow' .. i, 1)
            set('DPWhen' .. i, r.when); set('DPTitle' .. i, r.title); set('DPTip' .. i, r.tip or '')
            local own = r.ev and r.ev.src == 'file'
            if own then
                local sure = page.del == r.ev
                set('DPTag' .. i, sure and 'CLICK AGAIN' or 'DELETE')
                set('DPTagCol' .. i, sure and '#AlertColor#' or '#LabelColor#')
            else
                set('DPTag' .. i, r.holiday and 'HOLIDAY' or 'SUBSCRIBED'); set('DPTagCol' .. i, '#DimColor#')
            end
            local editing = form.edit and r.ev == form.edit
            set('DPFill' .. i, editing and '#ChipOnFill#' or '0,0,0,1')
        else
            set('DPShow' .. i, 0)
        end
    end
    if page.mode == 'subs' then
        -- empty-state text comes from buildSubs
    elseif page.mode == 'list' then
        set('DPCount', n > 0 and string.format('%d-%d OF %d', page.top + 1, math.min(page.top + ROWS, n), n) or '')
        set('DPEmpty', n == 0 and 'No events of your own yet. Click a day on the calendar to add one.' or '')
    elseif page.mode == 'day' then
        set('DPEmpty', n == 0 and 'Nothing on this day yet.' or '')
    end
end

local function draw() drawRows(); drawForm(); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw') end

local function buildDay()
    page.rows = {}
    for _, it in ipairs(on(page.y, page.m, page.d)) do
        local e = it.ev
        if e then
            local rt = repeatText(e)
            page.rows[#page.rows + 1] = { when = fmtTime(e.time), title = e.title, ev = e, tip = (rt ~= '' and rt or 'Once') .. ((e.src == 'ics') and ' (subscribed calendar)' or '') }
        else
            page.rows[#page.rows + 1] = { when = 'ALL DAY', title = it.title, holiday = true, tip = 'Holiday' }
        end
    end
    set('DPHead', FULLD[wday(page.y, page.m, page.d)] .. ', ' .. FULLM[page.m]:upper() .. ' ' .. page.d .. ', ' .. page.y)
end

local function buildList()
    local now = os.date('*t')
    local today = string.format('%04d-%02d-%02d', now.year, now.month, now.day)
    local up, rep, past = {}, {}, {}
    for _, e in ipairs(events) do
        if e.src == 'file' then
            if e.kind == 'once' then
                local key = string.format('%04d-%02d-%02d %s', e.y, e.m, e.d, e.time or '')
                local row = { key = key, ev = e, title = e.title,
                              when = MONTHS[e.m]:sub(1, 3) .. ' ' .. e.d .. ((e.y ~= now.year) and (' ' .. e.y) or '') .. ((e.time ~= '') and ('  ' .. fmtTime(e.time)) or ''),
                              tip = 'Click to open this day' }
                if key:sub(1, 10) >= today then up[#up + 1] = row else past[#past + 1] = row end
            else
                rep[#rep + 1] = { key = e.kind .. (e.time or ''), ev = e, title = e.title, tip = repeatText(e) .. ((e.time ~= '') and (', ' .. fmtTime(e.time)) or ''),
                                  when = (e.kind == 'weekly' and ('EVERY ' .. WDN[e.wd]:upper())) or (e.kind == 'biweekly' and ('EVERY OTHER ' .. WDN[e.wd]:upper()))
                                         or (e.kind == 'monthly' and ('MONTHLY ' .. e.d))
                                         or (MONTHS[e.m]:sub(1, 3) .. ' ' .. e.d .. ' YEARLY') }
            end
        end
    end
    table.sort(up, function(a, b) return a.key < b.key end)
    table.sort(past, function(a, b) return a.key > b.key end)
    page.rows = {}
    for _, r in ipairs(up) do page.rows[#page.rows + 1] = r end
    for _, r in ipairs(rep) do page.rows[#page.rows + 1] = r end
    for _, r in ipairs(past) do r.when = r.when .. ' (PAST)'; page.rows[#page.rows + 1] = r end
    set('DPHead', 'YOUR EVENTS')
end

refreshPage = function()
    if page.mode == 'day' then buildDay() elseif page.mode == 'list' then buildList() elseif page.mode == 'subs' then buildSubs() else return end
    page.top = math.max(0, math.min(page.top, #page.rows - 1))
    draw()
end

function ClearForm()
    form = { title = '', time = '', rep = 'once', edit = nil }
    set('DPMsg', '')
    draw()
end

local function openDate(y, m, d)
    page.mode, page.y, page.m, page.d, page.top, page.del = 'day', y, m, d, 0, nil
    form = { title = '', time = '', rep = 'once', edit = nil }
    set('DPMsg', ''); set('DPOpen', 1); set('DPForm', 1)
    refreshPage()
end

function OpenDay(cell)
    local cd = cellDate[cell]
    if cd then openDate(cd[1], cd[2], cd[3]) end
end

function OpenList()
    page.mode, page.top, page.del = 'list', 0, nil
    set('DPOpen', 1); set('DPForm', 0); set('DPSubs', 0)
    refreshPage()
end

function Back()
    if page.mode == 'subs' then return OpenList() end      -- subscriptions -> back to the list of events
    page.mode = nil
    set('DPOpen', 0); set('DPForm', 0); set('DPSubs', 0)
    Show()
end

-- ---- subscribed calendars (Subscriptions.txt, one ICS address per line; Get-Ics.ps1 downloads them)
local subURL = ''
local function readSubs()
    local all, urls, f = {}, {}, io.open(DIR .. 'Subscriptions.txt', 'r')
    if f then
        for l in f:lines() do
            all[#all + 1] = l
            local u = trim(l)
            if u ~= '' and u:sub(1, 1) ~= ';' then urls[#urls + 1] = { url = u, raw = l } end
        end
        f:close()
    end
    return all, urls
end

local function drawSubURL()
    set('DPSubURL', subURL); set('DPSubShown', subURL ~= '' and subURL or 'CLICK TO PASTE OR TYPE THE ADDRESS')
    set('DPSubCol', subURL ~= '' and '#ValueColor#' or '#DimColor#')
end

buildSubs = function()
    local _, urls = readSubs()
    page.rows = {}
    for n, u in ipairs(urls) do
        local host = u.url:match('^%a+://([^/]+)') or u.url
        page.rows[#page.rows + 1] = { when = 'CALENDAR ' .. n, title = host, ev = { src = 'file', sub = u }, tip = u.url }
    end
    set('DPHead', 'SUBSCRIBED CALENDARS')
    set('DPEmpty', #urls == 0 and 'None yet. Paste a calendar\'s ICS / iCal address below.' or '')
    drawSubURL()
end

function OpenSubs()
    page.mode, page.top, page.del = 'subs', 0, nil
    subURL = ''
    set('DPOpen', 1); set('DPForm', 0); set('DPSubs', 1)
    refreshPage()
end

function SetSub(t) subURL = trim(t):gsub('^webcal://', 'https://'); drawSubURL(); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw') end

function AddSub()
    if not subURL:match('^https?://') then set('DPMsg2', 'THAT DOES NOT LOOK LIKE A WEB ADDRESS'); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw'); return end
    local all = readSubs()
    all[#all + 1] = subURL
    local f = io.open(DIR .. 'Subscriptions.txt', 'w')
    if f then f:write(table.concat(all, '\n') .. '\n'); f:close() end
    subURL = ''
    set('DPMsg2', 'ADDED - DOWNLOADING...')
    refreshPage()
    SKIN:Bang('!CommandMeasure', 'MeasureIcs', 'Run')
end

local function removeSub(raw)
    local all = readSubs()
    for k, l in ipairs(all) do if l == raw then table.remove(all, k); break end end
    local f = io.open(DIR .. 'Subscriptions.txt', 'w')
    if f then f:write(table.concat(all, '\n') .. '\n'); f:close() end
    set('DPMsg2', 'REMOVED')
    SKIN:Bang('!CommandMeasure', 'MeasureIcs', 'Run')
    refreshPage()
end

function Scroll(n)
    if page.mode ~= 'list' and page.mode ~= 'day' then return end
    local shown = (page.mode == 'day') and 6 or ((page.mode == 'subs') and 8 or ROWS)
    page.top = math.max(0, math.min(page.top + n, #page.rows - shown))
    draw()
end

function RowClick(i)
    local r = page.rows[page.top + i + 1]
    if not r or not r.ev then return end
    if page.mode == 'subs' then return end
    if page.mode == 'list' then
        local e = r.ev
        if e.kind == 'once' then openDate(e.y, e.m, e.d) end
        return
    end
    if r.ev.src ~= 'file' then set('DPMsg', 'Subscribed events change in the calendar they come from.'); draw(); return end
    form = { title = r.ev.title, time = r.ev.time or '', rep = r.ev.kind, edit = r.ev }
    page.del = nil
    set('DPMsg', 'Change it below, then SAVE.')
    draw()
end

local function removeLine(raw)
    local lines = readAll()
    for k, l in ipairs(lines) do
        if l == raw then table.remove(lines, k); return writeAll(lines) end
    end
    return false
end

function TagClick(i)
    local r = page.rows[page.top + i + 1]
    if not r or not r.ev or r.ev.src ~= 'file' then return RowClick(i) end
    if page.del ~= r.ev then page.del = r.ev; draw(); return end
    page.del = nil
    if r.ev.sub then return removeSub(r.ev.sub.raw) end
    if form.edit == r.ev then form = { title = '', time = '', rep = 'once', edit = nil } end
    if removeLine(r.ev.line) then set('DPMsg', 'Deleted.') end
    Load()
end

function SetTitle(t) form.title = trim(t):gsub('|', '/'); set('DPMsg', ''); draw() end

function SetTime(t)
    local p = parseTime(t)
    if p then form.time = p; set('DPMsg', '') else set('DPMsg', 'Times look like 15:00, 3:00 PM or 3pm.') end
    draw()
end

function SetRepeat(k) form.rep = k; draw() end

function Save()
    if form.title == '' then set('DPMsg', 'Type what the event is first.'); draw(); return end
    local t = (form.time ~= '') and (' ' .. form.time) or ''
    local spec
    if form.rep == 'weekly' then spec = 'weekly ' .. WDN[wday(page.y, page.m, page.d)] .. t
    elseif form.rep == 'biweekly' then
        -- counted from the date it was first set; a new one (or a change to biweekly) from this day
        local a = (form.edit and form.edit.kind == 'biweekly') and form.edit or { y = page.y, m = page.m, d = page.d }
        spec = string.format('biweekly %04d-%02d-%02d', a.y, a.m, a.d) .. t
    elseif form.rep == 'monthly' then spec = 'monthly ' .. page.d .. t
    elseif form.rep == 'yearly' then spec = string.format('yearly %02d-%02d', page.m, page.d) .. t
    else spec = string.format('%04d-%02d-%02d', page.y, page.m, page.d) .. t end
    local line = spec .. '|' .. form.title
    local lines = readAll()
    local replaced = false
    if form.edit then
        for k, l in ipairs(lines) do if l == form.edit.line then lines[k] = line; replaced = true; break end end
    end
    if not replaced then lines[#lines + 1] = line end
    if not writeAll(lines) then set('DPMsg', 'Could not save (Events.txt is locked?)'); draw(); return end
    set('DPMsg', replaced and 'Saved.' or 'Added.')
    form = { title = '', time = '', rep = 'once', edit = nil }
    Load()
end
'''

ICS_PS1 = r'''# Get-Ics.ps1 (X2UI 4): downloads the ICS calendars listed in Calendar\Subscriptions.txt to Calendar\ics\subN.ics.
param([Parameter(Mandatory = $true)][string]$Folder)
$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$subs = Join-Path $Folder 'Subscriptions.txt'
$out = Join-Path $Folder 'ics'
New-Item -ItemType Directory -Force -Path $out | Out-Null
if (-not (Test-Path -LiteralPath $subs)) { 'no subscriptions'; exit 0 }
$n = 0
foreach ($line in Get-Content -LiteralPath $subs) {
    $u = $line.Trim()
    if ($u -eq '' -or $u.StartsWith(';')) { continue }
    $u = $u -replace '^webcal://', 'https://'
    $n++
    try {
        Invoke-WebRequest -Uri $u -UseBasicParsing -TimeoutSec 30 -OutFile (Join-Path $out "sub$n.ics")
        "ok $n"
    } catch { "failed $n : $($_.Exception.Message)" }
}
# a calendar that was removed from the list: drop its old download
Get-ChildItem -LiteralPath $out -Filter 'sub*.ics' -ErrorAction SilentlyContinue | Where-Object {
    $num = 0; [int]::TryParse(($_.BaseName -replace '^sub', ''), [ref]$num) -and $num -gt $n } | Remove-Item -Force -ErrorAction SilentlyContinue
'''


# ================================================================================ PROCESS MONITORING
def process():
    N = 10
    ini = Ini('X2UI Process Monitoring\nThe ten busiest processes, sorted by the column you click: CPU, memory, disk IO or GPU.\n'
              'Scripts\\ProcBridge.ps1 reads the Windows performance counters every 2 s while this skin is open (no plugin needed).\n'
              'CPU is per process across all logical processors, like Task Manager; processes with the same name are added together.')
    skin_head(ini, 'Process Monitoring', W, H,
              extra_vars=['CClose=#ControlColor#', 'SortCPU=', 'SortRAM=', 'SortIO=', 'SortGPU=', 'Procs=--', 'Threads=--', 'Handles=--',
                          'Status=STARTING COUNTERS...', 'Arrow=" ▼"',
                          *[f'P{i}{k}=' for i in range(1, N + 1) for k in ('N', 'C', 'R', 'I', 'G')], *[f'P{i}W=0' for i in range(1, N + 1)],
                          *[f'P{i}Off=1' for i in range(1, N + 1)]])
    frame(ini)
    ini.sec('MeasureBridge', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File "#@#Scripts\\ProcBridge.ps1" -Folder "#CURRENTPATH#Data"',
            'State=Hide', 'Timeout=-1', comment='performance-counter bridge: writes Data\\Procs.txt every 2 s while Data\\Alive.txt stays fresh')
    ini.sec('MeasureProcs', 'Measure=Script', 'ScriptFile=#@#Scripts\\ProcView.lua', f'Rows={N}')
    head(ini, 'PROCESS', 'MONITORING', resize=True)
    cols = [('NAME', 20, 'Left', None), ('CPU#SortCPU#', 255, 'Right', 'CPU'), ('MEM#SortRAM#', 423, 'Right', 'RAM'), ('IO#SortIO#', 507, 'Right', 'IO'),
            ('GPU#SortGPU#', 571, 'Right', 'GPU')]
    for t, x, al, sort in cols:
        ini.sec(f'MeterHead{x}', 'Meter=String', 'MeterStyle=sLabel', f'Text={t}', f'X={S(x)}', f'Y={S(45)}', f'StringAlign={al}', f'FontSize={ui.pt(11)}',
                'InlinePattern2=▼', 'InlineSetting2=Color | #UnitColor#',
                *([f'LeftMouseUpAction=[!CommandMeasure MeasureProcs "Sort(\'{sort}\')"]', f'ToolTipText=Sort by {sort}'] if sort else []))
    ui.rule(ini, 'MeterHeadRule', 20, 62.5, 551)
    ini.sec('MeterStatus', 'Meter=String', 'MeterStyle=sLabel', 'Text=#Status#', f'X={S(295.5)}', f'Y={S(250)}', 'StringAlign=CenterCenter',
            f'FontSize={ui.pt(11)}', 'FontColor=#TertiaryColor#', 'Hidden=(1-#P1Off#)')
    rh = 38.8
    for i in range(1, N + 1):
        y = 72 + (i - 1) * rh
        hid = f'Hidden=#P{i}Off#'
        ini.sec(f'Name{i}', 'Meter=String', 'MeterStyle=sText', f'Text=#P{i}N#', f'X={S(20)}', f'Y={S(y + rh / 2 - 4)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(14)}', f'W={S(185)}', f'H={S(20)}', 'ClipString=1', hid, f'ToolTipText=#P{i}N#', comment=f'---------- row {i}')
        ini.sec(f'Cpu{i}', 'Meter=String', 'MeterStyle=sValue', f'Text=#P{i}C#%', f'X={S(255)}',
                f'Y={S(y + rh / 2 - 4)}', 'StringAlign=RightCenter', f'FontSize={ui.pt(13)}', 'InlinePattern2=%$', 'InlineSetting2=Color | #UnitColor#', hid)
        ui.tickbar(ini, f'Bar{i}', 263, y + rh / 2 - 8.5, 65, 9, f'(Clamp(#P{i}W#,0.03,1)*65*#Scale#)', hidden=f'#P{i}Off#')
        for k, x in (('R', 423), ('I', 507)):
            ini.sec(f'{k}{i}', 'Meter=String', 'MeterStyle=sText', f'Text=#P{i}{k}#', f'X={S(x)}', f'Y={S(y + rh / 2 - 4)}', 'StringAlign=RightCenter',
                    f'FontSize={ui.pt(13)}', 'FontColor=#HeaderColor#', 'InlinePattern2=[KMGT]?B(/s)?$', 'InlineSetting2=Color | #UnitColor#', hid)
        ini.sec(f'Gpu{i}', 'Meter=String', 'MeterStyle=sText', f'Text=#P{i}G#%', f'X={S(571)}',
                f'Y={S(y + rh / 2 - 4)}', 'StringAlign=RightCenter', f'FontSize={ui.pt(13)}', 'FontColor=#HeaderColor#', 'InlinePattern2=%$',
                'InlineSetting2=Color | #UnitColor#', hid)
        if i < N:
            ini.sec(f'Rule{i}', 'Meter=Shape', f'X={S(20)}', f'Y={S(y + rh - 4.5)}', f'Shape=Line 0,0,{S(551)},0 | StrokeWidth {S(1)} | Stroke Color #RuleColor#,110',
                    'DynamicVariables=1', 'UpdateDivider=-1')
    ui.rule(ini, 'MeterFootRule', 20, 470.5, 551)
    for t, var, x, al in (('PROCESSES', 'Procs', 20, 'Left'), ('THREADS', 'Threads', 295.5, 'Center'), ('HANDLES', 'Handles', 571, 'Right')):
        ini.sec(f'Foot{var}', 'Meter=String', 'MeterStyle=sLabel', f'Text={t} #{var}#', f'X={S(x)}', f'Y={S(479)}', f'StringAlign={al}', f'FontSize={ui.pt(11)}',
                'InlinePattern2=(?<= )\\S+$', 'InlineSetting2=Color | #TertiaryColor#')
    ini.write('Skins/Process Monitoring/Process Monitoring.ini')
    os.makedirs(f'{OUT}/Skins/Process Monitoring/Data', exist_ok=True)
    write_text('Skins/Process Monitoring/Data/Procs.txt', '')
    write_text('@Resources/Scripts/ProcBridge.ps1', PROC_PS1)
    write_text('@Resources/Scripts/ProcView.lua', PROC_LUA)


PROC_PS1 = r"""# ProcBridge.ps1 (X2UI 4): per-process CPU, private memory, disk IO and GPU from the Windows performance counters.
# Writes Data\Procs.txt every 2 s:  Total=procs|threads|handles  then  name|cpu%|privateBytes|ioBytesPerSec|gpu%  per process name.
# Exits when the skin stops touching Data\Alive.txt (skin closed / Rainmeter quit). One copy at a time (named mutex).
param([Parameter(Mandatory = $true)][string]$Folder)
$ErrorActionPreference = 'SilentlyContinue'
$created = $false
$mutex = New-Object System.Threading.Mutex($true, 'X2UI_ProcBridge', [ref]$created)
if (-not $created) { exit 0 }
New-Item -ItemType Directory -Force -Path $Folder | Out-Null
$out = Join-Path $Folder 'Procs.txt'; $tmp = $out + '.tmp'; $alive = Join-Path $Folder 'Alive.txt'
$cores = [Environment]::ProcessorCount
$procCat = New-Object Diagnostics.PerformanceCounterCategory 'Process'
$gpuCat = $null
try { if ([Diagnostics.PerformanceCounterCategory]::Exists('GPU Engine')) { $gpuCat = New-Object Diagnostics.PerformanceCounterCategory 'GPU Engine' } } catch { }
$skip = @{ '_Total' = 1; 'Idle' = 1; 'Memory Compression' = 1 }
$prevP = $null; $prevG = $null
while ($true) {
    if ((Test-Path $alive) -and ((Get-Date) - (Get-Item $alive).LastWriteTime).TotalSeconds -gt 20) { break }
    $p = $procCat.ReadCategory()
    $g = $null; if ($gpuCat) { try { $g = $gpuCat.ReadCategory() } catch { } }
    if ($prevP) {
        $cpuNow = $p['% Processor Time']; $cpuOld = $prevP['% Processor Time']
        $ioNow = $p['IO Data Bytes/sec']; $ioOld = $prevP['IO Data Bytes/sec']
        $mem = $p['Working Set - Private']; $ids = $p['ID Process']; $thr = $p['Thread Count']; $hnd = $p['Handle Count']
        # GPU: busiest engine per process id (what Task Manager shows)
        $gpuPid = @{}
        if ($g -and $prevG) {
            $un = $g['Utilization Percentage']; $uo = $prevG['Utilization Percentage']
            $eng = @{}
            foreach ($k in $un.Keys) {
                $o = $uo[$k]; if ($null -eq $o) { continue }
                if ($k -match '^pid_(\d+)_.*engtype_(.+)$') {
                    $v = [Diagnostics.CounterSample]::Calculate($o.Sample, $un[$k].Sample)
                    $key = $Matches[1] + '|' + $Matches[2]
                    if ($eng.ContainsKey($key)) { $eng[$key] += $v } else { $eng[$key] = $v }
                }
            }
            foreach ($k in $eng.Keys) { $id = $k.Split('|')[0]; if (-not $gpuPid.ContainsKey($id) -or $eng[$k] -gt $gpuPid[$id]) { $gpuPid[$id] = $eng[$k] } }
        }
        $agg = @{}; $nP = 0; $nT = 0; $nH = 0
        foreach ($k in $cpuNow.Keys) {
            if ($skip.ContainsKey($k)) { continue }
            $nP++
            $nT += [int64]$thr[$k].RawValue; $nH += [int64]$hnd[$k].RawValue
            $name = $k -replace '#\d+$', ''
            $c = 0; $io = 0
            $o = $cpuOld[$k]; if ($o) { $c = [Diagnostics.CounterSample]::Calculate($o.Sample, $cpuNow[$k].Sample) / $cores }
            $o = $ioOld[$k]; if ($o -and $ioNow[$k]) { $io = [Diagnostics.CounterSample]::Calculate($o.Sample, $ioNow[$k].Sample) }
            $m = 0; if ($mem[$k]) { $m = [int64]$mem[$k].RawValue }
            $gp = 0; if ($ids[$k]) { $id = [string]$ids[$k].RawValue; if ($gpuPid.ContainsKey($id)) { $gp = $gpuPid[$id] } }
            if (-not $agg.ContainsKey($name)) { $agg[$name] = @(0.0, [int64]0, 0.0, 0.0) }
            $a = $agg[$name]; $a[0] += $c; $a[1] += $m; $a[2] += $io; $a[3] += $gp
        }
        $sb = New-Object Text.StringBuilder
        [void]$sb.AppendLine("Total=$nP|$nT|$nH")
        $inv = [Globalization.CultureInfo]::InvariantCulture
        foreach ($k in $agg.Keys) {
            $a = $agg[$k]
            [void]$sb.AppendLine(($k -replace '\|', '/') + '|' + $a[0].ToString('0.0', $inv) + '|' + $a[1] + '|' + ([int64]$a[2]) + '|' + ([math]::Min(100, $a[3])).ToString('0', $inv))
        }
        [IO.File]::WriteAllText($tmp, $sb.ToString(), [Text.Encoding]::UTF8)
        Move-Item -Force $tmp $out
    }
    $prevP = $p; $prevG = $g
    Start-Sleep -Milliseconds 2000
}
"""

PROC_LUA = r"""-- ProcView.lua (X2UI 4): reads Data\Procs.txt from ProcBridge.ps1, sorts, fills the ten rows.
local DIR, N, beat, sort, ARROW = nil, 10, 0, 'CPU', ''
local COL = { CPU = 2, RAM = 3, IO = 4, GPU = 5 }
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end

local function bytes(b, rate)
    b = tonumber(b) or 0
    local u, i = { 'B', 'KB', 'MB', 'GB', 'TB' }, 1
    while b >= 1000 and i < #u do b = b / 1024; i = i + 1 end
    local s = (b >= 100 or i == 1) and string.format('%d', math.floor(b + 0.5)) or string.format('%.1f', b)
    return s .. ' ' .. u[i] .. (rate and '/s' or '')
end

local function arrows()
    for k in pairs(COL) do set('Sort' .. k, k == sort and ARROW or '') end
end

function Initialize()
    N = tonumber(SELF:GetOption('Rows', '10')) or 10
    ARROW = SKIN:GetVariable('Arrow', '')
    DIR = SKIN:ReplaceVariables('#CURRENTPATH#Data\\')
    sort = (SKIN:GetVariable('ProcSort', 'CPU') or 'CPU'):upper()
    if not COL[sort] then sort = 'CPU' end
    arrows()
    local f = io.open(DIR .. 'Alive.txt', 'w'); if f then f:write(os.time()); f:close() end
    SKIN:Bang('!CommandMeasure', 'MeasureBridge', 'Run')
end

local function draw()
    local f = io.open(DIR .. 'Procs.txt', 'r')
    if not f then return end
    local rows, total = {}, nil
    for l in f:lines() do
        l = l:gsub('^\239\187\191', '')
        local t = l:match('^Total=(.*)$')
        if t then total = t
        else
            local n, c, r, io_, g = l:match('^(.-)|([%d%.]+)|(%d+)|(%d+)|(%d+)%s*$')
            if n then rows[#rows + 1] = { n, tonumber(c), tonumber(r), tonumber(io_), tonumber(g) } end
        end
    end
    f:close()
    if #rows == 0 then return end
    local c = COL[sort]
    table.sort(rows, function(a, b) if a[c] == b[c] then return a[2] > b[2] end return a[c] > b[c] end)
    for i = 1, N do
        local r = rows[i]
        if r then
            set('P' .. i .. 'N', r[1]); set('P' .. i .. 'C', string.format('%.1f', r[2]))
            set('P' .. i .. 'R', bytes(r[3])); set('P' .. i .. 'I', bytes(r[4], true)); set('P' .. i .. 'G', string.format('%d', r[5]))
            set('P' .. i .. 'W', string.format('%.3f', math.min(1, r[2] / 25))); set('P' .. i .. 'Off', '0')
        else
            set('P' .. i .. 'Off', '1')
        end
    end
    if total then
        local p, t, h = total:match('^(%d+)|(%d+)|(%d+)')
        local function grp(x) local s = tostring(x or '--'); while true do local k; s, k = s:gsub('^(%d+)(%d%d%d)', '%1,%2'); if k == 0 then break end end; return s end
        set('Procs', grp(p)); set('Threads', grp(t)); set('Handles', grp(h))
    end
end

function Update()
    beat = beat + 1
    if beat % 3 == 0 then local f = io.open(DIR .. 'Alive.txt', 'w'); if f then f:write(os.time()); f:close() end end
    draw()
    return 0
end

function Sort(k)
    k = k:upper(); if not COL[k] then return end
    sort = k; arrows()
    SKIN:Bang('!WriteKeyValue', 'Variables', 'ProcSort', k, SKIN:ReplaceVariables('#@#Variables.inc'))
    draw(); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end
"""


def build():
    calendar(); process()
