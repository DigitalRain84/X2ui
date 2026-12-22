"""CPU and GPU panels (X2UI 4 design). Readings, auto-detect and core layout are handled by
@Resources\\Scripts\\X2uiPanels.lua, which these skins share with the previous version (same measure names)."""
import math, re
import os
from paths import ASSETS
from rm import Ini, S, E, write_text
from common import skin_head, ROOT, GEARSVG, vars_first
import ui
import idpage
from crit import add_vars
from panels import F, fix_key, fix_x

REG = ['Measure=Registry', 'RegHKey=HKEY_CURRENT_USER', 'RegKey=SOFTWARE\\HWiNFO64\\VSB']
TINT = '#GraphDown#,56'


def frame_h(ini, w, hexpr):
    ini.sec('MeasureFrostedGlass', 'Measure=Plugin', 'Plugin=FrostedGlass', 'Type=#Effect#', 'Corner=Round', 'BorderVisible=0', 'DarkMode=1', 'UpdateDivider=-1')
    ini.sec('MeterFrame', 'Meter=Shape',
            f'Shape=Rectangle {S(1)},{S(1)},{S(w - 2)},{F(f"{hexpr}-2")},{S(8)} | Fill Color #BGColor#,#Opacity# | StrokeWidth 0',
            f'Shape2=Rectangle {S(1)},{S(1)},{S(w - 2)},{F(f"{hexpr}-2")},{S(8)} | Fill Color #PanelColor#,120 | StrokeWidth {S(2)} | Stroke Color #FrameColor#',
            'DynamicVariables=1', 'UpdateDivider=-1')


def section_box(ini, name, x, y, w, hexpr):
    ini.sec(name, 'Meter=Shape', f'X={S(x)}', f'Y={S(y)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{S(w - 1)},{F(f"{hexpr}-1")},{S(6)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
            'DynamicVariables=1', 'UpdateDivider=-1')


# ---------------------------------------------------------------------------------------------- rings
def ring(ini, name, cx, cy, R, rsw, n, dot_r, d, frac, colvar, particle=None, group=None):
    """Cyclotron: thin track circle, n square dots on radius dot_r drawn as a dashed arc, lit from the top clockwise.
    frac: formula 0..1. Lit dots take the bars' colour sequence by position (ui.tickbar's zone edges 27/54/79 %): teal up
    to 54 % (the bars' first band, BarZone1, is the ring's unlit colour, so the ring starts in BarZone2), BarZone3 to 79 %,
    BarZone4 beyond. The last lit dot is TertiaryColor. particle: orbit-angle formula. colvar is no longer used."""
    step = 360 / n
    delta = math.degrees((d / 2) / dot_r)
    circ = 2 * math.pi * dot_r
    period = circ / n
    dash = f'StrokeDashes 1,{(period - d) / d:.4f} | StrokeDashCap Flat | StrokeStartCap Flat | StrokeEndCap Flat'

    def pt(theta):
        return (f'({F(f"{cx}+{dot_r}*Sin(({theta})*PI/180)")})', f'({F(f"{cy}-{dot_r}*Cos(({theta})*PI/180)")})')

    def arc(a0, a1, color, size_expr):
        x0, y0 = pt(a0); x1, y1 = pt(a1)
        return (f'Arc {x0},{y0},{x1},{y1},{S(dot_r)},{S(dot_r)},0,0,{size_expr} | Fill Color 0,0,0,0 | StrokeWidth {S(d)} | Stroke Color {color} | {dash}')
    lit = f'[{name}Dots]'
    ini.sec(f'{name}Dots', 'Measure=Calc', f'Formula=Clamp(Round(({frac})*{n}),1,{n})', 'DynamicVariables=1',
            *( [f'Group={group}'] if group else []))
    a0 = -delta
    opts = ['Meter=Shape', 'X=0', 'Y=0',
            f'Shape=Ellipse {S(cx)},{S(cy)},{S(R)} | Fill Color 0,0,0,0 | StrokeWidth {S(rsw)} | Stroke Color #BarZone1#',
            f'Shape2={arc(a0, a0 + 180, "#BarZone1#", 0)}',
            f'Shape3={arc(a0 + 180, a0 + 359.999, "#BarZone1#", 0)}',
            ]
    # one dashed arc per colour zone, each starting on its first dot so the dashes stay in phase (Shape4-6);
    # an empty zone is a zero-length arc, which draws nothing. Then the last lit dot on top (Shape7).
    e2, e3 = round(n * .54), round(n * .79)
    for z, (s0, s1, col) in enumerate(((0, e2, '#BarZone2#'), (e2, e3, '#BarZone3#'), (e3, n, '#BarZone4#'))):
        cnt = f'Clamp({lit}-{s0},0,{s1 - s0})'
        zspan = f'((Max({cnt},1)-1)*{step}+{2 * delta}*Min({cnt},1))'
        start = f'({a0 + s0 * step:.6f})'
        opts.append(f'Shape{4 + z}={arc(start, f"{start}+{zspan}", col, f"({zspan}>180?1:0)")}')
    opts.append(f'Shape7={arc(f"{a0}+({lit}-1)*{step}", f"{a0}+({lit}-1)*{step}+{2 * delta}", "#TertiaryColor#", 0)}')
    if particle:
        # orbiting particle with its two-step tail on the rim (as in X2ui 3), in the three theme primaries: lead Primary2, then Primary3 7 deg behind, Primary1 14 deg behind
        for k, (lag, rad, col) in enumerate(((14, 2.0, '#ThemePrimary1#'), (7, 2.9, '#ThemePrimary3#'), (0, 3.6, '#ThemePrimary2#'))):
            a = f'(({particle})-{lag})'
            px = F(f'{cx}+{R}*Sin(({a})*PI/180)'); py = F(f'{cy}-{R}*Cos(({a})*PI/180)')
            opts.append(f'Shape{8 + k}=Ellipse {px},{py},{S(rad)} | Fill Color {col} | StrokeWidth 0')
    ini.sec(name, *opts, 'DynamicVariables=1', *( [f'Group={group}'] if group else []))


def sup_unit(ini, name, value_meter, unit):
    """the unit of a big readout, small and pinned to the top-right corner of the number (follows its width)"""
    ini.sec(name, 'Meter=String', 'MeterStyle=sValue', f'Text={unit}', f'X=([{value_meter}:X]+[{value_meter}:W]+{S(2)})', f'Y=([{value_meter}:Y]+{S(13)})',
            f'FontSize={ui.pt(26)}', 'FontColor=#UnitColor#', 'DynamicVariables=1')


def ring_text(ini, name, cx, top, label, value_var, unit, max_var, big=True):
    """centre text of a big ring: label, value with unit, MAX line"""
    if big:
        ini.sec(f'{name}Label', 'Meter=String', 'MeterStyle=sLabel', f'Text={label}', f'X={S(cx)}', f'Y={S(top)}', 'StringAlign=Center',
                f'FontSize={ui.pt(15)}')
        ini.sec(f'{name}Value', 'Meter=String', 'MeterStyle=sValue', f'Text={value_var}', f'X={S(cx - 9)}', f'Y={S(top + 21)}', 'StringAlign=Center',
                f'FontSize={ui.pt(60)}')
        sup_unit(ini, f'{name}Unit', f'{name}Value', unit)
        ini.sec(f'{name}Max', 'Meter=String', 'MeterStyle=sText', f'Text=MAX {max_var}', f'X={S(cx)}', f'Y={S(top + 83)}', 'StringAlign=Center',
                f'FontSize={ui.pt(12)}', f'InlineSetting=CharacterSpacing | {S(0.5)} | {S(0.5)}', 'InlinePattern2=^MAX', 'InlineSetting2=Color | #UnitColor#')


def small_ring_block(ini, name, x, y, label, value_text, unit, max_text, frac, click=None):
    """110 px ring with the value inside, name and MAX to the right (mockup: RAM / SWAP / HOT SPOT / M-JUNC)"""
    cx, cy = x + 55, y + 55
    ring(ini, f'{name}Ring', cx, cy, 50, 3, 24, 42, 6, frac, f'{name}Col')
    ini.sec(f'{name}Value', 'Meter=String', 'MeterStyle=sValue', f'Text={value_text}{unit}', f'X={S(cx)}', f'Y={S(cy)}', 'StringAlign=CenterCenter',
            f'FontSize={ui.pt(26)}', *( [f'InlinePattern2={re.escape(unit)}$', 'InlineSetting2=Color | #UnitColor#'] if unit else
                                       ['InlinePattern2=[^0-9.\\-]+$', 'InlineSetting2=Color | #UnitColor#']),
            f'InlinePattern3={re.escape(unit) if unit else "[^0-9.\\-]+"}$', f'InlineSetting3=Size | {ui.pt(15)}')
    ini.sec(f'{name}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text={label}', f'X={S(x + 124)}', f'Y={S(y + 36)}', f'FontSize={ui.pt(15)}',
            )
    ini.sec(f'{name}Max', 'Meter=String', 'MeterStyle=sText', f'Text=MAX {max_text}', f'X={S(x + 124)}', f'Y={S(y + 59)}', f'FontSize={ui.pt(12)}',
            'InlinePattern2=^MAX', 'InlineSetting2=Color | #UnitColor#')


def graph(ini, name, measure, x, y, w, h, line='#GraphDown#', fill=TINT, autoscale=False, extra=()):
    ui.grid_backdrop(ini, name, measure, S(x + 1), F(y) if isinstance(y, str) else S(y + 1), S(w - 2), S(h - 2), extra=extra, path=autoscale,
                     aspect=(w - 2) / (h - 2) if isinstance(w, (int, float)) and isinstance(h, (int, float)) else None)
    ini.sec(f'{name}Hist', 'Meter=Histogram', f'MeasureName={measure}', f'X={S(x + 1)}', f'Y={F(y)}' if isinstance(y, str) else f'Y={S(y + 1)}',
            f'W={S(w - 2)}', f'H={S(h - 2)}', f'PrimaryColor={fill}', 'AntiAlias=1', 'DynamicVariables=1', *(['AutoScale=1'] if autoscale else []), *extra)
    ini.sec(f'{name}Line', 'Meter=Line', f'MeasureName={measure}', f'X={S(x + 1)}', f'Y={F(y)}' if isinstance(y, str) else f'Y={S(y + 1)}',
            f'W={S(w - 2)}', f'H={S(h - 2)}', f'LineColor={line}', f'LineWidth={S(1)}', 'AntiAlias=1', 'DynamicVariables=1',
            *(['AutoScale=1'] if autoscale else []), *extra)


def tile(ini, name, x, y, w, key, input_meas=None):
    """LOAD / CLOCK / POWER / VCORE style: name box, value box (unit top-right), graph box"""
    click = []   # readings are changed in the gear menu's EDIT SENSOR IDS page
    ui.box(ini, f'{name}NameBox', x, y, w, 26)
    ini.sec(f'{name}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text=#Lbl{key}#', f'X={S(x + w / 2)}', f'Y={S(y + 13)}', 'StringAlign=CenterCenter',
            f'FontSize={ui.pt(11)}', *click)
    ui.box(ini, f'{name}ValueBox', x, y + 31, w, 46)
    ini.sec(f'{name}Value', 'Meter=String', 'MeterStyle=sValue', f'Text=#Txt{key}#', f'X={S(x + w / 2)}', f'Y={S(y + 36.5)}', 'StringAlign=Center',
            f'FontSize={ui.pt(28)}')
    ini.sec(f'{name}Unit', 'Meter=String', 'MeterStyle=sUnit', f'Text=#Unit{key}#', f'X={S(x + w - 6)}', f'Y={S(y + 35)}', 'StringAlign=Right',
            f'FontSize={ui.pt(10)}', 'InlineSetting=CharacterSpacing | 0 | 0')
    ui.box(ini, f'{name}GraphBox', x, y + 82, w, 42)
    graph(ini, name, f'Measure{key}Graph', x, y + 82, w, 42)


def tile_compact(ini, name, x, y, w, key, input_meas=None):
    """GPU readout tile, half height: name box, value box (unit top-right), no graph"""
    click = []   # readings are changed in the gear menu's EDIT SENSOR IDS page
    ui.box(ini, f'{name}NameBox', x, y, w, 22)
    ini.sec(f'{name}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text=#Lbl{key}#', f'X={S(x + w / 2)}', f'Y={S(y + 11)}', 'StringAlign=CenterCenter',
            f'FontSize={ui.pt(10)}', f'W={S(w - 8)}', f'H={S(14)}', 'ClipString=1', *click)
    ui.box(ini, f'{name}ValueBox', x, y + 25, w, 34)
    ini.sec(f'{name}Value', 'Meter=String', 'MeterStyle=sValue', f'Text=#Txt{key}#', f'X={S(x + w / 2)}', f'Y={S(y + 27.5)}', 'StringAlign=Center',
            f'FontSize={ui.pt(21)}')
    ini.sec(f'{name}Unit', 'Meter=String', 'MeterStyle=sUnit', f'Text=#Unit{key}#', f'X={S(x + w - 5)}', f'Y={S(y + 28)}', 'StringAlign=Right',
            f'FontSize={ui.pt(9)}', 'InlineSetting=CharacterSpacing | 0 | 0')


# EDIT SENSOR IDS: the panel's readings are just READING 1, 2 ... (any kind of sensor can go in any of them, in panel order);
# the slots that drive the header chips keep their names and sit in their own column after a divider (idpage.add split=)
# numbered in panel order. CPU: the four tiles under the rings (LOAD, CLOCK, POWER, VCORE); the rings are Windows' own counters.
_CPU_READ = ['CPUStat0ID', 'CPUStat1ID', 'CPUStat2ID', 'CPUStat3ID']
_CPU_CHIP = ['CPUMultID', 'CPUiGPUID', 'CPUClockID']
# GPU: 1 the big ring, 2-3 the top and bottom medium rings, 4-11 the eight tiles under them (row by row), 12-23 the
# histogram modules on the right (row by row)
_GPU_READ = (['GPUStat1ID', 'GPUTemp2ID', 'GPUTemp3ID'] + [f'GPUStat{s}ID' for s in (7, 8, 9, 10, 17, 18, 19, 20)]
             + ['GPUTempID'] + [f'GPUStat{s}ID' for s in (2, 3, 4, 5, 6, 11, 12, 13, 14, 15, 16)])
_GPU_CHIP = ['GPUFpsPresID', 'GPUFpsDispID', 'GPULimPowerID', 'GPULimThermID', 'GPULimVoltID', 'GPULimMaxVID', 'GPULimUtilID', 'GPULimSLIID']
CPU_IDS = [(k, f'READING {i}') for i, k in enumerate(_CPU_READ, 1)] + [(k, idpage.caption(k)) for k in _CPU_CHIP]
GPU_IDS = [(k, f'READING {i}') for i, k in enumerate(_GPU_READ, 1)] + [(k, idpage.caption(k)) for k in _GPU_CHIP]


def hw_measures(ini, key, idvar, graph_max=None, peak=False):
    ini.sec(f'Measure{key}', *REG, f'RegValue=ValueRaw#{idvar}#')
    ini.sec(f'Measure{key}Label', *REG, f'RegValue=Label#{idvar}#', 'UpdateDivider=30')
    ini.sec(f'Measure{key}Unit', *REG, f'RegValue=Value#{idvar}#', 'UpdateDivider=30')
    if peak:
        ini.sec(f'Measure{key}Peak', 'Measure=Calc', f'Formula=Max(Measure{key}Peak,Measure{key})')
    if graph_max:
        ini.sec(f'Measure{key}Graph', 'Measure=Calc', f'Formula=Measure{key}', 'MinValue=0', f'MaxValue={graph_max}', 'DynamicVariables=1')


