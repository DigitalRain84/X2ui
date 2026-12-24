"""Skins that open on top of Critical Monitoring (X2ui Settings, the alert popup, the Alert Settings page) follow its width:
their background takes #CritW# (see settings.py / popups.py / pages.py) and their contents, designed for 575 px, are centred
in it. Runs after inputfix, so input boxes already follow the meters they open over."""
import re
from pages import load, save

DX = '((Max(#CritW#,575)-575)/2)'
SKIP = {'PKCover', 'ASPKCover', 'XGCover', 'XACover', 'MeterFrame', 'MeterFrameSize', 'MeasureFrostedGlass', 'ASPageBack', 'WSPageBack', 'WSMeterTitle', 'MeterTitle', 'ASMeterTitle', 'IconWarn'}   # title stays top-left
RIGHT = {'IconClose', 'ASIconClose', 'WSIconClose', 'ASPKClose', 'XGClose', 'XAClose'}                                                                        # close stays top-right


def default_first(lines, defaults):
    i = lines.index('[Variables]')
    if not any(l.startswith(defaults[0].split('=')[0] + '=') for l in lines[i + 1:i + 4]):
        lines[i + 1:i + 1] = defaults
    return lines


def centre(rel, only_prefix=None, dx=DX, defaults=('CritW=575', 'CritH=826')):
    lines = load(rel)
    starts = [i for i, l in enumerate(lines) if re.match(r'^\[(.+)\]\s*$', l)] + [len(lines)]
    out = lines[:starts[0]]
    for a, b in zip(starts, starts[1:]):
        name = lines[a].strip()[1:-1]
        body = lines[a + 1:b]
        keys = {l.partition('=')[0].strip().lower(): i for i, l in enumerate(body) if '=' in l and not l.lstrip().startswith(';')}
        is_meter = 'meter' in keys
        ok = is_meter and name not in SKIP and (only_prefix is None or name.startswith(only_prefix))
        if ok:
            if 'x' in keys:
                i = keys['x']
                v = body[i].partition('=')[2].strip()
                k = 2 if name in RIGHT else 1
                if not re.search(r'[rR]$', v):          # relative positions follow the meter before them
                    body[i] = f'X=(({v})+{k}*{dx}*#Scale#)'
            else:
                body.insert(0, f'X=({dx}*#Scale#)')
            if 'dynamicvariables' not in keys:
                body.append('DynamicVariables=1')
        out += [lines[a]] + body
    out = default_first(out, list(defaults))
    save(rel, out)


def build():
    centre('Skins/X2ui Settings/X2ui Settings.ini')
    centre('Skins/Critical Monitoring/Alert/Alert.ini')
    centre('Skins/Critical Monitoring/Critical Monitoring.ini', only_prefix='AS')
    build_fit()
    # the Weather Settings page inside Weather: centred when Weather is wider than 591
    centre('Skins/Weather/Weather.ini', only_prefix='WS', dx='((Max(#WxW#,591)-591)/2)', defaults=('WxW=591', 'WxH=508'))


# ------------------------------------------------------------------------------------------- fit-to-size panels
# Master Control is a composition (the triangle), so it does not stretch: it takes any width and height, its contents
# scale to fit (the smaller of the two ratios) and sit centred, and its background fills the whole size.
def style_sizes(svar):
    from pages import parse
    _, secs = parse(load('@Resources/Styles.inc'))
    out = {}
    for name, opts in secs:
        for o in opts:
            k, _, v = o.partition('=')
            if '#Scale#' in v:
                out.setdefault(name.lower(), []).append((k.strip(), v.strip().replace('#Scale#', f'#{svar}#')))
    return out


FRAME = {'MeterFrame', 'MeasureFrostedGlass'}


