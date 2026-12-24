#!/usr/bin/env python3
"""Phulkari keepsake box in SolidCraft: a six-sided box with flowers carved into its
walls and a lift-off domed lid. Both parts print standing up with no supports."""
import os
import sys
import time

import numpy as np
import solidcraft as sc
from shapely.geometry import Polygon, box

from phulkari_art import SIDE, SIDES, box_panel, diamond

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
PINK, GLOW = "#ea5a9c", "#ffd98a"
C = np.cos(np.pi/6)
R = SIDE/2/np.tan(np.pi/SIDES)            # centre to the flat of a wall, outside
WALL, CARVE = 3.0, 1.3                    # wall thickness, and how deep the pattern is carved
WALL_H, LEDGE = 66.0, 4.0                # wall height; how far the ledge under the roof sticks out
SEAT = WALL_H + LEDGE + 1.6               # the roof rests at this height
RING_T, RING_H, CLEAR = 2.0, 3.4, 0.4     # rim that keeps the roof centred, and its fit gap
T0 = time.time(); say = lambda *a: print(f"[{time.time()-T0:5.1f}s]", *a, flush=True)

# dome outline, (height, radius) above the roof's underside
SQUASH = 0.86
DOME = [(z*SQUASH + 1.5, r) for z, r in [(11, 35.5), (18, 39.2), (25, 40.4), (33, 39.0), (42, 34.0), (51, 26.4), (60, 17.6), (68, 10.2), (75, 6.0), (81, 4.4)]]
TIP = [(z + 81*SQUASH + 1.5 - 81, r) for z, r in [(81, 4.4), (83, 4.6), (86, 7.0), (89, 7.8), (92, 7.0), (95.5, 3.8), (97, 3.4), (99, 4.6), (101, 5.0), (103, 4.2), (107, 1.6), (110, 0.6)]]


def curve(pts, n=12):
    """Smooth line through the points."""
    P = np.array([2*np.array(pts[0]) - np.array(pts[1])] + list(pts) + [2*np.array(pts[-1]) - np.array(pts[-2])], float); out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i-1:i+3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5*(2*b + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3))
    return np.array(out + [P[-2]])


def hexagon(ap): s = ap/C; return [[float(s*np.cos(k*np.pi/3)), float(s*np.sin(k*np.pi/3))] for k in [0, 1, 2, 3, 4, 5, 0]]


