"""X2ui Settings (theme + user colour layer, background, suite options) and Quick Launch."""
from rm import Ini, S, write_text
from common import skin_head, ICON, ROOT, CLOSE, GEARSVG
from svg2rm import icon_shapes
import ui, foundation
from crit import add_vars
from panels import F, fix_key, resize_action, gear_fix, frame_var, gear_menu_var
from slots import frame, head, icon_vars

W, H = 575, 826     # same footprint as Critical Monitoring (height follows #CritH#); opens on top of it
THEMES = [(2, 'LEGACY'), (1, 'PATINA'), (3, 'GRAPHITE'), (4, 'PHOSPHOR')]   # picker order; the number is the theme file
EFFECTS = [('None', 'NONE'), ('Backdrop', 'BACKDROP'), ('Translucent', 'TRANSLUCENT'), ('Acrylic', 'ACRYLIC'), ('Blur', 'BLUR'), ('Mica', 'MICA'),
           ('MicaAlt', 'MICA ALT'), ('MicaAcrylic', 'MICA ACRYLIC')]
ROWS = 4           # visible colour rows (4.0.6: one fewer, for the LAYOUT row)
RY0, RH = 668, 24.5


def vol_step(d):
    """one volume notch: change Rainmeter's mixer volume, then play the notch at the new level (that also puts Rainmeter in
    the Windows mixer the first time), then read the level back once the mixer has caught up"""
    return (f'[!CommandMeasure MeasureVolApp "SetVolume {d:+d}"][!Delay 60][Play "#@#Sounds\\UI\\Functions\\Notch.wav"][!Delay 250]'
            '[!UpdateMeasure MeasureVolParent][!UpdateMeasure MeasureVolApp][!UpdateMeasure MeasureVolume][!UpdateMeter *][!Redraw]')


def write_silent():
    # 0.1 s of silence (16-bit mono PCM), played on load to register Rainmeter in the Windows mixer
    import io, os, wave, rm
    b = io.BytesIO()
    with wave.open(b, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050); w.writeframes(b'\x00\x00' * 2205)
    p = os.path.join(rm.OUT, '@Resources', 'Sounds', 'UI', 'Functions', 'Silent.wav')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(b.getvalue())


