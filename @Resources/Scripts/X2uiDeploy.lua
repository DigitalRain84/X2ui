-- X2uiDeploy.lua (X2UI 4): works out where every skin goes for a monitor and loads them (setup's LAUNCH).
-- Arrangements are lists of skins with design positions (px at scale 1); the one that fits largest wins.
-- Below 0.65 text gets too small, so scale stays at 0.65 and the small-screen layouts drop the least important panels.
X2Deploy = {}

local ARR = {
    -- every arrangement tiles its w x h exactly: 10 between panels, nothing at the edges, no gaps (build checks this).
    -- own: slot skins that sit in a place of their own here instead of the shared slot.
    -- seam = { x, y }: where the spare room goes once the arrangement is scaled to the screen. Panels that cross the seam
    -- line grow by the spare room, panels past it move over, so every screen is filled edge to edge (build checks that
    -- stretching keeps the tiling).
    WIDE = { w = 3285, h = 1378, seam = { 700, 900 }, slot = { 399, 200 }, items = {
        { 'System Info', 0, 0 }, { 'Master Control', 0, 200 }, { 'Weather', 399, 200 }, { 'Critical Monitoring', 1000, 200, { CritH = 826 } },
        { 'Network Monitoring', 0, 718, { NetW = 990, NetH = 308 } }, { 'Fan Monitoring', 0, 1036, { FansW = 1575, FansH = 166 } },
        { 'Quick Launch', 0, 1212, { QLW = 1575, QLH = 166, QLCount = 9 } }, { 'CPU', 1585, 0 }, { 'GPU', 1585, 518 },
        { 'Voltage Monitoring', 1585, 1036, { VoltW = 1700, VoltH = 166 } }, { 'Drives', 1585, 1212, { DrivesW = 1700, DrivesH = 166 } } } },
    -- 16:9 (1920 x 1080), as laid out by hand on the real screen: MC over Critical | CPU, GPU, Drives, Voltage, Fans |
    -- the slot (Weather ...), News, Network
    COLUMNS = { w = 2891, h = 1554, seam = { 1000, 800 }, slot = { 2300, 0 }, own = { 'News' }, items = {
        { 'Master Control', 0, 0, { MCW = 580, MCH = 659 } }, { 'Critical Monitoring', 0, 669, { CritW = 580, CritH = 885 } },
        { 'CPU', 590, 0 }, { 'GPU', 590, 518 },
        { 'Drives', 590, 1036, { DrivesW = 1700, DrivesH = 166 } }, { 'Voltage Monitoring', 590, 1212, { VoltW = 1700, VoltH = 166 } },
        { 'Fan Monitoring', 590, 1388, { FansW = 1700, FansH = 166 } },
        { 'Weather', 2300, 0 }, { 'News', 2300, 518 }, { 'Network Monitoring', 2300, 1036, { NetW = 591, NetH = 518 } } } },
    -- smaller screens, richest first: the first that fits at 0.65 or more is used (below 0.65 text gets too small).
    -- Each fits its screen with a taskbar (1536x864, 1366x768, 1280x720, 800x600) and the seam fills the rest.
    S1536 = { w = 2301, h = 1202, seam = { 1200, 300 }, slot = { 0, 694 }, items = {
        { 'Master Control', 0, 0, { MCW = 591, MCH = 684 } }, { 'Weather', 0, 694 }, { 'CPU', 601, 0 }, { 'GPU', 601, 518 },
        { 'Fan Monitoring', 601, 1036, { FansW = 1700, FansH = 166 } } } },
    -- no room for the slot of its own here: slot skins open over the GPU (slotOver)
    S1366 = { w = 2099, h = 1026, seam = { 1000, 300 }, slot = { 399, 518 }, slotOver = true, items = {
        { 'Master Control', 0, 0, { MCW = 389, MCH = 850 } }, { 'Quick Launch', 0, 860, { QLW = 389, QLH = 166, QLCount = 3 } },
        { 'CPU', 399, 0 }, { 'GPU', 399, 518 } } },
    S1280 = { w = 1700, h = 1026, seam = { 1300, 300 }, slot = { 508, 518 }, items = {
        { 'CPU', 0, 0 }, { 'Master Control', 0, 518, { MCW = 498, MCH = 508 } }, { 'Weather', 508, 518 },
        { 'Network Monitoring', 1109, 518, { NetW = 591, NetH = 508 } } } },
    S800 = { w = 1192, h = 818, seam = { 300, 700 }, slot = { 601, 0 }, items = {
        { 'Master Control', 0, 0, { MCW = 591, MCH = 508 } }, { 'Weather', 601, 0 },
        { 'Quick Launch', 0, 518, { QLW = 1192, QLH = 300, QLCount = 6 } } } },
}
local SMALL = { 'S1536', 'S1366', 'S1280', 'S800' }
-- every panel's standard size (from Variables.inc's defaults): LAUNCH puts these back first, so sizes dragged for another
-- monitor never carry over into the new layout; the arrangement's own sizes (items' 4th field) are written after
local DEFAULTS = { CPUH = 508, CPUW = 1700, CalH = 508, CalW = 591, ClockH = 508, ClockW = 591, CritH = 826, CritW = 575, DrivesH = 166, DrivesW = 1700, FansH = 166, FansW = 1575, FramesH = 342, FramesW = 1700, GPUH = 508, GPUW = 1700, HistH = 508, HistW = 591, InfoH = 190, InfoW = 1575, MCH = 508, MCW = 389, MusicH = 508, MusicW = 591, NetH = 308, NetW = 990, NewsH = 508, NewsW = 591, ProcH = 508, ProcW = 591, QLH = 166, QLW = 1575, VoltH = 166, VoltW = 1700, WxH = 508, WxW = 591 }
-- each panel's width / height variable
local SIZEVAR = { ['CPU'] = { 'CPUW', 'CPUH' }, ['Calendar'] = { 'CalW', 'CalH' }, ['Clock'] = { 'ClockW', 'ClockH' }, ['Critical Monitoring'] = { 'CritW', 'CritH' }, ['Drives'] = { 'DrivesW', 'DrivesH' }, ['Fan Monitoring'] = { 'FansW', 'FansH' }, ['Frames'] = { 'FramesW', 'FramesH' }, ['GPU'] = { 'GPUW', 'GPUH' }, ['History'] = { 'HistW', 'HistH' }, ['Local AI'] = { 'FramesW', 'FramesH' }, ['Master Control'] = { 'MCW', 'MCH' }, ['Music'] = { 'MusicW', 'MusicH' }, ['Network Monitoring'] = { 'NetW', 'NetH' }, ['News'] = { 'NewsW', 'NewsH' }, ['Process Monitoring'] = { 'ProcW', 'ProcH' }, ['Quick Launch'] = { 'QLW', 'QLH' }, ['System Info'] = { 'InfoW', 'InfoH' }, ['Voltage Monitoring'] = { 'VoltW', 'VoltH' }, ['Weather'] = { 'WxW', 'WxH' } }
local EVERY = { 'System Info', 'Master Control', 'Weather', 'Critical Monitoring', 'Network Monitoring', 'Fan Monitoring', 'Quick Launch', 'CPU', 'GPU',
                'Voltage Monitoring', 'Drives', 'News', 'Clock', 'Calendar', 'Music', 'Process Monitoring', 'Frames', 'Local AI' }

