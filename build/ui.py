"""Building blocks shared by the X2UI 4 panels: titles, header icons, tick bars, boxes, chips, the gear menu."""
from rm import S, E
from common import icon_meter, GEARSVG, CLOSE

CHAR_W = 8.7          # chip text (12 px semibold, 1.5 spacing): width per character
SEG, GAP = 4 / 22, 2 / 22   # tick bar segment and gap, as a fraction of bar height (critical-temps shape)


def xy(v):
    """design px -> scaled formula; strings are already formulas"""
    return v if isinstance(v, str) else S(v)


def pt(px):
    """CSS px in the mockup -> Rainmeter font points"""
    return f'({round(px * 0.75, 3)}*#Scale#)'


def title(ini, first, rest, x=18, y=8, h=26, px=14, name='MeterTitle', extra=()):
    """Two-tone panel title: first word in TitleColor, the rest in HeaderColor, vertically centred in an h-tall header."""
    txt = f'{first} {rest}' if rest else first
    ini.sec(name, 'Meter=String', 'MeterStyle=sTitle', f'Text={txt}', f'X={S(x)}', f'Y={S(y + h / 2)}', 'StringAlign=LeftCenter',
            f'FontSize={pt(px)}', 'InlinePattern2=^\\S+', 'InlineSetting2=Color | #TitleColor#', *extra)


def header_icon(ini, name, svg, cx, cy, var, action, tip='', size=16, box=26, sw=1.8, extra=()):
    hov = [f'MouseOverAction=[!SetVariable {var} "#ControlActive#"][!UpdateMeter {name}][!Redraw]',
           f'MouseLeaveAction=[!SetVariable {var} "#ControlColor#"][!UpdateMeter {name}][!Redraw]']
    icon_meter(ini, name, svg, cx, cy, size, var, box=box, sw=sw,
               extra=[f'LeftMouseUpAction={action}', *([f'ToolTipText={tip}'] if tip else []), *hov, *extra])


CLOSESVG = '<path d="M6 6l12 12M18 6L6 18"></path>'   # same X as the slot panels
RESIZESVG = '<path d="M21 3 3 21"></path><path d="M15 3h6v6"></path><path d="M9 21H3v-6"></path>'


def resize_act():
    """open resize mode for the skin this is in (Resize takes the last part of the config name)"""
    from common import ROOT
    # the panel's live position goes along: Rainmeter.ini can lag behind a skin that was just moved by a bang (setup)
    return (f'[!WriteKeyValue Variables ResizeTarget "#CURRENTCONFIG#" "#@#Variables.inc"]'
            f'[!WriteKeyValue Variables ResizeX "#CURRENTCONFIGX#" "#@#Variables.inc"][!WriteKeyValue Variables ResizeY "#CURRENTCONFIGY#" "#@#Variables.inc"]'
            f'[!ActivateConfig "{ROOT}\\Resize" "Resize.ini"]'
            '[!HideMeterGroup Menu][!Redraw]')


def gear(ini, w, action='[!ToggleMeterGroup Menu][!UpdateMeterGroup Menu][!Redraw]', y=8, h=26):
    header_icon(ini, 'IconGear', GEARSVG, w - 18 - h / 2, y + h / 2, 'CGear', action, 'Settings')


def box(ini, name, x, y, w, h, r=4, fill=None, group=None, hidden=None, extra=()):
    f = f'Fill Color {fill}' if fill else 'Fill Color 0,0,0,1'
    ini.sec(name, 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{S(w - 1)},{S(h - 1)},{S(r)} | {f} | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'DynamicVariables=1', *([f'Group={group}'] if group else []), *([f'Hidden={hidden}'] if hidden is not None else []), *extra)


def rule(ini, name, x, y, w, group=None, hidden=None, color='#RuleColor#'):
    ini.sec(name, 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}', f'Shape=Line 0,0,{S(w)},0 | StrokeWidth {S(1)} | Stroke Color {color}',
            'DynamicVariables=1', *([f'Group={group}'] if group else []), *([f'Hidden={hidden}'] if hidden is not None else []))


def vrule(ini, name, x, y, h):
    ini.sec(name, 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}', f'Shape=Line 0,0,0,{S(h)} | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
            'DynamicVariables=1')


