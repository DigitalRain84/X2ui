"""X2UI 4.0 foundation: user settings, the four themes + user layer, shared meter styles, fonts, sounds, plugins."""
import caps
import os, shutil
from paths import ASSETS
from rm import Ini, OUT, write_text

SRC = ASSETS
VERSION = '4.0.9'

# ----------------------------------------------------------------------------- themes
# Every colour the skins use. Names are semantic; the same keys exist in every theme.
KEYS = [
 ('Triangle (Master Control)', [
   ('ThemePrimary1', 'Primary 1: left bar of the Master Control triangle'),
   ('ThemePrimary2', 'Primary 2: top bar of the triangle'),
   ('ThemePrimary3', 'Primary 3: right bar of the triangle'),
   ('ThemePressed', 'A bar while it is being clicked'),
   ('ThemeHidden', 'Invisible but still clickable (keep alpha at 1)')]),
 ('Panels', [
   ('PanelColor', 'Panel background (opacity comes from X2ui Settings)'),
   ('FrameColor', 'Outer frame of every panel'),
   ('BoxColor', 'Inner boxes and tiles'),
   ('RuleColor', 'Hairlines under labels and between rows')]),
 ('Text', [
   ('TitleColor', 'First word of every panel title'),
   ('HeaderColor', 'Rest of the title, and general text'),
   ('LabelColor', 'Sensor names and small labels'),
   ('ValueColor', 'Readings'),
   ('UnitColor', 'Units, degree signs and qualifiers'),
   ('TertiaryColor', 'Emphasis: today, selected, highlights'),
   ('DimColor', 'Read / unavailable text'),
   ('AccentColor', 'Decoration only: core numbers, fans, drive art')]),
 ('Controls', [
   ('ControlColor', 'Icons and buttons at rest'),
   ('ControlActive', 'Icons and buttons on hover'),
   ('ChipOnFill', 'Lit chip / active button fill'),
   ('ChipOnText', 'Lit chip text'),
   ('ChipOffFill', 'Unlit chip fill'),
   ('ChipOffText', 'Unlit chip text'),
   ('ToggleOnColor', 'ON switches (alarms, toggles)')]),
 ('Bars and graphs', [
   ('BarZone1', 'Bar zone 1 (coolest)'),
   ('BarZone2', 'Bar zone 2'),
   ('BarZone3', 'Bar zone 3 (warm)'),
   ('BarZone4', 'Bar zone 4 (hot / alert)'),
   ('BarOff', 'Unlit bar segments'),
   ('GraphDown', 'Download / main graph line'),
   ('GraphUp', 'Upload / second graph line'),
   ('WindColor', 'Wind dial on the weather map')]),
 ('Alerts', [
   ('AlertColor', 'Critical alert popups'),
   ('AlarmColor', 'Alarm popups'),
   ('ReminderColor', 'Reminder popups')]),
]

