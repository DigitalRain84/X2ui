"""Convert the mockup's 24x24 stroke icons (SVG elements) into Rainmeter Shape meter options.

Every coordinate is emitted as a formula (n*#Scale#) so icons follow the suite scale.
Returns a list of 'Shape' option values plus extra path-definition options.
"""
import re, math

NUM = re.compile(r'-?\d*\.?\d+(?:e-?\d+)?')
ATTR = re.compile(r'(\w[\w-]*)="([^"]*)"')
EL = re.compile(r'<(path|circle|rect|line|polyline|polygon|ellipse)\b([^>]*)>')


def f(v):
    v = round(v, 2)
    if v == int(v):
        v = int(v)
    return f'({v}*#Scale#)'


def _tokens(d):
    for m in re.finditer(r'[MmLlHhVvCcSsQqTtAaZz]|-?\d*\.?\d+(?:e-?\d+)?', d):
        yield m.group(0)


def parse_path(d):
    """Return list of subpaths; each is (start(x,y), [segments], closed). Segments use absolute coords:
    ('L',x,y) ('C',c1x,c1y,c2x,c2y,x,y) ('Q',cx,cy,x,y) ('A',rx,ry,rot,large,sweep,x,y)"""
    toks = list(_tokens(d)); i = 0
    subs = []; cur = None; x = y = 0; sx = sy = 0; cmd = None; lastc = None
    def num():
        nonlocal i
        v = float(toks[i]); i += 1; return v
    while i < len(toks):
        t = toks[i]
        if re.match(r'[A-Za-z]', t):
            cmd = t; i += 1
            if cmd in 'Zz':
                if cur: cur[2] = True
                x, y = sx, sy; lastc = None
                continue
        rel = cmd.islower(); C = cmd.upper()
        if C == 'M':
            nx, ny = num(), num()
            if rel: nx += x; ny += y
            x, y = sx, sy = nx, ny
            cur = [(x, y), [], False]; subs.append(cur)
            cmd = 'l' if rel else 'L'; lastc = None
        elif C == 'L':
            nx, ny = num(), num()
            if rel: nx += x; ny += y
            x, y = nx, ny; cur[1].append(('L', x, y)); lastc = None
        elif C == 'H':
            nx = num(); x = nx + x if rel else nx; cur[1].append(('L', x, y)); lastc = None
        elif C == 'V':
            ny = num(); y = ny + y if rel else ny; cur[1].append(('L', x, y)); lastc = None
        elif C == 'C':
            a = [num() for _ in range(6)]
            if rel: a = [a[0]+x, a[1]+y, a[2]+x, a[3]+y, a[4]+x, a[5]+y]
            cur[1].append(('C', *a)); lastc = (a[2], a[3]); x, y = a[4], a[5]
        elif C == 'S':
            a = [num() for _ in range(4)]
            if rel: a = [a[0]+x, a[1]+y, a[2]+x, a[3]+y]
            c1 = (2*x - lastc[0], 2*y - lastc[1]) if lastc else (x, y)
            cur[1].append(('C', c1[0], c1[1], a[0], a[1], a[2], a[3])); lastc = (a[0], a[1]); x, y = a[2], a[3]
        elif C == 'Q':
            a = [num() for _ in range(4)]
            if rel: a = [a[0]+x, a[1]+y, a[2]+x, a[3]+y]
            cur[1].append(('Q', *a)); lastc = None; x, y = a[2], a[3]
        elif C == 'A':
            rx, ry, rot, large, sweep, nx, ny = [num() for _ in range(7)]
            if rel: nx += x; ny += y
            cur[1].append(('A', rx, ry, rot, int(large), int(sweep), nx, ny)); x, y = nx, ny; lastc = None
        else:
            raise ValueError('unsupported path command ' + cmd)
    return subs


def icon_shapes(svg, ox, oy, size, stroke, sw=1.6, name='I', fill_color='0,0,0,0'):
    """svg: inner SVG of a 24x24 icon. Returns (shapes[], extra_options{})"""
    k = size / 24.0
    X = lambda v: f(ox + v * k)
    Y = lambda v: f(oy + v * k)
    R = lambda v: f(v * k)
    style = f'Fill Color {fill_color} | StrokeWidth {f(sw * k * 24 / 24)} | Stroke Color {stroke} | StrokeLineJoin Round | StrokeStartCap Round | StrokeEndCap Round'
    shapes = []; extra = {}; n = 0
    for tag, attrs in EL.findall(svg):
        a = dict(ATTR.findall(attrs))
        fillc = fill_color
        if a.get('fill') == 'currentColor':
            fillc = stroke
        st = style.replace(f'Fill Color {fill_color}', f'Fill Color {fillc}')
        if a.get('stroke') == 'none':
            st += ' | StrokeWidth 0'
        if tag == 'circle':
            shapes.append(f'Ellipse {X(float(a["cx"]))},{Y(float(a["cy"]))},{R(float(a["r"]))} | {st}')
        elif tag == 'ellipse':
            shapes.append(f'Ellipse {X(float(a["cx"]))},{Y(float(a["cy"]))},{R(float(a["rx"]))},{R(float(a["ry"]))} | {st}')
        elif tag == 'rect':
            rx = float(a.get('rx', 0))
            shapes.append(f'Rectangle {X(float(a.get("x",0)))},{Y(float(a.get("y",0)))},{R(float(a["width"]))},{R(float(a["height"]))},{R(rx)} | {st}')
        elif tag == 'line':
            shapes.append(f'Line {X(float(a["x1"]))},{Y(float(a["y1"]))},{X(float(a["x2"]))},{Y(float(a["y2"]))} | {st}')
        elif tag in ('polyline', 'polygon'):
            pts = [float(v) for v in NUM.findall(a['points'])]
            d = 'M' + ' L'.join(f'{pts[i]},{pts[i+1]}' for i in range(0, len(pts), 2)) + (' Z' if tag == 'polygon' else '')
            a = {'d': d}; tag = 'path'
        if tag == 'path':
            for start, segs, closed in parse_path(a['d']):
                n += 1; pn = f'{name}P{n}'
                parts = [f'{X(start[0])},{Y(start[1])}']
                for s in segs:
                    if s[0] == 'L':
                        parts.append(f'LineTo {X(s[1])},{Y(s[2])}')
                    elif s[0] == 'C':
                        parts.append(f'CurveTo {X(s[5])},{Y(s[6])},{X(s[1])},{Y(s[2])},{X(s[3])},{Y(s[4])}')
                    elif s[0] == 'Q':
                        parts.append(f'CurveTo {X(s[3])},{Y(s[4])},{X(s[1])},{Y(s[2])}')
                    elif s[0] == 'A':
                        rx, ry, rot, large, sweep, ex, ey = s[1:]
                        # SVG sweep 1 = clockwise on screen; Rainmeter SweepDirection 0 = clockwise
                        parts.append(f'ArcTo {X(ex)},{Y(ey)},{R(rx)},{R(ry)},{rot:g},{0 if sweep else 1},{large}')
                if closed:
                    parts.append('ClosePath 1')
                extra[pn] = ' | '.join(parts)
                shapes.append(f'Path {pn} | {st}')
    return shapes, extra