def x2settings():
    ini = Ini('X2UI Settings\nTheme (four built-in themes plus your User layer), background effect and opacity, suite options and every\n'
              'theme colour. Colour edits go to @Resources\\Themes\\Custom<n>.inc for the theme you are on (each theme keeps its own); RESET TO DEFAULTS empties it.')
    skin_head(ini, 'X2ui Settings', W, H,
              extra_vars=['@Include6=#ROOTCONFIGPATH#Skins\\Quick Launch\\Apps.inc', 'CClose=#ControlColor#', 'Dot=·', 'SetW=#CritW#', 'UserInfo=', 'UpdText=V#Version#', 'GMText=', 'AutoGMText=ON', 'AutoUpdText=ON', 'ListHead=', 'ResetText=',
                          'ScrollY=668', 'ScrollH=60', *[f'L{i}{k}=' for i in range(ROWS) for k in ('Name', 'Key', 'Val', 'Head')],
                          *[f'L{i}Sw=0,0,0,0' for i in range(ROWS)], *[f'L{i}Dot=0,0,0,0' for i in range(ROWS)]])
    frame_var(ini, 'SetW', 'CritH')
    ini.sec('MeasureSettings', 'Measure=Script', 'ScriptFile=#@#Scripts\\SettingsView.lua', 'UpdateDivider=-1')
    # Rainmeter's own volume in the Windows mixer (AppVolume plugin, as in X2ui 2): the parent's string is the device name ("Speakers"),
    # so the number comes from GetVolumeFromAppName (0-1) and changes go through the child measure.
    ini.sec('MeasureVolParent', 'Measure=Plugin', 'Plugin=AppVolume', 'IgnoreSystemSound=1', 'UpdateDivider=5')
    ini.sec('MeasureVolApp', 'Measure=Plugin', 'Plugin=AppVolume', 'Parent=MeasureVolParent', 'AppName=Rainmeter.exe', 'NumType=Volume', 'UpdateDivider=5')
    # After a reboot Rainmeter has no session in the Windows mixer until it plays a sound, so the child measure found nothing
    # and the first notch logged "Child measure index is out of range". A silent sound on load puts Rainmeter in the mixer,
    # then the parent and child are read again.
    ini.sec('MeasureVolWake', 'Measure=Calc', 'Formula=1', 'UpdateDivider=-1',
            'OnUpdateAction=[Play "#@#Sounds\\UI\\Functions\\Silent.wav"][!Delay 500][!UpdateMeasure MeasureVolParent][!UpdateMeasure MeasureVolApp][!UpdateMeasure MeasureVolume][!UpdateMeter *][!Redraw]')
    write_silent()
    ini.sec('MeasureVolume', 'Measure=Calc', 'Formula=Round(Clamp([MeasureVolParent:GetVolumeFromAppName(Rainmeter.exe)],0,1)*100)', 'MinValue=0', 'MaxValue=100',
            'DynamicVariables=1', 'UpdateDivider=5')
    ini.sec('MeasureUpdate', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\X2ui-Update.ps1" -Root "#ROOTCONFIGPATH#." -Check',
            'State=Hide', 'OutputType=UTF8', 'Timeout=60000', 'FinishAction=[!SetVariable UpdText "[MeasureUpdate]"][!UpdateMeter *][!Redraw]')
    ini.sec('MeasureApply', 'Measure=Plugin', 'Plugin=RunCommand', 'Program=powershell.exe',
            'Parameter=-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "#@#Scripts\\X2ui-Update.ps1" -Root "#ROOTCONFIGPATH#." -Apply',
            'State=Hide', 'OutputType=UTF8', 'Timeout=300000', 'FinishAction=[!SetVariable UpdText "[MeasureApply]"][!UpdateMeter *][!Redraw]',
            # after an install, Rainmeter reloads every skin so the new files and version show at once
            'IfMatch=UPDATED TO V', 'IfMatchAction=[!RefreshApp]')
    ini.sec('MeasureUpdState', 'Measure=String', 'String=#UpdText#', 'DynamicVariables=1', 'IfMatch=AVAILABLE',
            'IfMatchAction=[!SetOption BtnCheckText Text "INSTALL"][!SetOption BtnCheck LeftMouseUpAction """[!SetVariable UpdText "INSTALLING..."][!UpdateMeter *][!Redraw][!CommandMeasure MeasureApply "Run"]"""]',
            comment='when a newer release is found, CHECK NOW becomes INSTALL')
    inputs = [('Opacity', 501, 280, 70, 'SetOpacity'), ('BGColor', 461, 318, 110, 'SetBG')]
    for name, x, y, w, fn in inputs:
        ini.sec(f'MeasureIn{name}', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
                f'FontSize={ui.pt(13)}', 'StringAlign=Center', f'X={S(x)}', f'Y={S(y)}', f'W={S(w)}', f'H={S(30)}', f'DefaultValue=#{name}#', 'UpdateDivider=-1',
                'DynamicVariables=1', f'Command1=[!CommandMeasure MeasureSettings "{fn}([[$UserInput$]])"]')
    ini.sec('MeasureInColour', 'Measure=Plugin', 'Plugin=InputText', 'SolidColor=#ChipOnFill#', 'FontColor=#ValueColor#', 'FontFace=#FontFace#',
            f'FontSize={ui.pt(11)}', 'StringAlign=Center', f'X={S(401)}', 'Y=[#EditY]', f'W={S(120)}', f'H={S(22)}', 'DefaultValue=[#EditVal]', 'UpdateDivider=-1',
            'DynamicVariables=1', 'Command1=[!CommandMeasure MeasureSettings "SetColour([[$UserInput$]])"]')
    head(ini, 'X2UI', 'SETTINGS')
    v = ['EditY=0', 'EditVal=']

    def section(t, y):
        ini.sec(f'Sec{y}', 'Meter=String', 'MeterStyle=sLabel', f'Text={t}', f'X={S(20)}', f'Y={S(y)}', f'FontSize={ui.pt(11)}')
        ui.rule(ini, f'SecRule{y}', 20, y + 16.5, 535)

    def label(t, y, tip=None):
        ini.sec(f'Lab{y}', 'Meter=String', 'MeterStyle=sLabel', f'Text={t}', f'X={S(20)}', f'Y={S(y + 15)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(12)}',
                *([f'ToolTipText={tip}'] if tip else []))

    def btn(name, x, y, w, text, act, text_var=None, lit=False):
        _, a = ui.button(ini, name, x, y, text, act, w=w, lit=lit, text_var=text_var)
        v.append(a)
        fix_key(ini, name + 'Text', 'FontColor', f'[#{name}Col]')
        v.append(f'{name}Col=#ChipOffText#')

    gw = (535 - 30) / 4
    section('THEME', 49)
    for i, (n, t) in enumerate(THEMES):
        btn(f'BtnTheme{n}', 20 + i * (gw + 10), 74, gw, t, f'[!CommandMeasure MeasureSettings "SetTheme({n})"]')
    ini.sec('UserInfo', 'Meter=String', 'MeterStyle=sLabel', 'Text=#UserInfo#', f'X={S(20)}', f'Y={S(125)}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(10)}',
            f'W={S(535)}', f'H={S(16)}', 'ClipString=1',
            'InlinePattern2=^[A-Z ]+(?= ·)', 'InlineSetting2=Color | #TertiaryColor#', 'InlinePattern3=\\d+(?= COLOU?RS? CHANGED)', 'InlineSetting3=Color | #UnitColor#')
    section('BACKGROUND EFFECT', 151)
    for i, (key, t) in enumerate(EFFECTS):
        r, c = divmod(i, 4)
        btn(f'BtnFx{key}', 20 + c * (gw + 10), 176 + r * 36, gw, t, f'[!CommandMeasure MeasureSettings "SetEffect(\'{key}\')"]')
    section('BACKGROUND', 253)
    label('OPACITY', 280)
    ini.sec('OpacityBar', 'Meter=Shape', f'X={S(327)}', f'Y={S(290)}', *__import__('panels').fill_bar_shapes('149', 10, '(#Opacity#/255)'),
            'DynamicVariables=1', 'MouseScrollUpAction=[!CommandMeasure MeasureSettings "SetOpacity(#Opacity#+10)"]',
            'MouseScrollDownAction=[!CommandMeasure MeasureSettings "SetOpacity(#Opacity#-10)"]', 'ToolTipText=Scroll to change')
    ui.box(ini, 'OpacityBox', 485, 280, 70, 30, extra=['LeftMouseUpAction=[!CommandMeasure MeasureInOpacity "ExecuteBatch 1"]'])
    ini.sec('OpacityVal', 'Meter=String', 'MeterStyle=sValue', 'Text=#Opacity#', f'X={S(520)}', f'Y={S(295)}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(13)}')
    label('COLOUR', 318, 'Background colour for the current theme (each theme keeps its own)')
    ini.sec('BGSwatch', 'Meter=Shape', f'X={S(407)}', f'Y={S(318)}',
            f'Shape=Rectangle {S(.5)},{S(.5)},{S(29)},{S(29)},{S(3)} | Fill Color #BGColor# | StrokeWidth {S(1)} | Stroke Color #BoxColor#', 'DynamicVariables=1')
    ui.box(ini, 'BGBox', 445, 318, 110, 30, extra=['LeftMouseUpAction=[!CommandMeasure MeasureInBGColor "ExecuteBatch 1"]'])
    ini.sec('BGVal', 'Meter=String', 'MeterStyle=sValue', 'Text=#BGColor#', f'X={S(500)}', f'Y={S(333)}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(13)}')
    section('SUITE', 359)
    label('RAINMETER VOLUME', 386, 'Rainmeter\'s volume in the Windows mixer (alerts, alarms, chimes)')
    for i, (t, d, x) in enumerate((('◀', -10, 259), ('▶', 10, 455))):
        btn(f'BtnVol{i}', x, 386, 30, t, vol_step(d), lit=True)
    sc = [f'MouseScrollUpAction={vol_step(2)}', f'MouseScrollDownAction={vol_step(-2)}']
    ini.sec('VolBar', 'Meter=Shape', f'X={S(297)}', f'Y={S(396)}', *__import__('panels').fill_bar_shapes('150', 10, '([MeasureVolume]/100)'), 'DynamicVariables=1',
            *sc, 'ToolTipText=Scroll to change')
    ui.box(ini, 'VolBox', 493, 386, 62, 30, extra=sc)
    ini.sec('VolVal', 'Meter=String', 'MeterStyle=sValue', 'MeasureName=MeasureVolume', 'NumOfDecimals=0', 'Text=%1%', f'X={S(524)}', f'Y={S(401)}',
            'StringAlign=CenterCenter', f'FontSize={ui.pt(13)}')
    label('SCALE', 424, 'Size of the whole suite (1.00 = designed for a 1440 px tall screen)')
    # right-aligned: scale - / value / +
    px = 555 - 30
    bx = px - 8 - 70
    btn('BtnScaleDn', bx - 8 - 30, 424, 30, '−', '[!CommandMeasure MeasureSettings "SetScale(-0.05)"]')
    ui.box(ini, 'ScaleBox', bx, 424, 70, 30)
    ini.sec('ScaleVal', 'Meter=String', 'MeterStyle=sValue', 'Text=[#ScaleText]', f'X={S(bx + 35)}', f'Y={S(439)}', 'StringAlign=CenterCenter', f'FontSize={ui.pt(13)}')
    btn('BtnScaleUp', px, 424, 30, '+', '[!CommandMeasure MeasureSettings "SetScale(0.05)"]')
    # LAYOUT (4.0.6): RUN SETUP, AUTO LAYOUT (X2UI's arrangement for this screen, sizes and places, ROWS back to DEFAULT),
    # RESTORE USER LAYOUT (the panels you moved or resized back where you put them; X2uiLayout.lua keeps UserLayout.inc)
    label('LAYOUT', 462)
    rw = ui.chip_w('RESTORE USER LAYOUT'); lw = ui.chip_w('AUTO LAYOUT')
    rx = 555 - rw; lx = rx - 8 - lw; sx = lx - 8 - 107
    btn('BtnSetup', sx, 462, 107, 'RUN SETUP', f'[!ActivateConfig "{ROOT}\\Setup" "Setup.ini"]', lit=True)
    btn('BtnLayout', lx, 462, lw, 'AUTO LAYOUT', '[!CommandMeasure MeasureSettings "AutoLayout()"]', lit=True)
    btn('BtnUserLayout', rx, 462, rw, 'RESTORE USER LAYOUT', '[!CommandMeasure MeasureSettings "RestoreUserLayout()"]', lit=True)
    label('GAME MODE LAYOUT', 500)
    btn('BtnGMStacked', 310, 500, 93, 'STACKED', '[!CommandMeasure MeasureSettings "SetGM(\'Stacked\')"]')
    btn('BtnGMRow', 411, 500, 144, 'ULTRAWIDE ROW', '[!CommandMeasure MeasureSettings "SetGM(\'Row\')"]')
    label('AUTO GAME MODE', 538)
    ini.sec('AutoGMNote', 'Meter=String', 'MeterStyle=sLabel', 'Text=WHEN A GAME STARTS', 'ToolTipText=Steam, Epic, GOG, EA, Ubisoft and Xbox games, plus anything in the list', f'X={S(168)}', f'Y={S(553)}', 'StringAlign=LeftCenter',
            f'FontSize={ui.pt(9)}')
    btn('BtnAutoGM', 404, 538, 48, 'ON', '[!CommandMeasure MeasureSettings "Toggle(\'AutoGameMode\')"]', text_var='#AutoGMText#')
    btn('BtnGMList', 460, 538, 95, 'EDIT LIST', '[!CommandMeasure MeasureXS "Open(1)"]', lit=True)
    label('UPDATES', 576)
    ini.sec('UpdNote', 'Meter=String', 'MeterStyle=sLabel', 'Text=#UpdText#', 'FontColor=#TitleColor#', f'X={S(273)}', f'Y={S(591)}', 'StringAlign=RightCenter', f'FontSize={ui.pt(9)}',
            f'W={S(253)}', f'H={S(18)}', 'ClipString=1', 'ToolTipText=#UpdText#')
    btn('BtnAutoUpd', 281, 576, 155, 'AUTO UPDATE: ON', '[!CommandMeasure MeasureSettings "Toggle(\'AutoUpdate\')"]', text_var='AUTO UPDATE: #AutoUpdText#')
    btn('BtnCheck', 444, 576, 111, 'CHECK NOW', '[!SetVariable UpdText "CHECKING..."][!UpdateMeter *][!Redraw][!CommandMeasure MeasureUpdate "Run"]', lit=True)
    section('COLOURS', 618)
    ini.sec('ColNote', 'Meter=String', 'MeterStyle=sLabel', 'Text=SCROLL  ·  CLICK A VALUE TO EDIT  ·  HOVER A NAME FOR ITS VARIABLE', f'X={S(20)}',
            f'Y={S(643)}', f'FontSize={ui.pt(9)}', f'W={S(535)}', f'H={S(14)}', 'ClipString=1')
    for i in range(ROWS):
        y = RY0 + i * RH
        sc = ['MouseScrollUpAction=[!CommandMeasure MeasureSettings "Scroll(-1)"]', 'MouseScrollDownAction=[!CommandMeasure MeasureSettings "Scroll(1)"]']
        ini.sec(f'L{i}Back', 'Meter=Shape', f'X={S(20)}', f'Y={S(y)}', f'Shape=Rectangle 0,0,{S(521)},{S(RH)} | Fill Color 0,0,0,1 | StrokeWidth 0',
                f'Shape2=Line 0,{S(RH - .5)},{S(521)},{S(RH - .5)} | StrokeWidth {S(1)} | Stroke Color [#L{i}Rule]', 'DynamicVariables=1', *sc,
                comment=f'---------- colour row {i}')
        ini.sec(f'L{i}Head', 'Meter=String', 'MeterStyle=sLabel', f'Text=[#L{i}Head]', f'X={S(20)}', f'Y={S(y + 15)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(9)}', *sc)
        ini.sec(f'L{i}Name', 'Meter=String', 'MeterStyle=sText', f'Text=[#L{i}Name]', f'X={S(24)}', f'Y={S(y + RH / 2)}', 'StringAlign=LeftCenter',
                f'FontSize={ui.pt(13)}', f'W={S(339)}', f'H={S(18)}', 'ClipString=1', f'ToolTipText=[#L{i}Key]', *sc)
        ini.sec(f'L{i}Swatch', 'Meter=Shape', f'X={S(373)}', f'Y={S(y + RH / 2 - 9)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(17)},{S(17)},{S(2)} | Fill Color [#L{i}Sw] | StrokeWidth {S(1)} | Stroke Color [#L{i}SwB]',
                'DynamicVariables=1', *sc)
        ini.sec(f'L{i}ValBox', 'Meter=Shape', f'X={S(401)}', f'Y={S(y + 1)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{S(119)},{S(RH - 3)},{S(3)} | Fill Color 0,0,0,1 | StrokeWidth {S(1)} | Stroke Color [#L{i}VB]', 'DynamicVariables=1',
                f'LeftMouseUpAction=[!CommandMeasure MeasureSettings "Edit({i})"]', *sc)
        ini.sec(f'L{i}Val', 'Meter=String', 'MeterStyle=sValue', f'Text=[#L{i}Val]', f'X={S(461)}', f'Y={S(y + RH / 2)}', 'StringAlign=CenterCenter',
                f'FontSize={ui.pt(11)}', 'FontWeight=400', *sc)
        ini.sec(f'L{i}Changed', 'Meter=Shape', f'X={S(533)}', f'Y={S(y + RH / 2 - 2.5)}', f'Shape=Ellipse {S(2.5)},{S(2.5)},{S(2.5)} | Fill Color [#L{i}Dot] | StrokeWidth 0',
                'DynamicVariables=1', 'ToolTipText=Changed in your User theme')
        v += [f'L{i}Rule=0,0,0,0', f'L{i}SwB=0,0,0,0', f'L{i}VB=0,0,0,0']
    ini.sec('ColScroll', 'Meter=Shape', f'X={S(551)}', f'Y={S(RY0)}',
            f'Shape=Rectangle 0,0,{S(3)},{S(ROWS * RH)},{S(1.5)} | Fill Color #RuleColor# | StrokeWidth 0',
            f'Shape2=Rectangle 0,(([#ScrollY]-{RY0})*#Scale#),{S(3)},([#ScrollH]*#Scale#),{S(1.5)} | Fill Color #ControlColor# | StrokeWidth 0', 'DynamicVariables=1')
    ui.rule(ini, 'FootRule', 20, 0, 535)
    fix_key(ini, 'FootRule', 'Y', F('#CritH#-57.5'))
    ini.sec('ResetNote', 'Meter=String', 'MeterStyle=sLabel', 'Text=#ResetText#', f'X={S(20)}', f'Y={F("#CritH#-31")}', 'StringAlign=LeftCenter', f'FontSize={ui.pt(9)}',
            f'W={S(354)}', f'H={S(14)}', 'ClipString=1')
    btn('BtnReset', 555 - ui.chip_w('RESET TO DEFAULTS'), 0, ui.chip_w('RESET TO DEFAULTS'), 'RESET TO DEFAULTS', '[!CommandMeasure MeasureSettings "Reset()"]', lit=True)
    fix_key(ini, 'BtnReset', 'Y', F('#CritH#-46')); fix_key(ini, 'BtnResetText', 'Y', F('#CritH#-31'))
    add_vars(ini, v + ['ScaleText=1.00'])
    import xspages
    xspages.add(ini, F, fix_key, add_vars, QL_OPTIONS, list(QL_ICONS))
    ini.write('Skins/X2ui Settings/X2ui Settings.ini')
    # the colour list: key, label, group
    rows = []
    for g, keys in foundation.KEYS:
        rows.append(f'{{h="{g.upper()}"}}')
        for k, desc in keys:
            rows.append(f'{{k="{k}", n="{desc}"}}')
    write_text('@Resources/Scripts/SettingsView.lua', SETTINGS_LUA.replace('--ROWS--', ',\n    '.join(rows)).replace('--NROWS--', str(ROWS))
               .replace('--RY0--', str(RY0)).replace('--RH--', str(RH)))
    write_text('@Resources/GameList.txt', '; X2UI auto game mode: one program per line (the .exe name). Steam, Epic and Xbox games are found\n'
               '; automatically from their install folders (programs with a window only); add anything else here.\n'
               '; Start a line with ! for a program that should never count as a game, e.g. !wallpaper64.exe\n'
               '; The last program that switched game mode on is GMLastGame in Variables.inc.\nexample-game.exe\n')


