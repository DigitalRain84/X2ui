"""The user layout layer (X2uiUser.lua, X2UI 4.0.6) under a small mock of Rainmeter: a panel's first position is only
noted, a drag is recorded with the panel's size, X2UI's own moves are ignored, a resize marks the panel, AUTO LAYOUT
suspends the layer, and RESTORE USER LAYOUT moves the recorded panels back and turns the layer on again."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lua import run, lstr, OUT

LUA = r'''
unpack = table.unpack
local R=%s
local function wini(entries)
  local f=io.open(R..'set/Rainmeter.ini','w'); f:write('[Rainmeter]\n')
  for name,e in pairs(entries) do f:write('[X2ui\\Skins\\'..name..']\nActive='..e[1]..'\nWindowX='..e[2]..'\nWindowY='..e[3]..'\n') end
  f:close()
end
-- a tiny WriteKeyValue
local function wkv(file,k,v)
  local f=io.open(file,'r'); if not f then return end  -- like Rainmeter: a missing file is not created
  local t=f:read('*a'); f:close()
  if t:find('\n'..k..'=[^\n]*') then t=t:gsub('\n'..k..'=[^\n]*','\n'..k..'='..v) else t=t..k..'='..v..'\n' end
  f=io.open(file,'w'); f:write(t); f:close()
end
BANGS={}
SKIN={}
function SKIN:ReplaceVariables(s) return (s:gsub('#@#',R..'res/'):gsub('#SETTINGSPATH#',R..'set/'):gsub('#ROOTCONFIG#','X2ui')) end
function SKIN:MakePathAbsolute(p) return p end
function SKIN:Bang(b,...) local a={...}; BANGS[#BANGS+1]=b..' '..table.concat(a,' '); if b=='!WriteKeyValue' then wkv(a[4]:gsub('\\','/'),a[2],a[3]) end end
X2Screen={get=function() return 0 end}
local f=io.open(R..'res/Variables.inc','w'); f:write('[Variables]\nNetW=1141\nNetH=308\nWxW=591\nWxH=508\n'); f:close()
os.remove(R..'res/UserLayout.inc')
dofile(%s)
wini({['Weather']={1,2654,-1240},['Network Monitoring']={1,2255,-721}})
X2User.watch()
assert(X2User.read().Init=='1' and not X2User.has('Weather'), 'init')
X2User.watch()
assert(not X2User.has('Weather'), 'no change -> nothing')
wini({['Weather']={1,6000,500},['Network Monitoring']={1,2255,-721}})
X2User.watch()
assert(X2User.has('Weather') and X2User.placed('Weather') and not X2User.has('Network Monitoring'), 'drag recorded')
-- X2UI moves Network (ours) -> not recorded
X2User.ours('Network Monitoring', 100, 200); wini({['Weather']={1,6000,500},['Network Monitoring']={1,100,200}})
X2User.watch(); assert(not X2User.has('Network Monitoring'), 'ours ignored')
-- resize dirty
X2User.dirty('Network Monitoring'); X2User.watch(); assert(X2User.has('Network Monitoring'), 'dirty recorded')
-- auto layout
X2User.suspend(); assert(not X2User.placed('Weather'), 'suspended')
BANGS={}
local n=X2User.restore(); assert(n == 2, 'restored ' .. tostring(n))
assert(X2User.placed('Weather'), 'restored on')
error('OK', 0)
'''


def main():
    with tempfile.TemporaryDirectory() as d:
        root = d.replace('\\', '/') + '/'
        os.makedirs(root + 'res/Scripts'); os.makedirs(root + 'set')
        script = os.path.join(OUT, '@Resources', 'Scripts', 'X2uiUser.lua').replace('\\', '/')
        res = run(LUA % (lstr(root), lstr(script)))
    if res != 'OK':
        print('FAIL user layout:', res); return 1
    print('ok   user layout: init, drag, own moves, resize, suspend, restore')
    return 0


if __name__ == '__main__':
    sys.exit(main())