THEMES = {
 # 2 is the default and the one the design mockup shows (Oblivion-informed refinements applied)
 2: ('Legacy', {
   'BGColor': '11,14,17',
   'ThemePrimary1': '79,135,146', 'ThemePrimary2': '142,59,37', 'ThemePrimary3': '233,248,189', 'ThemePressed': '196,87,58', 'ThemeHidden': '0,0,0,1',
   'PanelColor': '8,13,17', 'FrameColor': '160,220,238,77', 'BoxColor': '130,209,222,56', 'RuleColor': '130,209,222,41',
   'TitleColor': '196,87,58', 'HeaderColor': '130,209,222', 'LabelColor': '68,105,111', 'ValueColor': '184,236,246', 'UnitColor': '196,87,58',
   'TertiaryColor': '233,248,189', 'AccentColor': '183,76,47', 'DimColor': '93,107,112',
   'ControlColor': '105,222,239', 'ControlActive': '211,224,171', 'ChipOnFill': '30,35,40', 'ChipOnText': '211,224,171', 'ChipOffFill': '17,21,24',
   'ChipOffText': '63,71,76', 'ToggleOnColor': '86,170,181',
   'BarZone1': '50,65,72', 'BarZone2': '86,170,181', 'BarZone3': '233,248,189', 'BarZone4': '183,76,47', 'BarOff': '28,36,40',
   'GraphDown': '130,209,222', 'GraphUp': '233,248,189', 'WindColor': '130,209,222',
   'AlertColor': '196,87,58', 'AlarmColor': '86,170,181', 'ReminderColor': '233,248,189'}),
 # 1: Patina (was Oxide Core), from the X2ui 2 palette (String Styles 1.inc): tan text 210,180,140, rust 183,76,47 units and titles, amber 234,163,0
 #    accents, brown 110,63,18 frame, neutral 40,40,40 buttons, the original temperature-bar zones
 1: ('Patina', {
   'ThemePrimary1': '52,45,35', 'ThemePrimary2': '183,76,47', 'ThemePrimary3': '234,163,0', 'ThemePressed': '251,52,0', 'ThemeHidden': '0,0,0,1',
   'PanelColor': '5,4,3', 'FrameColor': '110,63,18,230', 'BoxColor': '210,180,140,56', 'RuleColor': '210,180,140,40',
   'TitleColor': '183,76,47', 'HeaderColor': '210,180,140', 'LabelColor': '150,128,100', 'ValueColor': '210,180,140', 'UnitColor': '183,76,47',
   'TertiaryColor': '234,163,0', 'AccentColor': '255,53,0', 'DimColor': '120,110,90',
   'ControlColor': '183,76,47', 'ControlActive': '220,126,36', 'ChipOnFill': '40,40,40', 'ChipOnText': '234,163,0', 'ChipOffFill': '24,24,24',
   'ChipOffText': '96,88,76', 'ToggleOnColor': '234,163,0',
   'BarZone1': '96,45,0', 'BarZone2': '158,124,0', 'BarZone3': '255,162,0', 'BarZone4': '255,53,0', 'BarOff': '36,32,28',
   'GraphDown': '210,180,140', 'GraphUp': '234,163,0', 'WindColor': '210,180,140',
   'AlertColor': '183,76,47', 'AlarmColor': '234,163,0', 'ReminderColor': '210,180,140'}),
 # 3: Graphite (was Lunar Console), written from scratch: neutral greys with a single amber accent for anything that needs attention
 3: ('Graphite', {
   'ThemePrimary1': '150,150,154', 'ThemePrimary2': '184,132,26', 'ThemePrimary3': '226,226,230', 'ThemePressed': '184,132,26', 'ThemeHidden': '0,0,0,1',
   'PanelColor': '10,10,11', 'FrameColor': '210,210,214,70', 'BoxColor': '200,200,204,50', 'RuleColor': '200,200,204,36',
   'TitleColor': '184,132,26', 'HeaderColor': '190,190,194', 'LabelColor': '100,100,104', 'ValueColor': '232,232,236', 'UnitColor': '184,132,26',
   'TertiaryColor': '255,255,255', 'AccentColor': '184,132,26', 'DimColor': '90,90,94',
   'ControlColor': '200,200,204', 'ControlActive': '255,255,255', 'ChipOnFill': '34,34,36', 'ChipOnText': '232,232,236', 'ChipOffFill': '18,18,19',
   'ChipOffText': '70,70,74', 'ToggleOnColor': '184,132,26',
   'BarZone1': '56,56,60', 'BarZone2': '140,140,146', 'BarZone3': '210,210,214', 'BarZone4': '184,132,26', 'BarOff': '30,30,32',
   'GraphDown': '200,200,204', 'GraphUp': '184,132,26', 'WindColor': '184,132,26',
   'AlertColor': '184,132,26', 'AlarmColor': '200,200,204', 'ReminderColor': '255,255,255'}),
 # 4: Phosphor: after a colour barcode of the first Matrix film, kept on the warm (olive / pale yellow) side of its greens, no
 #    mint or teal. The title word and the triangle's top bar share 207,255,20 (#CFFF14), a yellow-leaning neon green (as Legacy pairs its title and top bar).
 #    A muted red is kept for real trouble only (alerts, the hot bar zone).
 4: ('Phosphor', {
   'BGColor': '9,10,8',
   'ThemePrimary1': '226,232,160', 'ThemePrimary2': '147,180,18', 'ThemePrimary3': '93,96,82', 'ThemePressed': '240,242,215', 'ThemeHidden': '0,0,0,1',
   'PanelColor': '15,17,13', 'FrameColor': '150,160,124,64', 'BoxColor': '119,134,107,72', 'RuleColor': '119,134,107,46',
   'TitleColor': '147,180,18', 'HeaderColor': '150,160,124', 'LabelColor': '98,106,82', 'ValueColor': '214,218,190', 'UnitColor': '170,176,112',
   'TertiaryColor': '236,238,214', 'AccentColor': '226,232,160', 'DimColor': '72,76,62',
   'ControlColor': '150,160,124', 'ControlActive': '226,230,196', 'ChipOnFill': '32,36,28', 'ChipOnText': '214,220,160', 'ChipOffFill': '17,19,15',
   'ChipOffText': '88,94,72', 'ToggleOnColor': '207,255,20',
   'BarZone1': '62,70,50', 'BarZone2': '118,134,90', 'BarZone3': '190,196,140', 'BarZone4': '190,60,50', 'BarOff': '32,35,28',
   'GraphDown': '160,176,110', 'GraphUp': '190,196,140', 'WindColor': '226,232,160',
   'AlertColor': '190,60,50', 'AlarmColor': '226,232,160', 'ReminderColor': '214,218,190'}),
}