def tickbar(ini, name, x, y, w, h, wexpr, group=None, hidden=None, peak=None, zones=(.27, .54, .79), extra=()):
    """Segmented bar like the critical-temps bar: dashed lines (4 on / 2 off per 22 px of height).
    wexpr: lit width in *scaled* pixels (a formula, e.g. [MeasureW1]). Zone edges snap to whole segments
    so every colour starts on a segment. peak: optional scaled-pixel formula for a peak tick."""
    period = h * (SEG + GAP)
    if isinstance(w, E):   # width follows the panel: zone edges still snap to whole segments, in the formula
        ends = [E(f'(Round({w}*{z}/{period:.4f})*{period:.4f})') for z in zones] + [w]
    else:
        ends = [round(w * z / period) * period for z in zones] + [w]
    starts = [0] + ends[:-1]
    ym = S(h / 2)
    dash = f'StrokeDashes {SEG:.4f},{GAP:.4f}'
    common = f'StrokeWidth {S(h)} | StrokeStartCap Flat | StrokeEndCap Flat | {dash} | StrokeDashCap Flat'
    opts = ['Meter=Shape', f'X={xy(x)}', f'Y={xy(y)}',
            f'Shape=Rectangle 0,0,{S(w)},{S(h)} | Fill Color 0,0,0,1 | StrokeWidth 0',
            f'Shape2=Line 0,{ym},{S(w)},{ym} | Stroke Color #BarOff# | {common}']
    for i, (a, b) in enumerate(zip(starts, ends)):
        opts.append(f'Shape{i + 3}=Line {S(a)},{ym},(Max({S(a)},Min({wexpr},{S(b)}))),{ym} | Stroke Color #BarZone{i + 1}# | {common}')
    if peak:
        opts.append(f'Shape7=Line ({peak}),0,({peak}),{S(h)} | StrokeWidth {S(2)} | Stroke Color #TertiaryColor#,#PeakAlpha#')
    opts += ['DynamicVariables=1', *([f'Group={group}'] if group else []), *([f'Hidden={hidden}'] if hidden is not None else []), *extra]
    ini.sec(name, *opts)


def devbar(ini, name, x, y, w, h, fexpr, group=None, extra=()):
    """Centred deviation bar (voltage rails with a nominal): teal in the middle, warming to rust at both ends.
    fexpr: deviation -1..1 (0 = nominal). Lights segments from the centre out to the reading."""
    period = h * (SEG + GAP)
    half = w / 2
    ym = S(h / 2)
    common = f'StrokeWidth {S(h)} | StrokeStartCap Flat | StrokeEndCap Flat | StrokeDashes {SEG:.4f},{GAP:.4f} | StrokeDashCap Flat'
    opts = ['Meter=Shape', f'X={xy(x)}', f'Y={xy(y)}', f'Shape=Rectangle 0,0,{S(w)},{S(h)} | Fill Color 0,0,0,1 | StrokeWidth 0',
            f'Shape2=Line 0,{ym},{S(w)},{ym} | Stroke Color #BarOff# | {common}']
    # zones from the centre outward: 0-40% teal, 40-75% amber, 75-100% rust (each side)
    edges = [0, .4, .75, 1.0]
    cols = ['#BarZone2#', '#BarZone3#', '#BarZone4#']
    k = 3
    for side in (1, -1):
        for i in range(3):
            a = round(half * edges[i] / period) * period
            b = round(half * edges[i + 1] / period) * period if i < 2 else half
            # lit length from centre on this side = Clamp(side*f,0,1)*half
            lit = f'(Clamp({side}*({fexpr}),0,1)*{S(half)})'
            if side == 1:
                x0, x1 = f'{S(half + a)}', f'({S(half)}+Max({S(a)},Min({lit},{S(b)})))'
            else:
                # draw leftward from the centre: start at centre-a, end at centre-min(lit,b)
                x0, x1 = f'{S(half - a)}', f'({S(half)}-Max({S(a)},Min({lit},{S(b)})))'
            opts.append(f'Shape{k}=Line {x0},{ym},{x1},{ym} | Stroke Color {cols[i]} | {common}')
            k += 1
    opts.append(f'Shape{k}=Line {S(half)},{S(-2)},{S(half)},{S(h + 2)} | StrokeWidth {S(1.5)} | Stroke Color #TertiaryColor#')
    opts += ['DynamicVariables=1', *([f'Group={group}'] if group else []), *extra]
    ini.sec(name, *opts)


def chip_w(text):
    return round(len(text) * CHAR_W + 28)


