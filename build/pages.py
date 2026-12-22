"""Settings pages inside their panels.

The per-panel settings that used to be separate skins (Alert Settings, Weather Settings, Voltage Ranges) are folded
into the panel they belong to, as a page that covers the whole panel while it is open.

How a page works in the built skin:
  * its sections are the old skin's sections with a prefix (no clashes with the panel's own names);
  * every page meter has  Hidden=((#Page<X>#=0)||(<its own rule>))  so one variable opens and closes the page;
  * an opaque backing meter (same frame as the panel) sits under the page and swallows clicks and scrolling;
  * Page<X> is also written to the skin's own file, so a refresh (after saving a value) keeps the page open.
The overlay sections are moved to the end of the file, so they are drawn on top of the panel.
"""
import os, re
from rm import OUT, S

STD_KEYS = {'@Include', '@Include2', '@Include3', '@Include4', 'SkinW', 'SkinH'}
SKIP = {'Rainmeter', 'Metadata', 'Variables', 'MeasureFrostedGlass', 'MeterFrame', 'MeterFrameSize'}


def load(rel):
    raw = open(os.path.join(OUT, rel), 'rb').read()
    t = raw[2:].decode('utf-16-le') if raw[:2] == b'\xff\xfe' else raw.decode('utf-8-sig')
    return t.replace('\r\n', '\n').split('\n')


def save(rel, lines):
    p = os.path.join(OUT, rel)
    data = '\r\n'.join(lines).rstrip('\r\n') + '\r\n'
    open(p, 'wb').write(b'\xff\xfe' + data.encode('utf-16-le'))


def parse(lines):
    """-> (head comment lines, [(name, [option lines])])"""
    head, secs, cur = [], [], None
    for l in lines:
        m = re.match(r'^\[(.+)\]\s*$', l)
        if m:
            cur = (m.group(1), []); secs.append(cur); continue
        if cur is None:
            head.append(l)
        elif l.strip() and not l.startswith(';'):
            cur[1].append(l)
    return head, secs


def emit(head, secs):
    out = list(head)
    for name, opts in secs:
        out.append(f'[{name}]'); out += opts; out.append('')
    return out


def kv(opts):
    d = {}
    for o in opts:
        if '=' in o:
            k, v = o.split('=', 1); d.setdefault(k.strip(), v)
    return d


def set_opt(opts, key, val):
    for i, o in enumerate(opts):
        if o.split('=', 1)[0].strip() == key:
            opts[i] = f'{key}={val}'; return
    opts.append(f'{key}={val}')


def page_actions(page):
    f = '"#CURRENTPATH##CURRENTFILE#"'
    open_ = (f'[!HideMeterGroup Menu][!SetVariable {page} 1][!WriteKeyValue Variables {page} 1 {f}]'
             f'[!UpdateMeasureGroup {page}][!UpdateMeter *][!Redraw]')
    close = f'[!SetVariable {page} 0][!WriteKeyValue Variables {page} 0 {f}][!UpdateMeter *][!Redraw]'
    return open_, close


def embed(host_rel, sub_rel, page, prefix, wexpr, hexpr, host_config, replace=()):
    """Fold sub_rel into host_rel as page `page` (e.g. 'PageAlerts'); section and group names get `prefix`."""
    hhead, hsecs = parse(load(host_rel))
    _, ssecs = parse(load(sub_rel))
    open_, close = page_actions(page)
    hvars = next(o for n, o in hsecs if n == 'Variables')
    hv = kv(hvars)
    svars = next(o for n, o in ssecs if n == 'Variables')

    # ---- variables: add what the host lacks; includes by file name
    inc_files = {os.path.basename(v.replace('\\', '/')).lower() for k, v in hv.items() if k.startswith('@Include')}
    n_inc = max([int(k[8:] or 1) for k in hv if k.startswith('@Include')] + [1])
    clashes = []
    for o in svars:
        if '=' not in o:
            continue
        k, v = o.split('=', 1); k = k.strip()
        if k in STD_KEYS:
            continue
        if k.startswith('@Include'):
            if os.path.basename(v.replace('\\', '/')).lower() not in inc_files:
                n_inc += 1; hvars.append(f'@Include{n_inc}={v}'); inc_files.add(os.path.basename(v.replace('\\', '/')).lower())
            continue
        if k in hv:
            if hv[k] != v:
                clashes.append(k)
            continue
        hvars.append(f'{k}={v}'); hv[k] = v
    hvars.append(f'{page}=0')

    # ---- names
    body = [(n, o) for n, o in ssecs if n not in SKIP]
    names = {n for n, _ in body}
    groups = set()
    for _, o in body:
        for x in o:
            if x.startswith('Group='):
                groups |= {g.strip() for g in x[6:].split('|')}
    ren = {n: prefix + n for n in names | groups}
    tok = re.compile(r'(?<![\w#])([A-Za-z_][A-Za-z0-9_]*)(?![\w])')
    # variables whose value differs in the host get the prefix too (#Var#, [#Var], SetVariable Var)
    vclash = {k: prefix + k for k in clashes}
    for k in clashes:
        svv = kv(svars)[k]
        hvars.append(f'{prefix}{k}={svv}')

    def fix(v):
        v = tok.sub(lambda m: ren.get(m.group(1), m.group(1)), v)
        for k, nk in vclash.items():
            v = v.replace(f'#{k}#', f'#{nk}#').replace(f'[#{k}]', f'[#{nk}]').replace(f'!SetVariable {k} ', f'!SetVariable {nk} ')
        for a, b in replace:
            v = v.replace(a, b)
        v = v.replace(f'[!Refresh "{host_config}"][!DeactivateConfig]', f'[!WriteKeyValue Variables {page} 0 "#CURRENTPATH##CURRENTFILE#"][!Refresh]')
        v = v.replace(f'[!Refresh "{host_config}"]', '')
        v = v.replace('[!DeactivateConfig]', close)
        return v

    out = []
    for n, opts in body:
        new = []
        for o in opts:
            if '=' in o:
                k, v = o.split('=', 1)
                new.append(f'{k}={fix(v)}')
            else:
                new.append(o)
        d = kv(new)
        if 'Meter' in d:
            g = d.get('Group')
            set_opt(new, 'Group', f'{g} | {page}' if g else page)
            h = d.get('Hidden', '0').strip()
            set_opt(new, 'Hidden', f'((#{page}#=0)||({fix(h)}))' if h not in ('', '0') else f'(#{page}#=0)')
            set_opt(new, 'DynamicVariables', '1')
        elif 'Measure' in d:
            g = d.get('Group')
            set_opt(new, 'Group', f'{g} | {page}' if g else page)
        out.append((prefix + n, new))

    F = lambda e: f'(({e})*#Scale#)'
    back = ('Meter=Shape', 'X=0', 'Y=0',
            f'Shape=Rectangle {S(1)},{S(1)},{F(f"{wexpr}-2")},{F(f"{hexpr}-2")},{S(8)} | Fill Color #BGColor#,255 | StrokeWidth 0',
            f'Shape2=Rectangle {S(1)},{S(1)},{F(f"{wexpr}-2")},{F(f"{hexpr}-2")},{S(8)} | Fill Color #PanelColor#,120 | StrokeWidth {S(2)} | Stroke Color #FrameColor#',
            'DynamicVariables=1', f'Group={page}', f'Hidden=(#{page}#=0)',
            'LeftMouseUpAction=[]', 'MouseScrollUpAction=[]', 'MouseScrollDownAction=[]', 'LeftMouseDoubleClickAction=[]')
    hsecs.append((f'{prefix}PageBack', list(back)))
    hsecs += out
    lines = emit(hhead, hsecs)
    # page overlays last (drawn on top); keep relative order
    from rm import Ini
    ini = Ini(); ini.lines = lines; ini.overlays_last()
    save(host_rel, ini.lines)
    os.remove(os.path.join(OUT, sub_rel))
    try:
        os.rmdir(os.path.dirname(os.path.join(OUT, sub_rel)))
    except OSError:
        pass
    return open_, close, clashes


