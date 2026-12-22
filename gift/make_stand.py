#!/usr/bin/env python3
"""Stand for the lithophane panel: a slot holds the panel upright, and an open
tray behind it holds a light (tape it down). Sizes are parameters at the top."""
import os
import trimesh
from trimesh.creation import box

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

PANEL_W, PANEL_T = 209.6, 3.2        # panel width and its thickest part (the frame)
CLEAR = 0.4                          # extra room around the panel
L, D, H = 232.0, 62.0, 32.0          # stand length (x), depth (y), height (z)
SLOT_Y0 = 10.0                       # slot distance from the front edge
SLOT_DEPTH = 20.0                    # how far the panel goes down into the stand
WALL = 4.0                           # wall between the slot and the light tray
TRAY_FLOOR = 6.0
BACK_WALL = 5.0
EDGE = 10.0                          # side wall beside the tray
NOTCH_W, NOTCH_Z = 16.0, 16.0        # cable notch in the back wall

def cuboid(x0, x1, y0, y1, z0, z1):
    b = box(extents=(x1 - x0, y1 - y0, z1 - z0))
    b.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return b

slot_w = PANEL_T + 2 * CLEAR
slot_l = PANEL_W + 2 * CLEAR
cx = L / 2
tray_y0 = SLOT_Y0 + slot_w + WALL

body = cuboid(0, L, 0, D, 0, H)
slot = cuboid(cx - slot_l / 2, cx + slot_l / 2, SLOT_Y0, SLOT_Y0 + slot_w, H - SLOT_DEPTH, H + 1)
tray = cuboid(EDGE, L - EDGE, tray_y0, D - BACK_WALL, TRAY_FLOOR, H + 1)
notch = cuboid(cx - NOTCH_W / 2, cx + NOTCH_W / 2, D - BACK_WALL - 1, D + 1, H - NOTCH_Z, H + 1)
stand = body.difference([slot, tray, notch], engine="manifold")

assert stand.is_watertight and stand.is_winding_consistent and stand.volume > 0
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, "panel_stand.3mf")
stand.export(path)
print(f"stand {L} x {D} x {H} mm, slot {slot_l:.1f} x {slot_w:.1f} x {SLOT_DEPTH:.0f} mm, "
      f"tray {L - 2*EDGE:.0f} x {D - BACK_WALL - tray_y0:.0f} mm, solid volume {stand.volume/1000:.0f} cm3, watertight OK")
print(path)
