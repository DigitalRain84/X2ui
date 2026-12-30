"""Whole-suite static check of the built skins (out/X2ui).
Reports: duplicate sections/keys, missing includes/files, bangs aimed at missing sections/configs,
!CommandMeasure calls to missing Lua functions, MeasureName/MeterStyle/Container to missing sections,
unbalanced brackets/parens/quotes, unknown bangs, Lua GetMeasure/GetMeter names missing from the skins that load the script,
Lua bangs and Calc formulas naming things that don't exist, and substitutes that would freeze Rainmeter.
The last line is the number of findings; anything but 0 also gives exit code 1, and fails check.py and CI.
Usage: python deepcheck.py   (from the folder that holds out/X2ui)"""
import os, re, sys, collections
OUT = 'out/X2ui'
ROOT = 'X2ui'

def rd(p):
    b = open(p, 'rb').read()
    if b[:2] == b'\xff\xfe': return b[2:].decode('utf-16-le')
    return b.decode('utf-8-sig', 'replace')

BANGS = set('''SetOption SetOptionGroup SetVariable SetVariableGroup WriteKeyValue CommandMeasure ShowMeter HideMeter ToggleMeter
MoveMeter UpdateMeter UpdateMeasure EnableMeasure DisableMeasure ToggleMeasure PauseMeasure UnpauseMeasure TogglePauseMeasure
ShowMeterGroup HideMeterGroup ToggleMeterGroup UpdateMeterGroup UpdateMeasureGroup EnableMeasureGroup DisableMeasureGroup
ToggleMeasureGroup PauseMeasureGroup UnpauseMeasureGroup TogglePauseMeasureGroup ActivateConfig DeactivateConfig ToggleConfig
DeactivateConfigGroup Refresh RefreshApp RefreshGroup Redraw Update UpdateGroup RedrawGroup Show Hide Toggle ShowFade HideFade ToggleFade
ShowGroup HideGroup ToggleGroup Move SetTransparency ZPos SetWindowPosition SetAnchor Draggable KeepOnScreen ClickThrough SnapEdges
AutoSelectScreen FadeDuration Log Delay About Manage SkinMenu TrayMenu ResetStats LoadLayout SetClip SetWallpaper Quit Execute
SetOptionGroup ShowBlur HideBlur ToggleBlur AddBlur RemoveBlur SkinCustomMenu EditSkin DisableMouseAction EnableMouseAction
ToggleMouseAction ClearMouseAction SetVariableGroup PlayStop Play PlayLoop ShowMeterGroup'''.split())
SECBANGS = {'showmeter':0,'hidemeter':0,'togglemeter':0,'updatemeter':0,'updatemeasure':0,'enablemeasure':0,'disablemeasure':0,
 'togglemeasure':0,'pausemeasure':0,'unpausemeasure':0,'togglepausemeasure':0,'setoption':0,'commandmeasure':0,'movemeter':2,
 'disablemouseaction':0,'enablemouseaction':0,'togglemouseaction':0,'clearmouseaction':0}
# index of the optional trailing config arg, per bang (by argument count)
CFGARG = {'showmeter':1,'hidemeter':1,'togglemeter':1,'updatemeter':1,'updatemeasure':1,'enablemeasure':1,'disablemeasure':1,
 'togglemeasure':1,'pausemeasure':1,'unpausemeasure':1,'togglepausemeasure':1,'setoption':3,'commandmeasure':2,'movemeter':3,
 'setvariable':2,'disablemouseaction':2,'enablemouseaction':2,'togglemouseaction':2,'clearmouseaction':2}

def split_args(s):
    out, i, n = [], 0, len(s)
    while i < n:
        while i < n and s[i] in ' \t': i += 1
        if i >= n: break
        if s.startswith('"""', i):
            j = s.find('"""', i + 3); j = n if j < 0 else j
            out.append(s[i+3:j]); i = j + 3
        elif s[i] == '"':
            j = s.find('"', i + 1); j = n if j < 0 else j
            out.append(s[i+1:j]); i = j + 1
        else:
            j = i
            while j < n and s[j] not in ' \t': j += 1
            out.append(s[i:j]); i = j
    return out

