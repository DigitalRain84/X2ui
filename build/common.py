"""Pieces every X2UI 4 skin shares."""
from rm import Ini, S
from svg2rm import icon_shapes
import os

ns = {}
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icons_src.py')).read(), ns)
ICON = ns['ICON']; CLOSE = ns['CLOSE']; BELL = ns['BELL']; GEARSVG = ns['GEARSVG']; LOCK = ns['LOCK']
HOV_NEWS = ns['HOV_NEWS']; HOV_WX = ns['HOV_WX']; HOV_GAME = ns['HOV_GAME']

ROOT = 'X2ui\\Skins'


# keys added after 4.0.4: defaults for an install whose Variables.inc doesn't have them yet (its own values win)
NEW_KEYS = ['DragCPU=0', 'DragGPU=0', 'DragCrit=0', 'DragVolt=0', 'DragFans=0', 'DragDrives=0', 'DragNet=0', 'DragFrames=0', 'DragAI=0', 'DragInfo=0',
            'DragWeather=0', 'DragNews=0', 'DragClock=0', 'DragCal=0', 'DragMusic=0', 'DragProc=0', 'DragHist=0', 'DragMC=0', 'DragQL=0', 'DragSettings=0',
            'QLRows=default']


def skin_head(ini, name, w, h, update=2000, extra_vars=(), context=(), rain=(), pre_vars=()):
    # pre_vars: defaults for keys Variables.inc may not have yet (an older install's file): set before it, so its values win
    # WeatherVariables.inc (from X2ui 3) carries BgColor and other old keys; Rainmeter variable names ignore case, so
    # load Variables.inc again right after it: the suite's BGColor, Opacity ... win
    ev = []
    for v in extra_vars:
        ev.append(v)
        if 'WeatherVariables.inc' in v:
            ev += ['@Include19=#@#Variables.inc', '@Include20=#@#Themes\\Theme#Theme#.inc', '@Include21=#@#Themes\\Custom#Theme#.inc']
    extra_vars = ev
    ctx = []
    for i, (t, a) in enumerate(context):
        n = '' if i == 0 else str(i + 1)
        ctx += [f'ContextTitle{n}={t}', f'ContextAction{n}={a}']
    ini.sec('Rainmeter', f'Update={update}', 'AccurateText=1', 'DynamicWindowSize=1', 'BackgroundMode=2', 'SolidColor=0,0,0,1', 'Group=' + ('X2uiSetup' if name == 'Setup' else 'X2ui'), *ctx, *rain)
    from foundation import VERSION
    ini.sec('Metadata', f'Name=X2UI {name}', 'Author=DigitalRain84', f'Version={VERSION}', 'License=MIT')
    ini.sec('Variables', *pre_vars, *NEW_KEYS, '@Include=#@#Variables.inc', '@Include2=#@#Themes\\Theme#Theme#.inc',
            '@Include3=#@#Themes\\Custom#Theme#.inc', '@Include4=#@#Styles.inc', f'SkinW={w}', f'SkinH={h}', *extra_vars)
    import screen
    screen.measures(ini)


def frame(ini, w, h, effect=True):
    if effect:
        ini.sec('MeasureFrostedGlass', 'Measure=Plugin', 'Plugin=FrostedGlass', 'Type=#Effect#', 'Corner=Round',
                'BorderVisible=0', 'DarkMode=1', 'UpdateDivider=-1', comment='background blur / acrylic behind the panel (Effect in X2ui Settings)')
    ini.sec('MeterFrame', 'Meter=Shape',
            f'Shape=Rectangle {S(1)},{S(1)},{S(w-2)},{S(h-2)},{S(8)} | Fill Color #BGColor#,#Opacity# | StrokeWidth 0',
            f'Shape2=Rectangle {S(1)},{S(1)},{S(w-2)},{S(h-2)},{S(8)} | Fill Color #PanelColor#,120 | StrokeWidth {S(2)} | Stroke Color #FrameColor#',
            'DynamicVariables=1', 'UpdateDivider=-1', comment='panel: your background colour/opacity, the theme panel tint, 2 px frame')


def icon_meter(ini, name, svg, cx, cy, size, colorvar, box=44, sw=1.6, extra=()):
    """A clickable icon: transparent hit box plus the icon drawn in #colorvar#."""
    ox, oy = cx - box / 2, cy - box / 2
    shapes, paths = icon_shapes(svg, (box - size) / 2, (box - size) / 2, size, f'#{colorvar}#', sw=sw, name=name)
    opts = [f'Meter=Shape', f'X={S(ox)}', f'Y={S(oy)}', f'Shape=Rectangle 0,0,{S(box)},{S(box)} | Fill Color 0,0,0,1 | StrokeWidth 0']
    for i, sh in enumerate(shapes):
        opts.append(f'Shape{i+2}={sh}')
    opts += [f'{k}={v}' for k, v in paths.items()]
    opts += ['DynamicVariables=1', *extra]
    ini.sec(name, *opts)


def hover_actions(meter, colorvar, label, rest_color='#ControlColor#', on_enter='', on_leave=''):
    return (f'MouseOverAction=[!SetVariable {colorvar} "#ControlActive#"][!SetOption MeterHoverText Text "{label}"]{on_enter}[!UpdateMeter {meter}][!UpdateMeter MeterHoverText][!Redraw]',
            f'MouseLeaveAction=[!SetVariable {colorvar} "{rest_color}"][!SetOption MeterHoverText Text ""]{on_leave}[!UpdateMeter {meter}][!UpdateMeter MeterHoverText][!Redraw]')


def vars_first(ini, defaults):
    """put default values at the top of [Variables], before Variables.inc is included (which overrides them), so a
    panel still draws if a key is missing from the user's Variables.inc"""
    i = ini.lines.index('[Variables]')
    ini.lines[i + 1:i + 1] = list(defaults)
