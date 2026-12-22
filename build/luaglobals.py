"""Scope-aware scan of every built Lua file: names read as globals that nothing defines (typos -> nil at runtime),
and globals assigned that are never declared local (leaks shared across a skin's script measures)."""
import re, glob, sys
STD = set('''_G _VERSION assert collectgarbage dofile error getfenv getmetatable ipairs load loadfile loadstring module next pairs pcall print
rawequal rawget rawset require select setfenv setmetatable tonumber tostring type unpack xpcall coroutine debug io math os package string table
SKIN SELF self arg Initialize Update GetStringValue'''.split())
KW = set('and break do else elseif end false for function goto if in local nil not or repeat return then true until while'.split())

def rd(p):
    b = open(p, 'rb').read()
    return b[2:].decode('utf-16-le') if b[:2] == b'\xff\xfe' else b.decode('utf-8-sig')

TOK = re.compile(r'''(?P<c>--\[(?P<ce>=*)\[.*?\](?P=ce)\]|--[^\n]*)|(?P<ls>\[(?P<le>=*)\[.*?\](?P=le)\])|(?P<s>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|(?P<n>0[xX][0-9a-fA-F]+|\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+)|(?P<id>[A-Za-z_]\w*)|(?P<op>\.\.\.|\.\.|==|~=|<=|>=|::|[-+*/%^#<>=(){}\[\];:,.])|(?P<ws>\s+)''', re.S)

def tokens(t):
    out, i, line = [], 0, 1
    while i < len(t):
        m = TOK.match(t, i)
        if not m: raise SystemExit('lex error at %d: %r' % (i, t[i:i+20]))
        k = m.lastgroup
        if k in ('id', 'op'): out.append((k, m.group(0), line))
        elif k in ('s', 'ls', 'n'): out.append(('lit', '', line))
        line += m.group(0).count('\n'); i = m.end()
    return out

def scan(path):
    tk = tokens(rd(path))
    scopes = [set()]; kinds = ['file']; pending = None; reads = []; writes = []; brace = []
    def declared(n): return any(n in s for s in scopes)
    i = 0
    while i < len(tk):
        k, v, ln = tk[i]
        prev = tk[i-1][1] if i else ''
        nxt = tk[i+1][1] if i + 1 < len(tk) else ''
        if k == 'op':
            if v == '{': brace.append(True)
            elif v == '}': brace and brace.pop()
            i += 1; continue
        if v == 'local':
            if nxt == 'function':
                scopes[-1].add(tk[i+2][1]); i += 1; continue
            j = i + 1
            while j < len(tk) and tk[j][0] == 'id':
                scopes[-1].add(tk[j][1]); j += 1
                if j < len(tk) and tk[j][1] == '<': j += 3   # <const>
                if j < len(tk) and tk[j][1] == ',': j += 1
                else: break
            i = j; continue
        if v == 'function':
            j = i + 1; name = []
            while j < len(tk) and tk[j][1] != '(':
                name.append(tk[j][1]); j += 1
            if name and len(name) == 1 and prev != 'local' and not declared(name[0]): writes.append((name[0], ln))
            if name and name[0] not in ('.', ':') and len(name) > 1 and not declared(name[0]) and name[0] not in STD: reads.append((name[0], ln))
            params = set(['self']) if ':' in name else set()
            j += 1
            while j < len(tk) and tk[j][1] != ')':
                if tk[j][0] == 'id': params.add(tk[j][1])
                j += 1
            scopes.append(params); kinds.append('function'); i = j + 1; continue
        if v == 'for':
            j = i + 1; names = set()
            while tk[j][1] not in ('in', '='):
                if tk[j][0] == 'id': names.add(tk[j][1])
                j += 1
            pending = names; i = j; continue
        if v == 'do':
            scopes.append(pending or set()); kinds.append('do'); pending = None; i += 1; continue
        if v in ('if', 'repeat'):
            scopes.append(set()); kinds.append(v); i += 1; continue
        if v in ('elseif', 'else'):
            scopes[-1] = set(); i += 1; continue
        if v in ('end', 'until'):
            if len(scopes) > 1: scopes.pop(); kinds.pop()
            i += 1; continue
        if k == 'id' and v not in KW:
            if prev in ('.', ':') or (prev == '::') or (brace and nxt == '=' and prev in ('{', ',', ';')):
                i += 1; continue
            if prev == 'goto': i += 1; continue
            if not declared(v):
                # assignment target at statement start?
                if nxt in ('=', ',') and (prev in ('', ')', 'end', 'then', 'do', 'else', 'local', ';') or tk[i-1][0] in ('lit', 'id') or prev in (']', '}')):
                    # crude: "a = ..." or "a, b = ..." treated as write
                    j = i
                    while j < len(tk) and tk[j][1] != '=' and tk[j][1] not in ('then', 'do', 'end', '(', ')'):
                        j += 1
                    if j < len(tk) and tk[j][1] == '=' and tk[j+1][1] != '=':
                        writes.append((v, ln)); i += 1; continue
                reads.append((v, ln))
        i += 1
    return reads, writes

if __name__ == '__main__':
    files = sorted(glob.glob('out/X2ui/**/*.lua', recursive=True))
    bad = 0
    for f in files:
        reads, writes = scan(f)
        wn = {w for w, _ in writes}
        undef = sorted({(r, l) for r, l in reads if r not in STD and r not in wn})
        leak = sorted({w for w, _ in writes if w not in STD})
        if undef:
            bad += 1; print('UNDEF', f[len('out/X2ui/'):], undef[:20])
        if leak and '-v' in sys.argv: print('  globals', f[len('out/X2ui/'):], leak)
    print('files', len(files), 'with undefined reads', bad)
