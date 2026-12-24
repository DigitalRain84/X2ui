"""release.py: package X2UI for other people.

Builds nothing itself: run build.py first. Copies out/X2ui to release/X2ui, then
  - drops what only an upgrade needs (the stubs where retired skins used to be) and scripts nothing uses,
  - resets every file that holds the builder's own data or cached state (sensor IDs, weather keys and location,
    alarms, caches) to a neutral first-run default,
  - checks that none of the builder's private values survive anywhere (fails if they do),
  - writes release/X2ui-<version>.zip (what X2ui-Update.ps1 downloads from a GitHub release: an asset named X2ui*.zip
    holding the X2ui folder) and release/X2ui-<version>.rmskin (Rainmeter's installer; it also carries FrostedGlass and
    AppVolume in Plugins/32bit and Plugins/64bit, which Rainmeter's installer puts in place itself).
"""
import os, re, shutil, struct, sys, zipfile

import installer

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'X2ui')
REL = os.path.join(HERE, 'release')
DST = os.path.join(REL, 'X2ui')

DROP = ['Skins/Critical Monitoring/Alert Settings', 'Skins/Weather/Settings', 'Skins/Voltage Monitoring/Ranges', 'Skins/Alarm Clock',
        '@Resources/Scripts/InfoMark.lua', 'Skins/News/Cache/News.inc', 'Skins/Music/Data/Now.txt']


def read(p):
    b = open(p, 'rb').read()
    if b[:2] == b'\xff\xfe':
        return b[2:].decode('utf-16-le'), 'utf16'
    if b[:3] == b'\xef\xbb\xbf':
        return b[3:].decode('utf-8'), 'utf8bom'
    return b.decode('utf-8'), 'utf8'


def write(p, t, enc):
    b = {'utf16': b'\xff\xfe' + t.encode('utf-16-le'), 'utf8bom': b'\xef\xbb\xbf' + t.encode('utf-8'), 'utf8': t.encode('utf-8')}[enc]
    open(p, 'wb').write(b)


def rewrite(rel, fn):
    """fn(key, value) -> new value, or None to keep the line as it is"""
    p = os.path.join(DST, rel)
    t, enc = read(p)
    parts = re.split(r'(\r\n|\n|\r)', t)        # keep each line's own ending (some files mix CRLF and LF)
    for i in range(0, len(parts), 2):
        m = re.match(r'^([^;\[=][^=]*)=(.*)$', parts[i])
        if m:
            v = fn(m.group(1).strip(), m.group(2))
            if v is not None:
                parts[i] = f'{m.group(1)}={v}'
    write(p, ''.join(parts), enc)


def num_or_blank(v):
    return '0' if re.fullmatch(r'\s*-?\d+(\.\d+)?\s*', v or '') else ''


def private_values():
    """the builder's own values, to prove none of them ship"""
    vals = set()
    for rel, keys in (('@Resources/WeatherVariables.inc', ('CartoApiKey', 'APIKey', 'Lat', 'Long')),
                      ('Skins/Weather/RainViewer/IPLocation.inc', ('IPLat', 'IPLong', 'ManualLat', 'ManualLong'))):
        t, _ = read(os.path.join(OUT, rel))
        for line in t.splitlines():
            m = re.match(r'^(\w+)=(.*)$', line)
            if m and m.group(1) in keys and len(m.group(2).strip()) >= 5:
                v = m.group(2).strip()
                vals.add(v)
                if re.fullmatch(r'-?\d+\.\d+', v):
                    vals.add(v[:6])   # a coordinate to ~100 m, however many digits a copy of it has
    # the build now copies sanitized data files, so on a public checkout the lines above find nothing to protect. The builder's
    # own values live in .private (one per line, never committed: .gitignore), and are checked as well.
    extra = os.path.join(HERE, '.private')
    if os.path.exists(extra):
        vals |= {l.strip() for l in open(extra, encoding='utf-8') if l.strip() and not l.startswith('#')}
    return vals


