"""The Manual skin (X2UI 4.0.5): the user manual inside the suite, opened from Module Bay's MANUAL button.

A window centred on the suite's monitor and above every other window, like Module Bay and Patch Notes. CONTENTS down the
left lists every section; the text scrolls on the right, one String meter per section stacked inside a Container (the
first is moved with !SetOption, the rest follow it with relative Y). The scrollbar thumb, the section marked in CONTENTS and
PREVIOUS / NEXT are worked out from the sections' measured heights (Manual.lua). Everything is text and shapes: the
printed manual's screenshots are left out.

The text is manualsrc/manual.json: sections of blocks (p, h3, li, li2, row), with `code` and **bold** marked inline."""
import json
import os
import re
from rm import Ini, S, write_text
from common import skin_head, frame, CLOSE
import ui
from crit import add_vars
from bay import chip, CENTRE_LUA

W, H = 1160, 820
TOP, FOOT = 66, H - 62            # body between the header rule and the footer rule
TOC_X, TOC_W = 18, 280            # CONTENTS column
DIV_X = 314                       # rule between CONTENTS and the text
BOX_X = 330                       # the text
BOX_W = W - BOX_X - 36            # leaves room for the scrollbar
BOX_H = FOOT - TOP - 10
BAR_X = W - 24                    # scrollbar track
SEP = 28                          # space between sections


def load():
    here = os.path.dirname(os.path.abspath(__file__))
    return json.load(open(os.path.join(here, 'manualsrc', 'manual.json'), encoding='utf-8'))


def rx(s):
    return re.escape(s).replace('/', '\\/')


def section_text(o, part_line):
    """one section -> (Rainmeter text with #CRLF#, inline patterns)"""
    title = (o['t1'] + ' ' + o['t2']).strip()
    lines, heads, bold, code = [], [], [], []
    if part_line:
        lines.append(part_line)
    lines += [title, '']

    def plain(t):
        for c in re.findall(r'`([^`]+)`', t):
            code.append(c)
        for b in re.findall(r'\*\*(.+?)\*\*', t):
            bold.append(b.replace('`', ''))
        return t.replace('**', '').replace('`', '')

    def gap():
        if lines and lines[-1] != '':
            lines.append('')

    prev = None
    for kind, t in o['blocks']:
        if kind == 'h3':
            gap(); lines.append(plain(t).upper()); heads.append(plain(t).upper())
        elif kind == 'p':
            if prev in ('li', 'li2', 'row'): gap()
            lines.append(plain(t)); lines.append('')
        elif kind == 'li':
            lines.append('■  ' + plain(t))
        elif kind == 'li2':
            lines.append('        –  ' + plain(t))
        elif kind == 'row':
            cells = [plain(c) for c in t.split(' | ')]
            lines.append('■  ' + cells[0] + '  ·  ' + '  ·  '.join(cells[1:]))
        prev = kind
    while lines and lines[-1] == '':
        lines.pop()
    # a #word# would read as a variable: escaped (line by line, before the #CRLF# breaks go in), it shows as written
    text = '#CRLF#'.join(re.sub(r'#([^#\s]+)#', r'#*\1*#', ln) for ln in lines)

    pats = []
    if any(k == 'row' for k, _ in o['blocks']):
        rp = '(?m)^■  ([^\\r\\n·]{1,90}?)(?=  ·  )'
        pats += [(rp, 'Color | #ValueColor#'), (rp, 'Weight | 600')]
    if bold:
        bp = '(' + '|'.join(rx(b) for b in sorted(set(bold), key=lambda t: (-len(t), t))) + ')'
        pats += [(bp, 'Color | #ValueColor#'), (bp, 'Weight | 600')]
    if code:
        pats.append(('(' + '|'.join(rx(c) for c in sorted(set(code), key=lambda t: (-len(t), t))) + ')', 'Color | #TertiaryColor#'))
    t1, t2 = o['t1'].strip(), o['t2'].strip()
    tp = f'(?m)^({rx(title)})\\r?$'
    pats += [(tp, 'Size | ' + ui.pt(18)), (tp, 'Weight | 600'), (tp, f'CharacterSpacing | {S(2.4)} | {S(2.4)}'), (tp, 'Color | #HeaderColor#')]
    pats.append((f'(?m)^({rx(t1)})' + (f'(?= {rx(t2)}\\r?$)' if t2 else '\\r?$'), 'Color | #TitleColor#'))
    if part_line:
        pp = f'(?m)^({rx(part_line)})\\r?$'
        pats += [(pp, 'Color | #TitleColor#'), (pp, 'Size | ' + ui.pt(10)), (pp, f'CharacterSpacing | {S(2.2)} | {S(2.2)}')]
    if heads:
        hp = '(?m)^(' + '|'.join(rx(h) for h in dict.fromkeys(heads)) + ')\\r?$'
        pats += [(hp, 'Color | #TitleColor#'), (hp, 'Weight | 600'), (hp, f'CharacterSpacing | {S(2.2)} | {S(2.2)}')]
    pats += [('(?m)^(■)', 'Color | #TitleColor#'), ('(?m)^ +(–)', 'Color | #TitleColor#')]
    return text, pats