def header(ini, w, kind, name_meas, menu, wvar, hvar):
    ini.sec('MeterTitle', 'Meter=String', 'MeterStyle=sTitle', f'Text={kind} MONITORING',
            f'X={S(22 if kind == "CPU" else 20)}', f'Y={S(36)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(14)}',
            'InlinePattern2=^\\S+', 'InlineSetting2=Color | #TitleColor#')
    # the processor / graphics card name: a chip starting at the left edge of the right-hand section (mirrors the status chips)
    nx = 618 if kind == 'CPU' else 616
    ini.sec('MeterNameChip', 'Meter=Shape', f'X={S(nx)}', f'Y={S(21)}',
            f'Shape=Rectangle 0,0,([MeterNameText:W]+{S(28)}),{S(30)},{S(3)} | Fill Color #ChipOnFill# | StrokeWidth 0', 'DynamicVariables=1')
    ini.sec('MeterNameText', 'Meter=String', 'MeterStyle=sText', f'MeasureName={name_meas}', 'Text=%1', 'StringCase=Upper', f'X={S(nx + 14)}', f'Y={S(36)}',
            'StringAlign=LeftCenter', f'FontSize={ui.pt(12)}', 'FontWeight=600', 'FontColor=#TitleColor#', f'InlineSetting=CharacterSpacing | {S(0.75)} | {S(0.75)}')
    gx = w - 22 - 44 if kind == 'CPU' else w - 20 - 44
    ui.header_icon(ini, 'IconGear', GEARSVG, gx + 31, 36, 'CGear', '[!ToggleMeterGroup Menu][!UpdateMeterGroup Menu][!Redraw]', 'Settings',
                   size=18, box=30)
    # status chips, right-aligned before the gear; widths follow their text ([Meter:W])
    right = gx - 14
    ini.sec('MeterChip2Text', 'Meter=String', 'MeterStyle=sText', 'Text=#Chip2Text#', f'X={S(right - 14)}', f'Y={S(36)}', 'StringAlign=RightCenter',
            f'FontSize={ui.pt(12)}', 'FontWeight=600', 'FontColor=#Chip2Col#', f'InlineSetting=CharacterSpacing | {S(0.75)} | {S(0.75)}', 'Group=Chips')
    ini.sec('MeterChip1Text', 'Meter=String', 'MeterStyle=sText', 'Text=#Chip1Text#', f'X=({S(right - 14 - 28 - 10)}-[MeterChip2Text:W])', f'Y={S(36)}',
            'StringAlign=RightCenter', f'FontSize={ui.pt(12)}', 'FontWeight=600', 'FontColor=#Chip1Col#',
            f'InlineSetting=CharacterSpacing | {S(0.75)} | {S(0.75)}', 'Group=Chips')
    ini.sec('MeterChips', 'Meter=Shape', 'X=0', f'Y={S(21)}',
            f'Shape=Rectangle ({S(right)}-[MeterChip2Text:W]-{S(28)}),0,([MeterChip2Text:W]+{S(28)}),{S(30)},{S(3)} | Fill Color #Chip2Fill# | StrokeWidth 0',
            f'Shape2=Rectangle ({S(right - 10 - 28)}-[MeterChip2Text:W]-[MeterChip1Text:W]-{S(28)}),0,([MeterChip1Text:W]+{S(28)}),{S(30)},{S(3)} | Fill Color #Chip1Fill# | StrokeWidth 0',
            'DynamicVariables=1', 'Group=Chips')
    # chips are drawn under their text: move the shape before the text meters
    for k, l in enumerate(ini.lines):
        if l == '[MeterChips]':
            j = k
            while ini.lines[j] != '':
                j += 1
            block = ini.lines[k:j + 1]
            del ini.lines[k:j + 1]
            t = ini.lines.index('[MeterChip2Text]')
            ini.lines[t:t] = block
            break
    # SCANNING SENSORS while a scan runs: centred between the name chip and the status chips, over the right section
    ini.sec('MeterScanStatus', 'Meter=String', 'MeterStyle=sLabel', 'Text=#ScanStatus#',
            f'X=(([MeterNameChip:X]+[MeterNameChip:W]+{S(right - 10 - 28 - 28)}-[MeterChip2Text:W]-[MeterChip1Text:W])/2)',
            f'Y={S(36)}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(11)}', 'FontColor=#TertiaryColor#', 'DynamicVariables=1')
    # opens EDIT SENSOR IDS when a scan misses a reading (X2uiPanels.lua openIDs): the gear menu's own action
    ini.sec('MeasureOpenIDs', 'Measure=Calc', 'Formula=#IDOpenReq#', 'DynamicVariables=1', 'UpdateDivider=-1',
            'IfCondition=MeasureOpenIDs=1', 'IfConditionMode=1', f'IfTrueAction=[!SetVariable IDOpenReq 0]{menu[2][2]}')
    v = ui.gear_menu(ini, 1700, menu, wexpr=f'#{wvar}#', hexpr=f'#{hvar}#', h0=508)
    return v


CHIP_VARS = ['IDOpenReq=0', 'Chip1Text=', 'Chip2Text=', 'Chip1Fill=#ChipOffFill#', 'Chip2Fill=#ChipOffFill#', 'Chip1Col=#ChipOffText#', 'Chip2Col=#ChipOffText#']


# ============================================================================================== CPU cores
def big_cores(ini):
    """up to 16 cores: 8 x 2 tiles with T0 / T1 values and bars (mockup)"""
    cw, chh = E('#BCW#'), 108          # BCW: tile width, (1019 + extra width) / 8
    for k in range(16):
        col, row = k % 8, k // 8
        x, y = 635 + col * (cw + 1), 112 + row * (chh + 1)
        g = f'Group=Core{k} | BigCores'
        gs = f'Group=Core{k} | Core{k}SMT | BigCores'
        Y = lambda off: f'Y={S(y + off)}'
        lines = []
        if col < 7:
            lines.append(f'Line {S(x + cw + 0.5)},0,{S(x + cw + 0.5)},{S(chh)}')
        if row > 0:
            lines.append(f'Line {S(x - (0.5 if col else 0))},{S(-0.5)},{S(x + cw + (0.5 if col < 7 else 0))},{S(-0.5)}')
        ini.sec(f'MeterCore{k}Grid', 'Meter=Shape', 'X=0', Y(0), *[f'Shape{"" if i == 0 else i + 1}={l} | StrokeWidth {S(1)} | Stroke Color #RuleColor#'
                                                       for i, l in enumerate(lines)], 'DynamicVariables=1', g, comment=f'---------- core {k}')
        ini.sec(f'MeterCore{k}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text=CORE {k}', f'X={S(x + 10)}', Y(8), f'FontSize={ui.pt(11)}',
                'InlinePattern2=\\d+$', 'InlineSetting2=Color | #AccentColor#', g)
        ini.sec(f'MeterCore{k}T0', 'Meter=String', 'MeterStyle=sValue', f'MeasureName=MeasureCore{k}T0', 'NumOfDecimals=0', f'X={S(x + 10)}', Y(27),
                f'FontSize={ui.pt(28)}', g)
        ini.sec(f'MeterCore{k}T1', 'Meter=String', 'MeterStyle=sValue', f'MeasureName=MeasureCore{k}T1', 'NumOfDecimals=0', f'X={S(x + cw - 10)}',
                Y(27), 'StringAlign=Right', f'FontSize={ui.pt(28)}', gs)
        for t, yy in ((0, 67), (1, 85)):
            gg = g if t == 0 else gs
            ini.sec(f'MeterCore{k}T{t}Tag', 'Meter=String', 'MeterStyle=sLabel', f'Text=T{t}', f'X={S(x + 10)}', Y(yy), f'FontSize={ui.pt(10)}',
                    f'InlineSetting=CharacterSpacing | {S(0.5)} | {S(0.5)}', gg)
            ui.tickbar(ini, f'MeterCore{k}T{t}Bar', x + 32, y + yy + 2, cw - 42, 9, f'(Clamp([MeasureCore{k}T{t}],0,100)/100*{cw - 42}*#Scale#)',
                       group=gg[6:])


def small_cores(ini):
    """17-64 cores: 16 x 4 compact tiles in the same space: core number, busier thread's load, T0 and T1 bars"""
    cw, chh = E('#SCW#'), 54           # SCW: compact tile width, (1026 + extra width) / 16
    for k in range(64):
        col, row = k % 16, k // 16
        x, y = 635 + col * cw, 112 + row * (chh + 1)
        g = f'Group=CCore{k} | SmallCores'
        gs = f'Group=CCore{k} | CCore{k}SMT | SmallCores'
        lines = []
        if col < 15:
            lines.append(f'Line {S(x + cw - 0.5)},0,{S(x + cw - 0.5)},{S(chh)}')
        if row > 0:
            lines.append(f'Line {S(x)},{S(-0.5)},{S(x + cw)},{S(-0.5)}')
        ini.sec(f'MeterCC{k}Grid', 'Meter=Shape', 'X=0', f'Y={S(y)}', *[f'Shape{"" if i == 0 else i + 1}={l} | StrokeWidth {S(1)} | Stroke Color #RuleColor#'
                                                         for i, l in enumerate(lines)], 'DynamicVariables=1', g, 'Hidden=1',
                comment=f'---------- compact core {k}' if k == 0 else None)
        ini.sec(f'MeterCC{k}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text=C{k}', f'X={S(x + 6)}', f'Y={S(y + 6)}', f'FontSize={ui.pt(9.5)}',
                'InlinePattern2=\\d+$', 'InlineSetting2=Color | #AccentColor#', g, 'Hidden=1')
        ini.sec(f'MeterCC{k}Val', 'Meter=String', 'MeterStyle=sValue', f'MeasureName=MeasureCore{k}Max', 'NumOfDecimals=0', f'X={S(x + cw - 7)}',
                f'Y={S(y + 3)}', 'StringAlign=Right', f'FontSize={ui.pt(14)}', g, 'Hidden=1', f'ToolTipText=Core {k}: busier thread')
        for t, yy in ((0, 29), (1, 41)):
            gg = g if t == 0 else gs
            ui.tickbar(ini, f'MeterCC{k}T{t}Bar', x + 6, y + yy, cw - 13, 7, f'(Clamp([MeasureCore{k}T{t}],0,100)/100*{cw - 13:.2f}*#Scale#)',
                       group=gg[6:], hidden=1)


def thread_plot(ini, name, k, x, y, w, h, group, tip=False):
    """THREAD PLOT: one histogram per core, its two threads drawn over each other (T0 and T1, 0-100 %). Where both are
    busy the shared part takes BothColor, so a core with one busy thread and one idle one is easy to spot."""
    ini.sec(name, 'Meter=Histogram', f'MeasureName=MeasureCore{k}T0', f'MeasureName2=MeasureCore{k}T1', f'X={S(x)}', f'Y={S(y)}',
            f'W={S(w)}', f'H={S(h)}', 'PrimaryColor=#GraphDown#,150', 'SecondaryColor=#GraphUp#,110', 'BothColor=#GraphDown#,235',
            'AntiAlias=0', 'DynamicVariables=1', group, 'Hidden=1', *([f'ToolTipText=Core {k}: threads T0 and T1'] if tip else []))


def core_strip(ini, XW, XH):
    """under the core tiles: one reading per core, same columns as the tiles. Up to 16 cores: 8 x 2 cells (core number,
    value, bar); 17-64: 16 x 4 cells (value and bar; hover for the core). The grid and core numbers follow the core tiles;
    the values (groups CXVB<k> / CXVS<k>) and the THREAD PLOT histograms (CXPB<k> / CXPS<k>) are shown by X2uiPanels.lua
    for the chosen mode, so the tiles' group bangs never show both."""
    ini.sec('MeterCXHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=#CXHead#', f'X={S(635)}', f'Y={S(339)}', f'FontSize={ui.pt(11)}', 'DynamicVariables=1')
    ini.sec('MeterCXPeak', 'Meter=String', 'MeterStyle=sLabel', 'Text=#CXPeak#', f'X={S(1661 + XW)}', f'Y={S(339)}', 'StringAlign=Right', f'FontSize={ui.pt(11)}',
            'FontColor=#UnitColor#', 'DynamicVariables=1')
    ini.sec('MeterCXBox', 'Meter=Shape', f'X={S(635)}', f'Y={S(357)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{S(1025 + XW)},{S(119 + XH)},{S(4)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color #BoxColor#', 'DynamicVariables=1')
    # up to 16 cores
    cw, rh = E('#BCW#'), E('((119+#XH#)/2)')
    for k in range(16):
        col, row = k % 8, k // 8
        x, y = 635 + col * (cw + 1), 357 + row * rh
        g = f'Group=Core{k} | BigCores'
        lines = []
        if col < 7:
            lines.append(f'Line {S(x + cw + 0.5)},{S(6)},{S(x + cw + 0.5)},({S(rh)}-{S(6)})')
        if row > 0:
            lines.append(f'Line {S(x + (6 if col == 0 else 0))},0,{S(x + cw - (6 if col == 7 else 0))},0')
        ini.sec(f'MeterCX{k}Grid', 'Meter=Shape', 'X=0', f'Y={S(y)}', *[f'Shape{"" if i == 0 else i + 1}={l} | StrokeWidth {S(1)} | Stroke Color #RuleColor#'
                                                       for i, l in enumerate(lines)], 'DynamicVariables=1', g, comment=f'---------- strip, core {k}')
        ini.sec(f'MeterCX{k}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text=C{k}', f'X={S(x + 10)}', f'Y={S(y + 7)}', f'FontSize={ui.pt(10)}',
                'InlinePattern2=\\d+$', 'InlineSetting2=Color | #AccentColor#', g)
        gv = f'Group=CXVB{k}'
        ini.sec(f'MeterCX{k}Val', 'Meter=String', 'MeterStyle=sValue', f'Text=#CXV{k}#', f'X={S(x + cw - 20)}', f'Y={S(y + rh / 2 - 2)}',
                'StringAlign=RightCenter', f'FontSize={ui.pt(17)}', 'DynamicVariables=1', gv, 'Hidden=1')
        ini.sec(f'MeterCX{k}Unit', 'Meter=String', 'MeterStyle=sUnit', 'Text=#CXUnit#', f'X={S(x + cw - 18)}', f'Y={S(y + rh / 2 - 6)}',
                'StringAlign=LeftCenter', f'FontSize={ui.pt(9)}', 'DynamicVariables=1', gv, 'Hidden=1')
        ui.tickbar(ini, f'MeterCX{k}Bar', x + 10, y + rh - 14, cw - 20, 6, f'(#CXF{k}#*{cw - 20}*#Scale#)', group=gv[6:], hidden=1)
        thread_plot(ini, f'MeterCX{k}Plot', k, x + 10, y + 21, cw - 20, rh - 27, f'Group=CXPB{k}')
    # 17-64 cores
    cw, rh = E('#SCW#'), E('((119+#XH#)/4)')
    for k in range(64):
        col, row = k % 16, k // 16
        x, y = 635 + col * cw, 357 + row * rh
        g = f'Group=CXVS{k}'
        ini.sec(f'MeterCXC{k}Val', 'Meter=String', 'MeterStyle=sValue', f'Text=#CXV{k}#', f'X={S(x + cw / 2)}', f'Y={S(y + rh / 2 - 3)}',
                'StringAlign=CenterCenter', f'FontSize={ui.pt(11)}', 'DynamicVariables=1', g, 'Hidden=1', f'ToolTipText=Core {k}',
                comment='---------- strip, compact cells' if k == 0 else None)
        ui.tickbar(ini, f'MeterCXC{k}Bar', x + 6, y + rh - 7, cw - 12, 3, f'(#CXF{k}#*{cw - 12}*#Scale#)', group=g[6:], hidden=1)
        thread_plot(ini, f'MeterCXC{k}Plot', k, x + 4, y + 4, cw - 8, rh - 8, f'Group=CXPS{k}', tip=True)