def main():
    if not os.path.isdir(OUT):
        sys.exit('run build.py first')
    t, _ = read(os.path.join(OUT, '@Resources/Variables.inc'))
    ver = re.search(r'^Version=(.+)$', t, re.M).group(1).strip()
    secrets = private_values()
    shutil.rmtree(REL, ignore_errors=True)
    shutil.copytree(OUT, DST)
    for rel in DROP:
        p = os.path.join(DST, rel)
        if os.path.isdir(p):
            shutil.rmtree(p)
        elif os.path.exists(p):
            os.remove(p)

    # the files the installers keep are the ones that ship: a wrong path in installer.py would let an update replace a user's file
    ships = {os.path.relpath(os.path.join(r, f), DST).replace(os.sep, '\\') for r, _, fs in os.walk(DST) for f in fs}
    wrong = [f for f in installer.KEEP + installer.RMSKIN_VARS if f not in ships and f not in installer.NOT_SHIPPED]
    wrong += [f for f in installer.MADE + installer.NOT_SHIPPED + [installer.RMSKIN_MARK] if f in ships]
    if wrong:
        sys.exit('installer.py does not match the package: ' + ', '.join(wrong))

    # ---- first-run defaults
    # sensors: Setup's import fills these from HWiNFO. Counts back to the skins' own default (0); board-specific voltage
    # ranges blank (AUTO); the generic temperature / GPU ranges and alert switches stay.
    def usi(k, v):
        if k in ('CPUThreads', 'CPUSMTCores'):
            return '0'
        if re.fullmatch(r'VoltSlot\d+(Min|Max|Nom)', k):
            return ''
        if re.fullmatch(r'(CritTemp\d+|GPUSlot\d+)(Min|Max)|Sensor\d+AlarmEnabled', k):
            return None
        return ''
    rewrite('@Resources/UserSensorInput.inc', usi)
    rewrite('@Resources/WeatherVariables.inc', lambda k, v: '' if k in ('CartoApiKey', 'APIKey', 'Lat', 'Long') else None)
    rewrite('Skins/Weather/RainViewer/IPLocation.inc',
            lambda k, v: 'IP' if k == 'LocationMode' else ('' if k in ('IPLat', 'IPLong', 'ManualLat', 'ManualLong', 'LocationStatus') else None))
    for rel in ('Skins/Weather/RainViewer/ForecastDetail.inc', 'Skins/Weather/RainViewer/WeatherAlert.inc', '@Resources/PopupState.inc'):
        rewrite(rel, lambda k, v: None if '#' in v else num_or_blank(v))

    def alarms(k, v):
        m = re.fullmatch(r'Alarm(Sun|Mon|Tue|Wed|Thu|Fri|Sat)\d(H|M|P|On)', k)
        if m:
            return {'H': '07', 'M': '00', 'P': 'AM', 'On': '0'}[m.group(2)]
        if k == 'AlarmSound':
            return '#@#Sounds\\UI\\Chimes\\Modern\\Alarm.wav'
        if k == 'Snooze':
            return '9'
        return None
    rewrite('@Resources/Alarms.inc', alarms)
    # drives: just C: until the user adds theirs (gear menu: ADD DRIVE)
    rewrite('@Resources/Variables.inc', lambda k, v: ('C:' if k == 'Drive1Letter' else '') if re.fullmatch(r'Drive\d+Letter', k) else None)

    # ---- nothing private may ship
    # every file, binaries included, as UTF-8 and UTF-16 bytes
    leaks = []
    needles = secrets | {'OneDrive'}
    for r, _, fs in os.walk(DST):
        for f in fs:
            p = os.path.join(r, f)
            data = open(p, 'rb').read()
            for n in needles:
                if n.encode('utf-8') in data or n.encode('utf-16-le') in data:
                    leaks.append(os.path.relpath(p, DST))
    if leaks:
        shutil.rmtree(REL, ignore_errors=True)
        sys.exit('PRIVATE DATA IN RELEASE: ' + ', '.join(sorted(set(leaks))))

    # ---- the bundled GPL plugins go out with the licence text (THIRD-PARTY.txt points to it)
    gpl = os.path.join(DST, '@Resources', 'SkinPlugins', 'GPL-3.0.txt')
    if not os.path.exists(gpl) or 'GNU GENERAL PUBLIC LICENSE' not in open(gpl, encoding='utf-8', errors='ignore').read(2000):
        print('WARNING: @Resources/SkinPlugins/GPL-3.0.txt missing: the FrostedGlass and AppVolume plugins are GPL v3 and need it. '
              'Packages are built, but do not publish them until it is in.')

    # ---- packages
    zp = os.path.join(REL, f'X2ui-{ver}.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for r, _, fs in os.walk(DST):
            for f in fs:
                p = os.path.join(r, f)
                arc = os.path.relpath(p, REL).replace(os.sep, '/')
                # the fonts travel as @Resources/FontPack: X2ui-Update.ps1 up to 4.0.2 copied every file over the live suite and
                # stopped at the first font Rainmeter had open (after Variables.inc already said the new version). The installer and
                # the updater from 4.0.2 on put FontPack back in @Resources/Fonts.
                arc = re.sub(r'^X2ui/@Resources/Fonts/', 'X2ui/@Resources/FontPack/', arc)
                z.write(p, arc)
    # .rmskin: a zip with RMSKIN.ini and Skins\X2ui\..., then Rainmeter's footer (size of the zip as a 64-bit int,
    # a flags byte, 'RMSKIN\0')
    rp = os.path.join(REL, f'X2ui-{ver}.rmskin')
    ini = ('[rmskin]\r\nName=X2ui\r\nAuthor=DigitalRain84\r\nVersion=' + ver + '\r\nMinimumRainmeter=4.5.0.0\r\nMinimumWindows=10.0\r\n'
           'LoadType=Skin\r\nLoad=X2ui\\Skins\\Setup\\Setup.ini\r\n'
           # installing over an older copy keeps the user's settings in these files (keys the new files still have)
           'VariableFiles=' + ' | '.join('X2ui\\' + f for f in installer.RMSKIN_VARS) + '\r\n')
    with zipfile.ZipFile(rp, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('RMSKIN.ini', ini)
        # tells Setup that Rainmeter's installer put this copy here: it then brings the user's files back from Skins\@Backup
        z.writestr('Skins/X2ui/' + installer.RMSKIN_MARK.replace('\\', '/'), installer.RMSKIN_NOTE)
        for r, _, fs in os.walk(DST):
            for f in fs:
                p = os.path.join(r, f)
                if f == 'Install-X2ui.ps1':
                    continue
                z.write(p, 'Skins/' + os.path.relpath(p, REL).replace(os.sep, '/'))
        for n in ('FrostedGlass', 'AppVolume'):
            for a, b in (('x86', '32bit'), ('x64', '64bit')):
                z.write(os.path.join(DST, '@Resources', 'SkinPlugins', n, a, n + '.dll'), f'Plugins/{b}/{n}.dll')
    size = os.path.getsize(rp)
    with open(rp, 'ab') as fh:
        fh.write(struct.pack('<q', size) + b'\x00' + b'RMSKIN\x00')
    n = sum(len(fs) for _, _, fs in os.walk(DST))
    print(f'X2UI {ver}: {n} files; {os.path.basename(zp)} {os.path.getsize(zp) // 1024} KB, {os.path.basename(rp)} {os.path.getsize(rp) // 1024} KB; '
          f'{len(secrets)} private values checked, none shipped')


if __name__ == '__main__':
    main()