def write_themes():
    for n, (name, c) in THEMES.items():
        ini = Ini(f'X2UI theme {n}: {name}\nBuilt-in theme: X2ui Settings never writes to this file, so it can always be restored.\n'
                  f'Your edits to this theme go to Custom{n}.inc, loaded on top of it (each theme keeps its own edits).\n'
                  'Colours are R,G,B or R,G,B,A (A = opacity 0-255).')
        lines = [f'ThemeName={name}',
                 '; Skin background behind every panel (X2ui Settings > BACKGROUND > COLOUR; opacity and effect are for the whole suite)',
                 f"BGColor={c.get('BGColor', '0,0,0')}"]
        for group, keys in KEYS:
            lines.append(f'; ---------- {group} ----------')
            for k, desc in keys:
                lines.append(f'; {desc}')
                lines.append(f'{k}={c[k]}')
        ini.sec('Variables', *lines)
        ini.write(f'@Resources/Themes/Theme{n}.inc')
    for n, (name, _) in THEMES.items():
        Ini(f'{name}: your colour edits (only the colours you changed in X2ui Settings), loaded on top of Theme{n}.inc.\n'
            'Each theme keeps its own edits. RESET TO DEFAULTS in X2ui Settings empties this file.').sec('Variables').write(f'@Resources/Themes/Custom{n}.inc')
    # the old single User layer (X2UI 4.0 betas): left empty; edits in it are moved to Custom<Theme>.inc once
    Ini('Old user theme layer, no longer loaded. Its edits were moved to Custom<Theme>.inc.').sec('Variables').write('@Resources/Themes/User0.inc')


# ----------------------------------------------------------------------------- user settings
def write_version():
    # the running version: always replaced by an install or update (Variables.inc keeps the user's values; inputfix.version_last)
    Ini('X2UI version. Replaced by every install and update; skins load it after Variables.inc.').sec('Variables', f'Version={VERSION}').write('@Resources/Version.inc')


