#!/usr/bin/env python3
"""Leaf name tags to tie on flowers. Each prints flat in one piece.
Usage: python3 make_name_leaves.py NAME [NAME ...]"""
import os
import sys

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from trimesh.creation import extrude_polygon

import punjabi_word_art as art
from make_snow_letters import write_3mf

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
FONT = os.path.join(HERE, "fonts", "Pacifico-Regular.ttf")
LEAF_T, RAISE = 2.4, 1.0
PINK, WHITE = "#ea5a9c", "#fbfbfd"


def leaf(name, letter_h=15.0):
    """Leaf outline, raised name, raised rim and veins (mm). The ribbon hole is at the left end."""
    word = art.outline(name, FONT, 50.0, 0)
    x0, y0, x1, y1 = word.bounds; k = min(letter_h / (y1 - y0), 62.0 / (x1 - x0))
    word = affinity.translate(affinity.scale(word, k, k, origin=(x0, y0)), -x0, -y0)
    w, h = word.bounds[2], word.bounds[3]
    L, H = max(w + 40, 64), max(h * 2.15, 27)
    t = np.linspace(0, 1, 160); half = H/2 * np.sin(np.pi * t**0.86)**0.80
    bend = 2.2 * np.sin(np.pi * t)
    body = Polygon(np.r_[np.c_[t*L, bend + half], np.c_[t*L, bend - half][::-1]]).buffer(0)
    stalk = LineString([(-7, -0.6), (3, 0.3), (10, 1.0)]).buffer(1.9, 16); ring = Point(-8.5, -0.8).buffer(4.6, 32)
    shape = unary_union([body, stalk, ring]).buffer(1.0, 16).buffer(-1.0, 16).difference(Point(-8.5, -0.8).buffer(2.3, 32))
    word = affinity.translate(word, (L - w)/2 - 0.5, 2.0 - h/2)
    rim = body.difference(body.buffer(-1.3))
    keep = body.buffer(-0.4).difference(word.buffer(1.4))
    veins = [LineString([(1, 0.2), (L*.5, 2.2), (L - 3, .3)]).buffer(.55)]
    for f in (.14, .84):
        for s in (-1, 1): veins.append(LineString([(L*f, 1.2), (L*f + 9, 1.2 + s*H*.42)]).buffer(.5))
    veins = unary_union(veins).intersection(keep)
    assert word.within(body.buffer(-1.4)), "name does not fit inside the leaf"
    return shape, word, unary_union([rim, veins])


def solid(g, z, h):
    g = g.buffer(-.02).buffer(.02).simplify(.015)          # drop slivers and needle points
    parts = [extrude_polygon(p, h) for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.area > .3]
    for p in parts: p.merge_vertices(); assert p.is_volume, "bad outline"
    m = trimesh.boolean.union(parts, engine="manifold") if len(parts) > 1 else parts[0]
    m.apply_translation([0, 0, z]); return m


def main(names):
    os.makedirs(OUT, exist_ok=True)
    for n in names:
        shape, word, trim = leaf(n)
        base = trimesh.boolean.union([solid(shape, 0, LEAF_T), solid(trim, LEAF_T - .3, RAISE*.6 + .3)], engine="manifold")
        text = solid(word, LEAF_T, RAISE + .2)
        base = trimesh.boolean.difference([base, text], engine="manifold")
        whole = trimesh.boolean.union([base, solid(word, LEAF_T - .3, RAISE + .5)], engine="manifold")
        assert whole.is_watertight and len(whole.split(only_watertight=False)) == 1
        write_3mf(os.path.join(OUT, f"leaf_{n}.3mf"), [(f"{n} leaf", base, PINK), (f"{n} name", text, WHITE)])
        base.export(os.path.join(OUT, f"_leaf_{n}.stl")); text.export(os.path.join(OUT, f"_name_{n}.stl"))
        print(n, "size", whole.extents.round(0), "thinnest letter stroke about %.1f mm" % (2*next(r for r in np.arange(2, 0, -.05) if not word.buffer(-r).is_empty)), "%.0f g solid" % (whole.volume/1000*1.24))


if __name__ == "__main__":
    main(sys.argv[1:])
