#!/usr/bin/env python3
"""A rose standing on two big leaves with a name on each. One piece, no supports.
Usage: python3 make_leaf_rose.py LEFT RIGHT [LEFT RIGHT ...]   (add +paw for a paw print)"""
import os
import sys

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from trimesh.creation import extrude_polygon

import punjabi_word_art as art
from make_name_rose import OUT, PINK, SCRIPT, UNION, Z0, bloom
from make_snow_letters import write_3mf

WHITE = "#fbfbfd"
LEAF_T, NAME_H = 4.2, 1.4       # leaf thickness; how far the names stand up
L, WID, TURN = 82.0, 37.0, 13.0 # leaf length and width; how far the leaves swing to the front


def paw(w):
    toes = [affinity.rotate(affinity.scale(Point(x, y).buffer(1, 24), a, b), r) for x, y, a, b, r in ((-3.7, 1.6, 1.25, 1.75, 22), (-1.35, 3.7, 1.3, 1.9, 7), (1.35, 3.7, 1.3, 1.9, -7), (3.7, 1.6, 1.25, 1.75, -22))]
    pad = unary_union([Point(-1.3, -1.9).buffer(1.75), Point(1.3, -1.9).buffer(1.75), Point(0, -.7).buffer(1.9)]).buffer(.6).buffer(-.6)
    g = unary_union(toes + [pad]); return affinity.scale(g, w/10, w/10, origin=(0, 0))


def leaf(name, side):
    """Leaf pointing right (side=1) or left (-1), with the name and the raised edge and veins."""
    t = np.linspace(0, 1, 420); teeth = .85*np.abs(((t*13) % 1) - .15)*np.clip(np.sin(np.pi*t)*3, 0, 1)
    half = WID/2*np.sin(np.pi*t**.80)**.72 + teeth; bow = 1.6*np.sin(np.pi*t)
    body = Polygon(np.r_[np.c_[t*L, bow + half], np.c_[t*L, bow - half][::-1]]).buffer(0).buffer(.5).buffer(-.5)
    if side < 0: body = affinity.scale(body, -1, 1, origin=(0, 0))
    room = body.buffer(-3.0); label, icon = (name[:-4], True) if name.endswith("+paw") else (name, False)
    raw = art.outline(label, SCRIPT, 50.0, 0)
    for h in np.arange(18, 7, -.25):              # biggest name that fits
        x0, y0, x1, y1 = raw.bounds; k = h/(y1 - y0); w = affinity.scale(raw, k, k, origin=(x0, y0)); w = affinity.translate(w, -w.bounds[0], -(w.bounds[1] + w.bounds[3])/2)
        if icon: w = unary_union([w, affinity.translate(paw(h*.72), w.bounds[2] + h*.36 + 3.2, 0)])
        wide = w.bounds[2]; w = affinity.translate(w, side*46 - wide/2, 1.3)
        if wide < 60 and w.within(room): break
    else: raise SystemExit(f"{label}: too long for the leaf")
    rim = body.difference(body.buffer(-1.2)); clear = body.buffer(-.4).difference(w.buffer(1.5)); s = side
    veins = [LineString([(s*4, .4), (s*L*.5, 1.6), (s*(L - 3), .2)]).buffer(.6)]
    veins += [LineString([(s*L*f, 1.2), (s*(L*f + 11), 1.2 + e*WID*.46)]).buffer(.5) for f in (.12, .74) for e in (-1, 1)]
    turn = lambda g: affinity.rotate(g, -s*TURN, origin=(0, 0))
    return turn(body), turn(w), turn(unary_union([rim, unary_union(veins).intersection(clear)]))


def solid(g, z, h):
    g = g.buffer(-.02).buffer(.02).simplify(.012)
    m = [extrude_polygon(p, h) for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.area > .25]
    for q in m: q.merge_vertices()
    m = UNION(m); m.apply_translation([0, 0, z]); return m


