import shutil, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rm import OUT
shutil.rmtree(os.path.join(os.path.dirname(OUT)), ignore_errors=True)
import sensors, foundation, mastercontrol, crit, panels, cpugpu, popups, slots, slots2, slots3, settings, installer, report, layout, extras, bay, manual, pages, inputfix, elastic, front, screen, cursors, userlayout
foundation.build(); sensors.build(); mastercontrol.build(); crit.write(); panels.build(); cpugpu.build(); popups.build(); slots.build(); slots2.build(); slots3.build(); settings.build(); installer.build(); report.build(); layout.build(); userlayout.build(); extras.build(); bay.build(); manual.build(); pages.build(); inputfix.build(); elastic.build(); front.build(); screen.build(); cursors.build(); inputfix.version_last()
for r, d, f in os.walk(OUT):
    for x in f: print(os.path.relpath(os.path.join(r, x), OUT))