def button(ini, name, x, y, text, action, w=None, h=30, group=None, hidden=None, lit=True, text_var=None, center=True, extra=()):
    """Settings-menu style button (same shape as status chips). text_var: show a variable's value instead of fixed text."""
    w = w or chip_w(text)
    fill = '#ChipOnFill#' if lit else '#ChipOffFill#'
    col = '#ChipOnText#' if lit else '#ChipOffText#'
    g = [f'Group={group}'] if group else []
    hd = [f'Hidden={hidden}'] if hidden is not None else []
    ini.sec(name, 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}',
            f'Shape=Rectangle 0,0,{S(w)},{S(h)},{S(3)} | Fill Color #{name}Fill# | StrokeWidth 0',
            'DynamicVariables=1', *g, *hd,
            f'MouseOverAction=[!SetVariable {name}Fill "#BoxColor#"][!UpdateMeter {name}][!Redraw]',
            f'MouseLeaveAction=[!SetVariable {name}Fill "{fill}"][!UpdateMeter {name}][!Redraw]',
            f'LeftMouseUpAction={action}', *extra)
    ini.sec(name + 'Text', 'Meter=String', 'MeterStyle=sText', f'Text={text_var or text}', f'X={S(x + w / 2)}', f'Y={S(y + h / 2)}',
            'StringAlign=CenterCenter', f'FontSize={pt(12)}', 'FontWeight=600', f'FontColor={col}', 'StringCase=Upper',
            f'InlineSetting=CharacterSpacing | {S(0.75)} | {S(0.75)}', *g, *hd)
    return w, f'{name}Fill={fill}'


def set_key(ini, meter, key, val):
    inside = False
    for k, l in enumerate(ini.lines):
        if l == f'[{meter}]':
            inside = True; continue
        if inside and l.startswith(key + '='):
            ini.lines[k] = f'{key}={val}'; return
        if inside and l == '':
            ini.lines.insert(k, f'{key}={val}'); return


def panel_title(ini):
    """the skin's own title text (MeterTitle), for the settings page header"""
    inside = False
    for l in ini.lines:
        if l == '[MeterTitle]':
            inside = True; continue
        if inside and l.startswith('Text='):
            return l[5:]
        if inside and l == '':
            break
    return 'PANEL'


def page_back(ini, name, wexpr, hexpr, group, hidden, close_action, title, close_var):
    """Opaque full-panel backing for a settings page: same frame as the panel, header rule, title, close button.
    It swallows clicks and scrolling so nothing underneath reacts while the page is open."""
    F = lambda e: f'(({e})*#Scale#)'
    ini.sec(name, 'Meter=Shape', 'X=0', 'Y=0',
            f'Shape=Rectangle {S(1)},{S(1)},{F(f"{wexpr}-2")},{F(f"{hexpr}-2")},{S(8)} | Fill Color #BGColor#,255 | StrokeWidth 0',
            f'Shape2=Rectangle {S(1)},{S(1)},{F(f"{wexpr}-2")},{F(f"{hexpr}-2")},{S(8)} | Fill Color #PanelColor#,120 | StrokeWidth {S(2)} | Stroke Color #FrameColor#',
            f'Shape3=Line {S(18)},{S(43.5)},{F(f"{wexpr}-18")},{S(43.5)} | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
            'DynamicVariables=1', f'Group={group}', f'Hidden={hidden}',
            'LeftMouseUpAction=[]', 'MouseScrollUpAction=[]', 'MouseScrollDownAction=[]', 'LeftMouseDoubleClickAction=[]')
    t = title.split(' ', 1)
    ini.sec(name + 'Title', 'Meter=String', 'MeterStyle=sTitle', f'Text={title}', f'X={S(18)}', f'Y={S(21)}', 'StringAlign=LeftCenter',
            f'FontSize={pt(14)}', 'InlinePattern2=^\\S+', 'InlineSetting2=Color | #TitleColor#', f'Group={group}', f'Hidden={hidden}')
    header_icon(ini, name + 'Close', CLOSE, 0, 21, close_var, close_action, 'Close', size=16, extra=[f'Group={group}', f'Hidden={hidden}'])
    set_key(ini, name + 'Close', 'X', F(f'{wexpr}-18-26'))


