"""Install-X2ui.ps1 and X2ui-Update.ps1, run for real under PowerShell 7 on small copies of the suite: your files survive every
way of installing, the version moves last, and -Restore brings back what a .rmskin install leaves in Skins\\@Backup.
Skipped where PowerShell (pwsh) is not installed; GitHub's Ubuntu runners have it."""
import hashlib, os, re, shutil, subprocess, sys, tempfile, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lua import OUT, BUILD, lstr, run, script
sys.path.insert(0, BUILD)
import installer

PWSH = shutil.which('pwsh')
P = lambda *a: os.path.join(*a).replace('\\', '/')


def inc(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(b'\xff\xfe' + text.replace('\n', '\r\n').encode('utf-16-le'))


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='').write(text)


def read(path):
    b = open(path, 'rb').read()
    return (b.decode('utf-16') if b[:2] == b'\xff\xfe' else b.decode('utf-8')).replace('\r', '')


def key(path, k):
    m = re.search(r'^%s=(.*)$' % re.escape(k), read(path), re.M)
    return m and m.group(1)


def suite(root, version, new=False):
    """a small X2UI: every kept file, one program file, a font, the real scripts"""
    inc(P(root, '@Resources/Version.inc'), f'[Variables]\nVersion={version}\n')
    inc(P(root, '@Resources/Variables.inc'), f'[Variables]\nVersion={version}\nTheme=2\nWxW=742\n' + ('NewKey=7\n' if new else ''))
    for f in installer.KEEP:
        if f not in installer.NOT_SHIPPED:
            put(P(root, f.replace('\\', '/')), 'default ' + f)
    put(P(root, 'Skins/Weather/Weather.ini'), 'program ' + version)
    put(P(root, '@Resources', 'FontPack' if new else 'Fonts', 'Oxanium.ttf'), 'font ' + version)
    put(P(root, '@Resources/Sounds/UI/Alarm.wav'), 'shipped sound')
    for f in ('X2ui-Update.ps1', 'Add-Plugins.ps1'):
        os.makedirs(P(root, '@Resources/Scripts'), exist_ok=True)
        shutil.copy(P(OUT, '@Resources/Scripts', f), P(root, '@Resources/Scripts', f))
    shutil.copy(P(OUT, 'Install-X2ui.ps1'), P(root, 'Install-X2ui.ps1'))


def mine(root):
    """what a user has changed or made"""
    for f in installer.KEEP:
        put(P(root, f.replace('\\', '/')), 'mine ' + f)
    for f in installer.MADE:
        put(P(root, f.replace('\\', '/').replace('*', '2026-12-23')), 'mine ' + f)
    inc(P(root, '@Resources/Variables.inc'), '[Variables]\nVersion=4.0.6\nTheme=3\nWxW=900\nQLCount=12\n')
    put(P(root, '@Resources/Sounds/UI/MySound.wav'), 'my sound')


def is_mine(root, but=()):
    return [f for f in installer.KEEP + installer.MADE if f not in but
            and (not os.path.exists(P(root, f.replace('\\', '/').replace('*', '2026-12-23')))
                 or read(P(root, f.replace('\\', '/').replace('*', '2026-12-23'))) != 'mine ' + f)]


def ps(tmp, script, before='', env=None):
    """runs a script with stand-ins defined first; returns its output"""
    w = P(tmp, 'run.ps1')
    put(w, before + '\n' + script + '\n')
    e = dict(os.environ, TEMP=tmp, TMPDIR=tmp, APPDATA=P(tmp, 'AppData'), ProgramFiles=P(tmp, 'PF'), **(env or {}))
    r = subprocess.run([PWSH, '-NoLogo', '-NoProfile', '-NonInteractive', '-File', w], capture_output=True, text=True, env=e, timeout=180)
    return (r.stdout + r.stderr).strip()


BUSY = r'''
function Copy-Item { param([string]$LiteralPath, [string]$Destination, [switch]$Force, $ErrorAction)
    if ($Destination -like '*Weather.ini') { throw 'in use' }
    Microsoft.PowerShell.Management\Copy-Item -LiteralPath $LiteralPath -Destination $Destination -Force -ErrorAction Stop }
function Start-Sleep { }
'''


def web(tag, zp, digest=None):
    """a GitHub release whose X2ui zip asset is zp; digest is the published "sha256:<hex>" (default: zp's own; '' for none)"""
    if digest is None:
        digest = 'sha256:' + hashlib.sha256(open(zp, 'rb').read()).hexdigest()
    return r'''
function Invoke-RestMethod { [pscustomobject]@{ tag_name = '%s'; zipball_url = 'x'; assets = @([pscustomobject]@{ name = 'X2ui-test.zip'; browser_download_url = 'y'; digest = '%s' }) } }
function Invoke-WebRequest { param($Uri, $OutFile, $Headers, [switch]$UseBasicParsing, $TimeoutSec) Microsoft.PowerShell.Management\Copy-Item -LiteralPath '%s' -Destination $OutFile }
''' % (tag, digest, zp)