local function round(x) return math.floor(x + 0.5) end
local SLOTSKINS = { 'Weather', 'News', 'Process Monitoring', 'Calendar', 'Clock', 'Music', 'History' }

-- WIDE with 0-3 spare columns of slot skins to its right (591 + 10 each); 3 = the 32:9 layout
local function wideVariant(a, cols, extra)
    local items, own = {}, {}
    for _, it in ipairs(a.items) do items[#items + 1] = { it[1], it[2], it[3], it[4] } end
    local sx, dw = a.w + 10, a.w
    if cols >= 3 then
        -- 32:9: Frames (or Local AI) under the GPU, Voltage and Drives move to the spare columns at 1793 wide
        for i = #items, 1, -1 do if items[i][1] == 'Voltage Monitoring' or items[i][1] == 'Drives' then table.remove(items, i) end end
        local fx = (extra == 'Local AI') and 'Local AI' or 'Frames'
        items[#items + 1] = { fx, 1585, 1036, { FramesW = 1700, FramesH = 342 } }
        items[#items + 1] = { 'Clock', sx, 0 }; items[#items + 1] = { 'Calendar', sx, 518 }
        items[#items + 1] = { 'News', sx + 601, 0 }; items[#items + 1] = { 'Music', sx + 601, 518, { MusicW = 1192 } }
        items[#items + 1] = { 'Process Monitoring', sx + 1202, 0 }   -- Music runs on under it (set by hand on the 32:9)
        items[#items + 1] = { 'Voltage Monitoring', sx, 1036, { VoltW = 1793, VoltH = 166 } }
        items[#items + 1] = { 'Drives', sx, 1212, { DrivesW = 1793, DrivesH = 166 } }
        own = { 'Clock', 'Calendar', 'News', 'Music', 'Process Monitoring' }
        dw = sx + 1793
    elseif cols >= 1 then
        items[#items + 1] = { 'Clock', sx, 0 }; items[#items + 1] = { 'Calendar', sx, 518 }; own = { 'Clock', 'Calendar' }
        if cols >= 2 then items[#items + 1] = { 'News', sx + 601, 0 }; items[#items + 1] = { 'Music', sx + 601, 518 }; own[#own + 1] = 'News'; own[#own + 1] = 'Music' end
        dw = sx + 601 * cols - 10
    end
    return items, own, dw
end

-- stretch an arrangement by ex / ey design px at its seam: panels crossing the seam line grow (their size variables are
-- written), panels past it move over. Returns the items and the slot's new place and size.
local function stretch(a, items, ex, ey)
    local sx, sy = a.seam[1], a.seam[2]
    local out = {}
    local function fit(x, y, w, h)
        local nx, nw, ny, nh = x, w, y, h
        if x < sx and x + w > sx then nw = w + ex elseif x >= sx then nx = x + ex end
        if y < sy and y + h > sy then nh = h + ey elseif y >= sy then ny = y + ey end
        return nx, ny, nw, nh
    end
    for _, it in ipairs(items) do
        local vars = {}
        for k, v in pairs(it[4] or {}) do vars[k] = v end
        local wk, hk = SIZEVAR[it[1]][1], SIZEVAR[it[1]][2]
        local nx, ny, nw, nh = fit(it[2], it[3], vars[wk] or DEFAULTS[wk], vars[hk] or DEFAULTS[hk])
        if nw ~= (vars[wk] or DEFAULTS[wk]) then vars[wk] = nw end
        if nh ~= (vars[hk] or DEFAULTS[hk]) then vars[hk] = nh end
        out[#out + 1] = { it[1], nx, ny, vars }
    end
    local slx, sly, slw, slh = fit(a.slot[1], a.slot[2], 591, 508)
    return out, slx, sly, slw, slh
end

-- grow = { Fans = true, Drives = true, Voltage = true }: those panels are set to ROWS: EXTENDED. Where the arrangement has
-- Quick Launch, one of them takes its place, so the layout stays tidy: Fans grows down into it (it sits right above it, the
-- same width); else Voltage moves into it and Drives grows up into Voltage's; else Drives moves into it and Voltage grows
-- down into Drives'. Any other EXTENDED panel just grows taller where it is (X2Deploy.launch).
local function size(it, wk, hk) return (it[4] and it[4][wk]) or DEFAULTS[wk], (it[4] and it[4][hk]) or DEFAULTS[hk] end
local function growInto(items, grow)
    if not grow then return items end
    local idx = {}
    for i, it in ipairs(items) do idx[it[1]] = i end
    local q = idx['Quick Launch']
    if not q then return items end
    local Q = items[q]
    local qw, qh = size(Q, 'QLW', 'QLH')
    local function copyVars(t) local o = {}; for k, v in pairs(t or {}) do o[k] = v end; return o end
    if grow.Fans and idx['Fan Monitoring'] then
        local F = items[idx['Fan Monitoring']]
        local fw, fh = size(F, 'FansW', 'FansH')
        if F[2] == Q[2] and fw == qw and F[3] + fh + 10 == Q[3] then
            local v = copyVars(F[4]); v.FansW, v.FansH = fw, fh + 10 + qh
            items[idx['Fan Monitoring']] = { F[1], F[2], F[3], v }
            table.remove(items, q)
            return items
        end
    end
    if grow.Drives and idx['Drives'] and idx['Voltage Monitoring'] then
        local D, V = items[idx['Drives']], items[idx['Voltage Monitoring']]
        local dw, dh = size(D, 'DrivesW', 'DrivesH')
        local vw, vh = size(V, 'VoltW', 'VoltH')
        if D[2] == V[2] and dw == vw and V[3] + vh + 10 == D[3] then
            local vv = copyVars(V[4]); vv.VoltW, vv.VoltH = qw, qh
            local dv = copyVars(D[4]); dv.DrivesW, dv.DrivesH = dw, dh + 10 + vh
            items[idx['Voltage Monitoring']] = { V[1], Q[2], Q[3], vv }
            items[idx['Drives']] = { D[1], V[2], V[3], dv }
            table.remove(items, q)
            return items
        end
    end
    -- Voltage: Drives (right under it, the same width) moves into Quick Launch's place and Voltage grows down into Drives'
    if grow.Voltage and idx['Drives'] and idx['Voltage Monitoring'] then
        local D, V = items[idx['Drives']], items[idx['Voltage Monitoring']]
        local dw, dh = size(D, 'DrivesW', 'DrivesH')
        local vw, vh = size(V, 'VoltW', 'VoltH')
        if D[2] == V[2] and dw == vw and V[3] + vh + 10 == D[3] then
            local dv = copyVars(D[4]); dv.DrivesW, dv.DrivesH = qw, qh
            local vv = copyVars(V[4]); vv.VoltW, vv.VoltH = vw, vh + 10 + dh
            items[idx['Drives']] = { D[1], Q[2], Q[3], dv }
            items[idx['Voltage Monitoring']] = { V[1], V[2], V[3], vv }
            table.remove(items, q)
        end
    end
    return items
end

-- returns arrangement name, scale, list of {rel, x, y, vars}, slot x/y, own-column list, origin, slot w/h
-- The big arrangements (COLUMNS, and WIDE with 0-3 spare columns) are each scaled to fit the work area; of those that
-- reach 0.65, the one that covers the most of the screen before stretching wins (the closest natural fit). When none
-- does, the richest small arrangement that fits at 0.65 is used. Either way the winner is then stretched at its seam
-- to fill the screen edge to edge.
function X2Deploy.plan(W, H, extra, grow)
    local best, bs, bcover, bitems, bown, bdw = nil, 0, -1, nil, nil, 0
    local function fitScale(dw, h) return math.floor(math.min(W / dw, H / h) * 1000) / 1000 end   -- Scale is saved to 3 places
    local function copy(a)
        local items = {}
        for _, it in ipairs(a.items) do items[#items + 1] = { it[1], it[2], it[3], it[4] } end
        return items, { unpack(a.own or {}) }, a.w
    end
    local function try(name, items, own, dw)
        local a = ARR[name]
        local sc = fitScale(dw, a.h)
        if sc < 0.65 then return end
        local cover = (dw * sc) * (a.h * sc) / (W * H)
        if cover > bcover + 0.001 or (math.abs(cover - bcover) <= 0.001 and sc > bs) then
            best, bs, bcover, bitems, bown, bdw = name, sc, cover, items, own, dw
        end
    end
    for cols = 0, 3 do try('WIDE', wideVariant(ARR.WIDE, cols, extra)) end
    try('COLUMNS', copy(ARR.COLUMNS))
    if not best then
        for _, name in ipairs(SMALL) do
            local a = ARR[name]
            local sc = fitScale(a.w, a.h)
            if sc >= 0.65 or name == SMALL[#SMALL] then
                best, bs = name, sc
                bitems, bown, bdw = copy(a)
                break
            end
        end
    end
    local a = ARR[best]
    bitems = growInto(bitems, grow)
    local ex, ey = math.max(0, math.floor(W / bs - bdw)), math.max(0, math.floor(H / bs - a.h))
    local items, slx, sly, slw, slh = stretch(a, bitems, ex, ey)
    local ox, oy = round((W - (bdw + ex) * bs) / 2), round((H - (a.h + ey) * bs) / 2)
    return best, bs, items, ox + slx * bs, oy + sly * bs, bown, ox, oy, slw, slh
end

-- load the plan on monitor n (work area); mode 'full' or 'game'
-- fresh: a first setup, or X2ui Settings > AUTO LAYOUT: the arrangement exactly as designed, every panel back to ROWS: DEFAULT.
-- Otherwise (setup run again) panels set to EXTENDED stay two rows tall: one takes Quick Launch's place where the
-- arrangement allows (growInto), the rest just grow taller where they are; what they cover is the user's choice.
-- auto: X2ui Settings > AUTO LAYOUT (moves every panel and switches the user layout layer off). Otherwise (Setup's LAUNCH)
-- panels you placed keep their place and size while the layer is on (X2uiUser.lua).
function X2Deploy.launch(n, mode, extra, fresh, auto)
    local R = SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\'
    if not X2User then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiUser.lua'))) end
    if auto then X2User.suspend() end
    local mine = function(rel) return not auto and X2User.placed(rel) end
    local V = SKIN:ReplaceVariables('#@#Variables.inc')
    -- monitor geometry in the units skins are placed in (Rainmeter 4.5 and 5.0, X2uiScreen.lua)
    if not X2Screen then dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiScreen.lua'))) end
    local function val(k) return X2Screen.get(k) or 0 end
    local mx, my = val('WORKAREAX@' .. n), val('WORKAREAY@' .. n)
    local W, H = val('WORKAREAWIDTH@' .. n), val('WORKAREAHEIGHT@' .. n)
    if W <= 0 then mx, my, W, H = val('WORKAREAX'), val('WORKAREAY'), val('WORKAREAWIDTH'), val('WORKAREAHEIGHT') end
    -- Values are read from the files, so any skin can run a launch (Setup, X2ui Settings > AUTO LAYOUT).
    local texts = {}
    local function fileVal(key)
        for _, f in ipairs({ V, SKIN:ReplaceVariables('#@#UserSensorInput.inc') }) do
            if not texts[f] then
                local h = io.open(f, 'rb'); local t = h and h:read('*a') or ''; if h then h:close() end
                if t:sub(1, 2) == '\255\254' then t = t:sub(3):gsub('(.)%z', '%1') end
                texts[f] = '\n' .. t
            end
            local v = texts[f]:match('\n[ \t]*' .. key .. '[ \t]*=[ \t]*([^\r\n]*)')
            if v then return v end
        end
        return ''
    end
    -- ROWS: EXTENDED (see growInto, and the panels' own growth below); a fresh layout puts every panel back to DEFAULT
    local ROWVAR = { ['Fan Monitoring'] = { 'FansRows', 'FansH', 'Fans' }, ['Drives'] = { 'DrivesRows', 'DrivesH', 'Drives' },
                     ['Voltage Monitoring'] = { 'VoltRows', 'VoltH', 'Voltage' } }
    local function extended(key) local r = fileVal(key):lower(); return r == 'extended' or r == 'expand' end
    local grow = {}
    for _, rv in pairs(ROWVAR) do
        if fresh then SKIN:Bang('!WriteKeyValue', 'Variables', rv[1], 'default', V) else grow[rv[3]] = extended(rv[1]) end
    end
    local best, s, items, slx, sly, own, ox, oy, slw, slh = X2Deploy.plan(W, H, extra, grow)
    local w = function(k, v) SKIN:Bang('!WriteKeyValue', 'Variables', k, tostring(v), V) end
    -- Game Mode starts from nothing: panels it hid are shown, its restore list and saved places go. Left behind, Master
    -- Control would run Game Mode's way back when it reloads and move Master Control and the row panels (Clock first)
    -- back to where they were before Game Mode: the old arrangement, or the old monitor
    local restore = SKIN:ReplaceVariables('#@#GameModeRestore.txt')
    local rf = io.open(restore, 'r')
    if rf then
        for line in rf:lines() do
            local hid = line:match('^H|(.+)$')
            if hid then SKIN:Bang('!Show', hid) end
        end
        rf:close()
        os.remove(restore)
    end
    w('GMCover', ''); w('GMReturnX', ''); w('GMReturnY', ''); w('GMAuto', 0)
    w('Scale', string.format('%.3f', s)); w('LayoutName', best); w('LayoutMonitor', n); w('GM', 0)
    -- a launch from Setup has nothing to announce: this version's patch notes count as seen (Notes() in X2uiLayout.lua)
    w('NotesSeen', SKIN:GetVariable('Version') or '')
    if fresh then w('QLRows', 'default') end
    w('SlotX', round(mx + slx)); w('SlotY', round(my + sly)); w('SlotFromLayout', 1); w('OwnColumns', table.concat(own, '|'))
    -- every slot skin without a place of its own here follows the new slot the next time it opens (X2uiLayout.lua)
    local isOwn, follow = {}, {}
    for _, r in ipairs(own) do isOwn[r] = true end
    for _, r in ipairs(SLOTSKINS) do if not isOwn[r] and not mine(r) then follow[#follow + 1] = r end end
    w('SlotFollow', table.concat(follow, '|'))
    -- standard sizes first; Game Mode's saved copies (k .. 'Full' / k .. 'Game') are emptied too, or its next toggle would
    -- bring the old monitor's sizes back
    for k, v in pairs(DEFAULTS) do w(k, v); w(k .. 'Full', ''); w(k .. 'Game', '') end
    -- the slot stretched with its arrangement: every slot skin that opens in it takes its size
    for _, r in ipairs(follow) do
        if slw ~= 591 then w(SIZEVAR[r][1], slw) end
        if slh ~= 508 then w(SIZEVAR[r][2], slh) end
    end
    for _, it in ipairs(items) do if it[4] then for k, v in pairs(it[4]) do w(k, v) end end end
    -- EXTENDED panels the arrangement could not give Quick Launch's place to: two rows tall where they are
    for _, it in ipairs(items) do
        local rv = ROWVAR[it[1]]
        if rv and grow[rv[3]] then
            local h = (it[4] and it[4][rv[2]]) or DEFAULTS[rv[2]]
            if h < 300 then w(rv[2], math.max(2 * h + 10, 300)) end
        end
    end
    local wanted = {}
    for _, it in ipairs(items) do wanted[it[1]] = it end
    -- panels you placed keep the size you gave them
    for rel in pairs(X2User.PANELS) do if mine(rel) then X2User.applySize(rel) end end
    for _, rel in ipairs(EVERY) do
        if not wanted[rel] and not mine(rel) then SKIN:Bang('!DeactivateConfig', R .. rel) end
    end
    for _, it in ipairs(items) do
        local cfg = R .. it[1]
        if mine(it[1]) then
            SKIN:Bang('!ActivateConfig', cfg, it[1] .. '.ini')
        else
        SKIN:Bang('!ActivateConfig', cfg, it[1] .. '.ini')
        -- Keep On Screen off first: the skin is still its old monitor's size when it is moved (it only shrinks on the
        -- refresh below), and with it on Windows-edge clamping shoved anything that overhung the screen to the left
        SKIN:Bang('!KeepOnScreen', '0', cfg)
        -- Snap To Edges off too: Rainmeter pulls a skin onto a neighbour's edge when it is moved or resized near one,
        -- and with Windows display scaling (Rainmeter 5.0) its reach covers X2UI's 10 px gaps
        SKIN:Bang('!SnapEdges', '0', cfg)
        local px, py = round(mx + ox + it[2] * s), round(my + oy + it[3] * s)
        X2User.ours(it[1], px, py)
        SKIN:Bang('!Move', tostring(px), tostring(py), cfg)
        end
    end
    SKIN:Bang('!RefreshGroup', 'X2ui')
    if mode == 'game' then SKIN:Bang('[!Delay 1500][!CommandMeasure MeasureGameModeScript "Toggle()" "' .. R .. 'Master Control"]') end
    return best, s
end

return X2Deploy