def bangs_in(v):
    """yield (name, argstring) for every [!Bang ...] in an action value; also flags imbalance"""
    res, errs = [], []
    i, n = 0, len(v)
    while i < n:
        if v[i] == '[' and i + 1 < n and v[i+1] == '!':
            depth, j, q = 0, i, None
            while j < n:
                c = v[j]
                if v.startswith('"""', j):
                    k = v.find('"""', j + 3)
                    if k < 0: errs.append('unclosed """'); j = n; break
                    j = k + 3; continue
                if c == '"':
                    k = v.find('"', j + 1)
                    if k < 0: errs.append('unclosed quote'); j = n; break
                    j = k + 1; continue
                if c == '[': depth += 1
                elif c == ']':
                    depth -= 1
                    if depth == 0: break
                j += 1
            if j >= n: errs.append('unclosed bang ' + v[i:i+40]); break
            body = v[i+2:j]
            m = re.match(r'(\w+)\s*(.*)$', body, re.S)
            if m: res.append((m.group(1), m.group(2)))
            i = j + 1
        else:
            i += 1
    return res, errs

class Skin:
    def __init__(self, rel):
        self.rel = rel; self.cfg = os.path.dirname(rel).replace('/', '\\')
        self.secs = collections.OrderedDict(); self.dupsec = []; self.dupkey = []; self.missinc = []
        self.vars = {}
        self.load(os.path.join(OUT, rel), set())
    def resolve(self, p):
        here = os.path.dirname(os.path.join(OUT, self.rel))
        p = p.replace('#@#', OUT + '/@Resources/').replace('#CURRENTPATH#', here + '/').replace('#SKINSPATH#', OUT + '/Skins/'.replace('Skins/','')) \
             .replace('#ROOTCONFIGPATH#', OUT + '/')
        p = p.replace('\\', '/')
        for _ in range(3):
            p = re.sub(r'#(\w+)#', lambda m: self.vars.get(m.group(1).lower(), m.group(0)), p)
        if not os.path.isabs(p) and not p.startswith(OUT): p = os.path.join(here, p)
        return os.path.normpath(p)
    def load(self, path, seen):
        if path in seen: return
        seen.add(path)
        try: t = rd(path)
        except Exception: self.missinc.append(path); return
        cur = None; keys = set()
        for l in t.replace('\r\n', '\n').split('\n'):
            s = l.strip()
            if not s or s.startswith(';'): continue
            m = re.match(r'^\[(.+)\]$', s)
            if m:
                nm = m.group(1); k = nm.lower()
                if k in self.secs and k not in ('variables', 'rainmeter', 'metadata'):
                    self.dupsec.append((nm, os.path.relpath(path, OUT)))
                cur = self.secs.setdefault(k, {'name': nm, 'opts': collections.OrderedDict(), 'file': path})
                keys = set(); continue
            if cur is None or '=' not in s: continue
            k, v = s.split('=', 1); k = k.strip(); kl = k.lower()
            # Rainmeter keeps the first; a repeat of the same value changes nothing, a different one is lost
            if kl in keys and not kl.startswith('@include') and cur['opts'].get(kl, '').strip() != v.strip():
                self.dupkey.append((cur['name'], k, os.path.relpath(path, OUT)))
            keys.add(kl)
            cur['opts'].setdefault(kl, v)   # first one wins
            if cur['name'].lower() == 'variables':
                self.vars.setdefault(kl, v)
            if kl.startswith('@include'):
                self.load(self.resolve(v.strip()), seen)

issues = collections.defaultdict(list)
CNT=[0]
skins = {}
for r, _, fs in os.walk(OUT + '/Skins'):
    for f in fs:
        if f.endswith('.ini'):
            rel = os.path.relpath(os.path.join(r, f), OUT); sk = Skin(rel)
            if 'rainmeter' in sk.secs: skins[sk.cfg.lower()] = sk

def cfg_name(arg, sk):
    a = arg.replace('#ROOTCONFIG#', ROOT).replace('#CURRENTCONFIG#', ROOT + '\\' + sk.cfg)
    a = re.sub(r'#(\w+)#', lambda m: sk.vars.get(m.group(1).lower(), m.group(0)), a)
    if a.lower().startswith(ROOT.lower() + '\\'): return a[len(ROOT)+1:]
    return None

def lua_funcs(path):
    try: t = rd(path)
    except Exception: return None
    return set(re.findall(r'^\s*function\s+([\w.:]+)\s*\(', t, re.M)) | set(re.findall(r'^\s*([A-Za-z_]\w*)\s*=\s*function', t, re.M))

