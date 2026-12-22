"""Every InputText box opens exactly over the meter that was clicked: X/Y/W/H come from that meter ([Box:X] ...), refreshed
by an !UpdateMeasure in the click action just before ExecuteBatch."""
import os, re
from rm import OUT
from pages import load, save, parse, emit, kv, set_opt


def fix(rel):
    head, secs = parse(load(rel))
    inputs = [n for n, o in secs if kv(o).get('Plugin', '').strip() == 'InputText']
    if not inputs:
        return 0
    done = 0
    byname = {n: o for n, o in secs}
    for m in inputs:
        o = byname[m]
        d = kv(o)
        box = d.get('X2Box')
        if not box:
            pat = f'!CommandMeasure {m} "ExecuteBatch'
            cands = [n for n, oo in secs if 'Meter' in kv(oo) and pat in kv(oo).get('LeftMouseUpAction', '')]
            shapes = [n for n in cands if kv(byname[n]).get('Meter') == 'Shape']
            box = (shapes or cands or [None])[0]
        if not box:
            continue
        set_opt(o, 'X', f'[{box}:X]'); set_opt(o, 'Y', f'[{box}:Y]'); set_opt(o, 'W', f'[{box}:W]'); set_opt(o, 'H', f'[{box}:H]')
        set_opt(o, 'DynamicVariables', '1')
        done += 1
    # every click that opens a box refreshes its position first
    for n, o in secs:
        for i, line in enumerate(o):
            for m in inputs:
                a = f'[!CommandMeasure {m} "ExecuteBatch 1"]'
                if a in line and f'[!UpdateMeasure {m}]{a}' not in line:
                    line = line.replace(a, f'[!UpdateMeasure {m}]{a}')
            o[i] = line
    save(rel, emit(head, secs))
    return done


def build():
    total = 0
    for r, _, fs in os.walk(OUT):
        for f in fs:
            if f.endswith('.ini'):
                total += fix(os.path.relpath(os.path.join(r, f), OUT))
    print('  input boxes tied to their meters:', total)
    suite_vars_last()
    inline_spaces()


def suite_vars_last():
    """Skins that load WeatherVariables.inc (directly or through RainViewer's IPLocation.inc) reload Variables.inc as the
    very last include, so the old BgColor in those files can never win over the suite's BGColor."""
    import re
    def keys(p):
        try:
            b = open(os.path.join(OUT, p), 'rb').read()
        except OSError:
            return set()
        t = b[2:].decode('utf-16-le') if b[:2] == b'\xff\xfe' else b.decode('utf-8', 'replace')
        return {m.lower() for m in re.findall(r'^\s*([^;\[\s=@][^=]*?)\s*=', t, re.M)}
    suite = keys('@Resources/Variables.inc')
    for r, _, fs in os.walk(OUT):
        for f in fs:
            if not f.endswith('.ini'):
                continue
            rel = os.path.relpath(os.path.join(r, f), OUT)
            head, secs = parse(load(rel))
            v = next((o for n, o in secs if n == 'Variables'), None)
            line = '@Include19=#@#Variables.inc'
            if not v or line not in v:
                continue
            tail = [line, '@Include20=#@#Themes\\Theme#Theme#.inc', '@Include21=#@#Themes\\Custom#Theme#.inc']
            for t in tail:
                if t in v: v.remove(t)
            # a skin's own Scale (Setup has a size of its own) goes after the reload, so the suite's Scale does not win
            late = [x for x in v if '=' in x and x.split('=', 1)[0].strip().lower() == 'scale']
            for x in late: v.remove(x)
            after = [x.split('=', 1)[0].strip().lower() for x in v[v.index(next(x for x in v if 'WeatherVariables.inc' in x)) + 1:] if '=' in x]
            clash = sorted(set(after) & suite)
            if clash:
                print('  WARNING suite reload would override skin values in', rel, clash)
            v.extend(tail)
            v.extend(late)
            save(rel, emit(head, secs))


def inline_spaces():
    """Rainmeter trims option values, so an InlinePattern that starts with spaces ("  TOK/S") would lose them and match
    from the start of the text. Write those spaces as \\s so the pattern means what it says."""
    import re
    n = 0
    for r, _, fs in os.walk(OUT):
        for f in fs:
            if not f.endswith('.ini'):
                continue
            rel = os.path.relpath(os.path.join(r, f), OUT)
            head, secs = parse(load(rel))
            changed = False
            for _, o in secs:
                for i, x in enumerate(o):
                    k, _, v = x.partition('=')
                    if k.startswith('InlinePattern') and v[:1] == ' ':
                        lead = len(v) - len(v.lstrip(' '))
                        o[i] = f'{k}=' + '\\s' * lead + v[lead:]
                        changed = True; n += 1
            if changed:
                save(rel, emit(head, secs))
    print('  inline patterns with leading spaces fixed:', n)


def version_last():
    """Every skin that loads Variables.inc loads @Resources\\Version.inc last (X2UI 4.0.5). Variables.inc is the user's file:
    the .rmskin installer keeps its values (VariableFiles), Version included, so after a .rmskin update #Version# would still
    name the old release (Settings and System Info showed it; Patch Notes never opened). Version.inc ships with every
    install and is always replaced, so the running version comes from it."""
    n = 0
    for r, _, fs in os.walk(OUT):
        for f in fs:
            if not f.endswith('.ini'):
                continue
            rel = os.path.relpath(os.path.join(r, f), OUT)
            head, secs = parse(load(rel))
            v = next((o for nm, o in secs if nm == 'Variables'), None)
            if not v or '@Include=#@#Variables.inc' not in v:
                continue
            line = '@IncludeVersion=#@#Version.inc'
            if line in v:
                v.remove(line)
            v.append(line)
            save(rel, emit(head, secs)); n += 1
    print('  skins loading Version.inc last:', n)