def write_variables():
    ini = Ini('X2UI settings. X2ui Settings and setup write to this file; you can edit it too.\n'
              'Skins load it first, then the theme, then your User theme changes.')
    ini.sec('Variables',
      '; ---------- suite ----------',
      f'Version={VERSION}',
      '; Scale for the whole suite (1 = designed for a 1440 px tall screen). Setup sets this from your monitor.',
      'Scale=1',
      '; Setup has a size of its own, the same on every screen: SetupScale (the size you want), SetupFit (what it uses: smaller only',
      '; on a screen too small for SetupScale, set by Setup itself)',
      'SetupScale=1.25', 'SetupFit=1.25',
      '; Theme 1-4 (1 Patina, 2 Legacy, 3 Graphite, 4 Phosphor); your edits to each live in Themes\\Custom<n>.inc',
      'Theme=2', 'UserTheme=0',

      'FontFace=Oxanium',
      '; ---------- background ----------',
      '; Effect: None, Backdrop, Translucent, Acrylic, Blur, Mica, MicaAlt, MicaAcrylic',
      'Effect=Acrylic', 'Opacity=190',
      '; ---------- game mode ----------',
      '; GameModeLayout: Row (ultrawide row when it fits) or Stacked; AutoGameMode: 1 switches when a listed game starts',
      'GameModeLayout=Row', 'AutoGameMode=1', 'GMSuppress=0', 'GMLastGame=', 'GameModeGap=10', 'GameModeSideWidth=591', 'GameModeMCWidth=389', 'GameModeMCHeight=508',
      'GM=0', 'GMAuto=0', 'GMCover=', 'GMReturnX=0', 'GMReturnY=0',
      '; written by setup (the deployer): where the slot skins go, which ones have columns of their own',
      'LayoutName=', 'LayoutMonitor=1', 'SlotX=0', 'SlotY=0', 'SlotFromLayout=0', 'OwnColumns=', 'SlotFollow=', 'FramesW=1700', 'FramesH=342',
      '; ---------- updates ----------',
      'AutoUpdate=1', 'UpdateRepo=DigitalRain84/X2ui',
      '; the version whose patch notes have been shown (Master Control shows them once after an update)',
      'NotesSeen=',
      '; Module Bay: 1 lets a panel be dragged, 0 locks it in place (each panel applies it when it loads)',
      'DragCPU=0', 'DragGPU=0', 'DragCrit=0', 'DragVolt=0', 'DragFans=0', 'DragDrives=0', 'DragNet=0', 'DragFrames=0', 'DragAI=0', 'DragInfo=0',
      'DragWeather=0', 'DragNews=0', 'DragClock=0', 'DragCal=0', 'DragMusic=0', 'DragProc=0', 'DragHist=0', 'DragMC=0', 'DragQL=0', 'DragSettings=0',
      '; ---------- skins ----------',
      '; panel sizes the layout deployer can change (design px; the suite scale is applied on top)',
      'MCW=389', 'MCH=508', 'WxW=591', 'WxH=508', 'ClockW=591', 'ClockH=508', 'CalW=591', 'CalH=508', 'NewsW=591', 'NewsH=508', 'MusicW=591', 'MusicH=508',
      'ProcW=591', 'ProcH=508', 'AlarmW=591', 'AlarmH=508', 'HistW=591', 'HistH=508', 'CritW=575', 'CritH=826', 'CPUW=1700', 'CPUH=508', 'GPUW=1700', 'GPUH=508', 'FansW=1575', 'FansH=166', 'VoltW=1700', 'VoltH=166', 'DrivesW=1700', 'DrivesH=166',
      'NetW=990', 'NetH=308', 'InfoW=1575', 'InfoH=190', 'QLW=1575', 'QLH=166',
      '; per-skin options',
      'CritPeakAlpha=0', 'ResizeTarget=', 'ResizeX=', 'ResizeY=',
      '; Fan animation: blades turn 2 degrees every 100 ms (Update 100, sensors still read every 2 s); off = one update every 2 s',
      'FanAnim=0',
      '; Voltage: VoltRanges AUTO (inferred) or MANUAL (VoltSlotNMin/Max); VoltAlerts 1 = out-of-range rails open the alert popup',
      'VoltRanges=AUTO', 'VoltAlerts=1',
      '; Drives shown in the Drives panel',
      '; (found by the Drives panel: every fixed drive, in the order REORDER gives them; new drives go at the end)',
      *[f'Drive{k}Letter=' for k in range(1, caps.DRIVES + 1)],
      '; DrivesRows / FansRows / VoltRows: Drives, Fan Monitoring and Voltage Monitoring one row tall (default) or two (extended):',
      '; each panel\'s gear menu > ROWS. Rows past what shows are reached with the ROW chip. X2ui Settings > AUTO LAYOUT sets them back to default.',
      'DrivesRows=default',
      'FansRows=default',
      'QLRows=default',
      'VoltRows=default',
      '; Network: NetUnitIdx 0 = bits (KBIT/S, MBIT/S, GBIT/S), 2 = bytes (KB/S, MB/S, GB/S), scaled to the value; NetGraphDiv 1 = a sample every 2 s, 4 = every 8 s',
      'NetUnitIdx=0', 'NetGraphDiv=1', 'PingHost=1.1.1.1',
      '; Music spectrum: live bars redraw 20 times a second (Update 50); off keeps Music at one update a second for the track clock',
      'MusicSpectrum=0', 'MusicSpecOff=1', 'MusicUpdate=1000', 'MusicDiv=1',
      '; Process Monitoring sort column: CPU, RAM, IO or GPU', 'ProcSort=CPU',
      '; Clock format for Master Control (Setup step 5 switches 12 / 24 h)',
      'ClockFmt=%#I:%M', 'AmPmFmt=%p', 'Hour24=0', 'CalWeekStart=1',
      '; Setup progress (SetupDone=1 once the first launch has been made)',
      'SetupStep=1', 'SetupMode=AUTO', 'SetupMonitor=1', 'SetupPicks=', 'SetupDone=0', 'SetupDetected=0', 'BrowserPath=', 'ModuleChoice=',
      '; ---------- sounds ----------',
      'NotchSound=#@#Sounds\\UI\\Functions\\Notch.wav', 'LockSound=#@#Sounds\\UI\\Functions\\Lock.wav', 'UnlockSound=#@#Sounds\\UI\\Functions\\Unlock.wav',
      'AlertSound=#@#Sounds\\UI\\Warning\\WarningLong.wav', 'AlarmSound=#@#Sounds\\UI\\Chimes\\Modern\\Alarm.wav')
    ini.write('@Resources/Variables.inc')


