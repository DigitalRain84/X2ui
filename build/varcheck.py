import os, re, glob, collections
from pages import load, parse, kv
OUT='out/X2ui'
BUILTIN={'CURRENTPATH','CURRENTFILE','CURRENTCONFIG','ROOTCONFIGPATH','ROOTCONFIG','SKINSPATH','SETTINGSPATH','PROGRAMPATH','PROGRAMDRIVE','ADDONSPATH','PLUGINSPATH',
 'CRLF','CURRENTCONFIGX','CURRENTCONFIGY','CURRENTCONFIGWIDTH','CURRENTCONFIGHEIGHT','WORKAREAX','WORKAREAY','WORKAREAWIDTH','WORKAREAHEIGHT','SCREENAREAX','SCREENAREAY',
 'SCREENAREAWIDTH','SCREENAREAHEIGHT','VSCREENAREAX','VSCREENAREAY','VSCREENAREAWIDTH','VSCREENAREAHEIGHT','PWORKAREAX','PWORKAREAY','PWORKAREAWIDTH','PWORKAREAHEIGHT','@','PI'}
def keys_of(path):
    try:
        b=open(path,'rb').read()
    except: return set()
    t=b[2:].decode('utf-16-le') if b[:2]==b'\xff\xfe' else b.decode('utf-8','replace')
    return {m.lower() for m in re.findall(r'^\s*([^;\[\s=][^=]*?)\s*=',t,re.M)}
common=set()
for f in ['@Resources/Variables.inc','@Resources/Themes/Theme1.inc','@Resources/Themes/Custom1.inc','@Resources/Styles.inc','@Resources/UserSensorInput.inc','@Resources/WeatherVariables.inc','@Resources/Alarms.inc']:
    common|=keys_of(os.path.join(OUT,f))
# variables set anywhere by bangs / lua
setv=set()
for p in glob.glob(OUT+'/**/*',recursive=True):
    if os.path.isfile(p) and p.endswith(('.ini','.inc','.lua')):
        b=open(p,'rb').read(); t=b[2:].decode('utf-16-le','replace') if b[:2]==b'\xff\xfe' else b.decode('utf-8','replace')
        setv|={m.lower() for m in re.findall(r'!SetVariable\s+"?([A-Za-z0-9_]+)',t)}
        setv|={m.lower() for m in re.findall(r"(?:set|setVar|setVariable|wv)\('([A-Za-z0-9_]+)'",t)}
        setv|={m.lower() for m in re.findall(r"'!SetVariable',\s*'([A-Za-z0-9_]+)'",t)}
        setv|={m.lower()+'*' for m in re.findall(r"(?:set|setVar)\('([A-Za-z]+)' \.\.",t)}
        setv|={m.lower()+'*' for m in re.findall(r"'!SetVariable',\s*'([A-Za-z]+)' \.\.",t)}
pref=[s[:-1] for s in setv if s.endswith('*')]
issues=collections.defaultdict(set)
for r,_,fs in os.walk(OUT):
    for f in fs:
        if not f.endswith('.ini'): continue
        rel=os.path.relpath(os.path.join(r,f),OUT); head,secs=parse(load(rel))
        names={n.lower() for n,_ in secs}
        local=set()
        for n,o in secs:
            if n=='Variables':
                for x in o:
                    if '=' in x:
                        k,v=x.split('=',1); local.add(k.strip().lower())
                        if k.strip().lower().startswith('@include'):
                            inc=v.replace('#@#','@Resources/').replace('#CURRENTPATH#',os.path.dirname(rel)+'/').replace('\\','/')
                            inc=os.path.normpath(inc)
                            local|=keys_of(os.path.join(OUT,inc))
        defined=common|local|setv
        for n,o in secs:
            for x in o:
                if '=' not in x: continue
                v=x.split('=',1)[1]
                for m in re.findall(r'#([A-Za-z0-9_@]+)#',v):
                    base=m.split('@')[0].lower()
                    if base.upper() in BUILTIN or not base: continue
                    if base in defined or any(base.startswith(p) for p in pref): continue
                    issues[rel].add('var '+m)
                for m in re.findall(r'\[([A-Za-z][A-Za-z0-9_]*)(?::[A-Za-z0-9%]*)?\]',v):
                    if m.lower() not in names and not m.startswith(('ATTR',)):
                        issues[rel].add('sec ['+m+']')
for k,v in sorted(issues.items()):
    print(k, sorted(v)[:40])