def build():
    from foundation import VERSION
    secs = load()
    n = len(secs)
    ini = Ini('X2UI Manual\nThe user manual, opened from Module Bay (MANUAL). Scroll the text, or click a section in CONTENTS to go to it.\n'
              'Built from manualsrc/manual.json (manual.py).')
    skin_head(ini, 'Manual', W, H, update=-1, rain=['OnRefreshAction=[!Delay 300][!CommandMeasure MeasureManual "Apply()"]'], extra_vars=['CClose=#ControlColor#', 'ThumbY=0', f'ThumbH={BOX_H}', 'ThumbHide=1'])
    frame(ini, W, H)
    ui.title(ini, 'X2UI', 'MANUAL')
    ui.header_icon(ini, 'IconClose', CLOSE, W - 18 - 13, 21, 'CClose', '[!DeactivateConfig]', 'Close', size=16)
    chip(ini, 'MeterVer', W - 18 - 34 - 10, 21, VERSION, '#ChipOnFill#', '#ChipOnText#', size=10)
    ui.rule(ini, 'HeadRule', 0, 51.5, W)

    # ---------------------------------------------------------------- CONTENTS
    v = []
    ini.sec('TocHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=CONTENTS', f'X={S(TOC_X)}', f'Y={S(TOP + 8)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(10)}', 'FontColor=#TitleColor#', f'InlineSetting=CharacterSpacing | {S(2.2)} | {S(2.2)}')
    parts = list(dict.fromkeys(o['part'] for o in secs))
    rows = n + len(parts)
    rh = min(18.0, (FOOT - 10 - (TOP + 26)) / rows)
    y = TOP + 26
    part_of = {}
    for i, o in enumerate(secs, 1):
        if i == 1 or o['part'] != secs[i - 2]['part']:
            k = parts.index(o['part']) + 1
            part_of[i] = f'PART {k}  ·  {o["part"].upper()}'
            ini.sec(f'TocPart{k}', 'Meter=String', 'MeterStyle=sLabel', f'Text=PART {k}  ·  {o["part"]}', f'X={S(TOC_X)}', f'Y={S(y + rh / 2)}',
                    'StringAlign=LeftCenter', f'FontSize={ui.pt(9)}', 'FontColor=#TitleColor#', f'InlineSetting=CharacterSpacing | {S(1.8)} | {S(1.8)}')
            y += rh
        title = (o['t1'] + ' ' + o['t2']).strip()
        ini.sec(f'Toc{i}', 'Meter=String', 'MeterStyle=sText', f'Text={i:02d}   {title}', f'X={S(TOC_X)}', f'Y={S(y)}',
                f'W={S(TOC_W)}', f'H={S(rh)}', 'ClipString=1', 'SolidColor=0,0,0,1', f'FontSize={ui.pt(10)}', f'FontColor=[#Toc{i}C]',
                'StringCase=Upper', 'DynamicVariables=1', 'InlinePattern=^(\\d+)', 'InlineSetting=Color | #TitleColor#',
                f'InlinePattern2=^\\d+   (.*)$', f'InlineSetting2=CharacterSpacing | {S(1.2)} | {S(1.2)}',
                f'LeftMouseUpAction=[!CommandMeasure MeasureManual "Go({i})"]', 'Group=Toc',
                f'MouseOverAction=[!CommandMeasure MeasureManual "Hover({i}, 1)"]', f'MouseLeaveAction=[!CommandMeasure MeasureManual "Hover({i}, 0)"]')
        v.append(f'Toc{i}C=#HeaderColor#')
        y += rh
    ini.sec('TocRule', 'Meter=Shape', f'Shape=Line {S(DIV_X + .5)},{S(TOP)},{S(DIV_X + .5)},{S(FOOT - 10)} | StrokeWidth {S(1)} | Stroke Color #RuleColor#')

    # ---------------------------------------------------------------- the text
    scroll = ['MouseScrollUpAction=[!CommandMeasure MeasureManual "Scroll(-1)"]', 'MouseScrollDownAction=[!CommandMeasure MeasureManual "Scroll(1)"]']
    # a container is never drawn; its alpha masks what it holds, so it is opaque
    ini.sec('MeterBox', 'Meter=Shape', f'X={S(BOX_X)}', f'Y={S(TOP)}', f'Shape=Rectangle 0,0,{S(BOX_W)},{S(BOX_H)} | Fill Color 255,255,255,255 | StrokeWidth 0',
            *scroll, comment='the text box: sections scroll inside it')
    for i, o in enumerate(secs, 1):
        text, pats = section_text(o, part_of.get(i))
        assert len(text) < 16000, (o['id'], len(text))
        inl = []
        for k, (p, st) in enumerate(pats, 1):
            sfx = '' if k == 1 else str(k)
            inl += [f'InlinePattern{sfx}={p}', f'InlineSetting{sfx}={st}']
        ini.sec(f'Sec{i}', 'Meter=String', 'MeterStyle=sText', 'Container=MeterBox', f'Text={text}', 'X=0',
                'Y=0' if i == 1 else f'Y={S(SEP)}R', f'W={S(BOX_W - 8)}', 'ClipString=2', f'FontSize={ui.pt(13)}', 'FontColor=#HeaderColor#',
                'Group=Sections', *scroll, *inl, comment=f'---------- {o["id"]}')
    # scrollbar: a faint track and a thumb sized to the share of the text in view
    ini.sec('Track', 'Meter=Shape', f'X={S(BAR_X)}', f'Y={S(TOP)}', f'Shape=Rectangle 0,0,{S(4)},{S(BOX_H)},{S(2)} | Fill Color #RuleColor# | StrokeWidth 0',
            'DynamicVariables=1', 'Hidden=#ThumbHide#', *scroll)
    ini.sec('Thumb', 'Meter=Shape', f'X={S(BAR_X)}', f'Y=({S(TOP)}+#ThumbY#)', 'Shape=Rectangle 0,0,' + S(4) + ',#ThumbH#,' + S(2) + ' | Fill Color #HeaderColor#,160 | StrokeWidth 0',
            'DynamicVariables=1', 'Hidden=#ThumbHide#', *scroll)

    # ---------------------------------------------------------------- footer
    ui.rule(ini, 'FootRule', 0, H - 62.5, W)
    bx = W - 18
    btns = []
    for name, text, act, lit in (('BtnClose', 'CLOSE', '[!DeactivateConfig]', True),
                                 ('BtnNext', 'NEXT', '[!CommandMeasure MeasureManual "Step(1)"]', False),
                                 ('BtnPrev', 'PREVIOUS', '[!CommandMeasure MeasureManual "Step(-1)"]', False)):
        w = ui.chip_w(text)
        bx -= w
        _, a = ui.button(ini, name, bx, H - 46, text, act, w=w, lit=lit)
        btns.append(a)
        if not lit:
            ui.set_key(ini, name + 'Text', 'FontColor', '#HeaderColor#')
        bx -= 10
    ini.sec('MeterHint', 'Meter=String', 'MeterStyle=sLabel', 'Text=SCROLL TO READ  ·  CLICK A SECTION IN CONTENTS TO GO TO IT',
            f'X={S(18)}', f'Y={S(H - 31)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(10)}', f'W={S(bx - 18 - 14)}', f'H={S(18)}', 'ClipString=1')
    ini.sec('MeasureManual', 'Measure=Script', 'ScriptFile=#@#Scripts\\Manual.lua', f'Sections={n}', f'BoxH={BOX_H}', f'WinW={W}', f'WinH={H}',
            comment='centres the window; scrolling, CONTENTS, the scrollbar, PREVIOUS / NEXT')
    add_vars(ini, v + btns)
    ini.write('Skins/Manual/Manual.ini')
    write_text('@Resources/Scripts/Manual.lua', MANUAL_LUA.replace('@CENTRE@\n', CENTRE_LUA))


