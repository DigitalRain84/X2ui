"""Run every script measure of every built skin under a mock Rainmeter: Initialize, Update, then every
!CommandMeasure / [&Measure:Func()] call the skin itself makes. Reports Lua runtime errors.
Works on a scratch copy of out/X2ui so file writes don't touch the build."""
import os, re, sys, shutil, ctypes, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'deepcheck.py')).read().split('def cfg_name')[0]
src = src.replace("OUT = 'out/X2ui'", "OUT = %r" % os.environ.get('SMOKE_OUT', 'out/X2ui'))
exec(src)
import atexit, tempfile
SCR = tempfile.mkdtemp(prefix='x2ui-smoke-')       # a folder of its own, so two users or two runs never meet
atexit.register(shutil.rmtree, SCR, ignore_errors=True)
shutil.copytree(OUT, SCR + '/X2ui')
os.makedirs(SCR + '/settings', exist_ok=True)


L = ctypes.CDLL('liblua5.4.so.0')
L.luaL_newstate.restype = ctypes.c_void_p
L.luaL_openlibs.argtypes = [ctypes.c_void_p]
L.luaL_loadstring.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
L.lua_pcallk.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
L.lua_tolstring.restype = ctypes.c_char_p
L.lua_tolstring.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
L.lua_close.argtypes = [ctypes.c_void_p]

def lq(s):
    s = str(s); n = 0
    while (']' + '=' * n + ']') in s or s.endswith(']' + '=' * n): n += 1
    return '[' + '=' * n + '[' + s + ']' + '=' * n + ']'

def ltab(d):
    return '{' + ','.join('[ %s ]=%s' % (lq(k), lq(v)) for k, v in d.items()) + '}'

PRELUDE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'luasmoke_prelude.lua')).read()

OVR = {'skins\\resize': [{'resizetarget': 'X2ui\\Skins\\' + t} for t in ('Drives', 'Weather', 'CPU', 'Clock', 'Quick Launch', 'Critical Monitoring')]}
def run(sk, mname, calls, ovr=None):
    secs = {s['name']: dict(s['opts']) for s in sk.secs.values()}
    vv = dict(sk.vars); vv.update(ovr or {})
    lua = ['VARS=' + ltab(vv),
           'SECS={' + ','.join('[ %s ]=%s' % (lq(n.lower()), ltab(o)) for n, o in secs.items()) + '}',
           'SECNAME=' + ltab({n.lower(): n for n in secs}),
           'ME=%s CFG=%s ROOT=%s SKINDIR=%s' % (lq(mname.lower()), lq(sk.cfg), lq(SCR + '/X2ui/'), lq(os.path.dirname(SCR + '/X2ui/' + sk.rel) + '/')),
           'SETTINGS=' + lq(SCR + '/settings/'),
           PRELUDE,
           'CALLS={' + ','.join(lq(c) for c in calls) + '}',
           'RUNALL()']
    code = '\n'.join(lua).encode('utf-8')
    st = ctypes.c_void_p(L.luaL_newstate()); L.luaL_openlibs(st)
    r = L.luaL_loadstring(st, code) or L.lua_pcallk(st, 0, 0, 0, None, None)
    out = None
    if r: out = L.lua_tolstring(st, -1, None).decode('utf-8', 'replace')
    L.lua_close(st)
    return out

total = 0; errs = 0
only = [a for a in sys.argv[1:] if not a.startswith('-')]
for key, sk in sorted(skins.items()):
    if only and not any(o.lower() in key for o in only): continue
    # collect CommandMeasure calls per measure
    calls = collections.defaultdict(list)
    for s in sk.secs.values():
        for ok, v in s['opts'].items():
            if '[!' in v:
                bl, _ = bangs_in(v)
                for bn, args in bl:
                    if bn.lower() != 'commandmeasure': continue
                    a = split_args(args)
                    if len(a) >= 2 and len(a) < 3:
                        calls[a[0].lower()].append(a[1])
            for sm, rest in re.findall(r'\[&(\w+):([^\]]+)\]', v):
                calls[sm.lower()].append(rest)
    for s in sk.secs.values():
        if s['opts'].get('measure', '').strip().lower() != 'script': continue
        cs = list(dict.fromkeys(calls.get(s['name'].lower(), [])))
        total += 1
        for ovr in OVR.get(key, [None]):
            runs = [cs] + ([[c] for c in cs] if '-i' in sys.argv else [])
            for r in runs:
                e = run(sk, s['name'], r, ovr)
                if e:
                    errs += 1
                    print('##', sk.cfg, s['name'], ovr or '', '(isolated)' if r is not cs else ''); print(e[:2500])
print('script measures run', total, 'with errors', errs)