SETTINGS_LUA = r'''-- SettingsView.lua (X2UI 4): X2ui Settings.
local ROWS = {
    --ROWS--
}
local N, RY0, RH = --NROWS--, --RY0--, --RH--
local VARS, USERFILE, top, editing = nil, nil, 0, nil
local THEMES = { 'PATINA', 'LEGACY', 'GRAPHITE', 'PHOSPHOR' }   -- by theme number
local EFFECTS = { 'None', 'Backdrop', 'Translucent', 'Acrylic', 'Blur', 'Mica', 'MicaAlt', 'MicaAcrylic' }

local function v(k) return SKIN:GetVariable(k) or '' end
local function set(k, v)
    -- Rainmeter evaluates a !SetVariable value wrapped in parentheses as a formula, so outside text such as a track named
    -- "(at 5'3 btw)" logged an error on every update. Text in parentheses (anything but numbers and operators, no
    -- variables) gets a zero-width space after the closing parenthesis, which keeps it text.
    if type(v) == 'string' and v:match('^%s*%(.*%)%s*$') and not v:find('[#%[]') and v:find('[^%d%.%s%+%-%*/%%%^%(%)<>=?:,&|!]') then v = v .. '\226\128\139' end
    SKIN:Bang('!SetVariable', k, v)
end
local function write(k, val, file) SKIN:Bang('!WriteKeyValue', 'Variables', k, val, file or VARS) end
local function refreshAll() SKIN:Bang('!RefreshGroup', 'X2ui') end

-- keys in Custom<Theme>.inc (read straight from the file: those are this theme's changed colours)
local function userKeys()
    local t, n = {}, 0
    local f = io.open(USERFILE, 'rb')
    if not f then return t, 0 end
    local s = f:read('*all'); f:close()
    if s:sub(1, 2) == '\255\254' then s = s:sub(3):gsub('(.)%z', '%1') end
    for k, val in s:gmatch('\n[ \t]*([%w]+)[ \t]*=[ \t]*([^\r\n]*)') do if val ~= '' then t[k] = val; n = n + 1 end end
    return t, n
end

local function chip(name, lit)
    set(name .. 'Fill', lit and '#ChipOnFill#' or '#ChipOffFill#')
    set(name .. 'Col', lit and '#ChipOnText#' or '#ChipOffText#')
end

local function showRows()
    local user = userKeys()
    for i = 0, N - 1 do
        local r = ROWS[top + i + 1]
        local p = 'L' .. i
        if r and r.h then
            set(p .. 'Head', r.h); set(p .. 'Name', ''); set(p .. 'Val', ''); set(p .. 'Key', '')
            set(p .. 'Sw', '0,0,0,0'); set(p .. 'SwB', '0,0,0,0'); set(p .. 'VB', '0,0,0,0'); set(p .. 'Dot', '0,0,0,0'); set(p .. 'Rule', '#RuleColor#')
        elseif r then
            local val = v(r.k)
            set(p .. 'Head', ''); set(p .. 'Name', r.n); set(p .. 'Key', '#' .. r.k .. '#'); set(p .. 'Val', val)
            set(p .. 'Sw', val); set(p .. 'SwB', '#BoxColor#'); set(p .. 'VB', '#BoxColor#'); set(p .. 'Rule', '0,0,0,0')
            set(p .. 'Dot', user[r.k] and '#UnitColor#' or '0,0,0,0')
        else
            for _, s in ipairs({ 'Head', 'Name', 'Val', 'Key' }) do set(p .. s, '') end
            for _, s in ipairs({ 'Sw', 'SwB', 'VB', 'Dot', 'Rule' }) do set(p .. s, '0,0,0,0') end
        end
    end
    local span = N * RH
    local h = math.max(16, span * N / #ROWS)
    set('ScrollH', string.format('%.1f', h)); set('ScrollY', string.format('%.1f', RY0 + (top / math.max(1, #ROWS - N)) * (span - h)))
end

local function show()
    local theme = tonumber(v('Theme')) or 2
    local _, changed = userKeys()
    for n = 1, 4 do chip('BtnTheme' .. n, n == theme) end
    set('UserInfo', THEMES[theme] .. ' ' .. v('Dot') .. ' ' .. ((changed > 0) and (changed .. (changed == 1 and ' COLOUR' or ' COLOURS') .. ' CHANGED (THIS THEME ONLY)')
        or 'DEFAULT COLOURS'))
    set('ResetText', 'RESTORES ' .. THEMES[theme] .. ' DEFAULTS')
    for _, e in ipairs(EFFECTS) do chip('BtnFx' .. e, v('Effect') == e) end
    chip('BtnGMStacked', v('GameModeLayout') ~= 'Row'); chip('BtnGMRow', v('GameModeLayout') == 'Row')
    local agm = v('AutoGameMode') == '1'; chip('BtnAutoGM', agm); set('AutoGMText', agm and 'ON' or 'OFF')
    local au = v('AutoUpdate') == '1'; chip('BtnAutoUpd', au); set('AutoUpdText', au and 'ON' or 'OFF')
    for _, b in ipairs({ 'BtnVol0', 'BtnVol1', 'BtnScaleDn', 'BtnScaleUp', 'BtnSetup', 'BtnGMList', 'BtnCheck', 'BtnReset' }) do chip(b, true) end
    set('ScaleText', string.format('%.2f', tonumber(v('Scale')) or 1))
    showRows()
    SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

function Initialize()
    -- X2ui Settings has Critical Monitoring's footprint and opens on top of it; in Game Mode (Critical Monitoring is
    -- hidden) it opens in the middle of the screen Master Control is on
    dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiPlace.lua')))
    local root = SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\'
    if tonumber(SKIN:ReplaceVariables('#GM#')) == 1 then
        local sc = tonumber(SKIN:ReplaceVariables('#Scale#')) or 1
        local w = (tonumber(SKIN:ReplaceVariables('#CritW#')) or 575) * sc
        local h = (tonumber(SKIN:ReplaceVariables('#CritH#')) or 826) * sc
        X2Place.centre(w, h, root .. 'Master Control')
        SKIN:Bang('!ZPos', '1')
    elseif X2Place.over(root .. 'Critical Monitoring') then SKIN:Bang('!ZPos', '1') end
    VARS = SKIN:ReplaceVariables('#@#Variables.inc')
    USERFILE = SKIN:ReplaceVariables('#@#Themes\\Custom' .. (tonumber(v('Theme')) or 2) .. '.inc')
    show()
end

function SetTheme(n) write('Theme', tostring(n)); refreshAll() end
function SetEffect(e) write('Effect', e); refreshAll() end
function SetGM(m) write('GameModeLayout', m); set('GameModeLayout', m); show() end
function Toggle(k) local n = (v(k) == '1') and '0' or '1'; write(k, n); set(k, n); show() end

function SetOpacity(x)
    x = tonumber(SKIN:ParseFormula('(' .. tostring(x) .. ')') or x)
    if not x then return end
    x = math.max(0, math.min(255, math.floor(x)))
    write('Opacity', tostring(x)); refreshAll()
end

local function rgb(s)
    s = (s or ''):gsub('%s', '')
    local p = {}
    for n in s:gmatch('[^,]+') do p[#p + 1] = tonumber(n) end
    if #p < 3 or #p > 4 then return nil end
    for _, n in ipairs(p) do if n < 0 or n > 255 then return nil end end
    return s
end

function SetBG(s) s = rgb(s); if s then write('BGColor', s, USERFILE); refreshAll() end end   -- per theme (Custom<Theme>.inc)

function SetScale(d)
    local s = math.max(0.4, math.min(3, (tonumber(v('Scale')) or 1) + d))
    write('Scale', string.format('%.2f', s)); refreshAll()
end

function Scroll(d) top = math.max(0, math.min(#ROWS - N, top + d)); showRows(); SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw') end

function Edit(i)
    local r = ROWS[top + i + 1]
    if not r or not r.k then return end
    editing = r.k
    for _, o in ipairs({ 'X', 'Y', 'W', 'H' }) do SKIN:Bang('!SetOption', 'MeasureInColour', o, '[L' .. i .. 'ValBox:' .. o .. ']') end
    set('EditVal', v(r.k))
    SKIN:Bang('!UpdateMeasure', 'MeasureInColour')
    SKIN:Bang('!CommandMeasure', 'MeasureInColour', 'ExecuteBatch 1')
end

function SetColour(s)
    s = rgb(s)
    if not s or not editing then return end
    write(editing, s, USERFILE)
    refreshAll()
end

-- AUTO LAYOUT: every panel laid out again as X2UI's layout for this screen has it, sizes and places, with ROWS back to
-- DEFAULT (X2Deploy.launch, fresh). A hand-picked setup has no layout to go back to: Setup opens instead.
function AutoLayout()
    local mode = v('SetupMode'):lower()
    if mode == 'pick' or v('LayoutName') == '' or v('SetupDone') ~= '1' then
        SKIN:Bang('!ActivateConfig', SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Setup', 'Setup.ini')
        return
    end
    dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiDeploy.lua')))
    X2Deploy.launch(tonumber(v('LayoutMonitor')) or 1, mode == 'game' and 'game' or 'full', v('ModuleChoice'), true, true)
end

-- RESTORE USER LAYOUT: the panels you moved or resized back where you put them (X2uiUser.lua; UserLayout.inc)
function RestoreUserLayout()
    dofile(SKIN:MakePathAbsolute(SKIN:ReplaceVariables('#@#Scripts\\X2uiUser.lua')))
    if X2User.restore() == 0 then
        SKIN:Bang('!SetVariable', 'UserInfo', 'NO USER LAYOUT YET ' .. v('Dot') .. ' MOVE OR RESIZE A PANEL FIRST'); SKIN:Bang('!UpdateMeter', 'UserInfo'); SKIN:Bang('!Redraw')
    end
end

function Reset()
    local f = io.open(USERFILE, 'wb')
    if f then
        local text = '; ' .. THEMES[tonumber(v('Theme')) or 2] .. ': your colour edits (only the colours you changed in X2ui Settings).\r\n[Variables]\r\n'
        f:write('\255\254' .. text:gsub('.', function(c) return c .. '\0' end)); f:close()
    end
    refreshAll()
end
'''