def gear_menu(ini, w, items, y=40, h=52, top_rule=True, wexpr=None, hexpr='508', h0=None, title=None):
    """Settings page for the gear: covers the whole panel (mockup: GearMenus, made full-size).
    items: [(name, text, action)]; stacked in the middle when they fit, otherwise one centred row.
    Returns the variable lines the buttons need."""
    W = wexpr or str(w)
    H = hexpr
    try:
        h0 = h0 or float(eval(str(H)))
    except Exception:
        h0 = h0 or 508
    F = lambda e: f'(({e})*#Scale#)'
    close = '[!HideMeterGroup Menu][!UpdateMeterGroup Menu][!Redraw]'
    page_back(ini, 'MenuBack', W, H, 'Menu', 1, close, (title or panel_title(ini)) + ' SETTINGS', 'CMenuClose')
    widths = [chip_w(t) for _, t, _ in items]
    n = len(items)
    vars_ = ['CMenuClose=#ControlColor#']
    body = h0 - 44 - 14
    stack = n * 40 - 10 <= body - 20
    if stack:
        bw = min(max(widths) + 60, w - 36)
        top = f'(44+({H}-44-14-{n * 40 - 10})/2)'
        for i, ((name, text, action), _) in enumerate(zip(items, widths)):
            tv = text if '#' in text else None
            _, v = button(ini, name, 0, 0, text, action, w=bw, group='Menu', hidden=1, text_var=tv)
            vars_.append(v)
            set_key(ini, name, 'X', F(f'({W}-{bw})/2')); set_key(ini, name + 'Text', 'X', F(f'{W}/2'))
            set_key(ini, name, 'Y', F(f'{top}+{i * 40}')); set_key(ini, name + 'Text', 'Y', F(f'{top}+{i * 40}+15'))
    else:
        gap = 16
        total = sum(widths) + gap * (n - 1)
        x = 0
        yy = f'(44+({H}-44-14-30)/2)'
        for (name, text, action), bw in zip(items, widths):
            tv = text if '#' in text else None
            _, v = button(ini, name, 0, 0, text, action, w=bw, group='Menu', hidden=1, text_var=tv)
            vars_.append(v)
            set_key(ini, name, 'X', F(f'({W}-{total})/2+{x}')); set_key(ini, name + 'Text', 'X', F(f'({W}-{total})/2+{x + bw / 2}'))
            set_key(ini, name, 'Y', F(yy)); set_key(ini, name + 'Text', 'Y', F(f'{yy}+15'))
            x += bw + gap
    return vars_


def sensor_file_action():
    return '["#@#UserSensorInput.inc"]'


def importer_measure(ini, mode, once=None):
    """AUTO-DETECT for a panel: reads HWiNFO's list and assigns that panel's readings (X2uiSensors.lua), then reloads it.
    once: a key in UserSensorInput.inc; until it is 1, the panel fills its empty slots once after load (sensors.detector)."""
    import sensors
    sensors.detector(ini, mode, once=once)


ARROW_PATHS = {'up': (11, 7, 17, 15, 5, 15), 'down': (5, 7, 17, 7, 11, 15), 'left': (15, 5, 15, 17, 7, 11), 'right': (7, 5, 7, 17, 15, 11)}


def arrow_btn(ini, name, x, y, d, action, tip='', extra=(), box=22):
    """22 px chip with a triangle: reorder arrows. x, y: design-px numbers or formula strings (already scaled when strings)."""
    a = ARROW_PATHS[d]
    k = box / 22
    p = f'{S(a[0] * k)},{S(a[1] * k)} | LineTo {S(a[2] * k)},{S(a[3] * k)} | LineTo {S(a[4] * k)},{S(a[5] * k)} | ClosePath 1'
    ini.sec(name, 'Meter=Shape', f'X={xy(x)}', f'Y={xy(y)}',
            f'Shape=Rectangle 0,0,{S(box)},{S(box)},{S(3)} | Fill Color #{name}Fill# | StrokeWidth 0',
            f'Shape2=Path T | Fill Color #ChipOnText# | StrokeWidth 0', f'T={p}', 'DynamicVariables=1',
            f'MouseOverAction=[!SetVariable {name}Fill "#BoxColor#"][!UpdateMeter {name}][!Redraw]',
            f'MouseLeaveAction=[!SetVariable {name}Fill "#ChipOnFill#"][!UpdateMeter {name}][!Redraw]',
            f'LeftMouseUpAction={action}', *([f'ToolTipText={tip}'] if tip else []), *extra)
    return f'{name}Fill=#ChipOnFill#'


GRID_MAXCOLS = 48


