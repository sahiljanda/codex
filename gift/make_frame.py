#!/usr/bin/env python3
"""One-piece picture frame that slides down over the lithophane panel while it
stands in its stand. Prints face down, no supports. All in mm."""
import os

import numpy as np
import trimesh
from shapely.geometry import box
from trimesh.creation import extrude_polygon

from make_snow_letters import write_3mf

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
PANEL_W, PANEL_H, PANEL_T = 209.6, 207.8, 3.2
IN_STAND = 20.0                 # how much of the panel is hidden in the stand
GAP = 0.45                      # room around the panel edge
WALL, FACE = 3.2, 2.4           # outer wall, front face thickness
BORDER, BOTTOM = 10.0, 6.0      # visible border: sides and top, and the bottom bar
GROOVE, LIP = 3.6, 2.6          # room for the panel's thickness; how far the back lip reaches in

W = PANEL_W + 2*(GAP + WALL)
H = PANEL_H - IN_STAND + GAP + WALL
ix = W/2 - WALL                 # inside of the side walls


def slab(shape, z, h):
    m = extrude_polygon(shape, h); m.apply_translation([0, 0, z]); return m


def frame():
    outer = box(-W/2, 0, W/2, H); window = box(-W/2 + BORDER, BOTTOM, W/2 - BORDER, H - BORDER)
    parts = []
    for i in range(3):          # small bevel on the front edges, one step per layer
        c = 0.6 - 0.2*i
        o = box(-W/2 + c, 0, W/2 - c, H - c); parts.append(slab(o.difference(window.buffer(c, join_style=2)), 0.2*i, 0.21))
    parts.append(slab(outer.difference(window), 0.6, FACE - 0.6))
    walls = lambda reach: outer.difference(box(-ix + reach, -1, ix - reach, H - WALL - reach))
    parts.append(slab(walls(0), FACE - 0.01, GROOVE + 0.02))
    n = int(round(LIP/0.2))     # back lip grows inwards at 45 degrees, so it needs no support
    for i in range(n): parts.append(slab(walls(0.2*(i + 1)), FACE + GROOVE + 0.2*i, 0.21))
    parts.append(slab(walls(LIP), FACE + GROOVE + LIP, 0.8))
    return trimesh.boolean.union(parts, engine="manifold")


if __name__ == "__main__":
    f = frame(); assert f.is_watertight and len(f.split(only_watertight=False)) == 1
    write_3mf(os.path.join(OUT, "black_frame.3mf"), [("Frame", f, "#1a1a1a")])
    print("frame", f.extents.round(1), "%.0f g solid" % (f.volume/1000*1.24))
    # stand it up and test the fit against the real stand and panel
    from trimesh.transformations import rotation_matrix as rot
    st = trimesh.load(os.path.join(OUT, "panel_stand.3mf"), force="mesh"); L, top = st.extents[0], st.extents[2]
    slot0 = 10.0; front = slot0 + 0.4                       # panel's front face inside the 4 mm slot
    up = f.copy(); up.apply_transform(rot(np.pi/2, [1, 0, 0]))   # y -> up, z (depth) -> towards the front
    up.apply_transform(rot(np.pi, [0, 0, 1])); up.apply_translation([L/2, front - FACE - 0.1 - up.bounds[0][1], top])
    panel = trimesh.creation.box(extents=(PANEL_W, PANEL_T, PANEL_H)); panel.apply_translation([L/2, front + PANEL_T/2, top - IN_STAND + PANEL_H/2])
    for a, b, n in ((up, st, "frame/stand"), (up, panel, "frame/panel"), (panel, st, "panel/stand")):
        h = trimesh.boolean.intersection([a, b], engine="manifold"); print(n, "overlap", 0 if h.is_empty else round(h.volume, 2), "mm3")
    lift = up.copy()
    hits = []
    for dz in range(0, 200, 10):                            # sliding it on from above
        m = up.copy(); m.apply_translation([0, 0, dz]); h = trimesh.boolean.intersection([m, panel], engine="manifold")
        if not h.is_empty and h.volume > .01: hits.append(dz)
    print("sliding on from the top hits:", hits or "nothing"); print("frame depth range", up.bounds[:, 1].round(1), "(stand's light tray starts at 18)")
    for n, m in (("st", st), ("fr", up)): m.export(os.path.join(OUT, f"_v_{n}.stl"))