# ================================================================================ QUICK LAUNCH
QL_ICONS = {
    'browser': ICON['globe'], 'files': ICON['folder'], 'terminal': ICON['terminal'],
    'taskmgr': '<path d="M22 12h-4l-3 9L9 3l-3 9H2"></path>',
    'settings': GEARSVG,
    'mixer': ICON['sliders'], 'notepad': ICON['notes'],
    'calculator': '<rect x="4" y="2" width="16" height="20" rx="2"></rect><path d="M8 6h8M8 11h.01M12 11h.01M16 11h.01M8 15h.01M12 15h.01M16 15h.01M8 19h.01M12 19h4"></path>',
    'music': ICON['music'],
    'video': '<rect x="3" y="3" width="18" height="18" rx="2"></rect><path d="M7 3v18M17 3v18M3 7.5h4M3 12h18M3 16.5h4M17 7.5h4M17 16.5h4"></path>',
    'photos': '<rect x="3" y="3" width="18" height="18" rx="2"></rect><circle cx="9" cy="9" r="2"></circle><path d="M21 15l-5-5L5 21"></path>',
    'mail': '<rect x="2" y="4" width="20" height="16" rx="2"></rect><path d="M22 7l-10 6L2 7"></path>',
    'calendar': ICON['calendar'], 'games': ICON['gamepad'],
    'chat': '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>',
    'fan': ICON['fan'], 'monitoring': ICON['bars'],
    'snip': '<circle cx="6" cy="6" r="3"></circle><circle cx="6" cy="18" r="3"></circle><path d="M20 4L8.1 15.9M14.5 14.5L20 20M8.1 8.1L12 12"></path>',
    'downloads': '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><path d="M7 10l5 5 5-5M12 15V3"></path>',
    'documents': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><path d="M14 2v6h6"></path>',
    'recycle': '<path d="M3 6h18M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M10 11v6M14 11v6"></path>',
    'devices': '<rect x="5" y="5" width="14" height="14" rx="2"></rect><rect x="9" y="9" width="6" height="6"></rect><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"></path>',
    'network': '<path d="M5 12.55a11 11 0 0 1 14.08 0M1.42 9a16 16 0 0 1 21.16 0M8.53 16.11a6 6 0 0 1 6.95 0M12 20h.01"></path>',
    'camera': '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3z"></path><circle cx="12" cy="13" r="3"></circle>',
    'control': '<rect x="3" y="3" width="18" height="18" rx="2"></rect><path d="M7 8h4M15 8h2M7 12h2M13 12h4M7 16h6M17 16h0"></path><circle cx="13" cy="8" r="1.5"></circle><circle cx="11" cy="12" r="1.5"></circle><circle cx="15" cy="16" r="1.5"></circle>',
    'modules': '<rect x="3" y="3" width="5" height="5"></rect><rect x="9.5" y="3" width="5" height="5"></rect><rect x="16" y="3" width="5" height="5"></rect>'
               '<rect x="3" y="9.5" width="5" height="5"></rect><rect x="9.5" y="9.5" width="5" height="5"></rect><rect x="16" y="9.5" width="5" height="5"></rect>'
               '<rect x="3" y="16" width="5" height="5"></rect><rect x="9.5" y="16" width="5" height="5"></rect><rect x="16" y="16" width="5" height="5"></rect>',
    # power-user tools (X2UI 4.0.5): drawn on the same 24-unit grid and stroke as the rest
    'events': '<rect x="3" y="3" width="18" height="18" rx="2"></rect><path d="M7 8h10M7 12h4M7 16h3"></path><path d="M16 10.5l4 7h-8z"></path>'
              '<path d="M16 13v1.6M16 16.2h.01"></path>',
    'startup': '<path d="M12 2.5c3 2.2 4.5 5.6 4.5 9.5l-2 4h-5l-2-4c0-3.9 1.5-7.3 4.5-9.5z"></path><circle cx="12" cy="9.5" r="1.8"></circle>'
               '<path d="M7.5 12L5 15.5l3 1M16.5 12l2.5 3.5-3 1M10.5 19v2.5M13.5 19v2.5"></path>',
    'run': '<rect x="2" y="4" width="20" height="16" rx="2"></rect><path d="M2 8.5h20"></path><rect x="5" y="12" width="10" height="4.5" rx="1"></rect>'
           '<path d="M17.5 12.5l1.75 1.75-1.75 1.75"></path>',
    'apps': '<rect x="3" y="3" width="7" height="7" rx="1"></rect><rect x="14" y="3" width="7" height="7" rx="1"></rect><rect x="3" y="14" width="7" height="7" rx="1"></rect>'
            '<path d="M17.5 14v7M14 17.5h7"></path>',
    'resmon': '<path d="M4.93 19.07a10 10 0 1 1 14.14 0"></path><path d="M12 14l4.5-5"></path><circle cx="12" cy="14" r="1.6"></circle>'
              '<path d="M12 4.5V6M5.5 9l1.3.75M18.5 9l-1.3.75"></path>',
    'services': '<rect x="3" y="3" width="18" height="7" rx="1.5"></rect><rect x="3" y="14" width="18" height="7" rx="1.5"></rect>'
                '<path d="M7 6.5h.01M7 17.5h.01M11 6.5h6M11 17.5h6"></path>',
    'registry': '<rect x="3" y="3" width="6" height="5" rx="1"></rect><rect x="15" y="9.5" width="6" height="5" rx="1"></rect>'
                '<rect x="15" y="16.5" width="6" height="5" rx="1"></rect><path d="M6 8v11h9M6 12h9"></path>',
    'disks': '<circle cx="12" cy="12" r="9.5"></circle><circle cx="12" cy="12" r="2.2"></circle><path d="M12 2.5v7.3M14.2 12h7.3"></path>',
    'scheduler': '<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"></path><path d="M21 3v5h-5"></path><path d="M12 7.5V12l3 2"></path>',
    'power': '<path d="M12 2v10"></path><path d="M18.36 6.64a9 9 0 1 1-12.73 0"></path>',
}
# the 36 setup choices: icon, name, what it opens (x2ui:modules opens Module Bay)
QL_OPTIONS = [('browser', 'Browser', 'http://'), ('files', 'Files', 'explorer.exe'), ('terminal', 'Terminal', 'wt.exe'), ('taskmgr', 'Task Manager', 'taskmgr.exe'),
              ('settings', 'Settings', 'ms-settings:'), ('mixer', 'Audio Mixer', 'sndvol.exe'), ('notepad', 'Notepad', 'notepad.exe'),
              ('calculator', 'Calculator', 'calc.exe'), ('music', 'Music', 'spotify:'), ('video', 'Video', 'mswindowsvideo:'), ('photos', 'Photos', 'ms-photos:'),
              ('mail', 'Mail', 'mailto:'), ('calendar', 'Calendar', 'outlookcal:'), ('games', 'Game Library', 'steam://open/games'), ('chat', 'Chat', 'discord://'),
              ('fan', 'Fan Control', 'ms-settings:'), ('monitoring', 'Monitoring', '%ProgramFiles%\\HWiNFO64\\HWiNFO64.EXE'), ('snip', 'Snip', 'ms-screenclip:'),
              ('downloads', 'Downloads', 'shell:Downloads'), ('documents', 'Documents', 'shell:Personal'), ('recycle', 'Recycle Bin', 'shell:RecycleBinFolder'),
              ('devices', 'Device Manager', 'devmgmt.msc'), ('network', 'Network', 'ms-settings:network'), ('camera', 'Camera', 'microsoft.windows.camera:'),
              ('control', 'Control Panel', 'control.exe'), ('modules', 'Module Bay', 'x2ui:modules'),
              # power-user tools (X2UI 4.0.5), added after the first 26 so saved choices (QL<n>IconN, SetupPicks) keep their numbers
              ('events', 'Event Viewer', 'eventvwr.msc'), ('startup', 'Startup Apps', 'ms-settings:startupapps'),
              ('run', 'Run', 'shell:::{2559a1f3-21d7-11d4-bdaf-00c04f60b9f0}'), ('apps', 'Apps & Features', 'ms-settings:appsfeatures'),
              ('resmon', 'Resource Monitor', 'resmon.exe'), ('services', 'Services', 'services.msc'), ('registry', 'Registry Editor', 'regedit.exe'),
              ('disks', 'Disk Management', 'diskmgmt.msc'), ('scheduler', 'Task Scheduler', 'taskschd.msc'), ('power', 'Power Options', 'powercfg.cpl')]