def flower(left, right):
    a, b = leaf(left, -1), leaf(right, 1)
    foot = affinity.scale(Point(0, 3).buffer(15, 64), 1.15, 1.0)
    plan = unary_union([a[0], b[0], foot]).buffer(2.5, 24).buffer(-2.5, 24)
    low = [solid(plan.buffer(-(.5 - .17*i)), .2*i, .21) for i in range(3)] + [solid(plan, .6, LEAF_T - .6)]
    stem = trimesh.creation.revolve(np.array([[0, 2], [13, 2], [13, LEAF_T], [9.5, LEAF_T + 1.3], [6.6, LEAF_T + 4], [5.2, LEAF_T + 8], [4.7, LEAF_T + 13], [4.7, Z0 - 6], [0, Z0 - 6]]), sections=72)
    top = [bloom(), stem]
    for m in top: m.apply_translation([0, 3, 0])
    keep = Point(0, 3).buffer(13.5)
    body = UNION(low + top + [solid(unary_union([a[2], b[2]]).difference(keep), LEAF_T - .3, .9)])
    names = solid(unary_union([a[1], b[1]]), 0, LEAF_T + NAME_H)      # right through the leaf
    whole = UNION([body, solid(unary_union([a[1], b[1]]), LEAF_T - .3, NAME_H + .3)])
    return whole, trimesh.boolean.difference([body, names], engine="manifold"), names


def write_plate(path, objects):
    """Several objects on one plate; each is a list of (name, mesh, colour) parts."""
    import zipfile
    cols = [PINK, WHITE]; x = ['<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources><basematerials id="1">']
    x += [f'<base name="{n}" displaycolor="{c.upper()}FF"/>' for n, c in zip(("Pink", "White"), cols)] + ["</basematerials>"]; k, items = 2, []
    for title, parts in objects:
        ids = []
        for n, m, c in parts:
            x.append(f'<object id="{k}" name="{n}" type="model" pid="1" pindex="{cols.index(c)}"><mesh><vertices>'); x += ['<vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(v) for v in m.vertices]
            x += ["</vertices><triangles>"] + ['<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in m.faces] + ["</triangles></mesh></object>"]; ids.append(k); k += 1
        if len(ids) > 1:
            x.append(f'<object id="{k}" name="{title}" type="model"><components>' + "".join(f'<component objectid="{i}"/>' for i in ids) + "</components></object>"); ids = [k]; k += 1
        items.append(ids[0])
    x.append("</resources><build>" + "".join(f'<item objectid="{i}"/>' for i in items) + "</build></model>")
    blank = os.path.join(OUT, "_t.3mf"); write_3mf(blank, [("t", trimesh.creation.box(), PINK)])
    with zipfile.ZipFile(blank) as z: files = {n: z.read(n) for n in z.namelist()}
    os.remove(blank); files["3D/3dmodel.model"] = "\n".join(x).encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in files.items(): z.writestr(n, d)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); args = sys.argv[1:]; one, two, view = [], [], [[], []]
    for i in range(0, len(args), 2):
        w, b, n = flower(args[i], args[i+1]); j = i//2; parts = w.split(only_watertight=False); assert w.is_watertight and len(parts) == 1 and b.is_watertight and n.is_watertight
        c = w.center_mass; lo, hi = w.bounds
        print(args[i], "+", args[i+1], "size", w.extents.round(0), "| tips past %.0f deg back, %.0f deg forward" % (np.degrees(np.arctan((hi[1] - c[1])/c[2])), np.degrees(np.arctan((c[1] - lo[1])/c[2]))))
        for q, m in zip(view, (b, n)): q.append(m.copy().apply_translation([172*j - 86, 0, 0]))
        for m in (w, b, n): m.apply_translation([0, 38 - 82*j, 0])
        one.append((f"Rose {j+1}", [(f"Rose {j+1}", w, PINK)])); two.append((f"Rose {j+1}", [(f"Rose {j+1} pink", b, PINK), (f"Rose {j+1} names white", n, WHITE)]))
    write_plate(os.path.join(OUT, "roses_all_pink.3mf"), one); write_plate(os.path.join(OUT, "roses_white_names.3mf"), two)
    for q, f in zip(view, "ab"): trimesh.util.concatenate(q).export(os.path.join(OUT, f"_v_{f}.stl"))