def fit(rel, wvar, hvar, w0, h0, top=0, stretch=None):
    """contents below `top` (design px; the header stays where it is) scale by ZS and sit centred in wvar x hvar.
    Meters marked X2Pin=left / right (title, header icons) keep their size; right ones follow the right edge.
    stretch=N: the panel fills its size instead (History). ZS then only sizes the text and controls: it grows with the smaller
    ratio, and shrinks only when the width does or fewer than N design px of height are left below the header. SpareW / SpareH
    hold the width and height left over, in design px, for the skin's own formulas to hand out."""
    styles = style_sizes('ZScale')
    lines = load(rel)
    starts = [i for i, l in enumerate(lines) if re.match(r'^\[(.+)\]\s*$', l)] + [len(lines)]
    out = lines[:starts[0]]
    for a, b in zip(starts, starts[1:]):
        name = lines[a].strip()[1:-1]
        body = lines[a + 1:b]
        while body and not body[-1].strip():
            body.pop()
        if name in ('Rainmeter', 'Metadata'):
            out += [lines[a]] + body + ['']; continue
        if name == 'Variables':
            body += [f'; fit to {wvar} x {hvar}: what is below the header scales by ZS (the smaller ratio to the designed {w0} x {h0}) and sits centred',
                     *([f'ZS=(Max(Min(#{wvar}#/{w0},(#{hvar}#-{top})/{h0 - top}),0.3))', 'ZScale=(#Scale#*#ZS#)',
                        f'OX=((#{wvar}#-{w0}*#ZS#)/2)', f'OY=({top}-{top}*#ZS#+((#{hvar}#-{top})-{h0 - top}*#ZS#)/2)'] if not stretch else
                       [f'ZS=(Max(Max(Min(#{wvar}#/{w0},(#{hvar}#-{top})/{h0 - top}),Min(1,Min(#{wvar}#/{w0},(#{hvar}#-{top})/{stretch}))),0.3))',
                        'ZScale=(#Scale#*#ZS#)', 'OX=0', f'OY=({top}-{top}*#ZS#)',
                        f'SpareW=(#{wvar}#/#ZS#-{w0})', f'SpareH=((#{hvar}#-{top})/#ZS#-{h0 - top})']),
                     'CResize=#ControlColor#', 'CClose=#ControlColor#']
            out += [lines[a]] + body + ['']; continue
        if name in FRAME or name.endswith('PageBack'):   # the background (and a page's backing, e.g. Clock's alarm page) takes the whole size
            body = [l.replace(f'({w0 - 2}*#Scale#)', f'((#{wvar}#-2)*#Scale#)').replace(f'({h0 - 2}*#Scale#)', f'((#{hvar}#-2)*#Scale#)') for l in body]
            body += ['DynamicVariables=1'] if not any(l.startswith('DynamicVariables=') for l in body) else []
            out += [lines[a]] + body + ['']; continue
        pin = next((l.partition('=')[2].strip().lower() for l in body if l.startswith('X2Pin=')), '')
        if pin:
            if pin == 'right':
                for i, l in enumerate(body):
                    if l.startswith('X='):
                        body[i] = f'X=(({l[2:]})+(#{wvar}#-{w0})*#Scale#)'
            if not any(l.startswith('DynamicVariables=') for l in body):
                body.append('DynamicVariables=1')
            out += [lines[a]] + body + ['']; continue
        body = [l.replace('#Scale#', '#ZScale#') for l in body]
        keys = {l.partition('=')[0].strip().lower(): i for i, l in enumerate(body) if '=' in l and not l.lstrip().startswith(';')}
        if 'meter' in keys:
            for k, off in (('x', '#OX#'), ('y', '#OY#')):
                if k in keys:
                    i = keys[k]
                    v = body[i].partition('=')[2].strip()
                    if not re.search(r'[rR]$', v):
                        body[i] = f'{k.upper()}=(({v})+{off}*#Scale#)'
                else:
                    body.insert(0, f'{k.upper()}=({off}*#Scale#)')
                    keys = {l.partition('=')[0].strip().lower(): i for i, l in enumerate(body) if '=' in l and not l.lstrip().startswith(';')}
            ms = next((l.partition('=')[2] for l in body if l.lower().startswith('meterstyle=')), '')
            for st in [x.strip().lower() for x in ms.split('|') if x.strip()]:
                for k, v in styles.get(st, []):
                    if k.lower() not in keys:
                        body.append(f'{k}={v}'); keys[k.lower()] = len(body) - 1
            if 'dynamicvariables' not in keys:
                body.append('DynamicVariables=1')
        out += [lines[a]] + body + ['']
    out = default_first(out, [f'{wvar}={w0}', f'{hvar}={h0}'])
    save(rel, out)