QL_DEFAULT = [QL_OPTIONS[k] for k in (0, 5, 1, 13, 15, 3, 2, 8, 6, 25)]   # browser, mixer, files, games, fan, task manager, terminal, music, notepad, Module Bay


# Fan Control icon, as drawn in the design document: six solid curved blades (80-unit grid, shown at 58 px), hub ring and centre dot
QL_FAN_BLADE = [(55.50, 40.00), (58.90, 41.99), (60.74, 43.29), (63.38, 45.40), (65.95, 47.44), (68.19, 50.26), (70.38, 52.89), (70.46, 56.20),
                (69.16, 60.42), (66.90, 64.22), (64.14, 67.77), (60.76, 69.65), (59.57, 69.02), (58.45, 67.36), (56.78, 64.87), (55.10, 62.38),
                (53.42, 59.90), (51.44, 57.61), (50.07, 56.11), (47.75, 53.42)]


def ql_fan(ini, k, x0, cy=None):
    import math
    size = 58
    u = size / 80                                  # design px per grid unit
    col = f'[#T{k}Col]'
    cy = cy or '(42+(#QLH#-55)/2)'
    opts = ['Meter=Shape', f'X={F(f"{x0}+#CW#/2-{size / 2}")}', f'Y={F(f"{cy}-{size / 2}")}',
            f'Shape=Rectangle 0,0,{S(size)},{S(size)} | Fill Color 0,0,0,0 | StrokeWidth 0']
    paths = {}
    for b in range(6):
        a = math.radians(60 * b)
        pts = []
        for x, y in QL_FAN_BLADE:
            dx, dy = x - 40, y - 40
            pts.append((40 + dx * math.cos(a) - dy * math.sin(a), 40 + dx * math.sin(a) + dy * math.cos(a)))
        p = [f'{S(pts[0][0] * u)},{S(pts[0][1] * u)}'] + [f'LineTo {S(x * u)},{S(y * u)}' for x, y in pts[1:]] + ['ClosePath 1']
        paths[f'QF{k}B{b}'] = ' | '.join(p)
        opts.append(f'Shape{b + 2}=Path QF{k}B{b} | Fill Color {col} | StrokeWidth 0')
    opts.append(f'Shape8=Ellipse {S(40 * u)},{S(40 * u)},{S(9 * u)} | Fill Color 0,0,0,0 | StrokeWidth {S(5.9 * u)} | Stroke Color {col}')
    opts.append(f'Shape9=Ellipse {S(40 * u)},{S(40 * u)},{S(3.5 * u)} | Fill Color {col} | StrokeWidth 0')
    opts += [f'{a}={b}' for a, b in paths.items()]
    ini.sec(f'Icon{k}fan', *opts, f'TransformationMatrix=#QLM{k}#', 'DynamicVariables=1', f'Group=T{k} | QLIcons', 'Hidden=1')


