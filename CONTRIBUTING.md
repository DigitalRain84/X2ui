# Contributing to X2ui

Thanks for wanting to help. X2ui is maintained by one person in their spare time, so the most useful contributions are the ones that make problems easy to see and fix.

## Ways to help

### Report a bug

Open an issue with the **Bug report** template and fill in as much as you can. The things that matter most:

- **Steps to reproduce.** What you did, in order.
- **Your setup.** X2ui, Rainmeter and HWiNFO versions, monitor resolution and Windows scaling.
- **The Rainmeter log.** The template explains how to save it.
- **A full-screen screenshot** for anything to do with layout.

Please **don't attach `WeatherVariables.inc`**. It holds your location and your CARTO map key.

### Report a sensor that X2ui misreads

Sensor names differ between motherboards, graphics cards and HWiNFO versions, and every report teaches X2ui's detection about another machine. If a reading is missing, wrong or in the wrong slot, open a **Bug report** and attach `UserSensorInput.inc`, the board or card model, and your sensor list:

```powershell
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\Documents\Rainmeter\Skins\X2ui\@Resources\Scripts\X2ui-SensorList.ps1" > sensors.txt
```

The script is read-only. It prints each HWiNFO Gadget reading's index, sensor, label and current value, and nothing else. Lists from real machines are added to the build's test fixtures, so detection is checked against them on every change.

### Suggest a feature

Use the **Feature request** template. Ideas that fit the rules below are the most likely to make it in.

### Send a pull request

Pull requests are welcome, especially for fixes. Before you start anything large, open an issue so we can agree on the approach first.

Good to know:

- **The suite is generated.** Every skin, script and include file in the repository root is written by the Python build in [`build/`](build/README.md). Make changes there, not in the generated files, and run `python check.py` in `build/` before opening the pull request; CI runs the same build, checks and tests on every push. A change made directly to a generated file may be ported to the build by hand. You'll be credited either way.
- **Keep the file encoding.** Rainmeter `.ini`, `.inc` and `.lua` files in X2ui are saved as UTF-16 LE. Saving them as UTF-8 can break special characters.
- **Keep it focused.** One fix or feature per pull request.
- **Test on real Rainmeter.** X2ui supports Rainmeter 4.5 and 5.0 on Windows 10 and 11. Please say which you tested.

## Design rules

X2ui keeps to a few rules so that it stays consistent, light and easy to set up:

- **Everything is drawn.** Panels are built from Rainmeter shapes and maths, not stretched images, so they redraw cleanly at any size.
- **2000 ms updates.** Panels update every 2 seconds, matching HWiNFO's default. Anything faster needs a good reason, such as the clock's second hand.
- **Nobody edits text files.** Every setting is changed inside the skins themselves.
- **No paid services.** Features that need a paid account or service are avoided. Free keys are allowed only where there's no alternative, as with the radar map.
- **It has to work on any hardware.** Detection must not assume one brand of CPU, GPU or motherboard, and setup must not fail on a machine it hasn't seen.
- **Controls stay inside their panel.** Nothing draws outside a skin's bounds.
- **Dark themes, consistent styling.** Follow the theme colours and the existing look rather than adding new ones.

## Licence

By contributing, you agree that your contribution is released under the project's [MIT licence](LICENSE.txt).
