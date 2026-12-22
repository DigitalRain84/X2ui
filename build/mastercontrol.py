"""Master Control: clock line, top/bottom icon rows, the triangle (News, Game Mode, Weather), date."""
import ui
import shutil
from rm import Ini, S, OUT
from common import *
from svg2rm import icon_shapes

W, H = 389, 508
SLOT = ROOT  # X2ui\Skins

# triangle bars (design px), from the mockup's polygons mapped into the panel
def tri_pts(pts):
    out = []
    for i in range(0, len(pts), 2):
        out.append((44.5 + (pts[i] - 60) * 300 / 270, 119 + (pts[i + 1] - 145) * 300 / 270))
    return out
LEFT = tri_pts([102.62,205.26, 187.5,352.28, 187.5,376.54, 163.98,376.54, 151.85,369.54, 69.85,227.5, 69.85,213.5, 81.61,193.13])
TOP = tri_pts([99.87,161.5, 111.99,154.5, 276.01,154.5, 288.13,161.5, 299.89,181.87, 278.88,194, 109.12,194, 88.11,181.87])
RIGHT = tri_pts([318.15,213.5, 318.15,227.5, 236.15,369.54, 224.02,376.54, 200.5,376.54, 200.5,352.28, 285.38,205.26, 306.39,193.13])

def bar_path(pts):
    return ' | '.join([f'{S(pts[0][0])},{S(pts[0][1])}'] + [f'LineTo {S(x)},{S(y)}' for x, y in pts[1:]] + ['ClosePath 1'])

# rows
ROW_X = [18 + 353 * (i + 0.5) / 4 for i in range(4)]
TOP_Y, BOT_Y = 70, 435

def configs(*names):
    return ''.join(f'[!ZPos "-2" "{SLOT}\\{n}"]' for n in names)

SLOTS = ['News', 'Weather', 'Clock', 'Calendar', 'Process Monitoring', 'Music']

def front(name):
    # rest the pointer on a button (HOVER_MS in X2uiLayout.lua) and its open skin comes to the front
    return f'[!CommandMeasure MeasureGameModeScript "Front(\'{name}\')"]'


FRONT_CANCEL = '[!CommandMeasure MeasureGameModeScript "FrontCancel()"]'


def toggle(name, ini_name=None):
    # click opens the slot skin (it comes to the front by itself as it loads); click again closes it
    # (Game Mode: the skin takes a place in the row instead; X2uiLayout.lua ToggleSlot)
    return (f'{FRONT_CANCEL}[!CommandMeasure MeasureGameModeScript "ToggleSlot(\'{name}\', \'{ini_name or name}.ini\')"]')