def quicklaunch():
    """Up to 36 buttons in rows of nine (six on small screens: QLPerRow in Apps.inc). The panel holds 18 button slots, two
    rows; ROWS (gear) makes it one row tall (default) or two (extended), and the ROW chip steps through the rest. Which app
    each slot shows is QuickLaunch.lua's (Apply): it maps the current rows onto the slots, shows each slot's icon and sets its
    action. Module Bay (x2ui:modules) is a built-in app; in Game Mode it is left out and the apps after it move up."""
    n, per = 18, 9
    W0, H0 = 1575, 166
    ini = Ini('X2UI Quick Launch\nUp to 36 buttons in rows of nine (QLCount, QLPerRow in Apps.inc). Change them with gear > EDIT APPS (a page in X2ui Settings);\n'
              f'gear > ROWS: EXTENDED shows two rows; the ROW chip steps through the rest. Icons: {", ".join(QL_ICONS)}.')
    skin_head(ini, 'Quick Launch', W0, H0,
              extra_vars=['@Include5=#CURRENTPATH#Apps.inc', 'CGear=#ControlColor#', 'QLPe=9', 'QLDual=0',
                          'CW=((#QLW#-36-8*12)/9)', 'TH=(#QLH#-55)',   # first draw only: QuickLaunch.lua sets both as numbers
                          
                          'Paged=0', 'PageText=', 'PageChipCol=#ChipOnText#', 'QLRowsText=DEFAULT'])
    frame_var(ini, 'QLW', 'QLH')
    ui.title(ini, 'QUICK', 'LAUNCH')
    gear_fix(ini, 'QLW')
    from panels import page_chip
    page_chip(ini, 'QLW', 'MeasureQLIcons')
    for j in range(1, n + 1):
        r, c = divmod(j - 1, per)
        x0 = f'(18+{c}*(#CW#+12))'
        y0 = f'(42+{r}*(#TH#+10))'
        ini.sec(f'Tile{j}', 'Meter=Shape', f'X={F(x0)}', f'Y={F(y0)}',
                f'Shape=Rectangle {S(.5)},{S(.5)},{F("#CW#-1")},{F("#TH#")},{S(4)} | Fill Color [#T{j}Fill] | StrokeWidth {S(1)} | Stroke Color #BoxColor#',
                'DynamicVariables=1', 'Hidden=1', f'LeftMouseUpAction=#S{j}Act#', f'ToolTipText=#S{j}Name#',
                f'MouseOverAction=[!SetVariable T{j}Fill "#ChipOnFill#"][!SetVariable T{j}Col "#ControlActive#"][!UpdateMeterGroup T{j}][!Redraw]',
                f'MouseLeaveAction=[!SetVariable T{j}Fill "0,0,0,1"][!SetVariable T{j}Col "#HeaderColor#"][!UpdateMeterGroup T{j}][!Redraw]',
                f'Group=T{j} | QLTiles', comment=f'---------- button slot {j} (row {r + 1})')
        cy = f'({y0}+#TH#/2)'
        for name, svg in QL_ICONS.items():
            if name == 'fan':
                ql_fan(ini, j, x0, cy)
                continue
            sh, pa = icon_shapes(svg, 0, 0, 64, f'[#T{j}Col]', sw=1.4, name=f'Q{j}{name}')
            ini.sec(f'Icon{j}{name}', 'Meter=Shape', f'X={F(f"{x0}+#CW#/2-32")}', f'Y={F(f"{cy}-32")}',
                    *[f'Shape{"" if i == 0 else i + 1}={s}' for i, s in enumerate(sh)], *[f'{a}={b}' for a, b in pa.items()],
                    f'TransformationMatrix=#QLM{j}#', 'DynamicVariables=1', f'Group=T{j} | QLIcons', 'Hidden=1')
    ini.sec('MeasureQLIcons', 'Measure=Script', 'ScriptFile=#@#Scripts\\QuickLaunch.lua', 'UpdateDivider=-1', f'Icons={",".join(QL_ICONS)}', f'Slots={n}',
            comment='which app each button slot shows (rows, pages, Game Mode), its icon and action; ROWS')
    v = gear_menu_var(ini, 'QLW', [
        ('BtnEdit', 'EDIT APPS', f'[!WriteKeyValue Variables XSPage 2 "#ROOTCONFIGPATH#Skins\\X2ui Settings\\X2ui Settings.ini"][!ActivateConfig "{ROOT}\\X2ui Settings" "X2ui Settings.ini"]'
                                 f'[!CommandMeasure MeasureXS "Open(2)" "{ROOT}\\X2ui Settings"][!HideMeterGroup Menu][!Redraw]'),
        ('BtnRows', 'ROWS: #QLRowsText#', '[!CommandMeasure MeasureQLIcons "CycleRows()"]'),
        ('BtnSetup', 'RUN SETUP', f'[!ActivateConfig "{ROOT}\\Setup" "Setup.ini"]'),
    ], W0)
    add_vars(ini, v + [f'T{j}Fill=0,0,0,1' for j in range(1, n + 1)] + [f'T{j}Col=#HeaderColor#' for j in range(1, n + 1)]
             + [f'QLM{j}=1;0;0;1;0;0' for j in range(1, n + 1)] + [f'S{j}Act=' for j in range(1, n + 1)] + [f'S{j}Name=' for j in range(1, n + 1)])
    ini.write('Skins/Quick Launch/Quick Launch.ini')
    names = list(QL_ICONS)
    lines = ['; X2UI Quick Launch apps. QL<n>Icon is one of: ' + ', '.join(names), '; QL<n>Path: a program, a file, a folder, a web address or a protocol (steam:, spotify:);',
             '; x2ui:modules opens Module Bay. QLCount: how many buttons (up to 36); QLPerRow: buttons in a row (9, or 6 on small screens)',
             f'QLCount={len(QL_DEFAULT)}', 'QLPerRow=9', 'QLBayAdded=1']
    for k, (ic, nm, path) in enumerate(QL_DEFAULT, 1):
        lines += [f'QL{k}Icon={ic}', f'QL{k}IconN={names.index(ic)}', f'QL{k}Name={nm}', f'QL{k}Path={path or "#CURRENTPATH#Apps.inc"}']
    Ini().sec('Variables', *lines).write('Skins/Quick Launch/Apps.inc')


QL_LUA = r"""-- QuickLaunch.lua (X2UI 4): which app each of Quick Launch's 18 button slots shows. Apps.inc holds up to 36 apps (QLCount),
-- QLPerRow to a row (9, or 6 on small screens); a page shows one row, or two when the panel is two rows tall (ROWS: EXTENDED).
-- The ROW chip steps through the pages. x2ui:modules is Module Bay: left out in Game Mode, the apps after it moving up.
-- Names from earlier builds are mapped; an install from before Module Bay gets its button once (QLBayAdded).
local ALIAS = { globe = 'browser', sliders = 'mixer', folder = 'files', gamepad = 'games', bars = 'taskmgr', notes = 'notepad', gear = 'settings',
                calc = 'calculator', download = 'downloads', image = 'photos', cpu = 'devices', headphones = 'music', book = 'documents', code = 'terminal',
                shield = 'control', cloud = 'network', stream = 'video', paint = 'photos', cart = 'browser' }
local known, slots, page, pages, shown, gm = {}, 18, 0, 1, {}, false
local APPS, VARS, ROOT

local function n(v, d) return tonumber(SKIN:ParseFormula('(' .. SKIN:ReplaceVariables(v) .. ')') or '') or d end
local function var(k, d) local x = SKIN:GetVariable(k); if x == nil or x == '' then return d end return x end
local function set(k, x) SKIN:Bang('!SetVariable', k, x) end

-- the apps in order (blank ones left out; Module Bay left out in Game Mode)
local function apps()
    local list = {}
    local count = math.max(0, math.min(36, tonumber(var('QLCount', '9')) or 9))
    for k = 1, count do
        local path = var('QL' .. k .. 'Path', '')
        local ic = (var('QL' .. k .. 'Icon', '')):lower()
        ic = ALIAS[ic] or ic
        if not known[ic] then ic = 'browser' end
        local bay = path:lower() == 'x2ui:modules' or ic == 'modules'
        if path ~= '' and not (bay and gm) then list[#list + 1] = { icon = ic, name = var('QL' .. k .. 'Name', ''), path = path, bay = bay } end
    end
    return list
end

local function action(a)
    if a.bay then return '[!ToggleConfig "' .. ROOT .. 'Module Bay" "Module Bay.ini"]' end
    return '["' .. SKIN:ReplaceVariables(a.path) .. '"]'
end

function Apply()
    local list = apps()
    local per = math.max(1, math.min(9, tonumber(var('QLPerRow', '9')) or 9))
    local pe = math.max(1, math.min(per, #list))
    local qh = n('#QLH#', 166)
    local dual = qh >= 300
    local rpp = dual and 2 or 1
    local rows = math.max(1, math.ceil(#list / pe))
    pages = math.ceil(rows / rpp)
    if page >= pages then page = 0 end
    set('QLPe', pe); set('QLDual', dual and 1 or 0)
    -- icons are drawn 64 wide; in narrow (or short) buttons shrink them about their centre so they stay inside
    local sc, qw = n('#Scale#', 1), n('#QLW#', 1575)
    local cw = (qw - 36 - (pe - 1) * 12) / pe
    local th = (qh - 55 - (dual and 10 or 0)) / (dual and 2 or 1)
    local f = math.max(0.3, math.min(1, math.min(cw - 18, th - 18) / 64))
    -- the tiles read CW and TH: set them here as numbers. A formula in [Variables] built on QLPe / QLDual would be worked out
    -- once, when the skin loads, before this script has set them (tiles one row tall while two rows are laid out)
    set('CW', string.format('%.3f', cw)); set('TH', string.format('%.3f', th))
    for j = 1, slots do
        local r, c = math.floor((j - 1) / 9), (j - 1) % 9
        local a = nil
        if r < rpp and c < pe then a = list[(page * rpp + r) * pe + c + 1] end
        if shown[j] then SKIN:Bang('!HideMeter', 'Icon' .. j .. shown[j]); shown[j] = nil end
        if a then
            local cx, cy = (18 + c * (cw + 12) + cw / 2) * sc, (42 + r * (th + 10) + th / 2) * sc
            set('QLM' .. j, string.format('%.4f;0;0;%.4f;%.2f;%.2f', f, f, cx * (1 - f), cy * (1 - f)))
            set('S' .. j .. 'Act', action(a)); set('S' .. j .. 'Name', a.name)
            SKIN:Bang('!ShowMeter', 'Tile' .. j)
            SKIN:Bang('!ShowMeter', 'Icon' .. j .. a.icon); shown[j] = a.icon
        else
            SKIN:Bang('!HideMeter', 'Tile' .. j); set('S' .. j .. 'Act', ''); set('S' .. j .. 'Name', '')
        end
    end
    local paged = pages > 1
    set('Paged', paged and '1' or '0')
    set('PageText', paged and ('ROW ' .. (page + 1)) or '')
    SKIN:Bang('!UpdateMeter', 'MeterPageChip'); SKIN:Bang('!UpdateMeter', 'MeterPageChipBg')
    SKIN:Bang('!UpdateMeter', '*'); SKIN:Bang('!Redraw')
end

function Page(d) page = (page + (tonumber(d) or 1)) % math.max(pages, 1); Apply() end
function Game(g) gm = tonumber(g) == 1; page = 0; Apply() end

-- an install from before Module Bay: its button goes after the others, once (taking it off later is kept)
local function addBay()
    if var('QLBayAdded', '0') == '1' then return end
    local count = tonumber(var('QLCount', '9')) or 9
    for k = 1, count do if (var('QL' .. k .. 'Path', '')):lower() == 'x2ui:modules' then count = -1; break end end
    local function w(k, x) SKIN:Bang('!WriteKeyValue', 'Variables', k, x, APPS); set(k, x) end
    if count >= 0 and count < 36 then
        local k = count + 1
        w('QL' .. k .. 'Icon', 'modules'); w('QL' .. k .. 'Name', 'Module Bay'); w('QL' .. k .. 'Path', 'x2ui:modules'); w('QLCount', tostring(k))
    end
    w('QLBayAdded', '1')
end

-- ROWS (gear menu): DEFAULT one row tall, EXTENDED two (the height key is QLH)
local function rowsNow() local r = var('QLRows', 'default'):lower(); return (r == 'extended') and 'extended' or 'default' end
function CycleRows()
    local r = rowsNow() == 'extended' and 'default' or 'extended'
    local h = n('#QLH#', 166)
    if r == 'extended' and h < 300 then h = math.max(2 * h + 10, 300) elseif r == 'default' and h >= 300 then h = math.min(math.max(math.floor((h - 10) / 2), 120), 299) end
    SKIN:Bang('!WriteKeyValue', 'Variables', 'QLRows', r, VARS)
    SKIN:Bang('!WriteKeyValue', 'Variables', 'QLH', tostring(h), VARS)
    SKIN:Bang('!Refresh')
end

function Initialize()
    for x in (SELF:GetOption('Icons', '')):gmatch('[^,]+') do known[x] = true end
    slots = tonumber(SELF:GetOption('Slots', '18')) or 18
    APPS = SKIN:ReplaceVariables('#CURRENTPATH#Apps.inc')
    VARS = SKIN:ReplaceVariables('#@#Variables.inc')
    ROOT = SKIN:ReplaceVariables('#ROOTCONFIG#') .. '\\Skins\\'
    gm = var('GM', '0') == '1'
    set('QLRowsText', rowsNow():upper())
    addBay()
    Apply()
end
"""


