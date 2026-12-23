#!/usr/bin/env python3
"""Build the Punjabi gifts in SolidCraft (pip install solidcraft):
  python3 make_punjabi_gift.py lantern       phulkari lantern for an LED light
  python3 make_punjabi_gift.py nani|dadi     "grandma" in Gurmukhi, standing letters
Parts are modelled in SolidCraft, then fused into one clean solid for printing."""
import os
import sys
import time

import numpy as np
import solidcraft as sc

from make_snow_letters import contour, write_3mf

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
PINK, GLOW = "#ea5a9c", "#ffd98a"
T0 = time.time()
WORDS = {"nani": "ਨਾਨੀ", "dadi": "ਦਾਦੀ"}
say = lambda *a: print(f"[{time.time()-T0:5.1f}s]", *a, flush=True)


def ring(poly): return [[round(x, 4), round(y, 4)] for x, y in poly.exterior.coords]


def fuse(parts, name):
    import trimesh
    g = trimesh.load(parts).geometry
    for m in g.values():
        m.merge_vertices(); assert m.is_watertight
    one = trimesh.boolean.union(list(g.values()), engine="manifold")
    one.apply_translation([0, 0, -one.bounds[0][2]])
    write_3mf(os.path.join(OUT, name + ".3mf"), [(name, one, PINK)]); os.remove(parts)
    say(name, "size", one.extents.round(1), "pieces", len(one.split(only_watertight=False)), "watertight", one.is_watertight)


def lantern():
    from phulkari_art import H_EDGE, H_PEAK, SIDE, SIDES, WALL, panel
    o, holes = panel(); R = SIDE/2/np.tan(np.pi/SIDES); h = SIDE/2
    arch = sorted([p for p in ring(o)[:-1] if p[1] >= H_EDGE - 1e-6])
    left = [p for p in arch if p[0] <= 1e-6]; right = [p for p in arch if p[0] >= -1e-6]
    with sc.session(report=False) as d:
        c = d.cmd
        c.sketch.create(plane={"origin": [0, -(R - WALL), 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]})
        c.sketch.line(points=[left[0], [-h, 0], [h, 0], right[-1]])
        c.sketch.spline.fit_tolerance(points=left, tolerance=0.02); c.sketch.spline.fit_tolerance(points=right, tolerance=0.02)
        for x in holes: c.sketch.line(points=ring(x))
        c.sketch.finish(); c.solid.extrude(distance=WALL, body_name="Wall", operation="new"); say("wall cut with", len(holes), "phulkari holes")
        c.solid.pattern.circular(bodies=["Wall"], axis="Z", count=SIDES)
        hexa = lambda s: [[s*np.cos(k*np.pi/3), s*np.sin(k*np.pi/3)] for k in list(range(6)) + [0]]
        c.sketch.create(plane="XY"); c.sketch.line(points=[[float(a), float(b)] for a, b in hexa(SIDE + 5)]); c.sketch.finish()
        c.solid.extrude(distance=4.0, body_name="Base", operation="new")
        a = (SIDE + 5)*np.cos(np.pi/6)
        try: c.solid.chamfer(edges=[[float(a*np.cos((k+.5)*np.pi/3)), float(a*np.sin((k+.5)*np.pi/3)), 4.0] for k in range(6)], distance=2.4, body="Base")
        except sc.SolidCraftError as e: say("base edge left square:", str(e)[:90])
        names = [b["name"] for b in d.measure(summary=True)["bodies"]]
        c.appearance.assign(bodies=names, color=PINK)
        c.file.save(path=os.path.join(OUT, "phulkari_lantern.sc"), overwrite=True)
        parts = os.path.join(OUT, "_lantern_parts.3mf"); c.file.export(path=parts); say("built", names)
        # picture only: a glowing light inside
        c.solid.cylinder(base=[0, 0, 5], radius=float(R - WALL - 4), height=float(H_EDGE - 12), body_name="Light"); c.appearance.assign(bodies=["Light"], color=GLOW)
        d.screenshot(path=os.path.join(OUT, "phulkari_lantern.png"), source="model", width=900, height=1000, grid=False, axes=False,
                     camera={"eye": [170, -330, 210], "target": [0, 0, 64], "up": [0, 0, 1], "fov": 0.42}); say("rendered")
    fuse(parts, "phulkari_lantern")


def word(key):
    from punjabi_word_art import outline, stitches
    T, FOOT_H, FOOT_D = 20.0, 5.0, 38.0
    o = outline(WORDS[key]); st = stitches(o); x0, _, x1, _ = o.bounds
    with sc.session(report=False) as d:
        c = d.cmd
        c.sketch.create(plane="XY")
        for r in [o.exterior] + list(o.interiors): c.sketch.spline.fit_tolerance(points=contour(r), tolerance=0.03, periodic=True)
        c.sketch.finish(); c.solid.extrude(distance=T, body_name="Word", operation="new")
        for r in (0.5, 0.3):
            p = o.exterior.interpolate(0.4, normalized=True)
            try: c.solid.fillet(edges=[[p.x, p.y, T]], radius=r, body="Word"); say("front edge rounded", r); break
            except sc.SolidCraftError: pass
        c.sketch.create(plane={"origin": [0, 0, T - 1.6], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
        for s in st: c.sketch.line(points=ring(s))
        c.sketch.finish(); c.solid.extrude(distance=5, operation="cut", targets=["Word"]); say(len(st), "stitches cut into the top line")
        c.solid.box(length=400, width=30, height=80, corner=[-60, -30, -10], operation="cut", targets=["Word"])
        c.solid.box(length=float(x1 - x0 - 8), width=FOOT_H, height=FOOT_D, corner=[float(x0 + 4), 0, 0], body_name="Foot", operation="new")
        c.solid.fillet(edges=[[75, FOOT_H, FOOT_D]], radius=3, body="Foot")
        c.appearance.assign(bodies=["Word", "Foot"], color=PINK)
        c.file.save(path=os.path.join(OUT, f"{key}_punjabi_letters.sc"), overwrite=True)
        parts = os.path.join(OUT, f"_{key}_parts.3mf"); c.file.export(path=parts)
        d.screenshot(path=os.path.join(OUT, f"{key}_punjabi_letters.png"), source="model", width=1000, height=640, grid=False, axes=False,
                     camera={"eye": [150, 105, 300], "target": [75, 33, 10], "up": [0, 1, 0], "fov": 0.36}); say("rendered")
    fuse(parts, f"{key}_punjabi_letters")


if __name__ == "__main__":
    k = sys.argv[1]; lantern() if k == "lantern" else word(k)
