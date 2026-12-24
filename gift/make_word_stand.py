#!/usr/bin/env python3
"""Stand for the framed photo with a slanted front: Family in Punjabi on the left, a
heart, and Grandma on the right. White letters sit in the black front."""
import os

import numpy as np
import trimesh
from shapely import affinity
from shapely.ops import unary_union
from trimesh.transformations import rotation_matrix as rot

import make_nice_stand as ns
import punjabi_word_art as art
from make_frame import FACE, IN_STAND, OUT, PANEL_H, PANEL_T, PANEL_W, frame
from make_leaf_rose import WHITE, solid
from make_snow_letters import write_3mf
from make_titled_frame import SCRIPT, heart, place, words

BLACK = "#1a1a1a"
L, D, H = ns.L, ns.D, ns.H
D0, D1, Z0, Z1 = 12.5, 1.6, 4.6, 26.4      # the slanted face: how far out, from which height to which


def outline():
    """(height, distance out): foot band, slanted panel, small rounded lip."""
    p = [(0, D0 + .9), (.6, D0 + 1.5), (3.2, D0 + 1.5), (3.8, D0 + 1.1), (3.81, D0), (Z0, D0), (Z1, D1), (Z1 + .01, D1 - .7), (H - 1.2, D1 - .7)]
    p += [(H - 1.2 + 1.2*np.sin(t), D1 - .7 - 1.2*(1 - np.cos(t))) for t in np.linspace(0, np.pi/2, 7)[1:]]
    out = [p[0]]
    for z, d in p[1:]: out.append((max(z, out[-1][0] + .004), d))
    return out


def on_front(shape, deep=1.4, up=0.8):
    """Raise a flat drawing out of the slanted front. x is along the stand, y up the slope."""
    tilt = np.arctan2(Z1 - Z0, D0 - D1); m = solid(shape, -deep, deep + up)
    m.apply_transform(rot(tilt, [1, 0, 0])); m.apply_translation([0, -D0, Z0]); return m


def build():
    slope = np.hypot(Z1 - Z0, D0 - D1); mid = slope/2
    fam = place(words(["ਪਰਿਵਾਰ"], art.FONT, 0), 70, 17.5, 60, mid)
    gran = place(words(["Grandma"], SCRIPT, 0), 70, 18.5, L - 60, mid)
    art2d = unary_union([fam, affinity.translate(heart(15), L/2, mid + .6), gran])
    assert art2d.bounds[1] > 1.5 and art2d.bounds[3] < slope - 1.5, "words too tall"
    print("Family %.0f x %.0f mm, Grandma %.0f x %.0f mm" % (fam.bounds[2]-fam.bounds[0], fam.bounds[3]-fam.bounds[1], gran.bounds[2]-gran.bounds[0], gran.bounds[3]-gran.bounds[1]))
    b, cx, back = ns.block, L/2, ns.SLOT_Y + ns.SLOT_W + 4
    body = trimesh.boolean.difference([ns.loft(outline()),
        b(cx - ns.SLOT_L/2, cx + ns.SLOT_L/2, ns.SLOT_Y, ns.SLOT_Y + ns.SLOT_W, H - ns.SLOT_DEPTH, H + 5),
        b(9, L - 9, back, D - 4, 4, H + 5),
        b(38, L - 38, ns.SLOT_Y + ns.SLOT_W - .5, back + 1, H - ns.SLOT_DEPTH + 3, H + 5),
        b(cx - 9, cx + 9, D - 6, D + 30, 13, H + 5)], engine="manifold")
    letters = on_front(art2d)
    return trimesh.boolean.difference([body, letters], engine="manifold"), letters, trimesh.boolean.union([body, letters], engine="manifold")


if __name__ == "__main__":
    body, letters, whole = build()
    assert whole.is_watertight and body.is_watertight and letters.is_watertight and len(whole.split(only_watertight=False)) == 1
    write_3mf(os.path.join(OUT, "word_stand_two_color.3mf"), [("Stand black", body, BLACK), ("Letters white", letters, WHITE)])
    write_3mf(os.path.join(OUT, "word_stand_one_color.3mf"), [("Stand", whole, BLACK)])
    print("stand", whole.extents.round(0))
    front = ns.SLOT_Y + .4; fr = frame(); fr.apply_transform(rot(np.pi/2, [1, 0, 0])); fr.apply_transform(rot(np.pi, [0, 0, 1]))
    fr.apply_translation([L/2, front - FACE - .1 - fr.bounds[0][1], H]); pn = ns.block(L/2 - PANEL_W/2, L/2 + PANEL_W/2, front, front + PANEL_T, H - IN_STAND, H - IN_STAND + PANEL_H)
    for a, c, n in ((fr, whole, "frame/stand"), (pn, whole, "panel/stand"), (fr, pn, "frame/panel")):
        h = trimesh.boolean.intersection([a, c], engine="manifold"); print(n, "overlap", 0 if h.is_empty else round(h.volume, 2))
    for n, m in (("st", body), ("tx", letters), ("fr", fr)): m.export(os.path.join(OUT, f"_v_{n}.stl"))
