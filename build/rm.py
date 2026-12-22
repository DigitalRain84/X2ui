"""Small helpers for writing Rainmeter .ini / .inc files."""
import os

from paths import OUT


class Ini:
    def __init__(self, header=''):
        self.lines = []
        if header:
            for l in header.strip('\n').split('\n'):
                self.lines.append('; ' + l if l else ';')
            self.lines.append('')

    def sec(self, name, *opts, comment=None, **kw):
        if comment:
            for l in comment.split('\n'):
                self.lines.append('; ' + l)
        self.lines.append(f'[{name}]')
        for o in opts:
            if o is None:
                continue
            self.lines.append(o)
        for k, v in kw.items():
            self.lines.append(f'{k}={v}')
        self.lines.append('')
        return self

    def raw(self, text):
        self.lines.extend(text.strip('\n').split('\n')); self.lines.append('')
        return self

    def overlays_last(self):
        """settings pages and gear menus are drawn last so they cover the panel"""
        import re
        blocks, cur = [], []
        for l in self.lines:
            if l.startswith('[') and l.endswith(']') and cur and not all(x.startswith(';') for x in cur):
                blocks.append(cur); cur = []
            cur.append(l)
        if cur: blocks.append(cur)
        top = lambda b: any(re.match(r'^Group=.*\b(Menu|Page\w+)\b', x) for x in b) and any(x.startswith('Meter=') for x in b)
        self.lines = [l for b in blocks if not top(b) for l in b] + [l for b in blocks if top(b) for l in b]

    def text(self):
        self.overlays_last()
        return '\r\n'.join(self.lines) + '\r\n'

    def write(self, rel, enc='utf-16'):
        p = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        data = self.text()
        if enc == 'utf-16':
            open(p, 'wb').write(b'\xff\xfe' + data.encode('utf-16-le'))
        else:
            open(p, 'w', encoding='utf-8', newline='').write(data)
        return p


class E:
    """A design-px expression that can hold Rainmeter variables, e.g. E('#XW#'): arithmetic with numbers builds the formula
    text, so layout code written for fixed numbers (x + w / 2 ...) also works for panels that follow their own W / H."""
    def __init__(self, t): self.t = str(t)
    def __str__(self): return self.t
    def __format__(self, spec): return self.t
    def __repr__(self): return f'E({self.t!r})'
    @staticmethod
    def _n(v):
        if isinstance(v, E): return v.t
        v = round(v, 3)
        return str(int(v)) if v == int(v) else str(v)
    def __add__(self, o): return self if (not isinstance(o, E) and o == 0) else E(f'({self.t}+{E._n(o)})')
    def __radd__(self, o): return self if o == 0 else E(f'({E._n(o)}+{self.t})')
    def __sub__(self, o): return self if (not isinstance(o, E) and o == 0) else E(f'({self.t}-{E._n(o)})')
    def __rsub__(self, o): return E(f'({E._n(o)}-{self.t})')
    def __mul__(self, o): return E(f'({self.t}*{E._n(o)})')
    def __rmul__(self, o): return E(f'({E._n(o)}*{self.t})')
    def __truediv__(self, o): return E(f'({self.t}/{E._n(o)})')
    def __neg__(self): return E(f'(-{self.t})')


def S(v):
    """design px -> scaled formula"""
    if isinstance(v, E):
        return f'({v.t}*#Scale#)'
    v = round(v, 2)
    if v == int(v):
        v = int(v)
    return f'({v}*#Scale#)'


def opts(d):
    return [f'{k}={v}' for k, v in d.items()]


# loaded with dofile() from other scripts: plain UTF-8 (ASCII) so Lua's own loader reads them in any Rainmeter version
LUA_UTF8 = {'X2uiUser.lua', 'X2uiDeploy.lua', 'X2uiPlace.lua', 'X2uiScreen.lua', 'X2uiRanges.lua', 'X2uiSensors.lua'}


def write_text(rel, text, crlf=True):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if crlf:
        text = text.replace('\r\n', '\n').replace('\n', '\r\n')
    if rel.endswith('.lua') and os.path.basename(rel) not in LUA_UTF8:
        # Script measures: UTF-16 LE with BOM. Rainmeter then runs the script in Unicode mode, so strings it exchanges with
        # the skin are UTF-8 (song titles, city names ... read from UTF-8 files show correctly). Works in 4.5 and 5.0.
        open(p, 'wb').write(b'\xff\xfe' + text.encode('utf-16-le'))
    else:
        open(p, 'w', encoding='utf-8', newline='').write(text)
    return p