ACTIONKEYS = re.compile(r'(action|onupdate|onchange|onrefresh|onclose|onfocus|onunfocus|ondismiss|onenter|command\d*|finishaction|ifabove|ifbelow|ifequal|ifmatch|iftrue|iffalse|ifcondition|ifnotmatch|ifcondition\d*|iftrueaction\d*|iffalseaction\d*|ifmatchaction\d*|ifnotmatchaction\d*|ifaboveaction|ifbelowaction|ifequalaction|over|leave|onwake|onchangeaction|onupdateaction|ondownloaderror|onconnecterror|onregexperror|onrefreshaction|oncloseaction|onfocusaction|onunfocusaction|onwakeaction|onfinishaction|finishaction|onerror|actionlist\d*|ifconditionmode|ifmatchmode)', re.I)

for key, sk in skins.items():
    me = sk.rel
    for d in sk.dupsec: issues[me].append('duplicate section [%s] in %s' % d)
    for d in sk.dupkey: issues[me].append('duplicate key %s.%s in %s' % (d[0], d[1], d[2]))
    for d in sk.missinc: issues[me].append('missing include ' + d)
    names = set(sk.secs)
    groups = collections.defaultdict(set)
    for s in sk.secs.values():
        for g in s['opts'].get('group', '').split('|'):
            if g.strip(): groups[g.strip().lower()].add(s['name'])
    for k, s in sk.secs.items():
        o = s['opts']
        # file references
        for fk in ('scriptfile', 'imagename', 'font', 'filename', 'playfile'):
            v = o.get(fk)
            if v and '#' not in re.sub(r'#(@|CURRENTPATH|SKINSPATH|ROOTCONFIGPATH)#', '', v) and '[' not in v and '%' not in v:
                p = sk.resolve(v.strip().strip('"'))
                if fk == 'imagename' and not os.path.splitext(p)[1]: p += '.png'
                if p.startswith(os.path.normpath(OUT)) and not os.path.exists(p):
                    issues[me].append('[%s] %s file missing: %s' % (s['name'], fk, v))
        for mk in [x for x in o if re.fullmatch(r'measurename\d*', x)]:
            v = o[mk].strip()
            if v and '#' not in v and '[' not in v and v.lower() not in names:
                issues[me].append('[%s] %s=%s missing' % (s['name'], mk, v))
        for st in o.get('meterstyle', '').split('|'):
            st = st.strip()
            if st and '#' not in st and '[' not in st and st.lower() not in names:
                issues[me].append('[%s] MeterStyle %s missing' % (s['name'], st))
        c = o.get('container', '').strip()
        if c and '#' not in c and c.lower() not in names: issues[me].append('[%s] Container %s missing' % (s['name'], c))
        # paren balance in formulas
        for fk in ('formula',):
            v = o.get(fk)
            if v and v.count('(') != v.count(')'): issues[me].append('[%s] Formula parens %d/%d' % (s['name'], v.count('('), v.count(')')))
        for ok, v in o.items():
            if '[!' not in v: continue
            bl, errs = bangs_in(v)
            for e in errs: issues[me].append('[%s] %s: %s' % (s['name'], ok, e))
            for bn, args in bl:
                CNT[0]+=1
                b = bn.lower()
                if bn not in BANGS and b not in {x.lower() for x in BANGS}:
                    issues[me].append('[%s] %s unknown bang !%s' % (s['name'], ok, bn)); continue
                a = split_args(args)
                # target skin
                tgt = sk; cfgi = CFGARG.get(b)
                if cfgi is not None and len(a) > cfgi:
                    cn = cfg_name(a[cfgi], sk)
                    if cn is None: tgt = None
                    else:
                        tgt = skins.get(cn.lower())
                        if tgt is None: issues[me].append('[%s] !%s config %s missing' % (s['name'], bn, a[cfgi])); continue
                if b in ('activateconfig', 'toggleconfig', 'deactivateconfig', 'refresh', 'show', 'hide', 'move', 'zpos', 'showfade', 'hidefade', 'togglefade', 'redraw', 'update', 'setwindowposition', 'draggable', 'clickthrough', 'keeponscreen', 'settransparency', 'toggle'):
                    pos = {'move': 2, 'zpos': 1, 'setwindowposition': 4, 'draggable': 1, 'clickthrough': 1, 'keeponscreen': 1, 'settransparency': 1}.get(b, 0)
                    if len(a) > pos and a[pos] not in ('*',):
                        cn = cfg_name(a[pos], sk)
                        if cn is not None and '#' not in cn and '[' not in cn and cn.lower() not in skins:
                            issues[me].append('[%s] !%s config %s missing' % (s['name'], bn, a[pos]))
                        if b in ('activateconfig', 'toggleconfig') and cn and len(a) > pos + 1 and cn.lower() in skins:
                            if os.path.basename(skins[cn.lower()].rel).lower() != a[pos+1].lower():
                                issues[me].append('[%s] !%s %s file %s' % (s['name'], bn, a[pos], a[pos+1]))
                if tgt is None or b not in SECBANGS: continue
                si = SECBANGS[b]
                if len(a) <= si: issues[me].append('[%s] !%s too few args' % (s['name'], bn)); continue
                t = a[si]
                if t in ('*',) or '#' in t or '[' in t or '\\' in t or '%' in t: continue   # (%d: a template that Lua fills in)
                if t.lower() not in tgt.secs:
                    issues[me].append('[%s] %s: !%s target [%s] not in %s' % (s['name'], ok, bn, t, tgt.cfg))
                    continue
                if b == 'commandmeasure':
                    ts = tgt.secs[t.lower()]['opts']
                    if ts.get('measure', '').strip().lower() == 'script' and len(a) > 1:
                        fm = re.match(r'\s*([\w.:]+)\s*\(', a[1])
                        sf = ts.get('scriptfile', '')
                        fn = lua_funcs(tgt.resolve(sf.strip()))
                        if fm and fn is not None and fm.group(1) not in fn:
                            issues[me].append('[%s] !CommandMeasure %s %s(): no such function in %s' % (s['name'], t, fm.group(1), sf))
        # inline lua section variables
        for ok, v in o.items():
            for sm, fn in re.findall(r'\[&(\w+):([\w.]+)\(', v):
                if sm.lower() not in names: issues[me].append('[%s] [&%s:] script measure missing' % (s['name'], sm)); continue
                sf = sk.secs[sm.lower()]['opts'].get('scriptfile', '')
                f = lua_funcs(sk.resolve(sf.strip()))
                if f is not None and fn not in f: issues[me].append('[%s] [&%s:%s()] no such function' % (s['name'], sm, fn))