def grid_backdrop(ini, name, measure, X, Y, W, H, color='#GraphDown#,32', extra=(), div='1', tag='', path=False, aspect=None):
    """A faint grid of square cells (8 rows) behind a histogram, hidden wherever the histogram fills the cell (X2UI 4.0.5). X, Y, W, H are the
    histogram's own scaled formulas. Every grid uses the same colour (GraphDown at alpha 32), whatever the curve's colour.
    Fixed-scale histograms (path=False): the mask is a second histogram of the same measure plus a constant full-height series
    (MeasureGridFull<tag>). Its BothColor (under the curve) is clear and its SecondaryColor (above it) solid; as a Container it
    lets the grid show only above the curve. A histogram takes a sample only when its measure updates: div is that measure's
    UpdateDivider, and the constant series updates with it. With no history yet at its left (one sample per pixel), a second
    copy of the grid fills that strip (GridArea, as wide as the part still empty; MeasureGridCount<tag> counts the samples
    itself: Rainmeter's Counter is not this skin's update count).
    AutoScale histograms (path=True) cannot use that mask: Rainmeter scales both series of an AutoScale histogram together, so
    the constant series no longer fills the cell. Their mask is a Shape path (option GridPath of <name>GridArea) that a script
    rebuilds from the same samples and scale as the histogram (Network: NetMask.lua); until it runs, the whole cell shows."""
    # Square cells (4.0.6): 8 rows, and as many columns as make each cell as near square as whole columns allow. A fixed-size
    # cell (aspect known here) gets exactly that many lines; a cell sized by variables (Network) works the count out in the
    # formula, up to GRID_MAXCOLS columns, and parks the lines it does not need outside the cell (clipped by the container).
    shapes = []
    if aspect:
        cols = max(1, round(aspect * 8))
        for k in range(1, cols):
            gx = f'(Floor({W}*{k}/{cols})+0.5)'
            shapes.append(f'Line {gx},0,{gx},{H} | StrokeWidth 1 | Stroke Color {color}')
    else:
        C = f'Clamp(Round({W}*8/Max({H},1)),1,{GRID_MAXCOLS})'
        for k in range(1, GRID_MAXCOLS):
            gx = f'({k}<{C}?(Floor({W}*{k}/{C})+0.5):-8)'
            shapes.append(f'Line {gx},0,{gx},{H} | StrokeWidth 1 | Stroke Color {color}')
    for k in range(1, 8):
        gy = f'(Floor({H}*{k}/8)+0.5)'
        shapes.append(f'Line 0,{gy},{W},{gy} | StrokeWidth 1 | Stroke Color {color}')
    opts = [f'Shape{"" if i == 0 else i + 1}={sh}' for i, sh in enumerate(shapes)]
    if path:
        ini.sec(f'{name}GridArea', 'Meter=Shape', f'X={X}', f'Y={Y}', 'Shape=Path GridPath | Fill Color 255,255,255,255 | StrokeWidth 0',
                f'GridPath=0,0 | LineTo {W},0 | LineTo {W},{H} | LineTo 0,{H} | ClosePath 1', 'DynamicVariables=1', *extra,
                comment='grid backdrop mask: the part of the cell above the curve (GridPath, set by the script)')
        ini.sec(f'{name}GridA', 'Meter=Shape', f'Container={name}GridArea', 'X=0', 'Y=0', *opts, 'DynamicVariables=1', *extra)
        return
    have = getattr(ini, '_grid_measures', set())
    if tag not in have:
        ini.sec(f'MeasureGridCount{tag}', 'Measure=Calc', f'Formula=(MeasureGridCount{tag}+1)', f'UpdateDivider={div}',
                comment='samples the histograms have taken since load (grid backdrops)')
        ini.sec(f'MeasureGridFull{tag}', 'Measure=Calc', 'Formula=2', 'MinValue=0', 'MaxValue=2', f'UpdateDivider={div}',
                comment='a constant full-height series for the grid masks, updating with the graphs\' measure')
        have.add(tag); ini._grid_measures = have
    ini.sec(f'{name}GridArea', 'Meter=Shape', f'X={X}', f'Y={Y}',
            f'Shape=Rectangle 0,0,(Clamp({W}-[MeasureGridCount{tag}],0,{W})),{H} | Fill Color 255,255,255,255 | StrokeWidth 0', 'DynamicVariables=1', *extra,
            comment='grid backdrop: the strip with no history yet, then the part above the curve')
    ini.sec(f'{name}GridMask', 'Meter=Histogram', f'MeasureName={measure}', f'MeasureName2=MeasureGridFull{tag}', f'X={X}', f'Y={Y}', f'W={W}', f'H={H}',
            'PrimaryColor=0,0,0,0', 'BothColor=0,0,0,0', 'SecondaryColor=255,255,255,255', 'AntiAlias=1', 'DynamicVariables=1', *extra)
    for part, box in (('A', 'GridArea'), ('B', 'GridMask')):
        ini.sec(f'{name}Grid{part}', 'Meter=Shape', f'Container={name}{box}', 'X=0', 'Y=0', *opts, 'DynamicVariables=1', *extra)