# ============================================================================================== CPU
def cpu():
    XW, XH = E('#XW#'), E('#XH#')     # extra width / height over the designed 1700 x 508 (Resize mode, CPUW / CPUH)
    LY = E('(#XH#/2)')                # the ring block sits in the middle of the extra height
    W = 1700 + XW
    ini = Ini('X2UI CPU\nTotal load, RAM and swap cyclotrons, four HWiNFO readouts with graphs, every core (T0/T1), and a strip with the VID or temperature of every core.\n'
              'Status chips: multiplier and integrated graphics. Readings are auto-detected from HWiNFO (gear > AUTO-DETECT);\n'
              'readings are changed in the gear menu (EDIT SENSOR IDS). Shared logic: @Resources\\Scripts\\X2uiPanels.lua.')
    skin_head(ini, 'CPU', 1700, 508,
              extra_vars=['PanelMode=CPU', 'CPUCycloMin=30', 'CPUCycloMax=95', 'CycloMotion=1', 'Deg=°', 'CGear=#ControlColor#',
                          'CPUThreads=0', 'CPUSMTCores=0', 'CPUTempID=', 'CPUTemp2ID=', 'CPUTemp3ID=', 'CPUStat0ID=', 'CPUStat1ID=', 'CPUStat2ID=',
                          'CPUStat3ID=', 'CPUMultID=', 'CPUiGPUID=', 'CPUFreqID=', 'CPUClockID=#CPUFreqID#', '@Include5=#@#UserSensorInput.inc', 'IGPUName=',
                          'XW=(Max(#CPUW#,1500)-1700)', 'XH=(Max(#CPUH#,508)-508)', 'BCW=((1019+#XW#)/8)', 'SCW=((1026+#XW#)/16)'])
    vars_first(ini, ['; panel size (Resize mode writes CPUW / CPUH to Variables.inc; these are the defaults)', 'CPUW=1700', 'CPUH=508',
                     '; strip under the cores: VID, TEMP or PLOT (the CORE VID / CORE TEMP / THREAD PLOT chips write it to Variables.inc)', 'CPUCoreMode=VID'])
    frame_h(ini, W, '(508+#XH#)')
    # ---------------- measures
    ini.sec('MeasureCPUName', 'Measure=Registry', 'RegHKey=HKEY_LOCAL_MACHINE', 'RegKey=HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0',
            'RegValue=ProcessorNameString', 'RegExpSubstitute=1',
            'Substitute="\\((R|TM)\\)":"","\\s+CPU\\b":""," @.*$":"","\\s+\\d+-Core\\b":"","\\s+Processor\\b":"","^\\d+(th|nd|rd|st) Gen\\s+":"","\\s+with .*$":"","\\s{2,}":" ","^\\s+|\\s+$":""',
            'UpdateDivider=-1')
    ini.sec('MeasureCPULoad', 'Measure=CPU', 'Processor=0')
    ini.sec('MeasureCPULoadPeak', 'Measure=Calc', 'Formula=Max(MeasureCPULoadPeak,MeasureCPULoad)')
    ini.sec('MeasureOrbit', 'Measure=Calc', 'Formula=(MeasureOrbit+#CycloMotion#*(8+28*MeasureCPULoad/100))%360', 'DynamicVariables=1')
    ini.sec('MeasureRAMUsed', 'Measure=PhysicalMemory')
    ini.sec('MeasureRAMTotal', 'Measure=PhysicalMemory', 'Total=1', 'UpdateDivider=-1')
    ini.sec('MeasureRAM', 'Measure=Calc', 'Formula=MeasureRAMTotal > 0 ? MeasureRAMUsed / MeasureRAMTotal * 100 : 0')
    ini.sec('MeasureRAMPeak', 'Measure=Calc', 'Formula=Max(MeasureRAMPeak,MeasureRAM)')
    ini.sec('MeasureSwapUsed', 'Measure=SwapMemory')
    ini.sec('MeasureSwapTotal', 'Measure=SwapMemory', 'Total=1', 'UpdateDivider=30')
    ini.sec('MeasureSwap', 'Measure=Calc', 'Formula=MeasureSwapTotal > 0 ? MeasureSwapUsed / MeasureSwapTotal * 100 : 0')
    ini.sec('MeasureSwapPeak', 'Measure=Calc', 'Formula=Max(MeasureSwapPeak,MeasureSwap)')
    for k in range(64):
        ini.sec(f'MeasureCore{k}T0', 'Measure=CPU', f'Processor=(Clamp(({k}<#CPUSMTCores#?{2 * k + 1}:#CPUSMTCores#+{k + 1}),0,#CPUThreads#))',
                f'Group=CoreM{k}', comment=f'core {k}: first thread (cores with two threads come first as T0/T1 pairs)' if k == 0 else None)
        ini.sec(f'MeasureCore{k}T1', 'Measure=CPU', f'Processor=(Clamp({2 * k + 2},0,#CPUThreads#))', f'Group=CoreM{k} | CoreM{k}T1')
        ini.sec(f'MeasureCore{k}Max', 'Measure=Calc', f'Formula=Max(MeasureCore{k}T0,MeasureCore{k}T1)', f'Group=CoreM{k}')
    ini.sec('MeasureIGPU', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -Command "Get-CimInstance Win32_VideoController | Where-Object { $_.Status -eq \'OK\' -and $_.Name -match \'Radeon\\(TM\\) Graphics|Radeon Graphics|UHD Graphics|Iris|Intel\\(R\\) (HD|Arc) Graphics|Intel\\(R\\) Graphics|Vega \\d\' } | Select-Object -First 1 -ExpandProperty Name"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=20000', 'RegExpSubstitute=1', 'Substitute="[\\r\\n]+":""',
            'FinishAction=[!SetVariable IGPUName "[MeasureIGPU]"]', comment='integrated graphics present and running (for the iGPU chip): checked once at load')
    ini.sec('MeasureIGPUOnLoad', 'Measure=Calc', 'Formula=1', 'UpdateDivider=-1', 'OnUpdateAction=[!CommandMeasure MeasureIGPU "Run"]')
    for s in range(4):
        hw_measures(ini, f'CPUStat{s}', f'CPUStat{s}ID', graph_max=f'#MaxCPUStat{s}#')
    for key, idv in [('CPUMult', 'CPUMultID'), ('CPUiGPU', 'CPUiGPUID'), ('CPUClock', 'CPUClockID')]:
        ini.sec(f'Measure{key}', *REG, f'RegValue=ValueRaw#{idv}#', comment='status chip reading' if key == 'CPUMult' else None)
    ini.sec('MeasureSensorScan', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\X2ui-SensorList.ps1"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=30000', 'FinishAction=[!CommandMeasure MeasurePanelScript "ScanDone()"]')
    for k in range(64):
        ini.sec(f'MeasureCX{k}', *REG, f'RegValue=ValueRaw#CX{k}#', 'DynamicVariables=1', f'Group=CoreM{k} | CoreX',
                comment='per-core strip: core VID or core temperature (X2uiPanels.lua points CX<k> at the HWiNFO reading)' if k == 0 else None)
    guard_measures(ini, GUARD_IDS['CPU'])
    ini.sec('MeasurePanelScript', 'Measure=Script', 'ScriptFile=#@#Scripts\\X2uiPanels.lua',
            comment='formats readings, scales graphs, hides cores this CPU does not have, sets the chips, runs auto-detect')

    # ---------------- header + sections
    menu = [('BtnDetect', 'AUTO-DETECT SENSORS', '[!CommandMeasure MeasurePanelScript "Scan(true)"]'),
            ('BtnMotion', 'CYCLOTRON MOTION: #MotionText#', '[!CommandMeasure MeasurePanelScript "ToggleMotion()"]'),
            ('BtnFile', 'EDIT SENSOR IDS', idpage.open_action(CPU_IDS))]
    section_box(ini, 'MeterLeftBox', 22, 70, 580, '(420+#XH#)')
    section_box(ini, 'MeterRightBox', 618, 70, 1060 + XW, '(420+#XH#)')
    # big ring: total CPU
    ring(ini, 'RingCPU', 164, 208 + LY, 118, 4, 36, 102, 9, '[MeasureCPULoad]/100', 'CPUCol', particle='[MeasureOrbit]')
    ini.sec('RingCPULabel', 'Meter=String', 'MeterStyle=sLabel', 'Text=TOTAL CPU', f'X={S(164)}', f'Y={S(159 + LY)}', 'StringAlign=Center', f'FontSize={ui.pt(15)}')
    ini.sec('RingCPUValue', 'Meter=String', 'MeterStyle=sValue', 'MeasureName=MeasureCPULoad', 'NumOfDecimals=0', 'Text=%1', f'X={S(164 - 9)}', f'Y={S(180 + LY)}',
            'StringAlign=Center', f'FontSize={ui.pt(60)}')
    sup_unit(ini, 'RingCPUUnit', 'RingCPUValue', '%')
    ini.sec('RingCPUMax', 'Meter=String', 'MeterStyle=sText', 'MeasureName=MeasureCPULoadPeak', 'NumOfDecimals=0', 'Text=MAX %1%', f'X={S(164)}', f'Y={S(242 + LY)}',
            'StringAlign=Center', f'FontSize={ui.pt(12)}', f'InlineSetting=CharacterSpacing | {S(0.5)} | {S(0.5)}', 'InlinePattern2=^MAX', 'InlineSetting2=Color | #UnitColor#')
    # RAM / SWAP
    for name, y, meas, lab in [('RAM', 89.5, 'MeasureRAM', 'RAM'), ('Swap', 216.5, 'MeasureSwap', 'SWAP')]:
        small_ring_block(ini, name, 307, y + LY, lab, f'[{meas}:0]', '%', f'[{meas}Peak:0]%', f'[{meas}]/100')
    ini.lines += []
    ui.rule(ini, 'MeterRingRule', 307, 208 + LY, 278)
    # readouts
    for s, x in enumerate([39, 177.5, 316, 454.5]):
        tile(ini, f'Tile{s}', x, 345 + XH, 130.5, f'CPUStat{s}')
    # cores header
    ini.sec('MeterCoresHead', 'Meter=String', 'MeterStyle=sLabel', 'Text=CORES [#Cores]  ·  THREADS #CPUThreads#', f'X={S(635)}', f'Y={S(83)}',
            f'FontSize={ui.pt(11)}', 'InlinePattern2=^CORES', 'InlineSetting2=Color | #AccentColor#', 'InlinePattern3=THREADS',
            'InlineSetting3=Color | #TertiaryColor#', 'InlinePattern4=\\d+', 'InlineSetting4=Color | #ValueColor#')
    ini.sec('MeterTLegend', 'Meter=String', 'MeterStyle=sLabel', 'Text=T0 | T1 %', f'X={S(1661 + XW)}', f'Y={S(83)}', 'StringAlign=Right', f'FontSize={ui.pt(11)}',
            'InlinePattern2=[|%]', 'InlineSetting2=Color | #UnitColor#')
    ui.rule(ini, 'MeterCoresRule', 635, 101.5, 1026 + XW)
    big_cores(ini)
    small_cores(ini)
    # per-core strip (instead of a total-load history, which the ring and core tiles already show): every core's VID or
    # temperature, laid out under its core tile; the CORE VID / CORE TEMP chip in the header swaps the two
    core_strip(ini, XW, XH)
    v = header(ini, W, 'CPU', 'MeasureCPUName', menu, 'CPUW', 'CPUH')
    # the strip's two chips: fixed width, right edge above the left section's right edge, opposite the CPU name chip;
    # the lit one is what the strip shows, click the other to swap
    CW, GAP = 116, 8
    CHIPS = [('Vid', 'CORE VID', 'VID'), ('Tmp', 'CORE TEMP', 'TEMP'), ('Plt', 'THREAD PLOT', 'PLOT')]
    for i, (key, label, mode) in enumerate(CHIPS):
        x0 = 602 - CW - (len(CHIPS) - 1 - i) * (CW + GAP)
        ini.sec(f'MeterCX{key}Chip', 'Meter=Shape', f'X={S(x0)}', f'Y={S(21)}',
                f'Shape=Rectangle 0,0,{S(CW)},{S(30)},{S(3)} | Fill Color #CX{key}Fill# | StrokeWidth 0', 'DynamicVariables=1',
                f'LeftMouseUpAction=[!CommandMeasure MeasurePanelScript "SetCoreMode(\'{mode}\')"]',
                f'MouseOverAction=[!CommandMeasure MeasurePanelScript "CoreChipHover(\'{mode}\', true)"]',
                f'MouseLeaveAction=[!CommandMeasure MeasurePanelScript "CoreChipHover(\'{mode}\', false)"]')
        ini.sec(f'MeterCX{key}Text', 'Meter=String', 'MeterStyle=sText', f'Text={label}', f'X={S(x0 + CW / 2)}', f'Y={S(36)}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(12)}', 'FontWeight=600', f'FontColor=#CX{key}Col#', f'InlineSetting=CharacterSpacing | {S(0.75)} | {S(0.75)}', 'DynamicVariables=1')
    add_vars(ini, v + CHIP_VARS + ['Cores=0', 'CXVidFill=#ChipOnFill#', 'CXVidCol=#ControlColor#', 'CXTmpFill=#ChipOffFill#', 'CXTmpCol=#ChipOffText#', 'CXPltFill=#ChipOffFill#', 'CXPltCol=#ChipOffText#', 'CXHead=CORE VID', 'CXUnit=V', 'CXPeak=']
             + [f'CX{k}=' for k in range(64)] + [f'CXV{k}=--' for k in range(64)] + [f'CXF{k}=0' for k in range(64)] + [ 'CPUCol=#BarZone2#', 'RAMCol=#BarZone2#', 'SwapCol=#BarZone2#', 'ScanStatus=', 'MotionText=ON']
             + [f'{a}CPUStat{s}={b}' for s in range(4) for a, b in [('Lbl', ''), ('Txt', '--'), ('Unit', ''), ('Peak', ''), ('Max', '100')]])
    idpage.add(ini, CPU_IDS, 'CPUW', 'CPUH', 1700, 508, top=58, split=len(_CPU_READ), on_save=saved_hook(CPU_IDS))
    ini.write('Skins/CPU/CPU.ini')


# ============================================================================================== GPU
def gpu():
    XW, XH = E('#XW#'), E('#XH#')     # extra width / height over the designed 1700 x 508 (Resize mode, GPUW / GPUH)
    LY, HY = E('(#XH#/2)'), E('(#XH#/2)')   # ring block centring / extra height for each row of graph modules
    W = 1700 + XW
    ini = Ini('X2UI GPU\nLoad cyclotron, hot spot and memory-junction cyclotrons, eight readout tiles and twelve graph modules, all from HWiNFO.\n'
              'Status chips: frame generation (displayed vs presented frame rate) and the active performance limiter.\n'
              'Shared logic: @Resources\\Scripts\\X2uiPanels.lua. Readings are changed in the gear menu (EDIT SENSOR IDS).')
    skin_head(ini, 'GPU', 1700, 508,
              extra_vars=['PanelMode=GPU', 'GPUCycloMin=30', 'GPUCycloMax=90', 'CycloMotion=1', 'Deg=°', 'CGear=#ControlColor#',
                          'GPUTempID=', 'GPUTemp2ID=', 'GPUTemp3ID=', *[f'GPUStat{s}ID=' for s in range(1, 21)],
                          'GPUFpsPresID=', 'GPUFpsDispID=', 'GPULimPowerID=', 'GPULimThermID=', 'GPULimVoltID=', 'GPULimMaxVID=', 'GPULimUtilID=', 'GPULimSLIID=',
                          'GPUSource=', 'GPUHaveD=', 'GPUHaveI=', 'GpuDFill=#ChipOnFill#', 'GpuDCol=#ControlColor#', 'GpuIFill=#ChipOffFill#', 'GpuICol=#ChipOffText#',
                          '@Include5=#@#UserSensorInput.inc', 'XW=(Max(#GPUW#,1500)-1700)', 'XH=(Max(#GPUH#,508)-508)',
                          'MW=((1030-3*16+#XW#)/4)'])
    vars_first(ini, ['; panel size (Resize mode writes GPUW / GPUH to Variables.inc; these are the defaults)', 'GPUW=1700', 'GPUH=508'])
    frame_h(ini, W, '(508+#XH#)')
    ini.sec('MeasureGPUName', *REG, 'RegValue=Sensor#GPUStat1ID#', 'RegExpSubstitute=1',
            'Substitute="^.*?:\\s*":"","\\[.*?\\]":"","(?i)\\b(NVIDIA|AMD|ATI|Intel\\(R\\))\\s+":"","(?i)^GeForce":"NVIDIA GeForce","(?i)^Radeon":"AMD Radeon",":.*$":"","\\s{2,}":" ","^\\s+|\\s+$":""',
            'UpdateDivider=30')
    for t in ['GPUTemp', 'GPUTemp2', 'GPUTemp3']:
        hw_measures(ini, t, f'{t}ID', peak=True)
    ini.sec('MeasureGPUTempGraph', 'Measure=Calc', 'Formula=MeasureGPUTemp', 'MinValue=0', 'MaxValue=100')
    for s in range(1, 21):
        hw_measures(ini, f'GPUStat{s}', f'GPUStat{s}ID', graph_max=f'#MaxGPUStat{s}#')
    ini.sec('MeasureGPULoadPeak', 'Measure=Calc', 'Formula=Max(MeasureGPULoadPeak,MeasureGPUStat1)')
    ini.sec('MeasureOrbit', 'Measure=Calc', 'Formula=(MeasureOrbit+#CycloMotion#*(8+28*Clamp(MeasureGPUStat1,0,100)/100))%360', 'DynamicVariables=1')
    for key in ['GPUFpsPres', 'GPUFpsDisp', 'GPULimPower', 'GPULimTherm', 'GPULimVolt', 'GPULimMaxV', 'GPULimUtil', 'GPULimSLI']:
        # the limiters are Yes / No readings: read as HWiNFO's text (Value), which is "Yes" or "No" whatever the raw value holds
        reg = 'Value' if key.startswith('GPULim') else 'ValueRaw'
        ini.sec(f'Measure{key}', *REG, f'RegValue={reg}#{key}ID#', comment='status chip readings' if key == 'GPUFpsPres' else None)
    # eight compact readout tiles in two rows of four (name + value; the graphs are in the modules on the right)
    tiles_x = [37, 175.5, 314, 452.5]
    tiles = [(s, tiles_x[i % 4], 337 + (i // 4) * 64) for i, s in enumerate([7, 8, 9, 10, 17, 18, 19, 20])]
    # twelve graph modules, four across and three down
    mods = [('GPUTemp', 'GPUTempID')] + [(f'GPUStat{s}', f'GPUStat{s}ID') for s in (2, 3, 4, 5, 6, 11, 12, 13, 14, 15, 16)]
    MW = E('#MW#')                    # module width: (982 + extra width) / 4
    MY3 = E('(#XH#/3)')               # each row takes a third of the extra height
    mx = [633 + k * (MW + 16) for k in range(4)]
    my = [81 + r * (133 + MY3) for r in range(3)]
    ini.sec('MeasureSensorScan', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\X2ui-SensorList.ps1"',
            'State=Hide', 'OutputType=UTF8', 'Timeout=30000', 'FinishAction=[!CommandMeasure MeasurePanelScript "ScanDone()"]')
    guard_measures(ini, GUARD_IDS['GPU'])
    ini.sec('MeasurePanelScript', 'Measure=Script', 'ScriptFile=#@#Scripts\\X2uiPanels.lua')

    menu = [('BtnDetect', 'AUTO-DETECT SENSORS', '[!CommandMeasure MeasurePanelScript "Scan(true)"]'),
            ('BtnMotion', 'CYCLOTRON MOTION: #MotionText#', '[!CommandMeasure MeasurePanelScript "ToggleMotion()"]'),
            ('BtnFile', 'EDIT SENSOR IDS', idpage.open_action(GPU_IDS))]
    section_box(ini, 'MeterLeftBox', 20, 68, 580, '(424+#XH#)')
    section_box(ini, 'MeterRightBox', 616, 68, 1064 + XW, '(424+#XH#)')
    # dGPU / iGPU chips over the left section's right edge: the graphics this panel shows (X2uiPanels.lua gpuChips)
    for k, word, x in (('D', 'dGPU', 600 - 68 - 10 - 68), ('I', 'iGPU', 600 - 68)):
        act = f'[!CommandMeasure MeasurePanelScript "SetGpuSource(\'{word.lower()}\')"]'
        ini.sec(f'MeterGpu{k}Chip', 'Meter=Shape', f'X={S(x)}', f'Y={S(21)}',
                f'Shape=Rectangle 0,0,{S(68)},{S(30)},{S(3)} | Fill Color #Gpu{k}Fill# | StrokeWidth 0', 'DynamicVariables=1', 'Group=GpuChips',
                f'LeftMouseUpAction={act}',
                f'MouseOverAction=[!CommandMeasure MeasurePanelScript "GpuChipHover(\'{k}\', true)"]',
                f'MouseLeaveAction=[!CommandMeasure MeasurePanelScript "GpuChipHover(\'{k}\', false)"]')
        ini.sec(f'MeterGpu{k}Text', 'Meter=String', 'MeterStyle=sText', f'Text={word}', f'X={S(x + 34)}', f'Y={S(36)}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(12)}', 'FontWeight=600', f'FontColor=#Gpu{k}Col#', f'InlineSetting=CharacterSpacing | {S(0.75)} | {S(0.75)}',
                'DynamicVariables=1', 'Group=GpuChips')
    ring(ini, 'RingLoad', 162, 206 + LY, 118, 4, 36, 102, 9, 'Clamp([MeasureGPUStat1]/Max(#MaxGPUStat1#,0.001),0,1)', 'LoadCol', particle='[MeasureOrbit]')
    ini.sec('RingLoadLabel', 'Meter=String', 'MeterStyle=sLabel', 'Text=#LblGPUStat1#', f'X={S(162)}', f'Y={S(157 + LY)}', 'StringAlign=Center', f'FontSize={ui.pt(15)}')
    ini.sec('RingLoadValue', 'Meter=String', 'MeterStyle=sValue', 'Text=#TxtGPUStat1#', f'X={S(162 - 9)}', f'Y={S(178 + LY)}', 'StringAlign=Center', f'FontSize={ui.pt(60)}')
    sup_unit(ini, 'RingLoadUnit', 'RingLoadValue', '#SfxGPUStat1#')
    ini.sec('RingLoadMax', 'Meter=String', 'MeterStyle=sText', 'Text=MAX #PeakGPUStat1##SfxGPUStat1#', f'X={S(162)}', f'Y={S(240 + LY)}', 'StringAlign=Center',
            f'FontSize={ui.pt(12)}', f'InlineSetting=CharacterSpacing | {S(0.5)} | {S(0.5)}', 'InlinePattern2=^MAX', 'InlineSetting2=Color | #UnitColor#')
    for name, key, y in [('Hot', 'GPUTemp2', 87.5), ('Junc', 'GPUTemp3', 214.5)]:
        small_ring_block(ini, name, 305, y + LY, f'#Lbl{key}#', f'#Txt{key}#', '', f'#Txt{key}Peak#',
                         f'(Clamp(([Measure{key}]-#CycloLo{key}#)/Max(#CycloHi{key}#-#CycloLo{key}#,1),0,1))')
    ui.rule(ini, 'MeterRingRule', 305, 206 + LY, 278)
    for s, x, y in tiles:
        tile_compact(ini, f'Tile{s}', x, y + XH, 130.5, f'GPUStat{s}')
    for j, (key, idv) in enumerate(mods):
        x, y = mx[j % 4], my[j // 4]
        w = MW
        temp = key == 'GPUTemp'
        ini.sec(f'Mod{j}Name', 'Meter=String', 'MeterStyle=sLabel', f'Text=#Lbl{key}#', f'X={S(x + w / 2)}', f'Y={S(y)}', 'StringAlign=Center',
                f'FontSize={ui.pt(11)}', f'W={S(w - 8)}', f'H={S(16)}', 'ClipString=1',
                comment=f'---------- module {j + 1}')
        ui.rule(ini, f'Mod{j}Rule', x, y + 17.5, w)
        # value in the middle, peak on the left and unit on the right of the same line, graph under it
        # the unit sits right after the number, smaller, in the unit colour and level with the top of the digits (its own
        # meter: Rainmeter sets smaller inline text on the baseline). Digit tops are 0.10 em under the top of the line in
        # Oxanium (ascent 790, cap height 690), so the unit goes 0.10 x (27 - 15) px lower than the number. The pair is
        # centred together: the number moves left by half the unit's width.
        ini.sec(f'Mod{j}Value', 'Meter=String', 'MeterStyle=sValue', f'Text=#Shown{key}#', f'X=({S(x + w / 2)}-[Mod{j}Unit:W]/2)', f'Y={S(y + 21)}',
                'StringAlign=Center', f'FontSize={ui.pt(27)}', 'DynamicVariables=1')
        ini.sec(f'Mod{j}Unit', 'Meter=String', 'MeterStyle=sValue', f'Text=#Unit{key}#', f'X=([Mod{j}Value:X]+[Mod{j}Value:W]+{S(1)})',
                f'Y={S(y + 21 + 1.2)}', f'FontSize={ui.pt(15)}', 'FontColor=#UnitColor#', 'DynamicVariables=1')
        ini.sec(f'Mod{j}Peak', 'Meter=String', 'MeterStyle=sUnit', f'Text=PEAK#CRLF#{f"#Txt{key}Peak#" if temp else f"#Peak{key}#"}', f'X={S(x + 4)}',
                f'Y={S(y + 23)}', f'FontSize={ui.pt(9)}', f'InlineSetting=CharacterSpacing | {S(0.5)} | {S(0.5)}',
                'InlinePattern2=(?<=PEAK\n).*$', 'InlineSetting2=Color | #HeaderColor#')
        ui.box(ini, f'Mod{j}Box', x, y + 62, w, 61 + MY3)
        graph(ini, f'Mod{j}', f'Measure{key}Graph', x, y + 62, w, 61 + MY3)
    v = header(ini, W, 'GPU', 'MeasureGPUName', menu, 'GPUW', 'GPUH')
    add_vars(ini, v + CHIP_VARS + ['LoadCol=#BarZone2#', 'HotCol=#BarZone2#', 'JuncCol=#BarZone2#', 'ScanStatus=', 'MotionText=ON']
             + [f'{a}{t}={b}' for t in ['GPUTemp', 'GPUTemp2', 'GPUTemp3'] for a, b in [('Lbl', ''), ('Txt', '--'), ('Unit', '')]]
             + [f'Txt{t}Peak=--' for t in ['GPUTemp', 'GPUTemp2', 'GPUTemp3']]
             + [f'Shown{t}=--' for t in ['GPUTemp', 'GPUTemp2', 'GPUTemp3'] + [f'GPUStat{n}' for n in range(1, 21)]]
             + [f'CycloLo{t}=#GPUCycloMin#' for t in ['GPUTemp', 'GPUTemp2', 'GPUTemp3']]
             + [f'CycloHi{t}=#GPUCycloMax#' for t in ['GPUTemp', 'GPUTemp2', 'GPUTemp3']]
             + [f'{a}GPUStat{s}={b}' for s in range(1, 21) for a, b in [('Lbl', ''), ('Txt', '--'), ('Unit', ''), ('Peak', ''), ('Max', '100'), ('Sfx', '')]])
    idpage.add(ini, GPU_IDS, 'GPUW', 'GPUH', 1700, 508, top=58, split=len(_GPU_READ), on_save=saved_hook(GPU_IDS))
    ini.write('Skins/GPU/GPU.ini')


def build():
    cpu(); gpu()
    lua = open(os.path.join(ASSETS, 'X2uiPanels.base.lua'), encoding='utf-8').read()
    write_text('@Resources/Scripts/X2uiPanels.lua', patch_lua(lua))


def patch_lua(s):
    """X2uiPanels.lua for the 4.0 skins: chips, core count, the new gear menu group, GPU readings 11-20"""
    # a scan started automatically only fills readings that are still empty (your choices are kept); the GPU's
    # readings 11-20 (added in 4.0) are filled once that way on the first load after the update
    for a, b in (("function Scan(force)\n  if scanning then return end\n  scanning = true",
                  "local onlyEmpty = false\nfunction Scan(force)\n  if scanning then return end\n  scanning = true\n  onlyEmpty = not force"),
                 ("    if w[1]:sub(-2) == 'ID' then found = found + 1 end\n    if var(w[1]) ~= w[2] then",
                  "    if w[1]:sub(-2) == 'ID' then found = found + 1 end\n    if var(w[1]) ~= w[2] and not (onlyEmpty and var(w[1]) ~= '') then"),
                 ("  autoScan = (not known) or (not anyId)\nend",
                  "  autoScan = (not known) or (not anyId)\n"
                  "  if MODE == 'GPU' and (var('GPUStat11ID') == '' or var('GPUStat12ID') == '' or var('GPUStat14ID') == '' or var('GPUStat17ID') == '') and var('GPUExtScan3') ~= '1' then\n"
                  "    autoScan = true\n"
                  "    SKIN:Bang('!WriteKeyValue', 'Variables', 'GPUExtScan3', '1', SENSORFILE)\n"
                  "  end\nend")):
        assert a in s, a[:40]
        s = s.replace(a, b)
    old = "              {'GPUStat10','GPUStat10ID','FRAMERATE'} },"
    assert old in s
    s = s.replace(old, "              {'GPUStat10','GPUStat10ID','FRAMERATE'}, {'GPUStat11','GPUStat11ID','CORE POWER'}, {'GPUStat12','GPUStat12ID','POWER %'},\n"
                  "              {'GPUStat13','GPUStat13ID','INPUT POWER'}, {'GPUStat14','GPUStat14ID','MEM POWER'}, {'GPUStat15','GPUStat15ID','D3D LOAD'},\n"
                  "              {'GPUStat16','GPUStat16ID','VIDEO ENC'}, {'GPUStat17','GPUStat17ID','VRAM %'}, {'GPUStat18','GPUStat18ID','EFF CLOCK'},\n"
                  "              {'GPUStat19','GPUStat19ID','FRAME TIME'}, {'GPUStat20','GPUStat20ID','VIDEO CLOCK'} },")
    s = s.replace("-- Lua 5.1 (Rainmeter); ASCII only (the degree sign comes from the skin's #Deg# variable).",
                  "--   * status chips (CPU: multiplier, iGPU; GPU: frame generation, performance limiter)  [X2UI 4.0]\n"
                  "-- Lua 5.1 (Rainmeter); ASCII only (the degree sign comes from the skin's #Deg# variable).")
    # new auto-detect rules for the chips
    s = s.replace("  GPUStat10ID = { {'any', 'FPS', {'framerate', 'framerate (presented)', 'fps'}}, {'gpu', '%', {'gpu bus load'}} },\n}",
                  "  GPUStat10ID = { {'gpu', '%', {'gpu bus load'}}, {'any', 'FPS', {'framerate', 'framerate (presented)', 'fps'}} },\n"
                  "  GPUStat11ID = { {'gpu', 'W', {'gpu core (nvvdd) input power (sum)', 'gpu core (nvvdd) input power', 'gpu core power', 'gpu asic power', 'gpu core (vddcr_gfx) power'}} },\n"
                  "  GPUStat12ID = { {'gpu', '%', {'total gpu power (normalized) [% of tdp]', 'total gpu power [% of tdp]', 'gpu power (normalized)', 'total board power (% of tdp)', 'gpu power (% of tdp)', 'gpu power %'}} },\n"
                  "  GPUStat13ID = { {'gpu', 'W', {'pcie +12v input power', 'gpu 16-pin hvpwr power', 'gpu 8-pin #1 input power', 'gpu input pp source power'}} },\n"
                  "  GPUStat14ID = { {'gpu', 'W', {'gpu fbvddq input power', 'gpu fbvdd input power', 'gpu memory power', 'gpu mem power'}}, {'gpu', 'V', {'gpu memory voltage', 'gpu mem voltage', 'gpu vddci'}} },\n"
                  "  GPUStat15ID = { {'gpu', '%', {'gpu d3d usage', 'gpu 3d load', 'gpu 3d usage'}} },\n"
                  "  GPUStat16ID = { {'gpu', '%', {'gpu video encode 0 usage', 'gpu video encode load', 'gpu vce load'}} },\n"
                  "  GPUStat17ID = { {'gpu', '%', {'vram usage', 'gpu memory usage', 'gpu memory used %'}} },\n"
                  "  GPUStat18ID = { {'gpu', 'MHz', {'gpu effective clock', 'gpu shader clock'}} },\n"
                  "  GPUStat19ID = { {'any', 'ms', {'frame time (presented)', 'frame time', 'frametime'}} },\n"
                  "  GPUStat20ID = { {'gpu', 'MHz', {'gpu video clock', 'gpu video engine clock'}} },\n"
                  "  -- status chips\n"
                  "  CPUMultID  = { {'cpu', 'x', {'core ratios (avg)', 'average core ratio', 'core ratios', 'core 0 ratio', 'cpu ratio', 'core 0 t0 ratio'}} },\n"
                  "  CPUClockID = { {'cpu', 'MHz', {'core clocks (avg)', 'average core clock', 'core clocks', 'core 0 clock (perf #1/1)', 'core 0 clock'}} },\n"
                  "  CPUiGPUID  = { {'igpu', '%', {'gpu d3d usage', 'gpu core load', 'gpu utilization', 'gpu load'}}, {'igpu', 'MHz', {'gpu clock', 'gpu core clock'}} },\n"
                  "  GPUFpsPresID = { {'any', 'FPS', {'framerate (presented)', 'framerate presented', 'presented framerate'}} },\n"
                  "  GPUFpsDispID = { {'any', 'FPS', {'framerate (displayed)', 'framerate displayed', 'displayed framerate'}} },\n"
                  "  GPULimPowerID = { {'gpu', {Yes=true, No=true}, {'performance limit - power'}} },\n"
                  "  GPULimThermID = { {'gpu', {Yes=true, No=true}, {'performance limit - thermal'}} },\n"
                  "  GPULimVoltID = { {'gpu', {Yes=true, No=true}, {'performance limit - reliability voltage', 'performance limit - voltage'}} },\n"
                  "  GPULimMaxVID = { {'gpu', {Yes=true, No=true}, {'performance limit - max operating voltage'}} },\n"
                  "  GPULimUtilID = { {'gpu', {Yes=true, No=true}, {'performance limit - utilization'}} },\n"
                  "  GPULimSLIID = { {'gpu', {Yes=true, No=true}, {'performance limit - sli gpuboost sync', 'performance limit - sli'}} },\n}")
    s = s.replace("  CPU = {'CPUTempID', 'CPUTemp2ID', 'CPUTemp3ID', 'CPUStat1ID', 'CPUStat2ID', 'CPUStat3ID'},",
                  "  CPU = {'CPUTempID', 'CPUTemp2ID', 'CPUTemp3ID', 'CPUStat1ID', 'CPUStat2ID', 'CPUStat3ID', 'CPUMultID', 'CPUiGPUID', 'CPUClockID'},")
    s = s.replace("         'GPUStat6ID', 'GPUStat7ID', 'GPUStat8ID', 'GPUStat9ID', 'GPUStat10ID'},",
                  "         'GPUStat6ID', 'GPUStat7ID', 'GPUStat8ID', 'GPUStat9ID', 'GPUStat10ID',\n"
                  "         'GPUStat11ID', 'GPUStat12ID', 'GPUStat13ID', 'GPUStat14ID', 'GPUStat15ID', 'GPUStat16ID', 'GPUStat17ID', 'GPUStat18ID', 'GPUStat19ID', 'GPUStat20ID',\n"
                  "         'GPUFpsPresID', 'GPUFpsDispID', 'GPULimPowerID', 'GPULimThermID', 'GPULimVoltID', 'GPULimMaxVID', 'GPULimUtilID', 'GPULimSLIID'},")
    # 'igpu' group in pick()
    s = s.replace("local function pick(entries, rule, gpu, used)",
                  "local function isIgpu(e, gpu)\n  return e.igpu or (e.gpu ~= nil and gpu ~= nil and e.gpu ~= gpu)\nend\n\nlocal function pick(entries, rule, gpu, used)")
    s = s.replace("local inGroup = (group == 'any') or (group == 'cpu' and e.cpu) or (group == 'gpu' and gpu ~= nil and e.gpu == gpu)",
                  "local inGroup = (group == 'any') or (group == 'cpu' and e.cpu) or (group == 'gpu' and gpu ~= nil and e.gpu == gpu)\n"
                  "                          or (group == 'igpu' and isIgpu(e, gpu))")
    # unit classes for ratios and yes/no
    s = s.replace("  if U == 'FPS' then return 'FPS' end",
                  "  if U == 'FPS' then return 'FPS' end\n  if U == 'X' then return 'x' end\n  if U == 'YES' then return 'Yes' end\n  if U == 'NO' then return 'No' end")
    # the gear menu group is Menu in 4.0
    s = s.replace("SKIN:Bang('!HideMeterGroup', 'Settings')\n  SKIN:Bang('!ShowMeter', 'MeterTitle')", "SKIN:Bang('!HideMeterGroup', 'Menu')")
    # chips + core count
    s = s.replace("function Update()\n  if firstUpdate then",
                  CHIPS_LUA + "\nfunction Update()\n  if firstUpdate then")
    s = s.replace("  for _, slot in ipairs(SLOTS[MODE].stats) do updateStat(slot) end\n",
                  "  for _, slot in ipairs(SLOTS[MODE].stats) do updateStat(slot) end\n  updateChips()\n")
    s = s.replace("  local cores = math.min(threads - smt, MAXCORES)\n",
                  "  local cores = math.min(threads - smt, MAXCORES)\n  setVar('Cores', tostring(cores))\n")
    s = s.replace("  setVar('Txt' .. key, text)\n  setVar('Txt' .. key .. 'Peak', ptext)\n  setVar('CycloLo' .. key, lo)",
                  "  setVar('Txt' .. key, text)\n  setVar('Txt' .. key .. 'Peak', ptext)\n  setVar('Unit' .. key, unit)\n"
                  "  setVar('Shown' .. key, (text:gsub(DEG .. '$', '')))\n  setVar('CycloLo' .. key, lo)")
    s = s.replace("  setVar('Unit' .. key, unit)\n  setVar('Peak' .. key, (fmt(p, cls)))",
                  "  setVar('Unit' .. key, unit)\n  setVar('Shown' .. key, (text:gsub(DEG .. '$', '')))\n  setVar('Sfx' .. key, cls == '%' and '%' or '')\n  setVar('Peak' .. key, (fmt(p, cls)))")
    # no reading: the module cells show -- too
    s = s.replace("    setVar('Txt' .. key, '--')\n    setVar('Unit' .. key, '')\n", "    setVar('Txt' .. key, '--')\n    setVar('Unit' .. key, '')\n    setVar('Shown' .. key, '--')\n")
    s = s.replace("    setVar('Txt' .. key, '--')\n    setVar('Txt' .. key .. 'Peak', '--')\n    return", "    setVar('Txt' .. key, '--')\n    setVar('Txt' .. key .. 'Peak', '--')\n    setVar('Shown' .. key, '--')\n    setVar('Unit' .. key, '')\n    return")
    assert s.count("setVar('Shown' .. key, '--')") == 2
    s = s.replace('local MAXCORES = 32', 'local MAXCORES = 64')
    a = s.index('local function layoutCores()'); b = s.index('\nend\n', a) + 5
    s = s[:a] + LAYOUT_LUA + s[b:]
    assert "setVar('Sfx'" in s and s.count("setVar('Shown' .. key, (text:gsub(DEG") == 2
    assert 'updateChips()' in s and "'igpu' and isIgpu" in s and "setVar('Cores'" in s and 'GPULimUtilID = {' in s
    return patch_guard(scan_feedback(gpu_layout(patch_cores(patch_dupes(s)))))



SCAN_TAIL = r"""
  -- no message after a scan: when every reading the panel shows was found, nothing; when any is missing, the panel's
  -- EDIT SENSOR IDS page opens (after the refresh, if the scan changed anything). The GPU page edits the graphics on
  -- screen, so a background scan of the other graphics (no swap) opens nothing.
  setVar('ScanStatus', '')
  statusTimer = 0
  local missing = false
  if #entries == 0 then
    setVar('ScanStatus', #out == 0 and 'SCAN FAILED' or 'NO HWiNFO READINGS')
    statusTimer = 10
  elseif not (wasStash and not wasSwap) then
    local keys = MODE == 'GPU' and slotKeys() or { 'CPUStat1ID', 'CPUStat2ID', 'CPUStat3ID' }
    for _, id in ipairs(keys) do
      local k = wasSwap and (wasSwap .. '_' .. id) or id
      if (picked[k] or '') == '' and not ((onlyEmpty or wasSwap) and var(k) ~= '') then missing = true break end
    end
  end
  if missing and changed then SKIN:Bang('!WriteKeyValue', 'Variables', MODE .. 'IDsOpen', '1', SENSORFILE) end
  if changed then
    SKIN:Bang('!Refresh')
    return
  end
  if missing then openIDs() end
  SKIN:Bang('!UpdateMeter', 'MeterScanStatus')
  SKIN:Bang('!Redraw')
end
"""


def scan_feedback(s):
    """the scan's status: SCANNING SENSORS while it runs; afterwards no message, or the EDIT SENSOR IDS page when a reading is missing"""
    s = s.replace("setVar('ScanStatus', 'SCANNING HWiNFO...')", "setVar('ScanStatus', 'SCANNING SENSORS')", 1)
    s = s.replace("function ScanDone()\n  scanning = false\n",
                  "function ScanDone()\n  scanning = false\n  local wasStash, wasSwap = stashOnly, swapTo\n", 1)
    a = s.index("  if changed then\n    SKIN:Bang('!Refresh')\n    return\n  end\n  if #out == 0 then")
    b = s.index("  statusTimer = 10\nend\n", a) + len("  statusTimer = 10\nend\n")
    s = s[:a] + SCAN_TAIL.lstrip('\n') + s[b:]
    # opens the page through MeasureOpenIDs (the gear menu's own EDIT SENSOR IDS action); a request left by a scan that refreshed
    s = s.replace("function Scan(force)",
                  "function openIDs()\n  setVar('IDOpenReq', '1')\n  SKIN:Bang('!UpdateMeasure', 'MeasureOpenIDs')\nend\n\nfunction Scan(force)", 1)
    s = s.replace("  if firstUpdate then\n    firstUpdate = false\n",
                  "  if firstUpdate then\n    firstUpdate = false\n"
                  "    if var(MODE .. 'IDsOpen') == '1' then\n"
                  "      SKIN:Bang('!WriteKeyValue', 'Variables', MODE .. 'IDsOpen', '', SENSORFILE)\n"
                  "      openIDs()\n    end\n", 1)
    assert s.count("local wasStash, wasSwap") == 1 and "SENSORS UP TO DATE" not in s and s.count("openIDs()") == 3
    assert "'SCANNING SENSORS'" in s and "IDsOpen', ''" in s
    return s


def patch_cores(s):
    """CPU panel: the per-core VID / temperature strip under the core tiles (auto-detected, chip swaps the two)"""
    edits = [
        ("function Initialize()\n", r"""-- ------------------------------------------------------------------ per-core strip (CPU)
-- CPUCoreVIDs / CPUCoreTemps (UserSensorInput.inc): HWiNFO indexes, one per core in core order (blank = not reported).
-- CPUCoreMode (Variables.inc): VID, TEMP or PLOT. MeasureCX<k> reads CX<k>; Update() writes CXV<k> (text) and CXF<k> (bar).
-- PLOT shows a load histogram per core instead (both threads); stripVis() shows the right set for the core count.
local CX = { ids = {}, mode = 'VID', peak = 0 }
local function coreList(name)
  local t = {}
  for x in (var(name) .. ','):gmatch('([^,]*),') do t[#t + 1] = trim(x) end
  return t
end
local function stripVis()
  local n = math.min(tonumber(var('Cores')) or 0, MAXCORES)
  local big = n <= 16
  local plot = CX.mode == 'PLOT'
  for k = 0, MAXCORES - 1 do
    local on = k < n
    if k < 16 then
      SKIN:Bang((on and big and not plot) and '!ShowMeterGroup' or '!HideMeterGroup', 'CXVB' .. k)
      SKIN:Bang((on and big and plot) and '!ShowMeterGroup' or '!HideMeterGroup', 'CXPB' .. k)
    end
    SKIN:Bang((on and not big and not plot) and '!ShowMeterGroup' or '!HideMeterGroup', 'CXVS' .. k)
    SKIN:Bang((on and not big and plot) and '!ShowMeterGroup' or '!HideMeterGroup', 'CXPS' .. k)
  end
end
local function coreMode()
  local m = var('CPUCoreMode'):upper()
  CX.mode = (m == 'TEMP' or m == 'PLOT') and m or 'VID'
  CX.ids = (CX.mode == 'PLOT') and {} or coreList(CX.mode == 'TEMP' and 'CPUCoreTemps' or 'CPUCoreVIDs')
  CX.peak = 0
  for k = 0, MAXCORES - 1 do SKIN:Bang('!SetVariable', 'CX' .. k, CX.ids[k + 1] or '') end
  local name = ({ VID = 'CORE VID', TEMP = 'CORE TEMP', PLOT = 'THREAD LOAD' })[CX.mode]
  setVar('CXHead', name)
  for _, c in ipairs({ { 'Vid', 'VID' }, { 'Tmp', 'TEMP' }, { 'Plt', 'PLOT' } }) do
    local on = (CX.mode == c[2])
    setVar('CX' .. c[1] .. 'Fill', on and '#ChipOnFill#' or '#ChipOffFill#')
    setVar('CX' .. c[1] .. 'Col', on and '#ControlColor#' or '#ChipOffText#')
  end
  setVar('CXUnit', (CX.mode == 'TEMP') and DEG or 'V')
  SKIN:Bang('!UpdateMeasureGroup', 'CoreX')
  stripVis()
end
local function updateCoreX()
  if CX.mode == 'PLOT' then setVar('CXPeak', 'T0 AND T1 PER CORE  0-100%'); return end
  local n = math.min(tonumber(var('Cores')) or 0, MAXCORES)
  local any = false
  for k = 0, n - 1 do
    local m = SKIN:GetMeasure('MeasureCX' .. k)
    local v = ((CX.ids[k + 1] or '') ~= '' and m) and m:GetValue() or 0
    if v > 0 then
      any = true
      if v > CX.peak then CX.peak = v end
      if CX.mode == 'TEMP' then
        setVar('CXV' .. k, string.format('%.1f', v)); setVar('CXF' .. k, string.format('%.4f', math.max(0.02, math.min(1, v / 100))))
      else
        setVar('CXV' .. k, string.format('%.3f', v)); setVar('CXF' .. k, string.format('%.4f', math.max(0.02, math.min(1, (v - 0.6) / 0.9))))
      end
    else
      setVar('CXV' .. k, '--'); setVar('CXF' .. k, '0')
    end
  end
  if not any then
    setVar('CXPeak', 'NOT IN HWiNFO: ENABLE THE CORE ' .. ((CX.mode == 'TEMP') and 'TEMPERATURES' or 'VIDs') .. ' IN ITS GADGET, THEN AUTO-DETECT')
  elseif CX.mode == 'TEMP' then
    setVar('CXPeak', string.format('MAX %.1f%s', CX.peak, DEG))
  else
    setVar('CXPeak', string.format('MAX %.3f V', CX.peak))
  end
end
function SetCoreMode(m)
  m = (m == 'TEMP' or m == 'PLOT') and m or 'VID'
  if m == CX.mode then return end
  SKIN:Bang('!SetVariable', 'CPUCoreMode', m)
  SKIN:Bang('!WriteKeyValue', 'Variables', 'CPUCoreMode', m, SKIN:ReplaceVariables('#@#Variables.inc'))
  coreMode()
  updateCoreX()
  SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end
function CoreChipHover(m, on)
  if m == CX.mode then return end
  local key = ({ VID = 'Vid', TEMP = 'Tmp', PLOT = 'Plt' })[m] or 'Vid'
  setVar('CX' .. key .. 'Col', on and '#ControlColor#' or '#ChipOffText#')
  SKIN:Bang('!UpdateMeter', 'MeterCX' .. key .. 'Text'); SKIN:Bang('!Redraw')
end

function Initialize()
"""),
        ("  updateChips()\n  if statusTimer > 0 then", "  updateChips()\n  if MODE == 'CPU' then updateCoreX() end\n  if statusTimer > 0 then"),
        ("    known = layoutCores()\n", """    known = layoutCores()
    coreMode()
    -- once: look for the per-core VID / temperature readings (added after the first auto-detects)
    if var('CPUCoreVIDs') == '' and var('CPUCoreTemps') == '' and var('CPUCoreScan') ~= '1' then
      autoCoreScan = true
      SKIN:Bang('!WriteKeyValue', 'Variables', 'CPUCoreScan', '1', SENSORFILE)
    end
"""),
        ("  autoScan = (not known) or (not anyId)\n", "  autoScan = (not known) or (not anyId) or autoCoreScan\n"),
        # CPUClockID falls back to CPUFreqID, which the HWiNFO importer fills: that alone is no sign the panel was set up
        ("      local exactOnly = lab:sub(-1) == '$'\n      if exactOnly then lab = lab:sub(1, -2) end\n      for pass = 1, exactOnly and 1 or 2 do\n",
         "      local exactOnly = lab:sub(-1) == '$'\n      if exactOnly then lab = lab:sub(1, -2) end\n"
         "      -- '*text': the label contains text (a reading renamed in HWiNFO, such as 'Hotspot' or 'GPU M-Junc')\n"
         "      local contains = lab:sub(1, 1) == '*'\n      if contains then lab = lab:sub(2) end\n"
         "      for pass = contains and 3 or 1, (contains and 3) or (exactOnly and 1 or 2) do\n"),
        ("            if (pass == 1 and (e.l == lab or e.n == nl)) or (pass == 2 and (e.l:sub(1, #lab) == lab or e.n:sub(1, #nl) == nl)) then\n",
         "            if (pass == 1 and (e.l == lab or e.n == nl)) or (pass == 2 and (e.l:sub(1, #lab) == lab or e.n:sub(1, #nl) == nl))\n"
         "               or (pass == 3 and e.l:find(lab, 1, true)) then\n"),
        ("'gpu hotspot', 'gpu junction temperature'}} },", "'gpu hotspot', 'gpu junction temperature', '*hot spot', '*hotspot'}} },"),
        ("{'gpu core (nvvdd) input power (sum)', 'gpu core (nvvdd) input power',", "{'gpu core (nvvdd) input power (sum)', 'gpu core (nvvdd) input power', 'gpu core (nvvdd)$',"),
        ("'gpu mem junction', 'gpu mem junc', 'gpu memory junc', 'gpu vram temp'}} },", "'gpu mem junction', 'gpu mem junc', 'gpu memory junc', 'gpu vram temp', '*m-junc', '*mem junc', '*memory junc', '*vram temp'}} },"),
        ("    if var(id) ~= '' then anyId = true end\n", "    if var(id) ~= '' and id ~= 'CPUClockID' then anyId = true end\n"),
        ("  local writes = Assign(topo, entries, MODE)\n", """  local writes = Assign(topo, entries, MODE)
  if MODE == 'CPU' then
    -- per-core readings, by label: AMD and Intel 'Core 3 VID'; temperatures AMD 'Core3 (CCD1)', Intel 'Core 3' / 'P-core 3' / 'E-core 9' (in C)
    local vid, tmp = {}, {}
    for _, e in ipairs(entries) do
      local lab = trim(e.label)
      local n = lab:match('^[Cc]ore%s*(%d+)%s+VID$')
      if n and not vid[tonumber(n)] then vid[tonumber(n)] = e.idx end
      local t = lab:match('^[Cc]ore%s*(%d+)%s*%(CCD%d+%)$')
      if not t and (e.unit or ''):find('C') then t = lab:match('^[PEpe]%-[Cc]ore%s*(%d+)$') or lab:match('^[Cc]ore%s*(%d+)$') end
      if t and not tmp[tonumber(t)] then tmp[tonumber(t)] = e.idx end
    end
    local function join(t)
      local mx = -1
      for k in pairs(t) do if k > mx then mx = k end end
      local o = {}
      for k = 0, mx do o[#o + 1] = t[k] and tostring(t[k]) or '' end
      return table.concat(o, ',')
    end
    if next(vid) then writes[#writes + 1] = { 'CPUCoreVIDs', join(vid) } end
    if next(tmp) then writes[#writes + 1] = { 'CPUCoreTemps', join(tmp) } end
  end
"""),
    ]
    for a, b in edits:
        assert s.count(a) == 1, a[:60]
        s = s.replace(a, b)
    s = s.replace('local onlyEmpty = false', 'local onlyEmpty = false', 1)
    return 'local autoCoreScan = false\n' + s


GPU_RULES = r"""  -- GPU panel (X2UI 4.0.2): ranked so the most useful reading lands in the most prominent place, and no reading twice
  -- (the GPU's fans are Fan Monitoring's). Labels are HWiNFO's for NVIDIA, AMD and Intel cards, board-partner
  -- sensors (ASUS / MSI / Gigabyte ... add their readings to the same GPU [#n] group) and integrated graphics.
  -- rings: the big one load; the two medium ones VRAM use and the hottest spot
  GPUStat1ID = { {'gpu', '%', {'gpu core load', 'gpu utilization', 'gpu load', 'gpu usage', 'gpu d3d usage', 'gpu 3d usage', 'gpu render usage', '*core load'}} },
  GPUTemp2ID = { {'gpu', '%', {'gpu memory usage', 'vram usage', 'gpu memory used %', 'gpu vram usage', 'memory usage', '*vram usage', '*memory usage'}},
                 {'gpu', {MB=true, GB=true}, {'gpu memory usage', 'gpu memory allocated', 'gpu d3d memory dedicated', 'gpu memory used', 'gpu dedicated memory', 'gpu d3d memory dynamic'}} },
  GPUTemp3ID = { {'gpu', 'C', {'gpu hot spot temperature', 'gpu hotspot temperature', 'gpu hot spot', 'gpu hotspot', 'gpu junction temperature',
                               '*hot spot', '*hotspot', 'gpu temperature', 'gpu edge temperature', 'gpu core temperature', 'gpu temp$'}} },
  -- the eight tiles: voltage over its power, column by column - core, memory, power connector, whole card
  GPUStat7ID = { {'gpu', 'V', {'gpu core voltage', 'gpu core voltage (vddcr_gfx)', 'gpu core (nvvdd) input voltage', 'gpu voltage', 'gpu vddc',
                               'gpu core (vddc)', 'gpu vddcr_gfx', 'gpu gt voltage', 'gpu core$'}} },
  GPUStat8ID = { {'gpu', 'V', {'gpu memory voltage', 'gpu memory voltage (mvdd)', 'gpu fbvdd input voltage', 'gpu fbvddq input voltage', 'gpu mem voltage',
                               'gpu mvdd', 'gpu vddci', 'gpu vddci_mem', 'gpu vddio', 'gpu memory voltage (vddio)'}},
                 -- no memory voltage (most NVIDIA cards): another of the card's rails rather than an empty tile
                 {'gpu', 'V', {'gpu rail voltages', 'gpu pcie +12v input voltage', 'pcie +12v input voltage', 'gpu soc voltage', 'gpu vddcr_soc',
                               'gpu 8-pin #2 input voltage', '*voltage'}} },
  GPUStat9ID = { {'gpu', 'V', {'gpu 16-pin hvpwr voltage', 'gpu 12vhpwr voltage', '12vhpwr voltage', 'gpu 8-pin #1 input voltage', 'gpu 8-pin input voltage',
                               'gpu pcie +12v input voltage', 'pcie +12v input voltage', 'gpu input pp source voltage', 'gpu rail voltages', 'gpu soc voltage',
                               'gpu soc voltage (vddcr_soc)', 'gpu vddcr_soc'}} },
  GPUStat10ID = { {'gpu', '%', {'total gpu power (normalized) [% of tdp]', 'total gpu power [% of tdp]', 'gpu power (normalized)', 'total board power (% of tdp)',
                                'gpu power (% of tdp)', 'gpu ppt limit', 'gpu power limit', 'gpu power %'}} },
  GPUStat17ID = { {'gpu', 'W', {'gpu core (nvvdd) input power (sum)', 'gpu core (nvvdd) input power', 'gpu core (nvvdd)$', 'gpu core power',
                                'gpu core power (vddcr_gfx)', 'gpu core (vddcr_gfx) power', 'gpu chip power', 'gpu asic power', 'gpu gt power', 'gpu power$'}} },
  GPUStat18ID = { {'gpu', 'W', {'gpu fbvdd input power', 'gpu fbvddq input power', 'gpu memory power', 'gpu memory power (mvdd)', 'gpu mem power',
                                'gpu mvdd power', 'gpu vddci power'}} },
  GPUStat19ID = { {'gpu', 'W', {'gpu 16-pin hvpwr power', 'gpu 12vhpwr power', '12vhpwr power', 'gpu 8-pin #1 input power', 'gpu 8-pin input power',
                                'gpu pcie +12v input power', 'pcie +12v input power', 'gpu input pp source power (sum)', 'gpu input pp source power',
                                'gpu rail powers', 'gpu soc power', 'gpu soc power (vddcr_soc)'}} },
  GPUStat20ID = { {'gpu', 'W', {'gpu power', 'total board power', 'total board power (tbp)', 'gpu total board power', 'total graphics power', 'gpu tbp',
                                'gpu ppt', 'gpu asic power', 'gpu package power', 'total gpu power'}} },
  -- the twelve graph modules, row by row, in order of use
  GPUTempID  = { {'gpu', 'C', {'gpu temperature', 'gpu edge temperature', 'gpu core temperature', 'gpu temp$', 'gpu core temp', 'gpu$'}} },
  GPUStat2ID = { {'gpu', 'MHz', {'gpu clock', 'gpu core clock', 'gpu graphics clock', 'gpu shader clock', 'gpu effective clock'}} },
  GPUStat3ID = { {'gpu', 'MHz', {'gpu memory clock', 'gpu mem clock', 'memory clock', 'gpu vram clock'}} },
  GPUStat4ID = { {'gpu', 'C', {'gpu memory junction temperature', 'gpu memory temperature', 'gpu mem temperature', 'gpu vram temperature',
                               'gpu mem junction', 'gpu mem junc', 'gpu memory junc', 'gpu vram temp', '*m-junc', '*mem junc', '*memory junc', '*vram temp'}} },
  GPUStat5ID = { {'gpu', 'MHz', {'gpu effective clock', 'gpu clock (effective)', 'gpu shader clock (effective)', 'gpu shader clock', 'gpu soc clock', 'gpu crossbar clock'}} },
  GPUStat6ID = { {'gpu', '%', {'gpu memory controller load', 'gpu memory controller utilization', 'gpu mem controller load', 'gpu memory load'}} },
  GPUStat11ID = { {'gpu', '%', {'gpu video engine load', 'gpu video decode 0 usage', 'gpu video decode 0 load', 'gpu video decode load', 'gpu vcn load',
                                'gpu video decode usage', 'gpu media engine usage', 'gpu uvd load'}} },
  GPUStat12ID = { {'gpu', '%', {'gpu video encode 0 usage', 'gpu video encode load', 'gpu video encode usage', 'gpu vce load'}} },
  GPUStat13ID = { {'gpu', '%', {'gpu bus load', 'gpu bus usage', 'gpu pcie bus load'}} },
  GPUStat14ID = { {'gpu', 'C', {'gpu vr vddc temperature', 'gpu vrm temperature', 'gpu vr soc temperature', 'gpu vr mvdd temperature', 'gpu vr temperature',
                                '*vrm', '*vr vddc'}},
                  {'gpu', 'W', {'gpu pcie +12v input power', 'pcie +12v input power', 'gpu pcie slot power'}} },
  GPUStat15ID = { {'gpu', 'GT/s', {'pcie link speed', 'gpu pcie link speed'}}, {'gpu', 'MHz', {'gpu crossbar clock', 'gpu fclk', 'gpu soc clock'}} },
  GPUStat16ID = { {'gpu', 'MHz', {'gpu video clock', 'gpu video engine clock', 'gpu crossbar clock', 'gpu soc clock', 'gpu fclk'}},
                  {'gpu', '%', {'gpu computing (compute_0) usage', 'gpu compute usage'}} },
"""

# slot -> default name (shown until HWiNFO's label is read), in the order the panel shows them
GPU_SLOTS = """  GPU = {
    temps = { {'GPUTemp','GPUTempID','GPU TEMP'}, {'GPUTemp2','GPUTemp2ID','VRAM'}, {'GPUTemp3','GPUTemp3ID','HOT SPOT'} },
    stats = { {'GPUStat1','GPUStat1ID','LOAD'}, {'GPUStat2','GPUStat2ID','CORE CLOCK'}, {'GPUStat3','GPUStat3ID','MEM CLOCK'},
              {'GPUStat4','GPUStat4ID','MEM TEMP'}, {'GPUStat5','GPUStat5ID','EFF CLOCK'}, {'GPUStat6','GPUStat6ID','MEM CTRL'},
              {'GPUStat7','GPUStat7ID','CORE VOLT'}, {'GPUStat8','GPUStat8ID','MEM VOLT'}, {'GPUStat9','GPUStat9ID','INPUT VOLT'},
              {'GPUStat10','GPUStat10ID','POWER % TDP'}, {'GPUStat11','GPUStat11ID','VIDEO DEC'}, {'GPUStat12','GPUStat12ID','VIDEO ENC'},
              {'GPUStat13','GPUStat13ID','BUS LOAD'}, {'GPUStat14','GPUStat14ID','VRM TEMP'}, {'GPUStat15','GPUStat15ID','PCIE LINK'},
              {'GPUStat16','GPUStat16ID','VIDEO CLOCK'}, {'GPUStat17','GPUStat17ID','CORE POWER'}, {'GPUStat18','GPUStat18ID','MEM POWER'},
              {'GPUStat19','GPUStat19ID','INPUT POWER'}, {'GPUStat20','GPUStat20ID','BOARD POWER'} },
  },
"""
GPU_ORDER = """  GPU = {'GPUStat1ID', 'GPUTemp2ID', 'GPUTemp3ID',
         'GPUStat7ID', 'GPUStat8ID', 'GPUStat9ID', 'GPUStat10ID', 'GPUStat17ID', 'GPUStat18ID', 'GPUStat19ID', 'GPUStat20ID',
         'GPUTempID', 'GPUStat2ID', 'GPUStat3ID', 'GPUStat4ID', 'GPUStat5ID', 'GPUStat6ID',
         'GPUStat11ID', 'GPUStat12ID', 'GPUStat13ID', 'GPUStat14ID', 'GPUStat15ID', 'GPUStat16ID',
         'GPUFpsPresID', 'GPUFpsDispID', 'GPULimPowerID', 'GPULimThermID', 'GPULimVoltID', 'GPULimMaxVID', 'GPULimUtilID', 'GPULimSLIID'},
"""
CHOOSE_GPU = """-- the graphics the GPU panel shows. Every GPU [#n] group in HWiNFO is scored by its recognised readings and marked
-- discrete or integrated: HWiNFO's own dGPU / iGPU prefix, else a card's own readings (fans, memory temperature, board
-- power ...), else the name (Intel UHD / Iris / Arc Graphics without an A, B or Pro model; Radeon / Radeon 780M graphics; Vega). The panel shows the discrete card unless
-- GPUSource is igpu (the iGPU chip); with no discrete card, the integrated graphics. GPUHAVE says which exist.
local GPUHAVE, GPUBEST = { d = false, i = false }, {}
-- the name, without (R) / (TM) marks: "intel(r) arc(tm) b580 graphics" -> "intel arc b580 graphics"
local function plainName(e) return (e.sensor:gsub('%(r%)', ''):gsub('%(tm%)', ''):gsub('%s+', ' ')) end
local function integratedByName(e)
  local s = plainName(e)
  if s:find('intel', 1, true) then
    return not (s:find('arc a%d') or s:find('arc b%d') or s:find('arc pro') or s:find('data center'))   -- Arc A / B / Pro cards
  end
  return s:find('radeon graphics', 1, true) ~= nil or s:find('radeon %d+m') ~= nil or s:find('vega %d') ~= nil
      or s:find('uhd', 1, true) ~= nil or s:find('iris', 1, true) ~= nil
end
-- readings only a graphics card has (its own fans, memory and power connector); a group with one is discrete whatever
-- its name says, so a card HWiNFO names in a way not listed above still counts as one
local CARDONLY = { 'gpu fan', 'gpu memory junction', 'gpu memory temperature', 'gpu hot spot', 'gpu hotspot', 'total board power',
                   'pcie link speed', '12vhpwr', '16-pin', '8-pin', 'fbvdd', 'gpu vram' }
local function cardOnly(e)
  for _, k in ipairs(CARDONLY) do if e.l:find(k, 1, true) then return true end end
  return false
end
local function chooseGpu(entries)
  local score, tagI, tagD, card, byName = {}, {}, {}, {}, {}
  for _, e in ipairs(entries) do
    if e.gpu then
      local s = score[e.gpu] or 0
      if e.l == 'gpu temperature' or e.l == 'gpu power' or e.l == 'gpu clock' or e.l == 'gpu core load' or e.l == 'gpu memory clock' then s = s + 2 end
      score[e.gpu] = s + 0.01
      if e.igpu then tagI[e.gpu] = true end
      if e.sensor:match('^dgpu') then tagD[e.gpu] = true end
      if cardOnly(e) then card[e.gpu] = true end
      if byName[e.gpu] == nil then byName[e.gpu] = integratedByName(e) end
    end
  end
  -- HWiNFO's own iGPU / dGPU prefix first, then a card's own readings, then the name
  local integ = {}
  for g in pairs(score) do integ[g] = tagI[g] or (not tagD[g] and not card[g] and byName[g]) end
  local best = {}
  for g, s in pairs(score) do
    local k = integ[g] and 'i' or 'd'
    local b = best[k]
    if not b or s > score[b] or (s == score[b] and tonumber(g) < tonumber(b)) then best[k] = g end
  end
  GPUHAVE = { d = best.d ~= nil, i = best.i ~= nil }
  GPUBEST = best
  if (SKIN:GetVariable('GPUSource') or ''):lower() == 'igpu' and best.i then return best.i end
  return best.d or best.i
end
"""


def gpu_layout(s):
    """GPU panel layout (4.0.2): ranked readings per place, discrete / integrated graphics choice, one re-detect on update"""
    a = s.index("  GPUTempID  = { {'gpu', 'C',")
    b = s.index("  -- status chips\n", a)
    s = s[:a] + GPU_RULES + s[b:]
    a = s.index("  GPU = {\n    temps = "); b = s.index("  },\n", a) + 5
    s = s[:a] + GPU_SLOTS + s[b:]
    a = s.index("  GPU = {'GPUTempID'"); b = s.index("},\n", a) + 3
    s = s[:a] + GPU_ORDER + s[b:]
    a = s.index("-- the discrete GPU: the GPU [#n] group"); b = s.index("\nend\n", a) + 5
    s = s[:a] + CHOOSE_GPU + s[b:]
    edits = [
        # the GPU panel detects every graphics it finds, each into its own set (D_ / I_ keys); the panel shows one of them
        ("-- returns the list of {variable, value} this panel should write\nfunction Assign(topo, entries, mode)\n",
         ASSIGN_GPU + "-- returns the list of {variable, value} this panel should write\nfunction Assign(topo, entries, mode)\n"),
        ("  local gpu = chooseGpu(entries)\n  local used = {}\n",
         "  local gpu = chooseGpu(entries)\n  if mode == 'GPU' then return assignGpu(entries, gpu) end\n  local used = {}\n"),
        ("    if w[1]:sub(-2) == 'ID' then found = found + 1 end\n", "    if w[1]:sub(-2) == 'ID' and not w[1]:match('^[DI]_') then found = found + 1 end\n"),
        # a scan for one graphics' set only writes that set; a swap waiting on it then shows it
        ("  local writes = Assign(topo, entries, MODE)\n",
         "  local writes = Assign(topo, entries, MODE)\n"
         "  if stashOnly then\n"
         "    local keep = {}\n"
         "    for _, w in ipairs(writes) do\n"
         "      if w[1]:sub(1, 2) == stashOnly .. '_' or w[1] == 'GPUHaveD' or w[1] == 'GPUHaveI' then keep[#keep + 1] = w end\n"
         "    end\n"
         "    writes = keep\n"
         "  end\n"),
        # a full detect leaves no reading on a number it did not pick (it would show an old, maybe repeated, sensor)
        ("  local byIdx = {}\n",
         "  if not onlyEmpty and not stashOnly and #entries > 0 then\n"
         "    for _, id in ipairs(ORDER[MODE]) do\n"
         "      if not picked[id] and var(id) ~= '' then\n"
         "        SKIN:Bang('!WriteKeyValue', 'Variables', id, '', SENSORFILE); changed = true\n"
         "      end\n"
         "    end\n"
         "  end\n"
         "  if swapTo then\n"
         "    for _, id in ipairs(slotKeys()) do\n"
         "      SKIN:Bang('!WriteKeyValue', 'Variables', id, picked[swapTo .. '_' .. id] or var(swapTo .. '_' .. id), SENSORFILE)\n"
         "    end\n"
         "    SKIN:Bang('!WriteKeyValue', 'Variables', 'GPUSource', swapTo == 'I' and 'igpu' or 'dgpu', SENSORFILE)\n"
         "    os.remove(SKIN:ReplaceVariables('#CURRENTPATH#Bindings.txt'))\n"
         "    changed = true\n"
         "  end\n"
         "  stashOnly, swapTo = nil, nil\n"
         "  local byIdx = {}\n"),
        # the scan log beside the panel (Skins\\GPU\\SensorScan.log): every HWiNFO reading the helper saw and what went where
        ("  LOGFILE = SKIN:ReplaceVariables('#@#Scripts\\\\Logs\\\\X2uiPanels-' .. MODE .. '.log')\n",
         "  LOGFILE = SKIN:ReplaceVariables('#CURRENTPATH#SensorScan.log')\n"),
        # once, after the 4.0.2 update: the GPU panel is detected again with the new layout
        ("  if MODE == 'GPU' and var('GPUExtScan4') ~= '1' then\n",
         "  if MODE == 'GPU' and var('GPULayout402') ~= '1' then\n"
         "    autoScan, autoForce = true, true\n"
         "    SKIN:Bang('!WriteKeyValue', 'Variables', 'GPULayout402', '1', SENSORFILE)\n"
         "  end\n"
         "  if MODE == 'GPU' then gpuChips() end\n"
         "  if MODE == 'GPU' and var('GPUStash402') ~= '1' then\n"
         "    -- once, on a panel set up before the two sets existed: what it shows now (with any readings you changed) becomes\n"
         "    -- the shown graphics' set, and the other graphics is detected into its own set without touching the panel\n"
         "    SKIN:Bang('!WriteKeyValue', 'Variables', 'GPUStash402', '1', SENSORFILE)\n"
         "    keepShown()\n"
         "    if not autoScan then stashOnly = (shownChip() == 'D') and 'I' or 'D'; autoScan, autoForce = true, true end\n"
         "  end\n"
         "  if MODE == 'GPU' and var('GPUExtScan4') ~= '1' then\n"),
        ("    if autoScan then Scan(false) end\n", "    if autoScan then Scan(autoForce) end\n"),
        ("local autoScan = false\n", "local autoScan, autoForce = false, false\nlocal stashOnly, swapTo = nil, nil   -- GPU: a scan that writes one graphics' set only / then shows it\n"),
        ("  ['gputemp'] = 'GPU',",
         "  ['gpu 16-pin hvpwr voltage'] = '16-PIN VOLT', ['gpu 16-pin hvpwr power'] = '16-PIN POWER', ['gpu 12vhpwr voltage'] = '12VHPWR VOLT',\n"
         "  ['gpu 12vhpwr power'] = '12VHPWR POWER', ['gpu 8-pin #1 input voltage'] = '8-PIN VOLT', ['gpu 8-pin #1 input power'] = '8-PIN POWER',\n"
         "  ['gpu pcie +12v input voltage'] = 'PCIE VOLT', ['pcie +12v input voltage'] = 'PCIE VOLT', ['gpu fbvdd input voltage'] = 'MEM VOLT',\n"
         "  ['gpu memory voltage'] = 'MEM VOLT', ['gpu memory voltage (mvdd)'] = 'MEM VOLT', ['gpu memory power'] = 'MEM POWER',\n"
         "  ['gpu asic power'] = 'ASIC POWER', ['gpu ppt'] = 'PPT', ['total board power'] = 'BOARD POWER', ['gpu memory usage'] = 'VRAM USAGE',\n"
         "  ['gpu utilization'] = 'LOAD', ['gpu rail voltages'] = 'RAIL VOLT', ['gpu soc voltage'] = 'SOC VOLT', ['gpu soc power'] = 'SOC POWER',\n"
         "  ['gpu vr vddc temperature'] = 'VRM TEMP', ['gpu memory temperature'] = 'MEM TEMP', ['gpu shader clock'] = 'SHADER CLOCK',\n"
         "  ['gpu soc clock'] = 'SOC CLOCK', ['gpu core voltage (vddcr_gfx)'] = 'CORE VOLT',\n"
         "  ['gputemp'] = 'GPU',"),
    ]
    for a, b in edits:
        assert s.count(a) == 1, a[:60]
        s = s.replace(a, b)
    s = s.replace("function Initialize()\n  MODE = var('PanelMode')", GPU_CHIPS_LUA + "\nfunction Initialize()\n  MODE = var('PanelMode')", 1)
    return s


GPU_CHIPS_LUA = r"""-- dGPU / iGPU chips (GPU panel): which graphics the panel shows. The one shown is lit; the other is unlit and lights
-- on hover when this PC has it (as the CPU panel's strip chips). Every graphics is detected into a set of its own (D_<slot> / I_<slot> in
-- UserSensorInput.inc, by Setup and by AUTO-DETECT); the panel's own slots (GPUTempID ... GPUStat20ID) hold the set
-- shown, so EDIT SENSOR IDS always edits the graphics on screen. Switching keeps the shown set (with your changes)
-- and puts the other one in its place: nothing is detected again.
function slotKeys()
  local t = {}
  for _, id in ipairs(ORDER.GPU) do
    if id:match('^GPUTemp%d*ID$') or id:match('^GPUStat%d+ID$') then t[#t + 1] = id end
  end
  return t
end
function shownChip()
  local haveD, haveI = var('GPUHaveD'), var('GPUHaveI')
  if haveD == '' and haveI == '' then haveD = '1' end           -- not detected yet: as before, the discrete card
  return ((var('GPUSource'):lower() == 'igpu' and haveI == '1') or haveD ~= '1') and 'I' or 'D'
end
-- the shown graphics' set takes the panel's current readings
function keepShown()
  local c = shownChip()
  for _, id in ipairs(slotKeys()) do
    SKIN:Bang('!WriteKeyValue', 'Variables', c .. '_' .. id, var(id), SENSORFILE)
    SKIN:Bang('!SetVariable', c .. '_' .. id, var(id))
  end
end
function gpuChips()
  local haveD, haveI = var('GPUHaveD'), var('GPUHaveI')
  if haveD == '' and haveI == '' then haveD = '1' end
  local showI = shownChip() == 'I'
  for _, c in ipairs({ { 'D', haveD == '1', not showI }, { 'I', haveI == '1', showI } }) do
    local k, have, on = c[1], c[2], c[3]
    setVar('Gpu' .. k .. 'Fill', on and '#ChipOnFill#' or '#ChipOffFill#')
    setVar('Gpu' .. k .. 'Col', on and '#ControlColor#' or '#ChipOffText#')
  end
end

-- like the CPU panel's CORE VID / CORE TEMP / THREAD PLOT chips: the unlit chip's text lights while the mouse is on it
-- (only when that graphics exists)
function GpuChipHover(k, on)
  if k == shownChip() or var(k == 'I' and 'GPUHaveI' or 'GPUHaveD') ~= '1' then return end
  setVar('Gpu' .. k .. 'Col', on and '#ControlColor#' or '#ChipOffText#')
  SKIN:Bang('!UpdateMeter', 'MeterGpu' .. k .. 'Text'); SKIN:Bang('!Redraw')
end
function SetGpuSource(k)
  if scanning then return end
  local tgt = (k == 'igpu') and 'I' or 'D'
  if tgt == shownChip() or var(tgt == 'I' and 'GPUHaveI' or 'GPUHaveD') ~= '1' then return end
  keepShown()
  local found = false
  for _, id in ipairs(slotKeys()) do if var(tgt .. '_' .. id) ~= '' then found = true break end end
  if not found then
    -- that graphics' set was never detected (set up by an older version): detect it once, then show it
    stashOnly, swapTo = tgt, tgt
    Scan(true)
    return
  end
  for _, id in ipairs(slotKeys()) do SKIN:Bang('!WriteKeyValue', 'Variables', id, var(tgt .. '_' .. id), SENSORFILE) end
  SKIN:Bang('!WriteKeyValue', 'Variables', 'GPUSource', k, SENSORFILE)
  os.remove(SKIN:ReplaceVariables('#CURRENTPATH#Bindings.txt'))   -- the other graphics' readings: the guard starts afresh
  SKIN:Bang('!Refresh')
end
"""

ASSIGN_GPU = r"""-- GPU panel: one graphics' readings for every slot. The ranked rules first; then every slot still empty takes another
-- of that graphics' readings, keeping kinds together: voltages, then power, then current in the eight tiles; the rings
-- load first, then temperatures; the modules temperatures, loads, clocks, memory, then whatever is left. Never fans
-- (Fan Monitoring's), Yes / No flags, limits, error counters or the same reading twice.
local TILEKEYS = { GPUStat7ID = true, GPUStat8ID = true, GPUStat9ID = true, GPUStat10ID = true,
                   GPUStat17ID = true, GPUStat18ID = true, GPUStat19ID = true, GPUStat20ID = true }
local RINGKEYS = { GPUStat1ID = true, GPUTemp2ID = true, GPUTemp3ID = true }
local NOFILL = { 'error', 'count', 'limit', 'fan', 'throttle', 'available', 'ratio' }
local function fillRest(entries, g, used, picks)
  local pool = {}
  for _, e in ipairs(entries) do
    if e.gpu == g and not used[e.idx] then
      local skip = e.unit == '' or e.unit == 'RPM' or e.unit == 'Yes' or e.unit == 'No' or e.unit == 'x'
      for _, w in ipairs(NOFILL) do if e.l:find(w, 1, true) then skip = true end end
      if not skip then pool[#pool + 1] = e end
    end
  end
  local function take(units)
    for i, e in ipairs(pool) do
      if units[e.unit] then table.remove(pool, i); used[e.idx] = true; return e.idx end
    end
  end
  local TILE = { { V = true }, { W = true }, { A = true } }
  local RING = { { ['%'] = true }, { C = true } }
  local MOD = { { C = true }, { ['%'] = true }, { MHz = true, GHz = true }, { MB = true, GB = true }, { W = true }, { V = true }, { A = true } }
  for _, id in ipairs(slotKeys()) do
    if not picks[id] then
      for _, u in ipairs(TILEKEYS[id] and TILE or (RINGKEYS[id] and RING or MOD)) do
        local idx = take(u)
        if idx then picks[id] = idx break end
      end
    end
  end
  for _, id in ipairs(slotKeys()) do        -- other units (GT/s, ms ...) into modules still empty
    if not picks[id] and not TILEKEYS[id] and not RINGKEYS[id] and #pool > 0 then
      local e = table.remove(pool, 1); used[e.idx] = true; picks[id] = e.idx
    end
  end
  for _, id in ipairs(slotKeys()) do        -- a graphics with few voltage / power readings: what is left fills the tiles
    if not picks[id] and TILEKEYS[id] and #pool > 0 then
      local e = table.remove(pool, 1); used[e.idx] = true; picks[id] = e.idx
    end
  end
end
local function detectChip(entries, g, used)
  local picks = {}
  for _, id in ipairs(slotKeys()) do
    local idx = pick(entries, RULES[id], g, used)
    if idx then picks[id] = idx end
  end
  fillRest(entries, g, used, picks)
  return picks
end
local function assignGpu(entries, gpu)
  local writes = {}
  if not gpu then return writes end
  local active = (gpu == GPUBEST.i and gpu ~= GPUBEST.d) and 'I' or 'D'
  local shown = {}
  for _, c in ipairs({ { 'D', GPUBEST.d }, { 'I', GPUBEST.i } }) do
    if c[2] then
      local picks = detectChip(entries, c[2], {})
      for _, id in ipairs(slotKeys()) do writes[#writes + 1] = { c[1] .. '_' .. id, picks[id] and tostring(picks[id]) or '' } end
      if c[1] == active then shown = picks end
    end
  end
  if onlyEmpty then
    -- a scan that only fills empty slots never hands out a reading a kept slot already shows
    local used = {}
    for _, id in ipairs(slotKeys()) do local n = tonumber(var(id)); if n then used[n] = true end end
    shown = detectChip(entries, gpu, used)
  end
  for _, id in ipairs(slotKeys()) do
    if shown[id] then writes[#writes + 1] = { id, tostring(shown[id]) } end
  end
  -- the status chips: frame rates and the discrete card's performance limiters, whichever graphics is shown
  local used = {}
  for _, id in ipairs(ORDER.GPU) do
    if not id:match('^GPUTemp%d*ID$') and not id:match('^GPUStat%d+ID$') then
      local idx = pick(entries, RULES[id], GPUBEST.d or gpu, used)
      if idx then writes[#writes + 1] = { id, tostring(idx) } end
    end
  end
  writes[#writes + 1] = { 'GPUHaveD', GPUHAVE.d and '1' or '0' }
  writes[#writes + 1] = { 'GPUHaveI', GPUHAVE.i and '1' or '0' }
  return writes
end

"""


def patch_dupes(s):
    """no GPU reading shows the same sensor twice; short names for the NVIDIA power/clock labels"""
    edits = [
        ("  autoScan = (not known) or (not anyId)\n",
         """  autoScan = (not known) or (not anyId)
  -- once: a reading 11-20 that shows the same sensor as another slot is cleared and filled again with something new
  if MODE == 'GPU' and var('GPUExtScan4') ~= '1' then
    local seen = {}
    for _, id in ipairs(ORDER[MODE]) do
      local v, n = var(id), tonumber(id:match('^GPUStat(%d+)ID$') or '')
      if v ~= '' and seen[v] and n and n >= 11 then
        SKIN:Bang('!WriteKeyValue', 'Variables', id, '', SENSORFILE)
        SKIN:Bang('!SetVariable', id, '')
        autoScan = true
      elseif v ~= '' then
        seen[v] = true
      end
    end
    SKIN:Bang('!WriteKeyValue', 'Variables', 'GPUExtScan4', '1', SENSORFILE)
  end
"""),
        ("  local gpu = chooseGpu(entries)\n  local used = {}\n",
         """  local gpu = chooseGpu(entries)
  local used = {}
  -- a scan that only fills empty readings never hands out a sensor that a kept reading already shows
  if onlyEmpty then
    for _, id in ipairs(ORDER[mode]) do
      local n = tonumber(var(id))
      if n then used[n] = true end
    end
  end
"""),
        ("  local s = l:gsub('%s*%b()', '')\n", "  local s = l:gsub('%s*%b()', ''):gsub('%s*%b[]', '')\n"),
        ("  ['gputemp'] = 'GPU',",
         """  ['gpu core (nvvdd) input power (sum)'] = 'CORE POWER', ['gpu core (nvvdd) input power'] = 'CORE POWER',
  ['total gpu power (normalized) [% of tdp]'] = 'POWER % TDP', ['total gpu power [% of tdp]'] = 'POWER % TDP',
  ['gpu input pp source power (sum)'] = 'INPUT POWER', ['gpu input pp source power'] = 'INPUT POWER',
  ['gpu pcie +12v input power'] = 'PCIE POWER', ['pcie +12v input power'] = 'PCIE POWER',
  ['gpu fbvddq input power'] = 'MEM POWER', ['gpu fbvdd input power'] = 'MEM POWER',
  ['gpu misc0 input power (sum)'] = 'MISC0 POWER', ['gpu misc1 input power'] = 'MISC1 POWER', ['gpu rail powers'] = 'RAIL POWER',
  ['gpu core (nvvdd) output power'] = 'CORE OUT', ['gpu power limit (rated)'] = 'POWER LIMIT',
  ['gpu effective clock'] = 'EFF CLOCK', ['gpu video clock'] = 'VIDEO CLOCK', ['gpu crossbar clock'] = 'XBAR CLOCK',
  ['gpu d3d usage'] = 'D3D LOAD', ['gpu video encode 0 usage'] = 'VIDEO ENC', ['gpu video encode 1 usage'] = 'VIDEO ENC 2',
  ['gpu video decode 0 usage'] = 'VIDEO DEC', ['vram usage'] = 'VRAM USAGE', ['pcie link speed'] = 'PCIE LINK',
  ['gpu memory available'] = 'VRAM FREE', ['gpu d3d memory dynamic'] = 'SHARED MEM', ['gpu fan2'] = 'FAN 2',
  ['gputemp'] = 'GPU',"""),
        # reading 17: VRAM % first; if another slot already shows it, the PCIe link speed (drops at idle, 16 GT/s under load)
        ("  GPUStat17ID = { {'gpu', '%', {'vram usage', 'gpu memory usage', 'gpu memory used %'}} },\n",
         "  GPUStat17ID = { {'gpu', '%', {'vram usage', 'gpu memory usage', 'gpu memory used %'}}, {'gpu', 'GT/s', {'pcie link speed', 'gpu pcie link speed'}},\n"
         "                  {'gpu', '%', {'gpu video decode 0 usage', 'gpu video decode load'}} },\n"),
    ]
    for a, b in edits:
        assert s.count(a) == 1, a[:50]
        s = s.replace(a, b)
    return s


LAYOUT_LUA = r'''local function layoutCores()
  -- up to 16 cores: big tiles (T0 / T1 values and bars); 17-64 cores: the compact 16 x 4 grid (one tile per core)
  local threads = tonumber(var('CPUThreads')) or 0
  local smt = tonumber(var('CPUSMTCores')) or 0
  if threads <= 0 then
    SKIN:Bang('!HideMeterGroup', 'BigCores'); SKIN:Bang('!HideMeterGroup', 'SmallCores')
    for k = 0, MAXCORES - 1 do SKIN:Bang('!DisableMeasureGroup', 'CoreM' .. k) end
    return false
  end
  if smt > math.floor(threads / 2) then smt = math.floor(threads / 2) end
  if smt < 0 then smt = 0 end
  local cores = math.min(threads - smt, MAXCORES)
  setVar('Cores', tostring(cores))
  local big = cores <= 16
  SKIN:Bang(big and '!HideMeterGroup' or '!ShowMeterGroup', 'SmallCores')
  SKIN:Bang(big and '!ShowMeterGroup' or '!HideMeterGroup', 'BigCores')
  local p = big and 'Core' or 'CCore'
  for k = 0, MAXCORES - 1 do
    if k >= cores then
      if k < 16 then SKIN:Bang('!HideMeterGroup', 'Core' .. k) end
      SKIN:Bang('!HideMeterGroup', 'CCore' .. k)
      SKIN:Bang('!DisableMeasureGroup', 'CoreM' .. k)
    elseif k >= smt then
      SKIN:Bang('!HideMeterGroup', p .. k .. 'SMT')
      SKIN:Bang('!DisableMeasureGroup', 'CoreM' .. k .. 'T1')
    end
  end
  return true
end
'''


CHIPS_LUA = r'''
-- ------------------------------------------------------------------ status chips (X2UI 4.0)
-- lit = active (#ChipOnFill# / #ChipOnText#), unlit = inactive or not reported
local function chip(n, text, lit)
  setVar('Chip' .. n .. 'Text', text)
  setVar('Chip' .. n .. 'Fill', lit and '#ChipOnFill#' or '#ChipOffFill#')
  setVar('Chip' .. n .. 'Col', lit and '#ChipOnText#' or '#ChipOffText#')
end

local function has(idvar) return var(idvar) ~= '' end

-- a theme's primary colour for a warning chip: the text in that colour (lifted toward white only when it is too dark to
-- read), on a darker shade of the same colour (Legacy: brick red on deep red)
local function limColours(n)
  local r, g, b = (SKIN:GetVariable('ThemePrimary' .. n) or ''):match('(%d+)%s*,%s*(%d+)%s*,%s*(%d+)')
  if not r then return '#ChipOnText#', '#ChipOnFill#' end
  r, g, b = tonumber(r), tonumber(g), tonumber(b)
  local fill = string.format('%d,%d,%d', r * 0.3 + 0.5, g * 0.3 + 0.5, b * 0.3 + 0.5)
  local L = 0.2126 * r + 0.7152 * g + 0.0722 * b
  if L < 70 then
    local t = (70 - L) / (255 - L)
    r, g, b = r + (255 - r) * t, g + (255 - g) * t, b + (255 - b) * t
  end
  return string.format('%d,%d,%d', r + 0.5, g + 0.5, b + 0.5), fill
end

function updateChips()
  if MODE == 'CPU' then
    local m = has('CPUMultID') and mValue('MeasureCPUMult') or 0
    if m <= 0 then
      -- no ratio reading in HWiNFO's Gadget list: core clock / 100 MHz reference clock.
      -- Only a real core clock: an "effective" clock averages in sleep time and gives nonsense ratios at idle.
      local c = mValue('MeasureCPUClock')
      if c >= 500 and c < 10000 then m = c / 100 end
      if m <= 0 then
        for s = 0, 3 do
          local u = (SKIN:GetVariable('UnitCPUStat' .. s) or ''):upper()
          local l = (SKIN:GetVariable('LblCPUStat' .. s) or ''):upper()
          if u == 'MHZ' and not l:find('EFF', 1, true) then m = mValue('MeasureCPUStat' .. s) / 100 break end
        end
      end
    end
    chip(1, m > 0 and string.format('MULTIPLIER: x%.1f', m) or 'MULTIPLIER: --', m > 0)
    -- integrated graphics: a HWiNFO iGPU reading if there is one, otherwise what Windows reports (MeasureIGPU)
    local name = SKIN:GetVariable('IGPUName') or ''
    local on = (has('CPUiGPUID') and mValue('MeasureCPUiGPU') > 0) or name ~= ''
    chip(2, on and 'iGPU: ACTIVE' or 'iGPU: INACTIVE', on)
  else
    local fg, known = false, has('GPUFpsPresID') and has('GPUFpsDispID')
    if known then
      local p, d = mValue('MeasureGPUFpsPres'), mValue('MeasureGPUFpsDisp')
      fg = p > 0 and d >= p * 1.6
    end
    -- lit like the CPU panel's multiplier: whenever there is a reading (ON or OFF); unlit only with no reading
    chip(1, known and (fg and 'FRAME GEN: ON' or 'FRAME GEN: OFF') or 'FRAME GEN: --', known)
    -- the performance limiter HWiNFO reports (NVIDIA): the most pressing one when several are on. Utilization (the GPU
    -- waits on the rest of the system) and SLI sync are lit like the CPU panel's chips; power, thermal and the two
    -- voltage limits (the card at its own ceiling) are a warning in theme primary 2. NONE stays an unlit chip.
    local LIMS = { { 'GPULimThermID', 'MeasureGPULimTherm', 'THERMAL', 2 }, { 'GPULimPowerID', 'MeasureGPULimPower', 'POWER', 2 },
                   { 'GPULimMaxVID', 'MeasureGPULimMaxV', 'MAX VOLTAGE', 2 }, { 'GPULimVoltID', 'MeasureGPULimVolt', 'RELIABILITY', 2 },
                   { 'GPULimSLIID', 'MeasureGPULimSLI', 'SLI', 1 }, { 'GPULimUtilID', 'MeasureGPULimUtil', 'UTILIZATION', 1 } }
    local lim, kind
    for _, l in ipairs(LIMS) do
      if has(l[1]) and (mValue(l[2]) > 0 or mString(l[2]):lower():sub(1, 3) == 'yes') then lim, kind = l[3], l[4] break end
    end
    chip(2, 'LIMIT: ' .. (lim or 'NONE'), lim ~= nil)
    if kind == 2 then
      local text, fill = limColours(2)
      setVar('Chip2Col', text); setVar('Chip2Fill', fill)
    end
  end
  -- texts first: the chip shapes and the left chip's place follow the texts' new widths in the same update
  SKIN:Bang('!UpdateMeter', 'MeterChip2Text'); SKIN:Bang('!UpdateMeter', 'MeterChip1Text'); SKIN:Bang('!UpdateMeterGroup', 'Chips')
end
'''


# ------------------------------------------------------------------ binding guard (X2UI 4.0.4)
GUARD_LUA = r"""
-- ------------------------------------------------------------------ binding guard (X2UI 4.0.4)
-- HWiNFO numbers its Gadget readings by position, and the numbers shift when a sensor appears or disappears earlier in its
-- list (a USB drive, a driver update, PresentMon starting). Every reading this panel shows is remembered by its sensor and
-- label in Bindings.txt beside the skin. About every 10 s the label and sensor at each saved number are compared with that;
-- when they changed, a quiet background scan finds where the same reading moved to and the panel follows it (one scan a
-- minute at most). A number changed by hand (EDIT SENSOR IDS, AUTO-DETECT) is taken as the new choice. PresentMon names its
-- sensor after the app in front ("PresentMon [dwm.exe]", "PresentMon [game.exe]"): the app's name is left out of the match.
-- A remembered reading whose slot is empty (it left HWiNFO's list - PresentMon stops when nothing is being presented - and
-- was cleared) is looked for again: first at its old number, which costs nothing, then by a background scan when
-- something else has taken that number, and while it stays missing by a scan after 5 minutes, doubling up to an hour (it may
-- have come back at another number). A slot emptied on purpose on the EDIT SENSOR IDS page is forgotten (IdsSaved).
local BINDFILE, bind, guardTick, healAt, healKeys, healMiss, probe = nil, {}, 0, -1000, nil, {}, {}
local lostAt, lostWait = os.time(), 300

local function baseSensor(s)
  s = (s or ''):lower():gsub('%s*%[[^%]]-%.exe%]%s*$', '')
  return trim(s)
end

local function loadBind()
  BINDFILE = SKIN:ReplaceVariables('#CURRENTPATH#Bindings.txt')
  local f = io.open(BINDFILE, 'r')
  if not f then return end
  for line in f:lines() do
    local id, idx, sen, lab = line:match('^([^\t]+)\t([^\t]*)\t([^\t]*)\t(.*)$')
    if id then bind[id] = { idx = idx, s = sen, l = lab } end
  end
  f:close()
end

local function saveBind()
  local f = io.open(BINDFILE, 'w')
  if not f then return end
  for _, id in ipairs(ORDER[MODE]) do
    local b = bind[id]
    if b then f:write(id, '\t', b.idx, '\t', b.s, '\t', b.l, '\n') end
  end
  f:close()
end

local function liveOf(id) return trim(mString('MeasureG_' .. id) or ''), baseSensor(mString('MeasureS_' .. id)) end

-- an empty slot's guard measures read the remembered number instead (they read Label / Sensor with no number otherwise)
local function aim(id, idx)
  if probe[id] == idx then return end
  probe[id] = idx
  SKIN:Bang('!SetOption', 'MeasureG_' .. id, 'RegValue', 'Label' .. idx)
  SKIN:Bang('!SetOption', 'MeasureS_' .. id, 'RegValue', 'Sensor' .. idx)
  SKIN:Bang('!UpdateMeasure', 'MeasureG_' .. id)
  SKIN:Bang('!UpdateMeasure', 'MeasureS_' .. id)
end

-- EDIT SENSOR IDS saved (before its refresh): a slot left empty there is not looked for again
function IdsSaved(keys)
  if not BINDFILE then loadBind() end
  local k = 0
  for id in (keys or ''):gmatch('[^,]+') do
    k = k + 1
    if trim(SKIN:GetVariable('IDV' .. k) or '') == '' then bind[id] = nil end
  end
  saveBind()
end

local function guard()
  if not BINDFILE then loadBind() end
  guardTick = guardTick + 1
  if guardTick % 5 ~= 1 or scanning or healKeys then return end
  local drift, dirty, back, retry = {}, false, false, false
  for _, id in ipairs(ORDER[MODE]) do
    local idx, b = var(id), bind[id]
    if idx == '' and b and b.idx ~= '' then
      if probe[id] ~= b.idx then
        aim(id, b.idx)
      else
        local l, s = liveOf(id)
        if l == b.l and s == b.s then
          SKIN:Bang('!WriteKeyValue', 'Variables', id, b.idx, SENSORFILE)
          back = true
        elseif healMiss[id] ~= l .. '|' .. s then
          drift[#drift + 1] = id
        elseif os.time() - lostAt >= lostWait then
          drift[#drift + 1] = id
          retry = true
        end
      end
    elseif idx ~= '' then
      local l, s = liveOf(id)
      if not b or b.idx ~= idx then
        if l ~= '' then bind[id] = { idx = idx, s = s, l = l }; dirty = true end
      elseif (b.l ~= l or b.s ~= s) and healMiss[id] ~= l .. '|' .. s then
        drift[#drift + 1] = id
      end
    end
  end
  if dirty then saveBind() end
  if back then SKIN:Bang('!Refresh') return end
  if #drift > 0 and os.time() - healAt >= 60 then
    healAt = os.time()
    if retry then lostAt, lostWait = os.time(), math.min(lostWait * 2, 3600) end
    healKeys = drift
    scanning = true
    SKIN:Bang('!CommandMeasure', 'MeasureSensorScan', 'Run')
  end
end

-- the background scan's answer: each moved reading goes to the entry with the same sensor and label (the nearest one to
-- where it was, if there are several); a reading that is gone is left as it is until its place changes again
local function healDone(entries)
  local keys = healKeys
  healKeys = nil
  if not keys or #entries == 0 then return end
  local changed = false
  for _, id in ipairs(keys) do
    local b, best = bind[id], nil
    if b then
      local was = tonumber(b.idx) or 0
      for _, e in ipairs(entries) do
        if trim(e.label) == b.l and baseSensor(e.sensor) == b.s then
          local d = math.abs(e.idx - was)
          if not best or d < best.d then best = { e = e, d = d } end
        end
      end
    end
    if best and tostring(best.e.idx) ~= var(id) then
      SKIN:Bang('!WriteKeyValue', 'Variables', id, tostring(best.e.idx), SENSORFILE)
      b.idx = tostring(best.e.idx)
      healMiss[id], lostWait = nil, 300
      changed = true
    elseif not best then
      local l, s = liveOf(id)
      healMiss[id] = l .. '|' .. s
    end
  end
  saveBind()
  if changed then SKIN:Bang('!Refresh') end
end
"""


QUIET_FILL = """  -- once, after the update to 4.0.4: 4.0.3 could empty the frame-rate and limit readings (see X2uiSensors.lua idKey).
  -- A silent fill-only scan puts them back; slots that have a number are not touched, and nothing opens if one is still
  -- missing (PresentMon only reports while something is being presented).
  if MODE == 'GPU' and var('GPUFill404') ~= '1' then
    SKIN:Bang('!WriteKeyValue', 'Variables', 'GPUFill404', '1', SENSORFILE)
    for _, id in ipairs({ 'GPUFpsPresID', 'GPUFpsDispID', 'GPULimPowerID', 'GPULimThermID', 'GPULimVoltID', 'GPULimMaxVID', 'GPULimUtilID', 'GPULimSLIID' }) do
      if var(id) == '' then quietFill = true end
    end
  end
"""


def patch_guard(s):
    """X2uiPanels.lua: the binding guard (above) in Initialize, Update and ScanDone; the one-time quiet fill (4.0.4)"""
    for a, b in (("local scanning = false\n", "local scanning = false\nlocal quietFill = false   -- a fill-only scan with no status text and no EDIT SENSOR IDS page\n"),
                 ("    SKIN:Bang('!WriteKeyValue', 'Variables', 'GPUExtScan3', '1', SENSORFILE)\n  end\n",
                  "    SKIN:Bang('!WriteKeyValue', 'Variables', 'GPUExtScan3', '1', SENSORFILE)\n  end\n" + QUIET_FILL),
                 ("    if autoScan then Scan(autoForce) end\n", "    if autoScan then quietFill = false; Scan(autoForce) elseif quietFill then QuietFill() end\n"),
                 ("  SKIN:Bang('!CommandMeasure', 'MeasureSensorScan', 'Run')\nend\n",
                  "  SKIN:Bang('!CommandMeasure', 'MeasureSensorScan', 'Run')\nend\nfunction QuietFill()\n  if scanning then return end\n"
                  "  scanning, onlyEmpty = true, true\n  SKIN:Bang('!CommandMeasure', 'MeasureSensorScan', 'Run')\nend\n"),
                 ("  local wasStash, wasSwap = stashOnly, swapTo\n", "  local wasStash, wasSwap, wasQuiet = stashOnly, swapTo, quietFill\n  quietFill = false\n"),
                 ("  elseif not (wasStash and not wasSwap) then\n", "  elseif not (wasStash and not wasSwap) and not wasQuiet then\n")):
        assert s.count(a) == 1, a[:60]
        s = s.replace(a, b)
    for a, b in (("\nfunction Update()\n  if firstUpdate then", "\n" + GUARD_LUA + "\nfunction Update()\n  if firstUpdate then"),
                 ("  updateChips()\n  if MODE == 'CPU' then updateCoreX() end\n", "  updateChips()\n  guard()\n  if MODE == 'CPU' then updateCoreX() end\n"),
                 ("  local topo, entries = ParseScan(out)\n", "  local topo, entries = ParseScan(out)\n  if healKeys then healDone(entries) return end\n")):
        assert s.count(a) == 1, a[:50]
        s = s.replace(a, b)
    return s


def saved_hook(slots):
    """EDIT SENSOR IDS -> SAVE: tells the binding guard which slots were left empty on purpose (before the refresh)"""
    keys = ','.join(v for v, _ in slots)
    return f"[!CommandMeasure MeasurePanelScript \"IdsSaved('{keys}')\"]"


def guard_measures(ini, ids):
    """the label and sensor HWiNFO shows at each saved number, for the binding guard (every 5 updates)"""
    for i in ids:
        ini.sec(f'MeasureG_{i}', *REG, f'RegValue=Label#{i}#', 'UpdateDivider=5')
        ini.sec(f'MeasureS_{i}', *REG, f'RegValue=Sensor#{i}#', 'UpdateDivider=5')


GUARD_IDS = {
    'CPU': ['CPUTempID', 'CPUTemp2ID', 'CPUTemp3ID', 'CPUStat1ID', 'CPUStat2ID', 'CPUStat3ID', 'CPUMultID', 'CPUiGPUID', 'CPUClockID'],
    'GPU': re.findall(r"'(\w+ID)'", GPU_ORDER),
}
