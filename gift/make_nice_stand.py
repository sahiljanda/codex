#!/usr/bin/env python3
"""Moulded stand for the lithophane panel and its frame: curved plinth with rounded
corners, a row of small phulkari stitches, a slot for the panel and a light tray."""
import os

import numpy as np
import trimesh
from shapely.geometry import Polygon
from trimesh.creation import box as cube, extrude_polygon
from trimesh.transformations import rotation_matrix as rot

from make_snow_letters import write_3mf

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
L, D, H = 230.0, 62.0, 29.0                 # size at the top; the plinth is wider
SLOT_L, SLOT_W, SLOT_Y, SLOT_DEPTH = 210.4, 4.0, 10.0, 20.0   # same slot as the first stand
FLARE, R = 7.0, 5.0                         # how far the plinth steps out; corner radius at the top


def ring(d, n=14):
    """Rounded rectangle grown outwards by d."""
    r = R + d; pts = []
    for cx, cy, a0 in ((L - R, D - R, 0), (R, D - R, 90), (R, R, 180), (L - R, R, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, n)): pts.append((cx + r*np.cos(a), cy + r*np.sin(a)))
    return np.array(pts)


def moulding():
    """(height, how far out) up the side: foot, flat band, bead, hollow curve, top lip."""
    p = [(0, FLARE - .6), (.6, FLARE), (10.2, FLARE), (10.8, FLARE - .6), (10.8, FLARE - 1.4)]
    p += [(12.4 - 1.6*np.cos(a), FLARE - 1.4 + .7*np.sin(a)) for a in np.linspace(0, np.pi, 9)[1:]]
    a = np.linspace(0, np.pi/2, 16)[1:]; z0, d0, d1, h = 14.0, FLARE - 1.6, 1.0, 9.5
    p += [(z0 + h*(1 - np.cos(t)), d0 - (d0 - d1)*np.sin(t)) for t in a]     # hollow curve
    p += [(24.2, 1.0), (24.8, .2), (24.8 + .01, 0), (H - 1.2, 0)] + [(H - 1.2 + 1.2*np.sin(t), -1.2*(1 - np.cos(t))) for t in np.linspace(0, np.pi/2, 7)[1:]]
    out = [p[0]]
    for z, d in p[1:]: out.append((max(z, out[-1][0] + .004), d))
    return out


def loft(prof):
    rings = [np.c_[ring(d), np.full(56, z)] for z, d in prof]; n = 56; V = np.vstack(rings); F = []
    for k in range(len(rings) - 1):
        for i in range(n):
            a, b = k*n + i, k*n + (i + 1) % n; F += [(a, b, b + n), (a, b + n, a + n)]
    c0, c1 = len(V), len(V) + 1; t = (len(rings) - 1)*n
    V = np.vstack([V, [L/2, D/2, prof[0][0]], [L/2, D/2, prof[-1][0]]])
    for i in range(n): j = (i + 1) % n; F += [(c0, j, i), (c1, t + i, t + j)]
    return trimesh.Trimesh(V, F, process=True)


def block(x0, x1, y0, y1, z0, z1):
    m = cube(extents=(x1 - x0, y1 - y0, z1 - z0)); m.apply_translation([(x0 + x1)/2, (y0 + y1)/2, (z0 + z1)/2]); return m


def stand():
    body = loft(moulding()); assert body.is_volume
    cx = L/2; back = SLOT_Y + SLOT_W + 4
    cut = [block(cx - SLOT_L/2, cx + SLOT_L/2, SLOT_Y, SLOT_Y + SLOT_W, H - SLOT_DEPTH, H + 5),
           block(9, L - 9, back, D - 4, 4, H + 5),                                   # light tray
           block(38, L - 38, SLOT_Y + SLOT_W - .5, back + 1, H - SLOT_DEPTH + 3, H + 5),   # low wall: light reaches the bottom
           block(cx - 9, cx + 9, D - 6, D + 20, 13, H + 5)]                           # cable notch
    st = []
    for x in np.linspace(8, L - 8, 25):
        s = extrude_polygon(Polygon([(x - 2.3, 5.6), (x, 2.9), (x + 2.3, 5.6), (x, 8.3)]), 3)
        s.apply_transform(rot(np.pi/2, [1, 0, 0])); s.apply_translation([0, -FLARE + .9 , 0]); st.append(s)
    return trimesh.boolean.difference([body] + cut + st, engine="manifold")


if __name__ == "__main__":
    m = stand(); assert m.is_watertight and len(m.split(only_watertight=False)) == 1
    write_3mf(os.path.join(OUT, "nice_stand.3mf"), [("Stand", m, "#1a1a1a")])
    print("stand", m.extents.round(1), "%.0f g solid" % (m.volume/1000*1.24))
    from make_frame import FACE, IN_STAND, PANEL_H, PANEL_T, PANEL_W, frame
    front = SLOT_Y + 0.4; up = frame(); up.apply_transform(rot(np.pi/2, [1, 0, 0])); up.apply_transform(rot(np.pi, [0, 0, 1]))
    up.apply_translation([L/2, front - FACE - .1 - up.bounds[0][1], H])
    panel = block(L/2 - PANEL_W/2, L/2 + PANEL_W/2, front, front + PANEL_T, H - IN_STAND, H - IN_STAND + PANEL_H)
    for a, b, n in ((up, m, "frame/stand"), (panel, m, "panel/stand"), (up, panel, "frame/panel")):
        h = trimesh.boolean.intersection([a, b], engine="manifold"); print(n, "overlap", 0 if h.is_empty else round(h.volume, 2), "mm3")
    whole = trimesh.util.concatenate([up, panel, m]); vol = [up.volume*.6, panel.volume*.65, m.volume*.4]
    c = np.average([up.center_mass, panel.center_mass, m.center_mass], axis=0, weights=vol); y0, y1 = m.bounds[:, 1]
    print("tips past %.0f deg forward, %.0f deg back" % (np.degrees(np.arctan((c[1] - y0)/c[2])), np.degrees(np.arctan((y1 - c[1])/c[2]))))
    m.export(os.path.join(OUT, "_v_st.stl")); up.export(os.path.join(OUT, "_v_fr.stl"))
