<p align="center"><img src="docs/banner.png" alt="X2UI telemetry dashboard" width="100%"></p>

# X2UI Telemetry Dashboard

X2UI takes technologies that were not originally designed to function as one unified desktop operations environment 
and coordinates them into one coherent system. It uses Rainmeter as its GUI, Lua and PowerShell for its 
underlying functionality, and HWiNFO for hardware telemetry, it transforms the your desktop into a fully 
customizable, real-time monitoring and control environment, with a dynamically rendered visual interface.
It automatically scales to fit your display, supporting resolutions from 1280×800 through ultrawide 32:9 
formats, with nearly every panel offering additional manual resizing.

## What's in it

| | |
|---|---|
| **CPU / GPU** | Load rings with per-core and per-thread detail, clocks, power, temperatures and selectable GPU modules |
| **Critical Monitoring** | The temperatures you care about most, with per-sensor alert thresholds and an alert sound |
| **Voltage Monitoring** | Rails with minimum, maximum and nominal markers, inferred from your board's sensor names |
| **Fan Monitoring** | Up to 18 fans and pumps (two rows on taller layouts), with optional blade animation |
| **Drives** | Every fixed drive, found automatically (up to 20): space, type (NVMe / SSD / HDD) and health, in the order you set |
| **Network / Process** | Up and down graphs, peaks, LAN IP and ping; the busiest processes with threads and handles |
| **History** | Longer plots of the sensors you pick, exportable |
| **Clock / Calendar / Alarms** | Clock with an alarm page, calendar with alarm bell |
| **Weather / Radar / News** | Forecast and alerts, an animated rain radar on a dark map, and RSS headlines |
| **Music** | Now playing with track clock and an optional live spectrum |
| **Frames / Local AI** | Frame rate, frame time, latency and CPU/GPU busy while gaming; tokens per second, first-token time and VRAM for a local AI model |
| **Quick Launch / Game Mode** | App launcher; Game Mode trims the deck to Master Control and a few panels while you play, then restores it |

Everything updates every 2 seconds, which is HWiNFO's own rate. The exceptions are the Clock (every second, for the second hand),
Music (every second for the track clock; every 50 ms only while LIVE spectrum is on) and Fan Monitoring while blade animation is on.

## Screenshots

X2UI picks a layout for the screen it's given. The same panels at 21:9, 16:9 and 32:9:

<p align="center"><img src="docs/layout-21x9.png" alt="X2UI at 21:9 (3440x1440)" width="100%"></p>
<p align="center"><img src="docs/layout-16x9.png" alt="X2UI at 16:9 (2560x1440)" width="100%"></p>
<p align="center"><img src="docs/layout-32x9.png" alt="X2UI at 32:9 (5120x1440)" width="100%"></p>

Weather with radar, Music, Critical Monitoring's alert settings, and X2ui Settings:

<p align="center"><img src="docs/panels.png" alt="Weather, Music, critical temperature alerts and X2ui Settings" width="100%"></p>

## Requirements

- Windows 10 or 11
- [Rainmeter](https://www.rainmeter.net/) 4.5 or later (5.0 works too)
- [HWiNFO64](https://www.hwinfo.com/), running, with **Settings > HWiNFO Gadget > Enable reporting to Gadget** turned on
  and the sensors you want ticked under **Report value in Gadget**. Sensors-only mode is fine.

## Install

**Option A: `.rmskin` (easiest).** Download `X2ui-4.0.0.rmskin` from the
[latest release](../../releases/latest) and double-click it. Rainmeter installs it (with the two plugins it needs) and opens Setup.

**Option B: zip.** Download `X2ui-4.0.0.zip`, extract it anywhere, then right-click `X2ui\Install-X2ui.ps1` and pick
**Run with PowerShell**. It copies X2UI into your Rainmeter Skins folder and opens Setup.
Running it again upgrades in place and keeps your settings.

Either way, **Setup** walks you through the rest. There are five steps and you never have to edit a text file:

1. **System check**: Rainmeter version, HWiNFO, Gadget output, and how many sensors it can see.
   It also adds the two plugins X2UI uses (FrostedGlass and AppVolume) if they're missing.
2. **Layout**: which monitor, which panels to load. X2UI picks the arrangement that fills that screen.
3. **Sensors**: X2UI auto-detects your CPU, GPU, frame-rate, temperature, voltage and fan sensors from what HWiNFO reports.
   Anything it gets wrong can be changed from lists of every reading.
4. **Apps**: browser for links, Quick Launch apps, and games for Game Mode.
5. **Finish**: theme, language and units, and the radar map key (below).

<p align="center"><img src="docs/setup.png" alt="Setup: layout and sensor steps" width="100%"></p>

Setup can be run again at any time from X2ui Settings.

### Radar map key (free)

The rain radar is drawn over CARTO's dark basemap. CARTO wants a free API key;
without one, the map tiles carry an "API key required" watermark.
Get one at [carto.com/basemaps/apikey](https://carto.com/basemaps/apikey/) (Setup's **GET A FREE KEY** button opens it),
then paste it into Setup's **CARTO MAP KEY** box or the same box in Weather Settings.
Forecasts (Open-Meteo) and radar frames (RainViewer) need no key.

## Resizing panels

Every panel on the deck can be resized: click the resize icon in its header.
The screen dims and shows the panel's outline. Click an edge, then click where it should go, or type an exact width
and height. Right-click or **CANCEL** leaves without saving. The contents redraw to fit, because everything is drawn
rather than stretched. CPU and GPU keep their shape and scale as a whole.

<p align="center"><img src="docs/resize.png" alt="Resize mode on the Fan Monitoring panel" width="100%"></p>

## Updates

X2ui Settings > Updates checks this repository's latest release. With **AUTO UPDATE** on, Master Control checks at start-up
and every 12 hours and installs newer releases itself. Your own files (sensor picks, alarms, colours, keys, location)
are never replaced; `Variables.inc` keeps your values and only gains new keys.

## Themes

Four built-in themes (Legacy, Patina, Graphite, Phosphor) live in `@Resources/Themes` and are never edited.
Colour changes made in X2ui Settings go to a User layer on top, and **Reset to Defaults** clears it.

## Credits

- Weather data by [Open-Meteo](https://open-meteo.com/) (CC BY 4.0)
- Radar frames by [RainViewer](https://www.rainviewer.com/)
- Map tiles by [CARTO](https://carto.com/attributions), map data by [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors
- [Oxanium](https://fonts.google.com/specimen/Oxanium) font, SIL Open Font License 1.1
- [FrostedGlass](https://github.com/KazukiGames82/RmPlugin-FrostedGlass) plugin by theAzack9, khanhas, Meti0X7CB and KazukiGames82; [AppVolume](https://github.com/khanhas/AppVolumePlugin) plugin by khanhas. Both GNU GPL v3, shipped unchanged (see THIRD-PARTY.txt)

## Licence

MIT (see [LICENSE.txt](LICENSE.txt)). Third-party parts keep their own licences.
