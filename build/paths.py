r"""Where the build lives and what it reads. Everything is relative to this folder, so the build runs from any checkout:
  python build.py          -> out/X2ui        (the suite, ready to copy into Rainmeter\Skins\X2ui)
  python release.py        -> release/        (the .zip and .rmskin for a GitHub release)
assets/ holds the inputs the build copies rather than writes: fonts, sounds, plugins, the radar scripts, the sensor-list
script, the base X2uiPanels.lua it patches, and the X2ui 3 alarm times it seeds Alarms.inc from."""
import os
ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, 'assets')
OUT = os.path.join(ROOT, 'out', 'X2ui')
