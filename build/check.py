"""Build X2UI and check it: the same run as CI (.github/workflows/build.yml).
  python check.py          build, static checks, script smoke test, unit tests; exit code 1 on any failure
Needs Python 3.12+ with Pillow, and the Lua 5.4 library (Ubuntu: apt install liblua5.4-0)."""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(args):
    p = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True)
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def count(text, pattern):
    """the sum of every count a check reports (luacheck.py reports two), None when it reports none: it stopped early"""
    m = re.findall(pattern, text)
    return sum(map(int, m)) if m else None


# names varcheck.py can't place, all harmless: [PlayStop] is a bang, [KMGT] and [mhs] are regular expressions
KNOWN = {'sec [PlayStop]', 'sec [KMGT]', 'sec [mhs]'}


def main():
    fails = []
    code, out = run(['build.py'])
    if code:
        print(out[-3000:]); print('FAIL build'); return 1
    print('ok   build')
    # each check reports a count that must be 0
    for script, pattern, label in (('luacheck.py', r'bad (\d+)', 'Lua syntax (5.4 compile + 5.1 subset)'),
                                   ('ordercheck.py', r'bad:? (\d+)', 'section order'),
                                   ('deepcheck.py', r'findings (\d+)', 'structure: sections, keys, includes, bangs, brackets, script calls'),
                                   ('luasmoke.py', r'with errors (\d+)', 'every script measure under a mock Rainmeter')):
        code, out = run([script])
        n = count(out, pattern)
        if code or n is None or n:
            print(out[-3000:]); print(f'FAIL {label}'); fails.append(label)
        else:
            print(f'ok   {label}')
    # variables and sections used without a definition the checker can see
    code, out = run(['varcheck.py'])
    new = [l for l in out.splitlines() if set(re.findall(r"'([^']*)'", l)) - KNOWN or not re.search(r"\['", l)]
    if code or new:
        print('\n'.join(new) or out[-3000:]); print('FAIL variables'); fails.append('variables')
    else:
        print('ok   variables')
    for test in sorted(f for f in os.listdir(os.path.join(HERE, 'tests')) if f.startswith('test_') and f.endswith('.py')):
        code, out = run([os.path.join('tests', test)])
        print(out.rstrip())
        if code:
            fails.append(test)
    print('FAILED: ' + ', '.join(fails) if fails else 'all checks passed')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