def build():
    ini = Ini('X2UI Master Control\nTop row: music player, process monitoring, clock, calendar (click to open or close the skin; rest the pointer on one to bring its skin to the front). Triangle: left = News, top = Game Mode, right = Weather.\n'
              'Bottom row: log out, reboot (double-click), shut down (double-click; right-click either to cancel), X2ui Settings.')
    skin_head(ini, 'Master Control', W, H,
              extra_vars=['CMusic=#ControlColor#', 'CProc=#ControlColor#', 'CClock=#ControlColor#', 'CCal=#ControlColor#',
                          'CLogout=#ControlColor#', 'CReboot=#ControlColor#', 'CPower=#ControlColor#', 'CGear=#ControlColor#',
                          'BarLeft=#ThemePrimary1#', 'BarTop=#ThemePrimary2#', 'BarRight=#ThemePrimary3#',
                          'GMLabel=TOGGLE#CRLF#GAME#CRLF#MODE#CRLF#ON', '@Include5=#@#Alarms.inc', 'ReminderLead=60', 'Dot=·'],
              context=[('X2ui Settings', f'[!ActivateConfig "{SLOT}\\X2ui Settings" "X2ui Settings.ini"]'),
                       # Quick Launch can give its place to Fans or Drives (Setup, when their second row is in use): open / close it here
                       ('Quick Launch', f'[!ToggleConfig "{SLOT}\\Quick Launch" "Quick Launch.ini"]'),
                       ('Resize Master Control', f'[!WriteKeyValue Variables ResizeTarget "Master Control" "#@#Variables.inc"][!ActivateConfig "{SLOT}\\Resize" "Resize.ini"]'),
                       ('Open Variables.inc', '["#@#Variables.inc"]')])
    frame(ini, W, H)

    # ---- measures
    # HWiNFO numbers its readings by position, and the numbers move when its list changes (a sensor turned on or off, a new
    # drive). A few seconds after loading and every 10 minutes: every sensor setting is checked against the reading it was
    # set to, and moved back to it if the numbers moved (X2uiSensors.lua, @Resources\SensorSources.txt).
    import sensors
    sensors.detector(ini, 'check', every=300)
    ini.sec('MeasureDay', 'Measure=Time', 'Format=%A', 'UpdateDivider=30')
    ini.sec('MeasureClock', 'Measure=Time', 'Format=#ClockFmt#')
    ini.sec('MeasureAMPM', 'Measure=Time', 'Format=#AmPmFmt#', 'UpdateDivider=30')
    ini.sec('MeasureDate', 'Measure=Time', 'Format=%B %d, %Y', 'UpdateDivider=30')
    ini.sec('MeasureGameModeScript', 'Measure=Script', 'ScriptFile=#@#Scripts\\X2uiLayout.lua', 'UpdateDivider=-1',
            comment='game mode toggle and docking the slot skins beside Master Control')
    ini.sec('MeasureUserWatch', 'Measure=Calc', 'Formula=(MeasureUserWatch % 3) + 1', 'IfCondition=MeasureUserWatch = 3',
            'IfTrueAction=[!CommandMeasure MeasureGameModeScript "Watch()"]',
            comment='user layout layer: every 3 s, records the panels you moved or resized (X2uiUser.lua)')
    ini.sec('MeasureLayoutOnLoad', 'Measure=Calc', 'Formula=1', 'OnUpdateAction=[!CommandMeasure MeasureGameModeScript "Layout()"]', 'UpdateDivider=-1')
    # patch notes after an update (bay.py): opened once; their folder removed when closed or already seen
    ini.sec('MeasureNotesOnLoad', 'Measure=Calc', 'Formula=1', 'OnUpdateAction=[!Delay 3000][!CommandMeasure MeasureGameModeScript "Notes()"]', 'UpdateDivider=-1')
    ini.sec('MeasureNotesDel', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\RemoveNotes.ps1" -Root "#ROOTCONFIGPATH#."',
            'State=Hide', 'Timeout=30000')
    ini.sec('MeasureGameWatch', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\GameWatch.ps1" -List "#@#GameList.txt"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=20000', 'RegExpSubstitute=1', 'Substitute="[\\r\\n\']+":""',
            'FinishAction=[!CommandMeasure MeasureGameModeScript "AutoCheck(\'[MeasureGameWatch]\')"]',
            'DynamicVariables=1', comment='auto game mode: is a game running? (every 15 s while AutoGameMode=1)')
    ini.sec('MeasureGameTimer', 'Measure=Calc', 'Formula=#AutoGameMode#', 'UpdateDivider=8', 'IfCondition=MeasureGameTimer = 1',
            'IfTrueAction=[!CommandMeasure MeasureGameWatch "Run"]', 'IfConditionMode=1')
    ini.sec('MeasureAutoUpdate', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\X2ui-Update.ps1" -Root "#ROOTCONFIGPATH#." -Auto',
            'State=Hide', 'OutputType=UTF8', 'Timeout=300000', 'IfMatch=UPDATED TO V', 'IfMatchAction=[!RefreshApp]',
            comment='auto update (AutoUpdate=1 and UpdateRepo set): at load, then every 12 hours; Rainmeter reloads after an install')
    ini.sec('MeasureAutoUpdateTimer', 'Measure=Calc', 'Formula=#AutoUpdate#', 'UpdateDivider=21600', 'IfCondition=MeasureAutoUpdateTimer = 1',
            'IfTrueAction=[!CommandMeasure MeasureAutoUpdate "Run"]', 'IfConditionMode=1')
    ini.sec('MeasureGMLabel', 'Measure=Calc', 'Formula=#GM#', 'DynamicVariables=1', 'IfCondition=MeasureGMLabel = 1',
            'IfTrueAction=[!SetVariable GMLabel "TOGGLE#CRLF#GAME#CRLF#MODE#CRLF#OFF"]', 'IfFalseAction=[!SetVariable GMLabel "TOGGLE#CRLF#GAME#CRLF#MODE#CRLF#ON"]',
            comment='hover text for the top bar follows the game mode state')
    ini.sec('MeasureWatch', 'Measure=Script', 'ScriptFile=#@#Scripts\\MCWatch.lua',
            comment='rings alarms, shows calendar reminders and snoozed popups over Master Control')

    # ---- clock line
    ini.sec('MeterTime', 'Meter=String', 'MeterStyle=sText', 'MeasureName=MeasureDay', 'MeasureName2=MeasureClock', 'MeasureName3=MeasureAMPM',
            'Text=%1, %2 %3', 'StringCase=Upper', f'X={S(W/2)}', f'Y={S(12)}', 'StringAlign=Center', 'FontSize=(15*#Scale#)',
            'InlineSetting=CharacterSpacing | (2*#Scale#) | (2*#Scale#)',
            'InlineSetting2=Color | #TitleColor#', 'InlinePattern2=^[^,]*,',
            'InlinePattern3=(AM|PM)$', 'InlineSetting3=Color | #LabelColor#')

    ini.sec('MeterTimeRule', 'Meter=Shape', f'Shape=Line {S(18)},{S(43)},{S(W-18)},{S(43)} | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
            'DynamicVariables=1', 'UpdateDivider=-1')

    # ---- top row
    # music player (replaces the X2ui 2 skin lock): a plain play triangle
    icon_meter(ini, 'IconMusic', '<path d="M7 4 L20 12 L7 20 Z"></path>', ROW_X[0], TOP_Y, 28, 'CMusic',
               extra=[f'LeftMouseUpAction={toggle("Music")}', *hover_actions('IconMusic', 'CMusic', 'MUSIC#CRLF#PLAYER', on_enter=front('Music'), on_leave=FRONT_CANCEL)])
    icon_meter(ini, 'IconProcess', ICON['chart'], ROW_X[1], TOP_Y, 28, 'CProc',
               extra=[f'LeftMouseUpAction={toggle("Process Monitoring")}',
                      *hover_actions('IconProcess', 'CProc', 'PROCESS#CRLF#MONITORING', on_enter=front('Process Monitoring'), on_leave=FRONT_CANCEL)])
    icon_meter(ini, 'IconClock', ICON['alarm'], ROW_X[2], TOP_Y, 28, 'CClock',
               extra=[f'LeftMouseUpAction={toggle("Clock")}', *hover_actions('IconClock', 'CClock', 'CLOCK', on_enter=front('Clock'), on_leave=FRONT_CANCEL)])
    icon_meter(ini, 'IconCalendar', ICON['calendar'], ROW_X[3], TOP_Y, 28, 'CCal',
               extra=[f'LeftMouseUpAction={toggle("Calendar")}', *hover_actions('IconCalendar', 'CCal', 'CALENDAR', on_enter=front('Calendar'), on_leave=FRONT_CANCEL)])

    # ---- triangle
    TXT_ROW, TXT_BAR = 232, 262   # hover text centre: triangle centroid for row icons; under the centre icon for the bars
    rest = '[!SetVariable BarLeft "#ThemePrimary1#"][!SetVariable BarTop "#ThemePrimary2#"][!SetVariable BarRight "#ThemePrimary3#"]'
    hide_all = '[!HideMeter HoverNews][!HideMeter HoverWeather][!HideMeter HoverGame]'
    def bar(name, pts, var, hover_set, show, label, click, press='', click_front=None):
        ini.sec(name, 'Meter=Shape', f'Shape=Path {name}Path | Fill Color #{var}# | StrokeWidth 0', f'{name}Path={bar_path(pts)}',
                'DynamicVariables=1',
                f'MouseOverAction={hover_set}{front(click_front) if click_front else ""}[!ShowMeter {show}][!SetOption MeterHoverText Text "{label}"][!SetOption MeterHoverText Y "{S(TXT_BAR)}"][!UpdateMeter *][!Redraw]',
                f'MouseLeaveAction={rest}{hide_all}{FRONT_CANCEL}[!SetOption MeterHoverText Text ""][!SetOption MeterHoverText Y "{S(TXT_ROW)}"][!UpdateMeter *][!Redraw]',
                *( [f'LeftMouseDownAction={press}[!UpdateMeter *][!Redraw]'] if press else []),
                f'LeftMouseUpAction={click}[!UpdateMeter *][!Redraw]')
    bar('BarNews', LEFT, 'BarLeft',
        '[!SetVariable BarLeft "#ThemePrimary3#"][!SetVariable BarTop "#ThemePrimary2#"][!SetVariable BarRight "#ThemePrimary1#"]',
        'HoverNews', 'NEWS#CRLF#FEED', toggle('News'), click_front='News')
    bar('BarGame', TOP, 'BarTop',
        '[!SetVariable BarLeft "#ThemePrimary1#"][!SetVariable BarTop "#ThemePrimary3#"][!SetVariable BarRight "#ThemePrimary2#"]',
        'HoverGame', '#GMLabel#', '[!CommandMeasure MeasureGameModeScript "Toggle()"]',
        press='[!SetVariable BarTop "#ThemePressed#"]')
    bar('BarWeather', RIGHT, 'BarRight',
        '[!SetVariable BarLeft "#ThemePrimary3#"][!SetVariable BarTop "#ThemePrimary1#"][!SetVariable BarRight "#ThemePrimary2#"]',
        'HoverWeather', 'WEATHER#CRLF#RADAR', toggle('Weather'), click_front='Weather')
    # hover icons in the centre of the triangle (hidden until a bar is hovered)
    for name, svg, sz in [('HoverNews', HOV_NEWS, 62), ('HoverWeather', HOV_WX, 62), ('HoverGame', HOV_GAME, 50)]:
        shapes, paths = icon_shapes(svg, 0, 0, sz, '#ControlActive#', sw=1.6 * 62 / sz, name=name)
        ini.sec(name, 'Meter=Shape', f'X={S(W/2-sz/2)}', f'Y={S(178 + (62 - sz) / 2)}', 'Hidden=1', 'DynamicVariables=1',
                *[f'Shape{"" if i == 0 else i+1}={s}' for i, s in enumerate(shapes)], *[f'{k}={v}' for k, v in paths.items()])
    ini.sec('MeterHoverText', 'Meter=String', 'MeterStyle=sHover', f'X={S(W/2)}', f'Y={S(TXT_ROW)}', 'StringAlign=CenterCenter', 'Text=', 'FontSize=(8.25*#Scale#)',
            comment='name of whatever is under the mouse, shown in the middle of the triangle')

    # ---- bottom row
    icon_meter(ini, 'IconLogout', ICON['logout'], ROW_X[0], BOT_Y, 28, 'CLogout',
               extra=['LeftMouseUpAction=["shutdown.exe" "/l"]', *hover_actions('IconLogout', 'CLogout', 'LOG OUT')])
    icon_meter(ini, 'IconReboot', ICON['reboot'], ROW_X[1], BOT_Y, 28, 'CReboot',
               extra=['LeftMouseDoubleClickAction=["%SystemRoot%\\System32\\shutdown.exe" -r -t 10]',
                      'RightMouseUpAction=["%SystemRoot%\\System32\\shutdown.exe" -a]',
                      *hover_actions('IconReboot', 'CReboot', 'REBOOT#CRLF#DOUBLE-CLICK')])
    icon_meter(ini, 'IconPower', ICON['power'], ROW_X[2], BOT_Y, 28, 'CPower',
               extra=['LeftMouseDoubleClickAction=["%SystemRoot%\\System32\\shutdown.exe" -s -t 10]',
                      'RightMouseUpAction=["%SystemRoot%\\System32\\shutdown.exe" -a]',
                      *hover_actions('IconPower', 'CPower', 'SHUT DOWN#CRLF#DOUBLE-CLICK')])
    icon_meter(ini, 'IconSettings', GEARSVG, ROW_X[3], BOT_Y, 28, 'CGear',
               extra=[f'LeftMouseUpAction=[!ToggleConfig "{SLOT}\\X2ui Settings" "X2ui Settings.ini"]{FRONT_CANCEL}', *hover_actions('IconSettings', 'CGear', 'X2UI#CRLF#SETTINGS', on_enter=front('X2ui Settings'), on_leave=FRONT_CANCEL)])

    # ---- date
    ini.sec('MeterDateRule', 'Meter=Shape', f'Shape=Line {S(18)},{S(465)},{S(W-18)},{S(465)} | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
            'DynamicVariables=1', 'UpdateDivider=-1')
    ini.sec('MeterDate', 'Meter=String', 'MeterStyle=sText', 'MeasureName=MeasureDate', 'StringCase=Upper', f'X={S(W/2)}', f'Y={S(472)}',
            'StringAlign=Center', 'FontSize=(15*#Scale#)', 'InlineSetting=CharacterSpacing | (2*#Scale#) | (2*#Scale#)',
            'InlineSetting2=Color | #TitleColor#', 'InlinePattern2=^\\S+',
            'InlinePattern3=\\d{4}$', 'InlineSetting3=Color | #LabelColor#',
            f'LeftMouseUpAction={toggle("Calendar")}', 'MouseOverAction=[!SetOption MeterHoverText Text "CALENDAR"][!UpdateMeter MeterHoverText][!Redraw]',
            'MouseLeaveAction=[!SetOption MeterHoverText Text ""][!UpdateMeter MeterHoverText][!Redraw]')
    # the standard resize icon, top-right corner (stays there at any size)
    ui.header_icon(ini, 'IconResize', ui.RESIZESVG, 389 - 18, 18, 'CResize', ui.resize_act(), 'Resize', size=16, box=26, extra=['X2Pin=right'])
    ini.write('Skins/Master Control/Master Control.ini')

    # game mode script: the old one, sized for the new Master Control


if __name__ == '__main__':
    build()