# Lua scripts: GetMeasure/GetMeter names vs. the skins that load them
users = collections.defaultdict(list)
for sk in skins.values():
    for s in sk.secs.values():
        sf = s['opts'].get('scriptfile')
        if sf: users[sk.resolve(sf.strip())].append(sk)
for path, sks in users.items():
    try: t = rd(path)
    except Exception: continue
    for kind, nm in re.findall(r"SKIN:Get(Measure|Meter)\(\s*['\"]([\w ]+)['\"]\s*\)", t):
        miss = [sk.cfg for sk in sks if nm.lower() not in sk.secs]
        if miss and len(miss) == len(sks):
            issues['lua ' + os.path.relpath(path, OUT)].append('Get%s(%s) missing in all users: %s' % (kind, nm, miss))

n = 0
print("bangs checked",CNT[0])
for k in sorted(issues):
    v = issues[k]
    print('==', k, len(v))
    for x in v[:60]: print('   ', x)
    n += len(v)
if not skins: print('no skins found in ' + OUT + ': run build.py first'); n += 1
print('structure', n, 'skins', len(skins))


def found(*what):
    """a finding of the checks below: printed, and counted with the rest"""
    global n
    n += 1
    print(*what)


def lua_args(rest):
    """the arguments left on a SKIN:Bang line, up to its closing bracket"""
    out, depth, q, cur, i = [], 0, None, '', 0
    while i < len(rest):
        c = rest[i]
        if q:
            cur += c
            if c == '\\': cur += rest[i+1:i+2]; i += 1
            elif c == q: q = None
        elif c in '"\'': q = c; cur += c
        elif c in '({[': depth += 1; cur += c
        elif c in ')}]':
            if depth == 0: break
            depth -= 1; cur += c
        elif c == ',' and depth == 0: out.append(cur.strip()); cur = ''
        else: cur += c
        i += 1
    return out + [cur.strip()] if cur.strip() else out