# ----------------------------------------------------------------------------- shared meter styles
def write_styles():
    ini = Ini('Shared meter styles. Every X2UI skin includes this after the theme, so a style change applies everywhere.\n'
              'Sizes are design pixels times #Scale#.')
    font = ['FontFace=#FontFace#', 'AntiAlias=1', 'DynamicVariables=1']
    # every style has an InlineSetting: Rainmeter only reads InlineSetting2, 3... when InlineSetting exists
    ini.sec('sText', *font, 'FontColor=#HeaderColor#', 'FontSize=(14*#Scale#)', 'FontWeight=400', 'InlineSetting=CharacterSpacing | 0 | 0')
    ini.sec('sTitle', *font, 'FontColor=#HeaderColor#', 'FontSize=(11*#Scale#)', 'FontWeight=600',
            'InlineSetting=CharacterSpacing | (1.5*#Scale#) | (1.5*#Scale#)', comment='panel title; colour the first word with InlinePattern2')
    ini.sec('sLabel', *font, 'FontColor=#LabelColor#', 'FontSize=(8.5*#Scale#)', 'FontWeight=400',
            'InlineSetting=CharacterSpacing | (1*#Scale#) | (1*#Scale#)', 'StringCase=Upper')
    ini.sec('sValue', *font, 'FontColor=#ValueColor#', 'FontSize=(16*#Scale#)', 'FontWeight=600', 'InlineSetting=CharacterSpacing | 0 | 0')
    ini.sec('sValueBig', *font, 'FontColor=#ValueColor#', 'FontSize=(24*#Scale#)', 'FontWeight=600', 'InlineSetting=CharacterSpacing | 0 | 0')
    ini.sec('sUnit', *font, 'FontColor=#UnitColor#', 'FontSize=(7.5*#Scale#)', 'FontWeight=400',
            'InlineSetting=CharacterSpacing | (1*#Scale#) | (1*#Scale#)')
    ini.sec('sHover', *font, 'FontColor=#ControlActive#', 'FontSize=(8.5*#Scale#)', 'FontWeight=400', 'StringAlign=Center',
            'InlineSetting=CharacterSpacing | (1*#Scale#) | (1*#Scale#)', 'StringCase=Upper')
    ini.write('@Resources/Styles.inc')


