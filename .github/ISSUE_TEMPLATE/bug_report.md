---
name: Bug report
about: Something in X2UI is broken, wrong, or not behaving the way it should
title: "[BUG] "
labels: bug
assignees: ''
---

<!--
Thanks for taking the time to report this. The more of this you fill in,
the faster it gets fixed. Delete any section that really doesn't apply.
-->

## What happened?

<!-- A clear, short description of the problem. -->

## What did you expect to happen?

<!-- What should X2UI have done instead? -->

## Steps to reproduce

<!-- Exactly what you did, in order, so the problem can be seen on another machine. -->

1.
2.
3.
4.
5.
6.
7.
8.
9.
10.

**Does it happen every time?** <!-- Always / Sometimes / Only once -->

## Which skin(s)?

<!-- e.g. CPU, GPU, Critical Monitoring, Fans, Voltages, Master Control, Weather/Radar,
News, Network Monitoring, X2ui Settings, Game Mode, Installer/Updater... -->

## Screenshots or video

<!-- Drag and drop images or a short clip here. For layout problems, a full-screen
screenshot showing where the skins sit is the most useful thing you can send. -->

---

## Logs (please include these)

Logs are usually what turns "it's broken" into a fix. Please attach the ones below as
files (drag them into this box) rather than pasting huge blocks of text.

### 1. Rainmeter log (most important)

**Quick look, no setup needed:**
Right-click the Rainmeter icon in the system tray → **About** → **Log** tab.
Look for lines in red/yellow (errors and warnings) that mention `X2ui`. You can
select them, copy, and paste them below.

**Full log file (best):**
1. Right-click the Rainmeter tray icon → **Manage** → **Settings** tab.
2. Tick **Log to file**. If asked to, also tick **Debug mode** for extra detail.
3. Right-click the tray icon → **Refresh all**, then make the problem happen again.
4. Attach the file from:
   ```
   %APPDATA%\Rainmeter\Rainmeter.log
   ```
   (Paste that path into the File Explorer address bar and press Enter.)
5. When you're done, untick **Debug mode** and **Log to file** again; they make the log
   grow quickly.

### 2. Sensor setup file (for anything sensor-related)

If a reading is missing, wrong, stuck at zero, or showing the wrong sensor, attach
`UserSensorInput.inc`. It's inside your X2UI skin folder, normally under:
```
Documents\Rainmeter\Skins\X2ui\
```
If you can't spot it, search that folder for `UserSensorInput.inc`.

### 3. HWiNFO debug file (only if sensors aren't reading at all)

1. Close HWiNFO completely (including from the tray).
2. Start it again and tick **Debug Mode** on the startup window, then click **Start**.
3. Let it run for a minute with the problem happening, then close it.
4. Attach `HWiNFO64.DBG` from the folder HWiNFO is installed or unzipped in.

> These logs list your hardware and Windows details. They don't contain passwords,
> but give them a quick look before posting if you're cautious.

<!-- Paste short log excerpts here if you aren't attaching files: -->
```

```

---

## Your setup

- **X2UI version:** <!-- e.g. 4.0.0 (shown in X2ui Settings, or the release you downloaded) -->
- **Rainmeter version:** <!-- Tray icon → About -->
- **HWiNFO version:** <!-- Help → About in HWiNFO -->
- **HWiNFO Gadget reporting turned on?** <!-- Yes / No / Not sure (HWiNFO: Settings > HWiNFO Gadget > Enable reporting to Gadget) -->
- **Windows version:** <!-- e.g. Windows 11 24H2 -->
- **Monitor resolution(s) and which monitor X2UI is on:** <!-- e.g. 5120x1440 primary, 2560x1440 secondary -->
- **Windows display scaling:** <!-- e.g. 100%, 125%, 150% -->
- **CPU:** <!-- e.g. Ryzen 9 9950X3D -->
- **GPU:** <!-- e.g. RTX 4080 -->
- **Desktop or laptop:**

## Anything else?

<!-- Did this start after an update? Other Rainmeter suites running? Anything you
already tried (refresh, reinstall, resetting the theme)? -->
