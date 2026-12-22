"""How many slots the row panels have (X2UI 4.0.2). Rainmeter cannot add meters while it runs, so each panel is built
with this many slots; the rows past what the panel shows are reached with the ROW chip."""
FANS, FAN_PER = 36, 9        # Fan Monitoring: 4 rows of 9
RAILS, RAIL_PER = 40, 10     # Voltage Monitoring: 4 rows of 10
DRIVES, DRIVE_PER = 30, 5    # Drives: 6 rows of 5


def lua(s):
    """fill @FANS@ / @RAILS@ / @DRIVES@ (and the per-row counts) in a Lua source"""
    for k, v in (('FANS', FANS), ('FAN_PER', FAN_PER), ('RAILS', RAILS), ('RAIL_PER', RAIL_PER), ('DRIVES', DRIVES), ('DRIVE_PER', DRIVE_PER)):
        s = s.replace(f'@{k}@', str(v))
    return s