def build():
    holes = box_panel(); h = SIDE/2
    prof = curve(DOME)
    solid_r = np.vstack([prof, curve(TIP)[1:]])
    inner = Polygon([(-1*r, z) for z, r in prof[::-1]] + [(r, z) for z, r in prof]).buffer(-2.6)
    ip = np.array([p for p in inner.exterior.coords if p[0] >= 0]); ip = ip[np.argsort(ip[:, 1])]
    ip = [p for p in ip if p[1] > 14]                          # the part inside the roof skirt is cut separately
    with sc.session(report=False) as d:
        c = d.cmd

        def prism(name, ap, z, height, taper=None, op="new", targets=None):
            c.sketch.create(plane={"origin": [0, 0, float(z)], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
            c.sketch.line(points=hexagon(ap)); c.sketch.finish()
            k = dict(distance=float(height), operation=op)
            if taper: k["taper"] = taper
            if op == "new": k["body_name"] = name
            else: k["targets"] = targets
            c.solid.extrude(**k)

        def spin(name, zr):
            c.sketch.create(plane={"origin": [0, 0, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]})
            z0, z1 = float(zr[0][0]), float(zr[-1][0])
            c.sketch.line(points=[[0, z1], [0, z0], [float(zr[0][1]), z0]])
            c.sketch.spline.fit_tolerance(points=[[float(r), float(z)] for z, r in zr], tolerance=0.03)
            if zr[-1][1] > 0.01: c.sketch.line(points=[[float(zr[-1][1]), z1], [0, z1]])
            c.sketch.finish(); c.solid.revolve(axis="Z", body_name=name, operation="new")

        # ---- body
        c.sketch.create(plane={"origin": [0, -(R - WALL), 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]})
        c.sketch.line(points=[[-h, 0], [h, 0], [h, WALL_H], [-h, WALL_H], [-h, 0]])
        c.sketch.finish(); c.solid.extrude(distance=WALL, body_name="Wall", operation="new")
        c.sketch.create(plane={"origin": [0, -(R - CARVE), 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]})
        for x in holes: c.sketch.line(points=[[float(a), float(b)] for a, b in x.exterior.coords])
        c.sketch.finish(); c.solid.extrude(distance=5, operation="cut", targets=["Wall"])
        c.solid.pattern.circular(bodies=["Wall"], axis="Z", count=SIDES)
        prism("Base", R + 5, 0, 4.0)
        prism("Ledge", R, WALL_H - 0.01, LEDGE, taper="45 deg"); prism("Ledge top", R + LEDGE, WALL_H + LEDGE - 0.02, 1.62)
        prism("Rim", R - WALL + RING_T, WALL_H, SEAT + RING_H - WALL_H)
        prism("", R - WALL, WALL_H - 2, 40, op="cut", targets=["Ledge", "Ledge top", "Rim"]); say("body built,", len(holes)*6, "carved shapes")
        body = [b["name"] for b in d.measure(summary=True)["bodies"]]
        c.appearance.assign(bodies=body, color=PINK)
        c.file.export(path=os.path.join(OUT, "_body.3mf"))
        c.file.save(path=os.path.join(OUT, "keepsake_box_body.sc"), overwrite=True)

        # ---- roof, modelled on the same axis with its underside at z = 0
        c.file.new()
        eave = 50.6; opening = R - WALL + RING_T + CLEAR
        prism("Eave", eave, 0, 3.0); prism("Skirt", eave, 2.99, 20, taper="-45 deg")
        spin("Dome", solid_r)
        shell = ["Eave", "Skirt", "Dome"]
        prism("", opening, -1, 5.0 + 0.0, op="cut", targets=shell)
        prism("", opening, 4.0, 17.0, taper="-45 deg", op="cut", targets=shell)
        spin("Hollow", [(z, r) for r, z in ip])
        c.solid.combine(target="Dome", tools=["Hollow"], operation="cut", keep_tools=True)
        for t in ("Skirt",): c.solid.combine(target=t, tools=["Hollow"], operation="cut", keep_tools=(t != "Skirt"))
        # carved petals: the cutters stop at a "core" just under the surface
        core = Polygon([(-1*r, z) for z, r in prof[::-1]] + [(r, z) for z, r in prof]).buffer(-1.1)
        cp = np.array([p for p in core.exterior.coords if p[0] >= 0]); cp = cp[np.argsort(cp[:, 1])]; cp = [p for p in cp if p[1] > 14]
        spin("Core", [(z, r) for r, z in cp])
        def ring_cut(name, shape, count, turn):
            a = np.radians(turn); c.sketch.create(plane={"origin": [0, 0, 0], "x_dir": [float(np.cos(a)), float(np.sin(a)), 0], "y_dir": [0, 0, 1]})
            c.sketch.line(points=[[float(p), float(q)] for p, q in shape.exterior.coords]); c.sketch.finish()
            c.solid.extrude(distance=60, body_name=name, operation="new")
            c.solid.pattern.circular(bodies=[name], axis="Z", count=count)
            tools = [b["name"] for b in d.measure(summary=True)["bodies"] if b["name"].startswith(name)]
            for i, n in enumerate(tools): c.solid.combine(target=n, tools=["Core"], operation="cut", keep_tools=True)
            c.solid.combine(target="Dome", tools=tools, operation="cut")
        ring_cut("Petal", diamond(0, 30.0, 8.6, 17), 12, 0); ring_cut("Stitch", diamond(0, 41.6, 4.4, 7.4), 12, 15)
        c.solid.remove(bodies=["Core"])
        roof = [b["name"] for b in d.measure(summary=True)["bodies"]]; say("roof built", roof)
        c.appearance.assign(bodies=roof, color=PINK)
        c.file.export(path=os.path.join(OUT, "_roof.3mf"))
        c.file.save(path=os.path.join(OUT, "keepsake_box_lid.sc"), overwrite=True)


def fuse():
    import trimesh
    done = {}
    for n in ("body", "roof"):
        p = os.path.join(OUT, f"_{n}.3mf"); g = trimesh.load(p).geometry
        for k, m in g.items():
            m.merge_vertices(); assert m.is_watertight, k
        m = trimesh.boolean.union(list(g.values()), engine="manifold"); os.remove(p); done[n] = m
        say(n, "size", m.extents.round(1), "z from %.1f" % m.bounds[0][2], "pieces", len(m.split(only_watertight=False)), "watertight", m.is_watertight)
    lid = done["roof"].copy(); lid.apply_translation([0, 0, SEAT])
    hit = trimesh.boolean.intersection([done["body"], lid], engine="manifold")
    say("roof seated: overlap %.2f mm3, total height %.0f mm" % (0 if hit.is_empty else hit.volume, lid.bounds[1][2]))
    done["body"].export(os.path.join(OUT, "_body.stl")); done["roof"].export(os.path.join(OUT, "_roof.stl"))


if __name__ == "__main__":
    build(); fuse()