# ----------------------------------------------------------------------------- assets
def copy_assets():
    fonts = os.path.join(ASSETS, 'fonts')
    for w in ['ExtraLight', 'Regular', 'Medium', 'SemiBold', 'Bold']:   # ExtraLight: the thin 2 in the X2UI logo
        dst = f'{OUT}/@Resources/Fonts/Oxanium-{w}.ttf'; os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(f'{fonts}/Oxanium-{w}.ttf', dst)
    shutil.copy(os.path.join(ASSETS, 'fonts', 'OFL.txt'), f'{OUT}/@Resources/Fonts/Oxanium-OFL.txt')
    for rel in ['Sounds/UI/Functions/Lock.wav', 'Sounds/UI/Functions/Unlock.wav', 'Sounds/UI/Warning/Warning.wav',
                'Sounds/UI/Warning/Warning2.wav', 'Sounds/UI/Warning/WarningLong.wav', 'Sounds/UI/Chimes/Modern/Alarm.wav',
                'Sounds/UI/Chimes/Modern/Chime.wav']:
        dst = f'{OUT}/@Resources/{rel}'; os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(f'{SRC}/Resources/{rel}', dst)
    write_notch(f'{OUT}/@Resources/Sounds/UI/Functions/Notch.wav')
    for rel in [f'SkinPlugins/{n}/{a}/{n}.dll' for n in ('FrostedGlass', 'AppVolume') for a in ('x64', 'x86')] + (['SkinPlugins/GPL-3.0.txt'] if os.path.exists(f'{SRC}/Resources/SkinPlugins/GPL-3.0.txt') else []):
        dst = f'{OUT}/@Resources/{rel}'; os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(f'{SRC}/Resources/{rel}', dst)
    # scripts carried over as they are (HWiNFO importer, sensor list, drive types)
    for rel in ['Scripts/X2ui-SensorList.ps1']:  # Get-DriveInfo.ps1 is written by panels.py      # X2ui-HWiNFO-Import.ps1 retired: X2uiSensors.lua
        dst = f'{OUT}/@Resources/{rel}'; os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(f'{SRC}/Resources/{rel}', dst)
    # your sensor assignments carry over unchanged
    shutil.copy(f'{SRC}/Resources/UserSensorInput.inc', f'{OUT}/@Resources/UserSensorInput.inc')


