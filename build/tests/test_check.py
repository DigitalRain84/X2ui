"""The structure check itself: a clean suite has no findings, and each kind of damage done to a copy is found, with exit code 1.
And check.py adds up every count a check prints."""
import os, re, shutil, subprocess, sys, tempfile
BUILD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BUILD)
import check

FAN = 'Skins/Fan Monitoring/Fan Monitoring.ini'
BAY = '@Resources/Scripts/ModuleBay.lua'
# what is added to the end of a file, and what the check must say about it
DAMAGE = [
    ('missing include', FAN, '[Variables]\n@Include99=#@#Nowhere.inc', 'missing include'),
    ('missing measure', FAN, '[T1]\nMeter=String\nMeasureName=NoSuchMeasure', 'measurename=NoSuchMeasure missing'),
    ('missing style', FAN, '[T1]\nMeter=String\nMeterStyle=NoSuchStyle', 'MeterStyle NoSuchStyle missing'),
    ('duplicate section', FAN, '[T1]\nMeter=String\n[T1]\nMeter=String', 'duplicate section [T1]'),
    ('conflicting key', FAN, '[T1]\nMeter=String\nW=1\nW=2', 'duplicate key T1.W'),
    ('bang to a missing meter', FAN, '[T1]\nMeter=String\nLeftMouseUpAction=[!HideMeter NoSuchMeter]', 'target [NoSuchMeter]'),
    ('unknown bang', FAN, '[T1]\nMeter=String\nLeftMouseUpAction=[!NoSuchBang]', 'unknown bang !NoSuchBang'),
    ('missing skin', FAN, '[T1]\nMeter=String\nLeftMouseUpAction=[!ActivateConfig "#ROOTCONFIG#\\Skins\\Nope" "Nope.ini"]', 'config'),
    ('missing Lua function', FAN, '[T1]\nMeter=String\nLeftMouseUpAction=[!CommandMeasure %s "NoSuchFunction()"]', 'NoSuchFunction(): no such function'),
    ('formula naming nothing', FAN, '[T1]\nMeasure=Calc\nFormula=NoSuchMeasure+1', 'CALC'),
    ('open bracket', FAN, '[T1]\nMeter=String\nX=(1+2', 'PAREN'),
    ('freezing substitute', FAN, '[T1]\nMeasure=String\nRegExpSubstitute=1\nSubstitute="x*":""', 'FREEZE'),
    ('Lua bang, own skin', BAY, "function T1() SKIN:Bang('!HideMeter', 'NoSuchMeter') end", 'LUA'),
    ('Lua bang, other skin', BAY, "function T1() SKIN:Bang('!CommandMeasure', 'NoSuchMeasure', 'F(1, 2)', 'X2ui\\\\Skins\\\\Clock') end", 'LUA'),
]
# these are fine, and must stay so
FINE = [
    ('repeated equal key', FAN, '[T1]\nMeter=String\nW=1\nW=1'),
    ('Random and Counter', FAN, '[T1]\nMeasure=Calc\nFormula=Random+Counter'),
    ('Lua bang to another skin', BAY, "function T1() SKIN:Bang('!CommandMeasure', 'MeasureGameModeScript', 'F(1, 2)', 'X2ui\\\\Skins\\\\Master Control') end"),
]


def deep(tmp):
    p = subprocess.run([sys.executable, os.path.join(BUILD, 'deepcheck.py')], cwd=tmp, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def damaged(tmp, rel, text):
    path = os.path.join(tmp, 'out', 'X2ui', rel); raw = open(path, 'rb').read()
    utf16 = raw[:2] == b'\xff\xfe'
    if '%s' in text:
        script = re.search(r'\[(\w+)\]\s*Measure=Script', raw[2:].decode('utf-16-le')).group(1)
        text = text % script
    add = '\r\n' + text.replace('\n', '\r\n') + '\r\n'
    open(path, 'ab').write(add.encode('utf-16-le' if utf16 else 'utf-8'))
    try: return deep(tmp)
    finally: open(path, 'wb').write(raw)


def main():
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(BUILD, 'out', 'X2ui'), os.path.join(tmp, 'out', 'X2ui'))
        code, out = deep(tmp)
        if code or check.count(out, r'findings (\d+)') != 0: bad.append('clean suite: ' + out[-600:])
        for name, rel, text, want in DAMAGE:
            code, out = damaged(tmp, rel, text)
            if not code or not check.count(out, r'findings (\d+)') or want not in out: bad.append(f'{name}: not found')
        for name, rel, text in FINE:
            code, out = damaged(tmp, rel, text)
            if code: bad.append(f'{name}: reported\n{out[-400:]}')
        shutil.rmtree(os.path.join(tmp, 'out', 'X2ui', 'Skins'))
        if not deep(tmp)[0]: bad.append('no skins at all: not found')
    if check.count('checked 42 bad 1\nlua 5.1 syntax: bad 0', r'bad (\d+)') != 1: bad.append('the first of two counts is lost')
    if check.count('Traceback', r'bad (\d+)') is not None: bad.append('a check that stopped early counts as clean')
    if bad: print('FAIL structure check:\n     ' + '\n     '.join(bad)); return 1
    print(f'ok   structure check: {len(DAMAGE)} kinds of damage found, {len(FINE)} harmless ones accepted')
    return 0


if __name__ == '__main__':
    sys.exit(main())