MANUAL_LUA = r'''-- Manual.lua (X2UI 4): the Manual window (manual.py). Sections are the meters Sec1..SecN, stacked in a Container; the first
-- is moved with !SetOption and the rest follow it (relative Y). Offsets and the total height are measured from the meters.
local N, s, step, y, box, total, cur = 0, 1, 60, 0, 0, 0, 0
local offs = {}
local hov = 0
@CENTRE@
local function measure()
    local first = SKIN:GetMeter('Sec1'); if not first then return end
    local y0 = first:GetY()
    for i = 1, N do
        local m = SKIN:GetMeter('Sec' .. i)
        offs[i] = m and (m:GetY() - y0) or 0
    end
    local last = SKIN:GetMeter('Sec' .. N)
    total = (offs[N] or 0) + (last and last:GetH() or 0)
end
local function colour(i)
    if i < 1 or i > N then return end
    local c = (i == cur) and '#ValueColor#' or ((i == hov) and '#ControlActive#' or '#HeaderColor#')
    SKIN:Bang('!SetVariable', 'Toc' .. i .. 'C', c); SKIN:Bang('!UpdateMeter', 'Toc' .. i)
end
local function apply()
    measure()
    y = math.max(math.min(0, box - total), math.min(0, y))
    SKIN:Bang('!SetOption', 'Sec1', 'Y', tostring(math.floor(y)))
    -- the section at the top of the box: the last one that starts at or above it
    local c = 1
    for i = 1, N do if (offs[i] or 0) <= -y + 12 * s then c = i end end
    if c ~= cur then local was = cur; cur = c; colour(was); colour(cur) end
    if total > box + 1 then
        local th = math.max(30 * s, box * box / total)
        local ty = (-y) / (total - box) * (box - th)
        SKIN:Bang('!SetVariable', 'ThumbH', tostring(math.floor(th))); SKIN:Bang('!SetVariable', 'ThumbY', tostring(math.floor(ty)))
        SKIN:Bang('!SetVariable', 'ThumbHide', '0')
    else
        SKIN:Bang('!SetVariable', 'ThumbHide', '1')
    end
    SKIN:Bang('!UpdateMeterGroup', 'Sections'); SKIN:Bang('!UpdateMeter', 'Track'); SKIN:Bang('!UpdateMeter', 'Thumb')
    SKIN:Bang('!Redraw')
end
function Initialize()
    N = tonumber(SELF:GetOption('Sections', '0')) or 0
    s = tonumber(SKIN:ReplaceVariables('#Scale#')) or 1
    step = 60 * s
    box = (tonumber(SELF:GetOption('BoxH', '0')) or 0) * s
    centre()
end
function Scroll(d) y = y - (tonumber(d) or 0) * step; apply() end
function Go(i)
    measure()
    i = math.max(1, math.min(N, tonumber(i) or 1))
    y = -(offs[i] or 0); apply()
end
function Step(d) Go((cur > 0 and cur or 1) + (tonumber(d) or 0)) end
function Hover(i, on)
    i = tonumber(i) or 0
    local was = hov
    hov = (tonumber(on) == 1) and i or 0
    colour(was); colour(i); SKIN:Bang('!Redraw')
end
-- no timer (Update=-1): the meters have their sizes after the first draw, and OnRefreshAction calls Apply a moment later
function Apply() apply() end
function Update() return 0 end
'''