INSTALL_PS1 = r'''# Install-X2ui.ps1 (X2UI 4): installs or upgrades X2UI from this folder into your Rainmeter Skins folder.
#   Right-click > Run with PowerShell, or:  powershell -ExecutionPolicy Bypass -File .\Install-X2ui.ps1
# Files you edit are never replaced once they exist (sensor list, weather location, alarms, events, feeds, Quick Launch,
# game list, your colours). Variables.inc keeps all your values and only gains new keys. Rainmeter must be installed.
param([string]$SkinsPath = '', [switch]$NoLaunch)
$ErrorActionPreference = 'Stop'
$src = $PSScriptRoot
if (-not (Test-Path (Join-Path $src '@Resources'))) { Write-Host 'Run this from the X2ui folder (the one with Skins and @Resources).' -ForegroundColor Red; exit 1 }

# ---- where Rainmeter keeps skins: Rainmeter.ini SkinPath, else Documents\Rainmeter\Skins
if (-not $SkinsPath) {
    $ini = Join-Path $env:APPDATA 'Rainmeter\Rainmeter.ini'
    if (Test-Path $ini) { foreach ($l in Get-Content $ini) { if ($l -match '^\s*SkinPath\s*=\s*(.+)$') { $SkinsPath = $Matches[1].Trim(); break } } }
    if (-not $SkinsPath) { $SkinsPath = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Rainmeter\Skins' }
}
$dst = Join-Path $SkinsPath 'X2ui'
if ((Resolve-Path $src).Path.TrimEnd('\') -eq $dst.TrimEnd('\')) { Write-Host 'Already in place.'; exit 0 }
Write-Host "Installing X2UI to $dst"

$Keep = @('@Resources\UserSensorInput.inc', '@Resources\WeatherVariables.inc', '@Resources\Alarms.inc', '@Resources\PopupState.inc',
          '@Resources\Calendar\Events.txt', '@Resources\Calendar\Subscriptions.txt', '@Resources\GameList.txt', '@Resources\Themes\User1.inc', '@Resources\Themes\Custom1.inc', '@Resources\Themes\Custom2.inc', '@Resources\Themes\Custom3.inc', '@Resources\Themes\Custom4.inc',
          'Skins\News\Feeds.inc', 'Skins\News\Cache\News.inc', 'Skins\Quick Launch\Apps.inc', 'Skins\Music\Data\Now.txt', 'Skins\Drives\DriveTypes.inc',
          'Skins\Weather\RainViewer\IPLocation.inc', 'Skins\Weather\RainViewer\RainViewerSettings.inc', '@Resources\AlertTrigger.inc',
          'Skins\Process Monitoring\Data\Procs.txt')

function Merge-Variables([string]$newFile, [string]$liveFile) {
    $live = Get-Content $liveFile
    $have = @{}
    foreach ($l in $live) { if ($l -match '^\s*([^;=\s][^=]*?)\s*=') { $have[$Matches[1]] = 1 } }
    $add = New-Object System.Collections.Generic.List[string]; $newVersion = $null
    foreach ($l in Get-Content $newFile) {
        if ($l -match '^\s*Version\s*=') { $newVersion = $l.Trim() }
        elseif ($l -match '^\s*([^;=\s][^=]*?)\s*=' -and -not $have.ContainsKey($Matches[1])) { $add.Add($l) }
    }
    $out = foreach ($l in $live) { if ($newVersion -and $l -match '^\s*Version\s*=') { $newVersion } else { $l } }
    if ($add.Count) { $out = @($out) + '' + '; ---------- added by the installer ----------' + $add }
    [IO.File]::WriteAllLines($liveFile, [string[]]$out, [Text.Encoding]::Unicode)
}

# a file is only replaced when it differs; a file Windows reports as busy (a font Rainmeter has open, a sound playing)
# is retried and then left for next time instead of stopping the whole install
function Copy-IfChanged([string]$from, [string]$to) {
    if (Test-Path -LiteralPath $to) {
        try {
            if ((Get-Item -LiteralPath $from).Length -eq (Get-Item -LiteralPath $to).Length -and
                (Get-FileHash -LiteralPath $from).Hash -eq (Get-FileHash -LiteralPath $to).Hash) { return $true }
        } catch { }
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $to) | Out-Null
    for ($i = 0; $i -lt 3; $i++) {
        try { Copy-Item -LiteralPath $from -Destination $to -Force -ErrorAction Stop; return $true } catch { Start-Sleep -Milliseconds 400 }
    }
    return $false
}

$n = 0; $kept = 0; $busy = New-Object System.Collections.Generic.List[string]; $varsNew = $null
# release zips carry the fonts as @Resources\FontPack (older updaters stop on a font Rainmeter has open); they go to @Resources\Fonts
Get-ChildItem -Path $src -Recurse -File | Where-Object { $_.FullName -notmatch '\\\.git(\\|$)' -and $_.Name -ne 'Install-X2ui.ps1' } | Sort-Object FullName | ForEach-Object {
    $rel = $_.FullName.Substring($src.Length + 1) -replace '^@Resources\\FontPack\\', '@Resources\Fonts\'
    $to = Join-Path $dst $rel
    if ($rel -eq '@Resources\Variables.inc' -and (Test-Path $to)) { $varsNew = $_.FullName; $kept++; return }
    if (($Keep -contains $rel) -and (Test-Path $to)) { $kept++; return }
    if (Copy-IfChanged $_.FullName $to) { $n++ } else { $busy.Add($rel) }
}
if ($busy.Count) {
    # the version number only moves once every file is in, so running this again finishes the job
    Write-Host "$($busy.Count) file(s) are in use and were not replaced:" -ForegroundColor Yellow
    $busy | ForEach-Object { Write-Host "  $_" }
    Write-Host 'Close Rainmeter (right-click its tray icon > Exit) and run this again.' -ForegroundColor Yellow
    exit 1
}
if ($varsNew) { Merge-Variables $varsNew (Join-Path $dst '@Resources\Variables.inc') }
$pack = Join-Path $dst '@Resources\FontPack'; if (Test-Path $pack) { Remove-Item -Recurse -Force $pack -ErrorAction SilentlyContinue }
Write-Host "$n files copied or already current, $kept of your files kept."

# ---- the two plugins X2UI needs that are not part of Rainmeter, in the build (64-bit or 32-bit) that matches Rainmeter.exe
$rm = @("$env:ProgramFiles\Rainmeter\Rainmeter.exe", "${env:ProgramFiles(x86)}\Rainmeter\Rainmeter.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
$arch = if ([Environment]::Is64BitOperatingSystem) { 'x64' } else { 'x86' }
if ($rm) {
    try {
        $fs = [IO.File]::OpenRead($rm); $h = New-Object byte[] 4096; [void]$fs.Read($h, 0, 4096); $fs.Close()
        $pe = [BitConverter]::ToInt32($h, 60)
        switch ([BitConverter]::ToUInt16($h, $pe + 4)) { 0x8664 { $arch = 'x64' } 0x14c { $arch = 'x86' } }
    } catch { }
}
$plug = Join-Path $env:APPDATA 'Rainmeter\Plugins'
New-Item -ItemType Directory -Force -Path $plug | Out-Null
foreach ($n in @('FrostedGlass', 'AppVolume')) {
    $f = Join-Path $dst "@Resources\SkinPlugins\$n\$arch\$n.dll"
    $t = Join-Path $plug "$n.dll"
    if ((Test-Path $f) -and -not (Test-Path $t)) { try { Copy-Item $f $t; Write-Host "Plugin added: $n ($arch; restart Rainmeter to load it)" } catch { Write-Host "Could not add $n while Rainmeter is running; close Rainmeter and run again." } }
}

if (-not $NoLaunch) {
    if ($rm) {
        & $rm '!RefreshApp'
        Start-Sleep -Seconds 2
        & $rm '!ActivateConfig' 'X2ui\Skins\Setup' 'Setup.ini'
        Write-Host 'Setup is open on your screen.'
    } else { Write-Host 'Rainmeter was not found; install it from https://www.rainmeter.net and load X2ui\Skins\Setup.' }
}
'''