# slot panels (591 x 508) that scale to fit: header pinned, the rest scales below it
FIT_SLOTS = {'Clock': ('ClockW', 'ClockH'), 'Calendar': ('CalW', 'CalH'), 'News': ('NewsW', 'NewsH'), 'Music': ('MusicW', 'MusicH'),
             'Process Monitoring': ('ProcW', 'ProcH'), 'History': ('HistW', 'HistH')}
STRETCH = {'History': 240}      # these fill their size instead (see fit)


NEXT_TO_GEAR = ['MeterAdapter', 'MeterChips', 'MeterChip1Text', 'MeterChip2Text', 'BtnOrderDone', 'BtnOrderDoneText', 'IconPeaks', 'IconHistory']


def add_resize_icons():
    """Standard header icons on every panel that has a gear (slot panels get theirs from head()): from the right,
    close (X), gear, resize, all 16 px in 26 px boxes, 34 px apart, centred where the gear used to be."""
    import os, ui
    from rm import Ini
    root = 'out/X2ui/Skins'
    for d in sorted(os.listdir(root)):
        rel = f'Skins/{d}/{d}.ini'
        if not os.path.exists(f'out/X2ui/{rel}'):
            continue
        lines = load(rel)
        if '[IconGear]' not in lines or '[IconResize]' in lines:
            continue
        i = lines.index('[IconGear]')
        j = next((k for k in range(i + 1, len(lines)) if re.match(r'^\[.+\]\s*$', lines[k])), len(lines))
        body = lines[i + 1:j]
        get = lambda key: next((l.partition('=')[2] for l in body if l.startswith(key + '=')), None)
        box = float(re.search(r'Rectangle 0,0,\(([\d.]+)\*#Scale#\)', get('Shape')).group(1))
        cx = f'(({get("X")})/#Scale#+{box / 2})'          # the gear's centre, design px
        cy = f'(({get("Y")})/#Scale#+{box / 2})'
        keep = [f'{k}={get(k)}' for k in ('Hidden', 'Group') if get(k) is not None]
        icons = [('IconClose', ui.CLOSESVG, 'CClose', '[!DeactivateConfig]', 'Close', 0),
                 ('IconGear', ui.GEARSVG, 'CGear', get('LeftMouseUpAction'), 'Settings', 34),
                 ('IconResize', ui.RESIZESVG, 'CResize', ui.resize_act(), 'Resize', 68)]
        new = []
        for name, svg, var, act, tip, off in icons:
            t = Ini()
            ui.header_icon(t, name, svg, 13, 13, var, act, tip, size=16, box=26)
            sec = [l for l in t.lines if l.strip() and not l.startswith(('X=', 'Y='))]
            new += [sec[0], f'X=(({cx}-{off}-13)*#Scale#)', f'Y=(({cy}-13)*#Scale#)'] + sec[1:] + keep + ['']
        lines[i:j] = new
        # header items that sat next to the gear move left so they keep their gap to the new leftmost icon
        shift = 81 - box / 2
        for nm in NEXT_TO_GEAR:
            if f'[{nm}]' in lines:
                a2 = lines.index(f'[{nm}]')
                for k in range(a2 + 1, len(lines)):
                    if re.match(r'^\[.+\]\s*$', lines[k]):
                        break
                    if lines[k].startswith('X='):
                        lines[k] = f'X=(({lines[k][2:]})-{shift}*#Scale#)'
                        break
        v = lines.index('[Variables]')
        lines[v + 1:v + 1] = ['CResize=#ControlColor#', 'CClose=#ControlColor#', 'CGear=#ControlColor#']
        save(rel, lines)


def build_fit():
    add_resize_icons()
    for d, (wv, hv) in FIT_SLOTS.items():
        fit(f'Skins/{d}/{d}.ini', wv, hv, 591, 508, top=42, stretch=STRETCH.get(d))
    fit('Skins/Master Control/Master Control.ini', 'MCW', 'MCH', 389, 508)
    fit('Skins/Master Control/Alarm/Alarm.ini', 'MCW', 'MCH', 389, 508)