def retire(rel, now_in, how='gear menu'):
    """a stub where an old standalone settings skin used to be: it closes itself straight away"""
    from rm import Ini
    ini = Ini(f'X2UI 4: these settings are now a page inside {now_in} ({how}). This stub only closes itself;\n'
              'you can delete this folder.')
    ini.sec('Rainmeter', 'Update=-1', 'OnRefreshAction=[!DeactivateConfig]')
    ini.sec('MeterNothing', 'Meter=String', 'Text=')
    ini.write(rel)


def build():
    from common import ROOT
    # Critical Monitoring  <-  Alert Settings
    o, c, cl = embed('Skins/Critical Monitoring/Critical Monitoring.ini', 'Skins/Critical Monitoring/Alert Settings/Alert Settings.ini',
                     'PageAlerts', 'AS', '#CritW#', '#CritH#', f'{ROOT}\\Critical Monitoring')
    hook('Skins/Critical Monitoring/Critical Monitoring.ini', 'BtnAlerts', o, cl)
    # Weather  <-  Weather Settings
    o, c, cl = embed('Skins/Weather/Weather.ini', 'Skins/Weather/Settings/Weather Settings.ini', 'PageWx', 'WS', '#WxW#', '#WxH#', f'{ROOT}\\Weather')
    hook('Skins/Weather/Weather.ini', 'Gear', o, cl)
    # Voltage Monitoring  <-  Voltage Ranges
    o, c, cl = embed('Skins/Voltage Monitoring/Voltage Monitoring.ini', 'Skins/Voltage Monitoring/Ranges/Ranges.ini', 'PageRanges', 'VR',
                     '#VoltW#', '#VoltH#', f'{ROOT}\\Voltage Monitoring')
    hook('Skins/Voltage Monitoring/Voltage Monitoring.ini', 'BtnEdit', o, cl, lua_prefix=('VRMeasureRanges', 'VR'))
    # Clock  <-  Alarm Clock: the alarm editor is a page of Clock; its bell and the next-alarm chip open it
    o, c, cl = embed('Skins/Clock/Clock.ini', 'Skins/Alarm Clock/Alarm Clock.ini', 'PageAlarm', 'AC', '#ClockW#', '#ClockH#', f'{ROOT}\\Clock')
    hook('Skins/Clock/Clock.ini', 'Bell', o, cl)
    hook('Skins/Clock/Clock.ini', 'MeterAlarmChip', o, cl)
    # old standalone skins on machines that had them: close themselves
    retire('Skins/Critical Monitoring/Alert Settings/Alert Settings.ini', 'Critical Monitoring')
    retire('Skins/Weather/Settings/Weather Settings.ini', 'Weather')
    retire('Skins/Voltage Monitoring/Ranges/Ranges.ini', 'Voltage Monitoring')
    retire('Skins/Alarm Clock/Alarm Clock.ini', 'Clock', 'its bell, or the next-alarm chip')


def hook(host_rel, meter, open_action, clashes, lua_prefix=None):
    head, secs = parse(load(host_rel))
    for n, o in secs:
        if n == meter:
            set_opt(o, 'LeftMouseUpAction', open_action)
        if lua_prefix and n == lua_prefix[0]:
            set_opt(o, 'Prefix', lua_prefix[1])
    save(host_rel, emit(head, secs))
    if clashes:
        print('  page variables renamed in', host_rel, clashes)
