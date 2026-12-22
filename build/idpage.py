"""EDIT SENSOR IDS: a page inside a panel (gear menu) listing every HWiNFO reading the panel uses.
Each slot shows what it is, its HWiNFO Gadget index in a box and the HWiNFO label for that index. Click a box, type a
new index (blank = slot empty), and the label underneath updates straight away. SAVE writes every slot to
UserSensorInput.inc and refreshes the panel; CANCEL closes the page and keeps the old numbers."""
import math
import ui
from rm import S

REG = ['Measure=Registry', 'RegHKey=HKEY_CURRENT_USER', 'RegKey=SOFTWARE\\HWiNFO64\\VSB']
CELL_H, TOP, BTN_W = 48, 50, 130


def open_action(slots):
    """gear menu button: copy the current numbers into the page and show it"""
    copy = ''.join(f'[!SetVariable IDV{k} "#{var}#"]' for k, (var, _) in enumerate(slots, 1))
    return f'[!HideMeterGroup Menu]{copy}[!SetVariable IDPg 0][!SetVariable IDPage 1][!UpdateMeasureGroup IDPage][!UpdateMeter *][!Redraw]'


def add(ini, slots, wv, hv, w0, h0, top=40, split=None, per_page=None, on_save=''):
    """slots: [(variable in UserSensorInput.inc, caption)]. Call last, so the page is drawn over the panel.
    split: slots from this index on (the ones that drive header chips) start a column of their own, after a thin divider.
    per_page: more slots than fit; each page holds this many in the same places, a button under CANCEL steps through the pages."""
    from crit import add_vars
    from panels import F, fix_key
    n_all = len(slots)
    n = per_page or n_all
    pages = math.ceil(n_all / n)
    TOP = top + 10
    grid_w = w0 - 36 - BTN_W - 16
    rows_max = max(1, (h0 - TOP - 12) // CELL_H)
    if split:
        ns = n - split
        cols_s = math.ceil(ns / rows_max)
        cols = max(math.ceil(split / rows_max) + cols_s, min(n, math.ceil(grid_w / 430)))
        cols_r = cols - cols_s
        rows = max(math.ceil(split / cols_r), math.ceil(ns / cols_s))
    else:
        cols = max(math.ceil(n / rows_max), min(n, math.ceil(grid_w / 430)))
        rows = math.ceil(n / cols)
    cw = f'((#{wv}#-{36 + BTN_W + 16})/{cols})'
    hid = '(#IDPage#=0)'
    g = 'Group=IDPage'
    ini.sec('IDCover', 'Meter=Shape', f'X={S(2)}', f'Y={S(top)}',
            f'Shape=Rectangle 0,0,{F(f"#{wv}#-4")},{F(f"#{hv}#-{top + 2}")},{S(6)} | Fill Color #BGColor#,255 | StrokeWidth 0',
            f'Shape2=Rectangle 0,0,{F(f"#{wv}#-4")},{F(f"#{hv}#-{top + 2}")},{S(6)} | Fill Color #PanelColor#,235 | StrokeWidth 0',
            'DynamicVariables=1', g, f'Hidden={hid}', 'LeftMouseUpAction=[]', 'MouseOverAction=[]', 'MouseScrollUpAction=[]', 'MouseScrollDownAction=[]',
            comment='---------- EDIT SENSOR IDS page (gear menu): covers the panel below its header while open')
    v = []
    if split:
        dx = f'18+{cols_r}*{cw}-12'
        ini.sec('IDDivider', 'Meter=Shape', 'X=0', f'Y={S(TOP)}',
                f'Shape=Line {F(dx)},{S(2)},{F(dx)},{S(rows * CELL_H - 6)} | StrokeWidth {S(1)} | Stroke Color #RuleColor#',
                'DynamicVariables=1', g, f'Hidden={hid}', comment='between the readings and the slots that drive the header chips')
    for k, (var, cap) in enumerate(slots, 1):
        pg = (k - 1) // n
        hid = f'((#IDPage#=0)||(#IDPg#<>{pg}))' if pages > 1 else '(#IDPage#=0)'
        i = (k - 1) % n
        c, r = i // rows, i % rows
        if split and i >= split:
            c, r = cols_r + (i - split) // rows, (i - split) % rows
        x = f'18+{c}*{cw}'
        y = TOP + r * CELL_H
        ini.sec(f'IDLabel{k}', *REG, f'RegValue=Label[#IDV{k}]', 'DynamicVariables=1', 'UpdateDivider=-1', 'Group=IDPage',
                'RegExpSubstitute=1', 'Substitute="^$":"-"', comment=f'slot {k}: {var}')
        ini.sec(f'IDCap{k}', 'Meter=String', 'MeterStyle=sLabel', f'Text={cap}', f'X={F(x)}', f'Y={S(y)}', f'FontSize={ui.pt(10)}',
                f'W={F(f"{cw}-16")}', f'H={S(14)}', 'ClipString=1', 'DynamicVariables=1', g, f'Hidden={hid}')
        ini.sec(f'IDBox{k}', 'Meter=Shape', f'X={F(x)}', f'Y={S(y + 17)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(69)},{S(25)},{S(3)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color [#IDLine{k}]',
                'DynamicVariables=1', g, f'Hidden={hid}', f'ToolTipText=HWiNFO Gadget index for {var}. Click to type another (blank = none).',
                f'MouseOverAction=[!SetVariable IDLine{k} "#ControlActive#"][!UpdateMeter IDBox{k}][!Redraw]',
                f'MouseLeaveAction=[!SetVariable IDLine{k} "#BoxColor#"][!UpdateMeter IDBox{k}][!Redraw]',
                f'LeftMouseUpAction=[!CommandMeasure MeasureIDIn{k} "ExecuteBatch 1"]')
        ini.sec(f'IDVal{k}', 'Meter=String', 'MeterStyle=sValue', f'Text=[#IDV{k}]', f'X={F(f"{x}+35")}', f'Y={S(y + 30)}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(13)}', f'FontColor=[#IDCol{k}]', 'DynamicVariables=1', g, f'Hidden={hid}')
        ini.sec(f'IDName{k}', 'Meter=String', 'MeterStyle=sText', f'MeasureName=IDLabel{k}', f'X={F(f"{x}+82")}', f'Y={S(y + 30)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(12)}', 'FontColor=#ValueColor#', f'W={F(f"{cw}-98")}', f'H={S(17)}', 'ClipString=1', 'DynamicVariables=1', g, f'Hidden={hid}')
        ini.sec(f'MeasureIDIn{k}', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
                f'FontSize={ui.pt(13)}', 'StringAlign=Center', 'InputNumber=1', 'InputLimit=5', f'DefaultValue=[#IDV{k}]', 'DynamicVariables=1',
                'UpdateDivider=-1', f'X2Box=IDBox{k}',
                f'Command1=[!SetVariable IDV{k} "$UserInput$"][!SetVariable IDCol{k} "#TitleColor#"][!SetVariable IDDirty 1][!UpdateMeasure IDLabel{k}]'
                f'[!UpdateMeter *][!Redraw]')
        v += [f'IDV{k}=', f'IDLine{k}=#BoxColor#', f'IDCol{k}=#ValueColor#']
    hid = '(#IDPage#=0)'
    # buttons, right column
    bx = f'#{wv}#-18-{BTN_W}'
    save = ''.join(f'[!WriteKeyValue Variables {var} "[#IDV{k}]" "#@#UserSensorInput.inc"]' for k, (var, _) in enumerate(slots, 1)) + on_save + '[!Refresh]'
    for name, yy, txt, act, lit in (('IDSave', TOP + 2, 'SAVE', save, True),
                                    ('IDCancel', TOP + 40, 'CANCEL', '[!SetVariable IDPage 0][!SetVariable IDDirty 0][!UpdateMeter *][!Redraw]', False)):
        _, a = ui.button(ini, name, 0, yy, txt, act, w=BTN_W, lit=lit, group='IDPage', hidden=hid); v.append(a)
        fix_key(ini, name, 'X', F(bx)); fix_key(ini, name + 'Text', 'X', F(f'{bx}+{BTN_W / 2}'))
    if pages > 1:
        # more slots than one page: a button where the hint would be steps to the next page (wrapping), named for it
        for pg in range(pages):
            nx = (pg + 1) % pages
            a0, a1 = nx * n + 1, min(n_all, (nx + 1) * n)
            nm = f'IDPgBtn{pg}'
            _, a2 = ui.button(ini, nm, 0, TOP + 78, f'SLOTS {a0}-{a1}', f'[!SetVariable IDPg {nx}][!UpdateMeter *][!Redraw]', w=BTN_W, lit=False,
                              group='IDPage', hidden=f'((#IDPage#=0)||(#IDPg#<>{pg}))'); v.append(a2)
            fix_key(ini, nm, 'X', F(bx)); fix_key(ini, nm + 'Text', 'X', F(f'{bx}+{BTN_W / 2}'))
        v.append('IDPg=0')
    else:
        ini.sec('IDHint', 'Meter=String', 'MeterStyle=sLabel', 'Text=#IDHint#', f'X={F(f"#{wv}#-18")}', f'Y={S(TOP + 86)}', 'StringAlign=Right',
                f'FontSize={ui.pt(9)}', f'W={S(BTN_W + 20)}', f'H={S(28)}', 'ClipString=2', 'DynamicVariables=1', g, f'Hidden={hid}')
    v += ['IDPage=0', 'IDDirty=0', 'IDHint=CLICK A NUMBER TO#CRLF#CHANGE IT']
    add_vars(ini, v)
    return rows, cols


def caption(var):
    import re
    s = var[:-2] if var.endswith('ID') else var
    s = re.sub(r'^(CPU|GPU|Fr)', '', s)
    m = {'Temp': 'TEMP', 'Temp2': 'TEMP 2', 'Temp3': 'TEMP 3', 'Mult': 'MULTIPLIER', 'iGPU': 'IGPU', 'Clock': 'CLOCK', 'FpsPres': 'FPS PRESENTED',
         'FpsDisp': 'FPS DISPLAYED', 'LimPower': 'LIMIT: POWER', 'LimTherm': 'LIMIT: THERMAL', 'LimVolt': 'LIMIT: RELIABILITY V', 'LimMaxV': 'LIMIT: MAX VOLTAGE', 'LimUtil': 'LIMIT: UTILIZATION', 'LimSLI': 'LIMIT: SLI',
         'Fps': 'FRAMERATE', 'Low': '1% LOW', 'Ft': 'FRAME TIME', 'GpuBusy': 'GPU BUSY', 'Disp': 'DISPLAYED', 'Pres': 'PRESENTED', 'CpuBusy': 'CPU BUSY',
         'Lat': 'LATENCY'}
    if s in m:
        return m[s]
    mm = re.match(r'^Stat(\d+)$', s)
    if mm:
        return f'READING {mm.group(1)}'
    return s.upper()