UPDATE_PS1 = r'''# X2ui-Update.ps1 (X2UI 4): updates the suite from the GitHub releases of UpdateRepo (Variables.inc, e.g. DigitalRain84/X2ui).
#   -Check   prints one line for X2ui Settings: "V4.0.2 IS CURRENT", "V4.0.3 AVAILABLE", "NO UPDATE REPO SET" or "CHECK FAILED"
#   -Apply   downloads the newest release and installs it over the suite, keeping your settings
#   -Auto    -Check, then -Apply when a newer release exists (Master Control runs this when AutoUpdate=1)
# A release is a tag like v4.0.1 with an asset named X2ui*.zip (or, failing that, GitHub's source zip). The zip holds the X2ui folder
# (Skins, @Resources ...) or its contents. Files you edit are never replaced; Variables.inc only gains the new keys.
param([Parameter(Mandatory = $true)][string]$Root, [switch]$Check, [switch]$Apply, [switch]$Auto)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
# the skins pass "#ROOTCONFIGPATH#.": a path ending in \ just before the closing quote would escape the quote
$Root = [IO.Path]::GetFullPath($Root.Trim().Trim('"')).TrimEnd('\')
$varsFile = Join-Path $Root '@Resources\Variables.inc'

# files that belong to you once they exist (same list as the installer)
$Keep = @('@Resources\UserSensorInput.inc', '@Resources\WeatherVariables.inc', '@Resources\Alarms.inc', '@Resources\PopupState.inc',
          '@Resources\Calendar\Events.txt', '@Resources\Calendar\Subscriptions.txt', '@Resources\GameList.txt', '@Resources\Themes\User1.inc', '@Resources\Themes\Custom1.inc', '@Resources\Themes\Custom2.inc', '@Resources\Themes\Custom3.inc', '@Resources\Themes\Custom4.inc',
          'Skins\News\Feeds.inc', 'Skins\News\Cache\News.inc', 'Skins\Quick Launch\Apps.inc', 'Skins\Music\Data\Now.txt', 'Skins\Drives\DriveTypes.inc',
          'Skins\Weather\RainViewer\IPLocation.inc', 'Skins\Weather\RainViewer\RainViewerSettings.inc', '@Resources\AlertTrigger.inc',
          'Skins\Process Monitoring\Data\Procs.txt')

function Get-Var([string]$name) {
    if (-not (Test-Path $varsFile)) { return '' }
    foreach ($l in Get-Content $varsFile) { if ($l -match "^\s*$name\s*=\s*(.*)$") { return $Matches[1].Trim() } }
    return ''
}

function Merge-Variables([string]$newFile, [string]$liveFile) {
    # keep every value you have; add keys the new version introduces; always take the new Version
    $live = Get-Content $liveFile
    $have = @{}
    foreach ($l in $live) { if ($l -match '^\s*([^;=\s][^=]*?)\s*=') { $have[$Matches[1]] = 1 } }
    $add = New-Object System.Collections.Generic.List[string]
    $newVersion = $null
    foreach ($l in Get-Content $newFile) {
        if ($l -match '^\s*Version\s*=') { $newVersion = $l.Trim() }
        elseif ($l -match '^\s*([^;=\s][^=]*?)\s*=' -and -not $have.ContainsKey($Matches[1])) { $add.Add($l) }
    }
    $out = foreach ($l in $live) { if ($newVersion -and $l -match '^\s*Version\s*=') { $newVersion } else { $l } }
    if ($add.Count) { $out = @($out) + '' + '; ---------- added by the update ----------' + $add }
    [IO.File]::WriteAllLines($liveFile, [string[]]$out, [Text.Encoding]::Unicode)
}

# a file is only replaced when it differs; a file Windows reports as busy (a font Rainmeter has open, a sound playing)
# is retried and then left for next time instead of stopping the whole install
function Copy-IfChanged([string]$from, [string]$to) {
    if (Test-Path -LiteralPath $to) {
        try {
            if ((Get-Item -LiteralPath $from).Length -eq (Get-Item -LiteralPath $to).Length -and
                (Get-FileHash -LiteralPath $from).Hash -eq (Get-FileHash -LiteralPath $to).Hash) { return $true }
        } catch { }
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $to) | Out-Null
    for ($i = 0; $i -lt 3; $i++) {
        try { Copy-Item -LiteralPath $from -Destination $to -Force -ErrorAction Stop; return $true } catch { Start-Sleep -Milliseconds 400 }
    }
    return $false
}

$repo = Get-Var 'UpdateRepo'
# the installed version: Version.inc (replaced by every install), else Variables.inc (installs before 4.0.5)
$current = ''
$verFile = Join-Path $Root '@Resources\Version.inc'
if (Test-Path $verFile) { foreach ($l in Get-Content $verFile) { if ($l -match '^\s*Version\s*=\s*(.*)$') { $current = $Matches[1].Trim() } } }
if (-not $current) { $current = (Get-Var 'Version') }; if (-not $current) { $current = '0.0.0' }
if (-not $repo) { 'NO UPDATE REPO SET'; exit 0 }
try {
    $rel = Invoke-RestMethod -Uri "https://api.github.com/repos/$repo/releases/latest" -Headers @{ 'User-Agent' = 'X2UI-Updater'; 'Accept' = 'application/vnd.github+json' } -TimeoutSec 20
} catch { 'CHECK FAILED'; exit 1 }
$latest = ($rel.tag_name -replace '^[vV]', '').Trim()
$newer = $false
try { $newer = [version]$latest -gt [version]$current } catch { $newer = $latest -ne $current }
if ($Check -or ($Auto -and -not $newer)) {
    if ($newer) { "V$latest AVAILABLE" } else { "V$current IS CURRENT" }
    if (-not $Auto) { exit 0 }
}
if (-not $newer -and -not $Apply) { exit 0 }
if (-not ($Apply -or $Auto)) { exit 0 }

# ---------- install
$asset = $rel.assets | Where-Object { $_.name -like 'X2ui*.zip' } | Select-Object -First 1
$url = if ($asset) { $asset.browser_download_url } else { $rel.zipball_url }
$tmp = Join-Path $env:TEMP ('X2ui-update-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
try {
    $zip = Join-Path $tmp 'x2ui.zip'
    Invoke-WebRequest -Uri $url -OutFile $zip -Headers @{ 'User-Agent' = 'X2UI-Updater' } -UseBasicParsing -TimeoutSec 120
    Expand-Archive -Path $zip -DestinationPath (Join-Path $tmp 'x') -Force
    # find the folder that holds Skins and @Resources
    $src = Get-ChildItem -Path (Join-Path $tmp 'x') -Recurse -Directory -Filter '@Resources' | Select-Object -First 1
    if (-not $src) { throw 'release zip has no @Resources folder' }
    $src = $src.Parent.FullName
    $busy = 0; $varsNew = $null
    # release zips carry the fonts as @Resources\FontPack (older updaters stop on a font Rainmeter has open); they go to @Resources\Fonts
    Get-ChildItem -Path $src -Recurse -File | Sort-Object FullName | ForEach-Object {
        $rel_ = $_.FullName.Substring($src.Length + 1) -replace '^@Resources\\FontPack\\', '@Resources\Fonts\'
        $dst = Join-Path $Root $rel_
        if ($rel_ -eq '@Resources\Variables.inc' -and (Test-Path $dst)) { $varsNew = $_.FullName; return }
        if (($Keep -contains $rel_) -and (Test-Path $dst)) { return }
        if (-not (Copy-IfChanged $_.FullName $dst)) { $busy++ }
    }
    # the version number only moves once every file is in: anything left busy is tried again at the next check
    if ($busy) { "UPDATE PAUSED: $busy FILE(S) IN USE" }
    else {
        if ($varsNew) { Merge-Variables $varsNew $varsFile }
        $pack = Join-Path $Root '@Resources\FontPack'; if (Test-Path $pack) { Remove-Item -Recurse -Force $pack -ErrorAction SilentlyContinue }
        # the skin that ran this reloads Rainmeter when it reads this line (IfMatch ^UPDATED TO -> !RefreshApp), wherever
        # Rainmeter is installed
        "UPDATED TO V$latest"
    }
} catch { "UPDATE FAILED: $(($_.Exception.Message -split '[\r\n]')[0].TrimEnd('.').ToUpper())" }
finally { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }
'''


def build():
    x2settings(); quicklaunch()
    write_text('@Resources/Scripts/X2ui-Update.ps1', UPDATE_PS1)
    write_text('Install-X2ui.ps1', INSTALL_PS1)
    write_text('@Resources/Scripts/QuickLaunch.lua', QL_LUA)
