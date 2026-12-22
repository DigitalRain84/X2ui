import ctypes, glob, sys
L = ctypes.CDLL('liblua5.4.so.0')
L.luaL_newstate.restype = ctypes.c_void_p
L.luaL_loadstring.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
L.lua_tolstring.restype = ctypes.c_char_p
L.lua_tolstring.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
bad = 0
for f in sorted(glob.glob('out/X2ui/**/*.lua', recursive=True)):
    st = L.luaL_newstate()
    src = open(f, 'rb').read()
    if src[:2] == b'\xff\xfe': src = src[2:].decode('utf-16-le').encode('utf-8')
    if L.luaL_loadstring(st, src) != 0:
        bad += 1; print(f, L.lua_tolstring(st, -1, None).decode())
print('checked', len(glob.glob('out/X2ui/**/*.lua', recursive=True)), 'bad', bad)

# Rainmeter runs Lua 5.1; the compile above is 5.4, which also accepts newer syntax. Strip strings and comments, then
# refuse 5.2+ only syntax: goto / labels, integer division, bitwise operators, <const> / <close>.
import re
def code_only(t):
    out, i, n = [], 0, len(t)
    while i < n:
        if t.startswith('--', i):
            m = re.match(r'--\[(=*)\[', t[i:])
            if m:
                j = t.find(']' + m.group(1) + ']', i); i = n if j < 0 else j + len(m.group(1)) + 2
            else:
                j = t.find('\n', i); i = n if j < 0 else j
            continue
        m = re.match(r'\[(=*)\[', t[i:])
        if m:
            j = t.find(']' + m.group(1) + ']', i); out.append(' '); i = n if j < 0 else j + len(m.group(1)) + 2; continue
        c = t[i]
        if c in '"\'':
            j = i + 1
            while j < n and t[j] != c:
                j += 2 if t[j] == '\\' else 1
            out.append(' '); i = j + 1; continue
        out.append(c); i += 1
    return ''.join(out)
NEWER = [(r'\bgoto\b', 'goto'), (r'::\w+::', 'label'), (r'//', 'integer division //'), (r'<<|>>', 'bit shift'),
         (r'[^~]~[^=]', 'bitwise ~'), (r'(?<![&])&(?![&])', 'bitwise &'), (r'\|', 'bitwise |'), (r'<\s*(const|close)\s*>', '<const>/<close>')]
bad51 = 0
for f in sorted(glob.glob('out/X2ui/**/*.lua', recursive=True)):
    src = open(f, 'rb').read()
    t = src[2:].decode('utf-16-le') if src[:2] == b'\xff\xfe' else src.decode('utf-8-sig', 'replace')
    c = code_only(t)
    for pat, what in NEWER:
        for m in re.finditer(pat, c):
            ln = c.count('\n', 0, m.start()) + 1
            print(f'{f}:{ln}: Lua 5.2+ syntax ({what}) - Rainmeter runs Lua 5.1'); bad51 += 1
print('lua 5.1 syntax: bad', bad51)