def write_docs():
    write_text('LICENSE.txt', f'''MIT License

Copyright (c) 2012-2026 DigitalRain84

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

Third-party parts of X2ui keep their own licences:
- Oxanium font: SIL Open Font License 1.1 (@Resources/Fonts/Oxanium-OFL.txt)
- FrostedGlass and AppVolume Rainmeter plugins (@Resources/SkinPlugins): GNU GPL v3, unmodified builds by their
  authors; see THIRD-PARTY.txt for versions, copyright and where their source code is
''')
    write_text('THIRD-PARTY.txt', '''Third-party parts shipped with X2ui (unchanged, as their authors released them)

FrostedGlass Rainmeter plugin 1.2.0, 64-bit and 32-bit  (@Resources/SkinPlugins/FrostedGlass/x64 and x86)
  Copyright (c) 2018 theAzack9, khanhas, Meti0X7CB, KazukiGames82
  Licence: GNU General Public License v3.0
  Source code: https://github.com/KazukiGames82/RmPlugin-FrostedGlass  (release v1.2.0)

AppVolume Rainmeter plugin 1.2.3, 64-bit and 32-bit  (@Resources/SkinPlugins/AppVolume/x64 and x86)
  Copyright (c) 2018 khanhas
  Licence: GNU General Public License v3.0
  Source code: https://github.com/khanhas/AppVolumePlugin

Both are separate programs that Rainmeter loads; X2ui's own files stay under its MIT licence (LICENSE.txt).
The .rmskin package also carries them in Plugins/32bit and Plugins/64bit, where Rainmeter's installer expects them.
The full text of the GNU GPL v3 is in @Resources/SkinPlugins/GPL-3.0.txt, and at https://www.gnu.org/licenses/gpl-3.0.txt

Oxanium font  (@Resources/Fonts)
  Copyright 2019 The Oxanium Project Authors
  Licence: SIL Open Font License 1.1 (@Resources/Fonts/Oxanium-OFL.txt)
''')
    write_text('README.md', f'''<p align="center"><img src="docs/banner.png" alt="X2ui telemetry dashboard" width="100%"></p>

# X2ᴜɪ Telemetry Dashboard

X2ᴜɪ is a comprehensive desktop operations suite that leverages Rainmeter as its GUI, Lua and PowerShell for its underlying functionality, and HWiNFO for hardware telemetry. It transforms the Windows desktop into a fully customizable, real-time monitoring and control environment with a dynamically rendered interface. It automatically scales to fit your display, supporting resolutions from 1280×800 through ultrawide 32:9 formats, with nearly every panel offering additional manual resizing.

Sensor discovery is automated: detection classifies the HWiNFO Gadget registry by sensor name, unit and source chip,
and populates each panel without manual index entry. All geometry is drawn procedurally rather than from bitmaps,
so panels render cleanly at any size.

## Panels

| | |
|---|---|
| **CPU / GPU** | Load rings with per-core and per-thread resolution, clocks, package power and temperatures. GPU adds VRAM and hot spot rings, twelve ranked modules, frame generation state and limiter reporting, with discrete and integrated graphics detected into separate sensor sets |
| **Critical Monitoring** | Priority temperatures with per-sensor thresholds and an audible alarm. Alarms require three consecutive out-of-range samples to suppress transients |
| **Voltage Monitoring** | Every rail, up to 40, with min/max/nominal markers inferred from sensor nomenclature (Vcore, ATX rails, VBAT, then the remaining board-side inputs). Unlabelled inputs are excluded from alerting |
| **Fan Monitoring** | Fans, pumps and flow sensors, up to 36, with optional blade animation |
| **Drives** | Every volume, up to 30: capacity, media class (NVMe / SATA SSD / HDD / USB / SD / network) and health, in a user-defined order |
| **Session Info** | User, host, uptime, OS edition and build, board, BIOS, memory, GPU driver and Rainmeter version |
| **Network / Process** | Throughput graphs with peaks, LAN IP and latency; top processes with thread and handle counts |
| **History** | Extended plots of selected sensors, with export |
| **Clock / Calendar / Alarms** | Analog clock with alarms, and a calendar with alarm integration |
| **Weather / Radar / News** | Forecast and alerts, an animated precipitation radar on a dark basemap, and RSS |
| **Music** | Now playing with track progress and an optional real-time spectrum |
| **Frames / Local AI** | PresentMon frame rate, frame time, latency and CPU/GPU busy; tokens per second, time to first token and VRAM for local inference |
| **Quick Launch / Game Mode** | Application launcher. Game Mode reduces the deck to a minimal set while a listed game is in the foreground, then restores it |

Polling runs at 2000 ms, matching HWiNFO's default sampling interval. The exceptions are the Clock (1000 ms),
Music (1000 ms; 50 ms only while the live spectrum is on) and Fan Monitoring while blade animation is on.

## Screenshots

The generated layout at 21:9, 16:9 and 32:9:

<p align="center"><img src="docs/layout-21x9.png" alt="X2ui at 21:9 (3440x1440)" width="100%"></p>
<p align="center"><img src="docs/layout-16x9.png" alt="X2ui at 16:9 (2560x1440)" width="100%"></p>
<p align="center"><img src="docs/layout-32x9.png" alt="X2ui at 32:9 (5120x1440)" width="100%"></p>

Weather with radar, Music, Critical Monitoring alert configuration and X2ᴜɪ Settings:

<p align="center"><img src="docs/panels.png" alt="Weather, Music, critical temperature alerts and X2ᴜɪ Settings" width="100%"></p>

## Requirements

- Windows 10 or 11
- [Rainmeter](https://www.rainmeter.net/) 4.5+ (5.0 supported)
- [HWiNFO64](https://www.hwinfo.com/) with **Settings > HWiNFO Gadget > Enable reporting to Gadget** on, and the relevant
  sensors set to **Report value in Gadget**. Sensors-only mode is sufficient.

## Installation

**`.rmskin`:** Run `X2ui-{VERSION}.rmskin` from the [latest release](../../releases/latest).
The required plugins are bundled, and Setup launches on completion.

**Zip:** Extract `X2ui-{VERSION}.zip` and run `X2ui\\Install-X2ui.ps1` with PowerShell. It deploys to the Rainmeter
Skins directory, upgrades existing installs in place and preserves user configuration.

Setup handles configuration end to end; no `.ini` editing is required:

1. **System check:** Validates the Rainmeter version, HWiNFO presence, Gadget output and sensor count; provisions
   FrostedGlass and AppVolume if they are absent; sets locale and units (°F / °C, 12- / 24-hour).
2. **Layout:** Target display and panel selection; the arrangement is solved for that display's geometry.
3. **Sensors:** Automatic assignment for CPU, GPU, frame-rate, temperature, voltage and fan sensors. Overrides are
   available afterwards per panel through **EDIT SENSOR IDS**.
4. **Apps:** Browser and Quick Launch targets. The Game Mode process list is managed in X2ᴜɪ Settings.
5. **Finish:** Theme, a deployment summary and the basemap key.

<p align="center"><img src="docs/setup.png" alt="Setup: layout and sensor steps" width="100%"></p>

Setup can be re-run from X2ᴜɪ Settings without losing configuration, extended panels included.

### Basemap key (free)

Radar renders over CARTO's dark basemap, which requires a free API key to remove the tile watermark.
Keys are issued at [carto.com/basemaps/apikey](https://carto.com/basemaps/apikey/) (Setup's **GET A FREE KEY** opens it);
enter yours in Setup's **CARTO MAP KEY** field or in Weather Settings. Forecast (Open-Meteo) and radar frame
(RainViewer) sources are keyless.

## Resizing

Each panel has a resize mode in its header: drag-to-target on any edge, or exact dimensions. Right-click or **CANCEL**
exits without saving. Content is recomputed at the new size rather than scaled; CPU and GPU hold their aspect ratio
and scale uniformly.

<p align="center"><img src="docs/resize.png" alt="Resize mode on the Fan Monitoring panel" width="100%"></p>

## Rows and layouts

Fan, Voltage and Drive Monitoring enumerate every qualifying sensor. A per-panel **ROWS** setting
(**DEFAULT** / **EXTENDED**) sets one- or two-row height without disturbing the rest of the layout, so panels can be
placed freely, across monitors included. Overflow is paged through an indexed **ROW** control in the header
(ROW 1, ROW 2 ...): click to advance, or scroll on it.

**X2ᴜɪ Settings > AUTO LAYOUT** restores the reference arrangement for the current display at standard sizes,
with ROWS reset to DEFAULT.

## Updates

Release checks run against this repository. With **AUTO UPDATE** on, Master Control checks at load and every 12 hours
and installs newer releases unattended. User data (sensor assignments, alarms, events, palettes, keys, location, history,
layout) is never overwritten; `Variables.inc` is merged, preserving existing values and adding only new keys. An upgrade
through the `.rmskin` retains the same data: Setup restores it from the copy Rainmeter keeps in `Skins\\@Backup`.

## Reporting a problem

**X2ᴜɪ Settings > REPORT ISSUE** opens a prefilled GitHub issue: component versions, hardware, display geometry, layout
settings, loaded panels, assigned sensor names, and the suite's errors and warnings from the Rainmeter log. Nothing is
submitted automatically, and no location, key, address, path or account data is included.

## Themes

Four read-only base themes (Legacy, Patina, Graphite, Phosphor) live in `@Resources/Themes`. User colour changes are
written to an override layer, which **Reset to Defaults** discards.

## Building from source

The suite in this repository is generated. Every skin, script and include file is written by the Python build in
[`build/`](build/README.md): `python build.py` writes the suite, `python check.py` builds it and runs the static checks,
a smoke test of every script measure and the unit tests, and `python release.py` packages a release. CI runs `check.py`
on every push that changes the build.

## Credits

- Weather data: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0)
- Radar frames: [RainViewer](https://www.rainviewer.com/)
- Map tiles: [CARTO](https://carto.com/attributions); map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors
- Typeface: [Oxanium](https://github.com/sevmeyer/oxanium) © 2019 The Oxanium Project Authors (SIL Open Font License 1.1)
- Plugins: [FrostedGlass](https://github.com/KazukiGames82/RmPlugin-FrostedGlass) by theAzack9, khanhas, Meti0X7CB and KazukiGames82; [AppVolume](https://github.com/khanhas/AppVolumePlugin) by khanhas. Both GNU GPL v3, shipped unmodified (see THIRD-PARTY.txt)

## Licence

MIT © 2012-2026 DigitalRain84 (see [LICENSE.txt](LICENSE.txt)). Third-party components retain their own licences.
''')


def build():
    write_variables(); write_version(); write_themes(); write_styles(); copy_assets(); write_docs()


if __name__ == '__main__':
    build()


def write_notch(path):
    """Notch.wav: a 35 ms detent click (2.2 kHz tick on a short 900 Hz body, fast decay), synthesised here (no sampled audio).
    X2ui Settings plays it on each volume step: it gives feedback at the new level, and it makes Rainmeter appear in the
    Windows volume mixer, which it only does once it has played a sound."""
    import math, struct, wave
    rate, n = 44100, int(44100 * 0.035)
    frames = bytearray()
    for i in range(n):
        t = i / rate
        v = 0.55 * math.sin(2 * math.pi * 2200 * t) * math.exp(-t / 0.004) + 0.35 * math.sin(2 * math.pi * 900 * t) * math.exp(-t / 0.009)
        frames += struct.pack('<h', int(max(-1, min(1, v * 0.6)) * 32767))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(bytes(frames))