# Lua bangs with literal section targets
SB = {'!showmeter','!hidemeter','!togglemeter','!updatemeter','!updatemeasure','!enablemeasure','!disablemeasure','!setoption','!commandmeasure','!togglemeasure','!pausemeasure','!unpausemeasure'}
nl = 0
for path, sks in users.items():
    try: t = rd(path)
    except Exception: continue
    for m in re.finditer(r"SKIN:Bang\(\s*'(![A-Za-z]+)'\s*,\s*'([\w ]+)'\s*([,)])", t):
        b, tgt = m.group(1).lower(), m.group(2)
        if b not in SB: continue
        rest = t[m.end():].split('\n')[0] if m.group(3) == ',' else ''
        nl += 1
        # a trailing config argument means another skin: the section has to exist in one of the suite's skins
        away = len(lua_args(rest)) >= CFGARG[b[1:]]
        if all(tgt.lower() not in sk.secs for sk in (skins.values() if away else sks)):
            found('LUA', os.path.relpath(path, OUT), m.group(1), tgt, 'missing in', [sk.cfg for sk in sks], '| rest:', rest[:80])
    for m in re.finditer(r"SKIN:Bang\(\s*'\[(![A-Za-z]+) ([\w]+)[ \]]", t):
        b, tgt = m.group(1).lower(), m.group(2)
        if b in SB:
            nl += 1
            if all(tgt.lower() not in sk.secs for sk in sks):
                found('LUA[]', os.path.relpath(path, OUT), m.group(1), tgt, 'missing in', [sk.cfg for sk in sks])
print('lua literal bangs checked', nl, 'getmeasure', sum(len(re.findall(r'SKIN:Get(?:Measure|Meter)\(', rd(p))) for p in users))

# Calc formulas / IfConditions naming measures that don't exist
FN = set('abs acos asin atan atan2 ceil cos exp floor frac log max min rad round sgn sin sqrt tan trunc clamp pi e random counter'.split())
for key, sk in skins.items():
    for k, s in sk.secs.items():
        o = s['opts']
        exprs = []
        if o.get('measure', '').strip().lower() == 'calc': exprs.append(('formula', o.get('formula', '')))
        exprs += [(x, o[x]) for x in o if re.fullmatch(r'ifcondition\d*', x)]
        for ok, e in exprs:
            e2 = re.sub(r'#[^#]*#', '0', e); e2 = re.sub(r'\[[^\]]*\]', '0', e2)
            for idn in re.findall(r'(?<![\w.])([A-Za-z_]\w*)', e2):
                if idn.lower() in FN or re.fullmatch(r'0x[0-9a-f]+', idn.lower()): continue
                if idn.lower() not in sk.secs:
                    found('CALC', sk.cfg, s['name'], ok, idn)

SKIPK = re.compile(r'(text|tooltip\w*|substitute|regexp|inlinepattern\d*|prefix|postfix|\w*action\w*|parameter|command\d*|program|url|stringvalue|defaultvalue|\w*template|notes|description|information|name|author|version|license|filter|finishaction|onupdateaction|.*value)$', re.I)
bal = 0
for key, sk in skins.items():
    for k, s in sk.secs.items():
        for ok, v in s['opts'].items():
            if SKIPK.fullmatch(ok) or k in ('variables', 'metadata') : continue
            if v.count('(') != v.count(')'):
                bal += 1
                found('PAREN', sk.cfg, s['name'], ok, v[:120])
print('paren issues', bal)

# RegExpSubstitute patterns that can match an empty string: Rainmeter's replace loop never ends and Rainmeter freezes
for key, sk in skins.items():
    for s in sk.secs.values():
        o = s['opts']
        if o.get('regexpsubstitute', '').strip() != '1' or 'substitute' not in o: continue
        for pat, rep in re.findall(r'"([^"]*)"\s*:\s*"([^"]*)"', o['substitute']):
            try: rx = re.compile(pat)
            except Exception: found('REGEX', sk.cfg, s['name'], 'does not compile:', pat); continue
            zero = any((m := rx.match(t)) is not None and m.end() == 0 for t in ['RPM', 'x', ' 1'])
            if zero or (rx.search('') is not None and rep == ''):
                found('FREEZE', sk.cfg, s['name'], 'pattern can match nothing:', pat)

print('findings', n)
if __name__ == '__main__': sys.exit(1 if n else 0)
