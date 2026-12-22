"""flag a local function / local variable called above the line that declares it (Lua resolves it as a nil global)"""
import os, re, sys
bad = 0
for root, _, fs in os.walk('out/X2ui'):
    for f in fs:
        if not f.endswith('.lua'): continue
        p = os.path.join(root, f); b = open(p, 'rb').read()
        t = b[2:].decode('utf-16-le') if b[:2] == b'\xff\xfe' else b.decode('utf-8-sig', 'replace')
        lines = t.splitlines()
        decl = {}
        for i, l in enumerate(lines):
            m = re.match(r'\s*local\s+function\s+(\w+)', l)
            if m and m.group(1) not in decl: decl[m.group(1)] = i
        for name, d in decl.items():
            for i in range(d):
                code = re.sub(r'--.*$', '', lines[i])
                code = re.sub(r"'[^']*'|\"[^\"]*\"", '', code)
                if re.search(r'(?<![\w.:])' + name + r'\s*\(', code) and not re.match(r'\s*local\s+' + name + r'\b', lines[i]):
                    # a forward declaration (local name) earlier makes it fine
                    if any(re.match(r'\s*local\s+[\w, ]*\b' + name + r'\b', lines[j]) for j in range(i)): continue
                    print(f'{p}:{i + 1}: {name}() used before its local declaration at line {d + 1}'); bad += 1
print('order check: bad', bad)
