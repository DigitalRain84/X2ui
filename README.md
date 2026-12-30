<p align="center"><img src="docs/banner.png" alt="X2ui telemetry dashboard" width="100%"></p>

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

**`.rmskin`:** Run `X2ui-4.0.9.rmskin` from the [latest release](../../releases/latest).
The required plugins are bundled, and Setup launches on completion.

**Zip:** Extract `X2ui-4.0.9.zip` and run `X2ui\Install-X2ui.ps1` with PowerShell. It deploys to the Rainmeter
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
through the `.rmskin` retains the same data: Setup restores it from the copy Rainmeter keeps in `Skins\@Backup`.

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