# Setup's side (SetupView.lua): it runs -Restore only when the .rmskin's note is there, reloads once it is gone, never loops
SETUP = r'''
unpack = table.unpack
local NOTE = %s
local V, LOG = { SetupScale = '1.25', SetupFit = '1.00', Scale = '1' }, {}
SKIN = {
  ReplaceVariables = function(_, s) return (s:gsub('#@#Rmskin.txt', function() return NOTE end):gsub('#@#Scripts\\', function() return %s end):gsub('#@#SetupReturn.txt', function() return NOTE .. '.return' end):gsub('#Scale#', '1')) end,
  MakePathAbsolute = function(_, p) return p end,
  GetVariable = function(_, k, d) return V[k] or d end,
  GetMeasure = function(_, m) return { GetStringValue = function() return m == 'MeasureRestore' and STR or '' end, GetValue = function() return 0 end } end,
  Bang = function(_, b, ...) LOG[#LOG + 1] = b .. ' ' .. table.concat({ ... }, ' ') end,
}
X2Screen = { get = function(k) return k:find('WIDTH') and 1920 or k:find('HEIGHT') and 1080 or 0 end }
local function count(s) local n = 0; for _, l in ipairs(LOG) do if l:find(s, 1, true) == 1 then n = n + 1 end end return n end
local function note() local f = assert(io.open(NOTE, 'w')); f:write('x'); f:close() end
local realdofile = dofile
STR = 'RESTORED 12 FILES\n'
dofile(%s)
BringBack(); assert(count('!CommandMeasure MeasureRestore Run') == 0, 'nothing to bring back without the note')
note(); BringBack(); assert(count('!CommandMeasure MeasureRestore Run') == 1, 'runs with the note')
BroughtBack(); assert(count('!Refresh') == 0, 'no reload while the note is there (it could not be deleted)')
os.remove(NOTE); STR = 'NOTHING TO RESTORE\n'; BroughtBack(); assert(count('!Refresh') == 0, 'a first install has nothing to reload for')
STR = 'RESTORED 12 FILES\n'; BroughtBack(); BroughtBack(); assert(count('!Refresh') == 1, 'one reload once the note is gone')
-- a load that is about to reload to fit the screen leaves the restore to the next one
realdofile(%s); LOG = {}; dofile = function() end; note()
Initialize(); assert(count('!Refresh') == 1, 'SetupFit changed: Setup reloads'); BringBack()
assert(count('!CommandMeasure MeasureRestore Run') == 0, 'the restore waits for the next load')
error('OK', 0)
'''


def setup():
    with tempfile.TemporaryDirectory() as t:
        t = t.replace('\\', '/')
        s = script('SetupView.lua', t)
        res = run(SETUP % (lstr(t + '/Rmskin.txt'), lstr(t + '/'), lstr(s), lstr(s)))
    assert res == 'OK', res


