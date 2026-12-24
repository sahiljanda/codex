#!/usr/bin/env python3
"""A tall rose: curved stem on a small round foot, two leaves at different heights with
a name on each. One piece, prints standing up without supports.
Usage: python3 make_stem_rose.py LOWER UPPER [LOWER UPPER ...]   (add +paw for a paw print)"""
import os
import sys

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

import punjabi_word_art as art
from make_leaf_rose import paw, solid, write_plate
from make_name_rose import OUT, PINK, SCRIPT, UNION, Z0, bloom

TOP = 128.0                     # height where the flower starts
L, HALF = 86.0, 13.2            # leaf length and half width
RISE, LEAN = 57.0, 14.0         # leaves climb at this angle; their faces lean back a little
LEAF_T, NAME_H = 2.8, 1.3


def path(z, flip):
    """Gentle natural curve of the stem: x, y at height z."""
    t = np.clip(z/TOP, 0, 1); return flip*5.5*np.sin(np.pi*1.15*t)*t**.5, 1.5*np.sin(np.pi*t)


def stem(flip):
    zs = np.linspace(2, TOP + 3, 90); n = 40; a = np.linspace(0, 2*np.pi, n, endpoint=False)
    r = 3.7 + .6*(1 - zs/TOP) + 4.6*np.exp(-(zs - 2)/4.5) + sum(.9*np.exp(-((zs - h)/3.2)**2) for h in (LOW, HIGH))
    rings = [np.c_[path(z, flip)[0] + q*np.cos(a), path(z, flip)[1] + q*np.sin(a), np.full(n, z)] for z, q in zip(zs, r)]
    V = np.vstack(rings + [[[*path(zs[0], flip), zs[0]], [*path(zs[-1], flip), zs[-1]]]]); F = []; m = len(zs); c0, c1 = m*n, m*n + 1
    for k in range(m - 1):
        for i in range(n): j = (i + 1) % n; F += [(k*n+i, k*n+j, (k+1)*n+j), (k*n+i, (k+1)*n+j, (k+1)*n+i)]
    for i in range(n): j = (i + 1) % n; F += [(c0, j, i), (c1, (m-1)*n + i, (m-1)*n + j)]
    return trimesh.Trimesh(V, F, process=True)


def leaf(name, side):
    """Leaf drawn flat, pointing right or left. Its foot is a narrow wedge, so the lower edge climbs from the stem."""
    t = np.linspace(0, 1, 400); k = np.sin(np.pi*t**1.32)**.98; k = np.minimum(k, 1.75*(1 - t)**.72*1.2); k /= k.max()
    half = HALF*k + .7*np.abs(((t*12) % 1) - .15)*np.clip((t - .55)*6, 0, 1)*np.clip((1 - t)*9, 0, 1) + 1.5*(1 - t)**3
    body = Polygon(np.r_[np.c_[t*L, half], np.c_[t*L, -half][::-1]]).buffer(0).buffer(.4).buffer(-.4)
    if side < 0: body = affinity.scale(body, -1, 1, origin=(0, 0))
    label, icon = (name[:-4], True) if name.endswith("+paw") else (name, False); raw = art.outline(label, SCRIPT, 50.0, 0); room = body.buffer(-2.2)
    for h in np.arange(17, 6, -.25):
        x0, y0, x1, y1 = raw.bounds; q = h/(y1 - y0); w = affinity.scale(raw, q, q, origin=(x0, y0)); w = affinity.translate(w, -w.bounds[0], -(w.bounds[1] + w.bounds[3])/2)
        if icon: w = unary_union([w, affinity.translate(paw(h*.70), w.bounds[2] + h*.35 + 2.6, 0)])
        got = [g for g in (affinity.translate(w, side*c - w.bounds[2]/2, d) for c in np.arange(44, 60, 1) for d in (0, .8, -.8)) if g.within(room)]
        if got: w = got[len(got)//2]; break
    else: raise SystemExit(f"{label}: too long for the leaf")
    rim = body.difference(body.buffer(-1.0)); s = side
    veins = unary_union([LineString([(s*3, 0), (s*(L - 3), 0)]).buffer(.55)] + [LineString([(s*L*f, 0), (s*(L*f + 9), e*HALF*.8)]).buffer(.45) for f in (.13, .24, .74) for e in (-1, 1)])
    trim = unary_union([rim, veins.intersection(body.buffer(-.4)).difference(w.buffer(1.3))])
    m = UNION([solid(body, 0, LEAF_T), solid(trim, LEAF_T - .3, .8), solid(w, LEAF_T - .3, NAME_H + .3)])
    m.apply_translation([0, 0, -LEAF_T/2]); print("  ", label, "letters %.0f mm tall" % h); return m


def stand_leaf(m, side, z, turn, flip):
    """Tip the flat leaf up so its name faces the front, climbing away from the stem."""
    R = trimesh.transformations.rotation_matrix; r = np.radians
    m.apply_transform(R(-side*r(-RISE), [0, 0, 1]))         # climb
    m.apply_transform(R(r(90 - LEAN), [1, 0, 0]))           # stand it up, name to the front
    m.apply_transform(R(side*r(-turn), [0, 0, 1]))          # swing it round the stem
    x, y = path(z, flip); m.apply_translation([x, y, z]); return m


LOW, HIGH = 26.0, 54.0


def flower(lower, upper, flip=1):
    prof = np.array([[0, 0], [30.4, 0], [31, .6], [31, 3.2], [30, 4.4], [24, 6.0], [15, 7.6], [9, 9.4], [0, 9.6]])
    foot = trimesh.creation.revolve(prof, sections=120)
    head = bloom(); x, y = path(TOP, flip); head.apply_translation([x, y, TOP + 8 - Z0])
    a = stand_leaf(leaf(lower, -flip), -flip, LOW, 20, flip); b = stand_leaf(leaf(upper, flip), flip, HIGH, 34, flip)
    return UNION([foot, stem(flip), head, a, b])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); args = sys.argv[1:]; plate, view = [], []
    for i in range(0, len(args), 2):
        j = i//2; print(args[i], "+", args[i+1]); m = flower(args[i], args[i+1], 1 if j % 2 == 0 else -1); parts = m.split(only_watertight=False); assert m.is_watertight and len(parts) == 1, len(parts)
        c = m.center_mass; N, tc, ar = m.face_normals, m.triangles_center, m.area_faces; low = (N[:, 2] < -.82) & (tc[:, 2] > .05) & (tc[:, 2] < TOP - 6)
        print("   size", m.extents.round(0), "%.0f g solid" % (m.volume/1000*1.24), "| tips past %.0f deg" % np.degrees(np.arctan((31 - np.hypot(c[0], c[1]))/c[2])), "| shallow undersides on stem and leaves %.0f mm2" % ar[low].sum())
        view.append(m.copy().apply_translation([150*j - 75, 0, 0])); m.apply_translation([130*j - 65, 0, 0]); plate.append((f"Rose {j+1}", [(f"Rose {j+1}", m, PINK)]))
    write_plate(os.path.join(OUT, "tall_roses.3mf"), plate); trimesh.util.concatenate(view).export(os.path.join(OUT, "_v_rose.stl"))