def main():
    setup()
    if not PWSH:
        print('skip installer: PowerShell (pwsh) is not installed'); return 0
    with tempfile.TemporaryDirectory() as t:
        t = t.replace('\\', '/')
        # ---- the zip, by hand, over an older copy; a clone's other folders stay out
        new, live = P(t, 'dl/X2ui'), P(t, 'Skins/X2ui')
        suite(new, '4.0.7', new=True); suite(live, '4.0.6'); mine(live)
        put(P(new, 'build/build.py'), 'x'); put(P(new, 'dist/old.zip'), 'x')
        install = f"& '{P(new, 'Install-X2ui.ps1')}' -SkinsPath '{P(t, 'Skins')}' -NoLaunch"
        out = ps(t, install, BUSY)
        assert 'in use' in out and 'Weather.ini' in out, out
        assert key(P(live, '@Resources/Version.inc'), 'Version') == '4.0.6', 'the version moved with a file still busy'
        assert key(P(live, '@Resources/Variables.inc'), 'Version') == '4.0.6' and not key(P(live, '@Resources/Variables.inc'), 'NewKey')
        out = ps(t, install)
        assert 'files copied' in out, out
        v = P(live, '@Resources/Variables.inc')
        assert (key(v, 'Version'), key(v, 'Theme'), key(v, 'WxW'), key(v, 'QLCount'), key(v, 'NewKey')) == ('4.0.7', '3', '900', '12', '7'), read(v)
        assert key(P(live, '@Resources/Version.inc'), 'Version') == '4.0.7'
        assert not is_mine(live), is_mine(live)
        assert read(P(live, 'Skins/Weather/Weather.ini')) == 'program 4.0.7' and read(P(live, '@Resources/Fonts/Oxanium.ttf')) == 'font 4.0.7'
        assert not os.path.exists(P(live, '@Resources/FontPack')) and not os.path.exists(P(live, 'build')) and not os.path.exists(P(live, 'dist'))

        # ---- the same zip into an empty Skins folder
        shutil.rmtree(P(t, 'Skins')); os.makedirs(P(t, 'Skins'))
        out = ps(t, install)
        assert 'files copied' in out and read(P(live, '@Resources/GameList.txt')).startswith('default') and key(v, 'NewKey') == '7', out

        # ---- CHECK NOW / Auto Update from GitHub
        shutil.rmtree(live); suite(live, '4.0.6'); mine(live)
        put(v, read(v) + 'UpdateRepo=a/b\n')
        zp = P(t, 'X2ui-test.zip')
        with zipfile.ZipFile(zp, 'w') as z:
            for r, _, fs in os.walk(new):
                for f in fs:
                    z.write(P(r, f), os.path.relpath(P(r, f), P(t, 'dl')).replace(os.sep, '/'))
        up = f"& '{P(live, '@Resources/Scripts/X2ui-Update.ps1')}' -Root '{live}/.' "
        assert ps(t, up + '-Check', web('v4.0.7', zp)) == 'V4.0.7 AVAILABLE'
        assert ps(t, up + '-Check', web('v4.0.6', zp)) == 'V4.0.6 IS CURRENT'
        assert ps(t, up + '-Auto', web('v4.0.6', zp)) == 'V4.0.6 IS CURRENT'
        assert ps(t, up + '-Check', 'function Invoke-RestMethod { throw }') == 'CHECK FAILED'
        # a tag that is not a version number is never taken for a newer release
        assert ps(t, up + '-Check', web('latest', zp)) == 'VERSION NOT COMPARABLE'
        assert ps(t, up + '-Auto', web('v4.1-beta', zp)) == 'VERSION NOT COMPARABLE'
        # a download that does not match the published digest, or an asset without one, is never installed
        bad = ps(t, up + '-Auto', web('v4.0.7', zp, 'sha256:' + '0' * 64))
        assert bad == 'UPDATE FAILED: DOWNLOAD DOES NOT MATCH THE PUBLISHED SHA-256 DIGEST', bad
        assert ps(t, up + '-Auto', web('v4.0.7', zp, '')) == 'UPDATE FAILED: RELEASE ASSET HAS NO SHA-256 DIGEST'
        assert ps(t, up + '-Check', web('v4.0.7', zp)) == 'V4.0.7 AVAILABLE', 'a refused download must change nothing'
        assert ps(t, up + '-Auto', web('v4.0.7', zp) + BUSY) == 'UPDATE PAUSED: 1 FILE(S) IN USE'
        assert ps(t, up + '-Check', web('v4.0.7', zp)) == 'V4.0.7 AVAILABLE', 'a paused update must be offered again'
        assert ps(t, up + '-Auto', web('v4.0.7', zp)) == 'UPDATED TO V4.0.7'
        assert ps(t, up + '-Check', web('v4.0.7', zp)) == 'V4.0.7 IS CURRENT'
        assert not is_mine(live) and (key(v, 'Theme'), key(v, 'NewKey')) == ('3', '7'), is_mine(live)
        assert not [f for f in os.listdir(t) if f.startswith('X2ui-update-')], 'the download was not cleaned up'

        # ---- the .rmskin over an older copy: Rainmeter moves the old folder to @Backup, Setup runs -Restore
        def rmskin(old='4.0.6', age=0):
            shutil.rmtree(P(t, 'Skins')); suite(live, old); mine(live)
            if old != '4.0.6': inc(P(live, '@Resources/Variables.inc'), f'[Variables]\nVersion={old}\nTheme=3\nQLCount=12\n')
            os.makedirs(P(t, 'Skins/@Backup')); shutil.move(live, P(t, 'Skins/@Backup/X2ui'))
            suite(live, '4.0.7', new=True); shutil.move(P(live, '@Resources/FontPack'), P(live, '@Resources/Fonts'))
            put(P(live, installer.RMSKIN_MARK.replace('\\', '/')), installer.RMSKIN_NOTE)
            if age: os.utime(P(t, 'Skins/@Backup'), (time.time() - age, time.time() - age))
        rmskin()
        out = ps(t, up + '-Restore')
        assert re.fullmatch(r'RESTORED \d+ FILES', out), out
        assert not is_mine(live, but=installer.CACHE), is_mine(live, but=installer.CACHE)
        assert read(P(live, '@Resources/Sounds/UI/MySound.wav')) == 'my sound' and read(P(live, '@Resources/Sounds/UI/Alarm.wav')) == 'shipped sound'
        assert key(v, 'QLCount') == '12' and key(v, 'NewKey') == '7' and key(P(live, '@Resources/Version.inc'), 'Version') == '4.0.7', read(v)
        assert read(P(live, 'Skins/Weather/Weather.ini')) == 'program 4.0.7'
        mark = P(live, installer.RMSKIN_MARK.replace('\\', '/'))
        assert not os.path.exists(mark), 'the note is still there'
        for old, age, why in (('4.0.6', 7200, 'a backup from an earlier day'), ('3.2', 0, 'an X2UI 3 backup')):
            rmskin(old, age)
            out = ps(t, up + '-Restore')
            assert out == 'NOTHING TO RESTORE' and read(P(live, '@Resources/GameList.txt')).startswith('default') and not os.path.exists(mark), (why, out)
        shutil.rmtree(P(t, 'Skins/@Backup'))
        assert ps(t, up + '-Restore') == 'NOTHING TO RESTORE'
    print('ok   installer: zip over an old copy and fresh, busy files, update from GitHub, .rmskin restore')
    return 0


if __name__ == '__main__':
    sys.exit(main())
