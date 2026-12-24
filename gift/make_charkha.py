#!/usr/bin/env python3
"""Miniature charkha (Punjabi spinning wheel) in SolidCraft. The wheel turns with the
crank. Eight parts, no supports, no glue: frame, two wheel halves, axle, crank, cap,
spindle and pulley."""
import os
import sys
import time

import numpy as np
import solidcraft as sc
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
T0 = time.time(); say = lambda *a: print(f"[{time.time()-T0:5.1f}s]", *a, flush=True)

AXLE_Z, POST_Y, FRONT_X = 68.0, 28.0, 120.0      # axle height, wheel posts, where the spindle sits
SPIN_Z, SPIN_Y = 38.0, 17.0
AX, SP = 7.0, 4.0                                # square axle and spindle
# lathe-turned profiles, (height, radius); every bulge grows at 45 degrees or steeper
POST = [(7, 9), (10, 9), (13, 8.6), (17, 5.6), (21, 4.8), (28, 7), (34, 8.4), (40, 7.2), (46, 5), (49, 4.9), (52, 7), (54, 7.1), (56, 6.4),
        (59.6, 9.7), (68, 9.9), (76.4, 9.7), (79, 6.6), (82, 4.5), (85, 5), (89, 7.4), (92.5, 7.6), (96, 5.8), (99.5, 2.8), (103, 0.8)]
FRONT = [(7, 6), (10, 5.8), (13, 3.7), (16.5, 3.3), (21, 5), (24, 4.8), (27, 3.3), (29, 3.5), (32, 6.1), (38, 6.3), (44, 6.1), (46, 4), (48.5, 3), (52, 4.8), (54.5, 4.6), (57, 2.6), (60, 0.7)]
HANDLE = [(5.5, 4), (8, 3.6), (11, 3.2), (16, 4.8), (21, 5.4), (25, 4.6), (28, 3.2), (30, 1.2)]
PULLEY = [(0, 8), (1.4, 8), (3.6, 5.8), (4.4, 5.8), (6.6, 8), (8, 8)]


def curve(pts, n=10):
    P = np.array([2*np.array(pts[0]) - np.array(pts[1])] + list(pts) + [2*np.array(pts[-1]) - np.array(pts[-2])], float); out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i-1:i+3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5*(2*b + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3))
    return np.array(out + [P[-2]])


def dia(cx, cy, w, h): return Polygon([(cx-w/2, cy), (cx, cy-h/2), (cx+w/2, cy), (cx, cy+h/2)])


def square(s, cut=0.0):
    h = s/2
    return Polygon([(-h+cut, -h), (h-cut, -h), (h, -h+cut), (h, h-cut), (h-cut, h), (-h+cut, h), (-h, h-cut), (-h, -h+cut)]) if cut else box(-h, -h, h, h)


def wheel():
    """One wheel half: scalloped rim, eight petal spokes, stitches cut through the rim."""
    rim = Point(0, 0).buffer(54, 90).difference(Point(0, 0).buffer(45.5, 90))
    beads = [Point(53*np.cos(a), 53*np.sin(a)).buffer(2.6, 12) for a in np.linspace(0, 2*np.pi, 32, endpoint=False)]
    spokes, cuts = [], []
    for k in range(8):
        petal = Polygon([(9, -2.2), (28, -7.2), (47.5, -2.4), (47.5, 2.4), (28, 7.2), (9, 2.2)])
        spokes.append(affinity.rotate(petal, k*45, origin=(0, 0)))
        cuts.append(affinity.rotate(Polygon([(17.5, 0), (28, -4.0), (41, 0), (28, 4.0)]), k*45, origin=(0, 0)))
        spokes.append(affinity.rotate(Point(33, 0).buffer(3.6, 24).union(box(33, -1.5, 47, 1.5)), k*45 + 22.5, origin=(0, 0)))
    ring = Point(0, 0).buffer(34.2, 60).difference(Point(0, 0).buffer(31.6, 60))
    hub = Point(0, 0).buffer(12.5, 48)
    cuts += [affinity.rotate(dia(49.6, 0, 5.2, 3.2), a, origin=(0, 0)) for a in np.arange(0, 360, 360/32) + 360/64]
    return unary_union([rim, ring, hub] + beads + spokes).difference(unary_union(cuts))


def build():
    with sc.session(report=False) as d:
        c = d.cmd
        XY = lambda z=0: {"origin": [0, 0, float(z)], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}

        def ext(name, shape, z, height, taper=None, cut=None):
            c.sketch.create(plane=XY(z))
            for g in (shape.geoms if hasattr(shape, "geoms") else [shape]):
                for r in [g.exterior] + list(g.interiors): c.sketch.line(points=[[round(float(a), 4), round(float(b), 4)] for a, b in r.coords])
            c.sketch.finish(); k = {"distance": float(height), "operation": "cut" if cut else "new"}
            if taper: k["taper"] = taper
            k.update({"targets": cut} if cut else {"body_name": name}); c.solid.extrude(**k)

        def spin(name, prof, x=0.0, y=0.0, smooth=True):
            pts = curve(prof) if smooth else np.array(prof, float); z0, z1 = float(pts[0][0]), float(pts[-1][0])
            c.sketch.create(plane={"origin": [x, y, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]})
            c.sketch.line(points=[[float(pts[-1][1]), z1], [0, z1], [0, z0], [float(pts[0][1]), z0]])
            if smooth: c.sketch.spline.fit_tolerance(points=[[float(r), float(z)] for z, r in pts], tolerance=0.03)
            else: c.sketch.line(points=[[float(r), float(z)] for z, r in pts])
            c.sketch.finish(); c.solid.revolve(axis={"origin": [x, y, 0], "dir": [0, 0, 1]}, body_name=name, operation="new")

        def save(name):
            c.file.export(path=os.path.join(OUT, f"_ch_{name}.3mf")); c.file.save(path=os.path.join(OUT, f"charkha_{name}.sc"), overwrite=True)
            say(name, "built"); c.file.new()

        # frame: boards with a bevelled edge, carved stitches, four turned posts
        plan = unary_union([box(-14, -50, 14, 50), box(FRONT_X-11, -36, FRONT_X+11, 36), box(-14, -12, FRONT_X+11, 12)]).buffer(-3).buffer(3, 16)
        plan = plan.buffer(3, 16).buffer(-3, 16).simplify(0.02)
        ext("Boards", plan, 0, 6.5); ext("Bevel", plan, 6.49, 1.51, taper="-45 deg")
        st = [dia(x, 0, 6.4, 4.4) for x in np.arange(24, 104, 9)] + [dia(0, s*y, 4.4, 6.0) for y in (42.5,) for s in (-1, 1)] + [dia(FRONT_X, s*29, 4.0, 5.4) for s in (-1, 1)] + [dia(0, y, 4.4, 6.4) for y in (-13, 0, 13)]
        ext("", unary_union(st), 7.0, 5, cut=["Boards", "Bevel"])
        for i, s in enumerate((-1, 1)):
            spin(f"Post {i}", POST, 0, s*POST_Y); spin(f"Small post {i}", FRONT, FRONT_X, s*SPIN_Y)
            c.solid.cylinder(base=[0, float(s*POST_Y - 15), AXLE_Z], axis=[0, 1, 0], radius=5.1, height=30, operation="cut", targets=[f"Post {i}"])
            c.solid.cylinder(base=[FRONT_X, float(s*SPIN_Y - 10), SPIN_Z], axis=[0, 1, 0], radius=3.05, height=20, operation="cut", targets=[f"Small post {i}"])
        save("frame")
        # wheel half: face down, hub up
        ext("Disc", wheel(), 0, 5); ext("Hub", Point(0, 0).buffer(11, 48), 4.5, 12.5)
        ext("", square(AX + 0.35), -1, 30, cut=["Disc", "Hub"]); save("wheel_half")
        # crank with a turned handle, end cap, pulley
        arm = unary_union([Point(0, 0).buffer(9, 32), Point(36, 0).buffer(6.5, 32), Polygon([(0, -6.5), (36, -4.6), (36, 4.6), (0, 6.5)])])
        ext("Arm", arm, 0, 6); spin("Handle", HANDLE, 36.0, 0); ext("", square(AX + 0.2), -1, 8, cut=["Arm"]); save("crank")
        ext("Cap", unary_union([Point(0, 0).buffer(7, 32)] + [Point(6.6*np.cos(a), 6.6*np.sin(a)).buffer(2.2, 12) for a in np.arange(8)*np.pi/4]), 0, 6)
        ext("", square(AX + 0.2), -1, 8, cut=["Cap"]); save("cap")
        spin("Pulley", PULLEY, smooth=False); ext("", square(SP + 0.2), -1, 12, cut=["Pulley"]); save("pulley")
        # rods, modelled upright and laid flat for printing
        ext("Axle", square(AX, 0.9), 0, 90); save("axle")
        # spindle: drawn flat, so its point and stop lie fully on the bed
        ext("Spindle", Polygon([(-4.5, 0), (4.5, 0), (4.5, 4), (SP/2, 4), (SP/2, 60), (0.5, 72), (-0.5, 72), (-SP/2, 60), (-SP/2, 4), (-4.5, 4)]), 0, SP); save("spindle")


def finish():
    import trimesh
    from trimesh.transformations import rotation_matrix as rot, translation_matrix as mov
    names = ["frame", "wheel_half", "crank", "cap", "pulley", "axle", "spindle"]; P = {}
    for n in names:
        f = os.path.join(OUT, f"_ch_{n}.3mf"); g = trimesh.load(f).geometry
        for m in g.values(): m.merge_vertices(); assert m.is_watertight, n
        P[n] = trimesh.boolean.union(list(g.values()), engine="manifold"); os.remove(f)
        assert P[n].is_watertight and len(P[n].split(only_watertight=False)) == 1, n
    X = lambda a: rot(np.radians(a), [1, 0, 0]); at = lambda n, *M: P[n].copy().apply_transform(np.linalg.multi_dot([*M, np.eye(4)]))
    A = {"frame": P["frame"], "wheel A": at("wheel_half", mov([0, -17, AXLE_Z]), X(-90)), "wheel B": at("wheel_half", mov([0, 17, AXLE_Z]), X(90)),
         "axle": at("axle", mov([0, -44.6, AXLE_Z]), X(-90)), "crank": at("crank", mov([0, 38.6, AXLE_Z]), X(-90)), "cap": at("cap", mov([0, -38.6, AXLE_Z]), X(90)),
         "spindle": at("spindle", mov([FRONT_X, -28.5, SPIN_Z - SP/2])), "pulley": at("pulley", mov([FRONT_X, -4, SPIN_Z]), X(-90))}
    k = list(A); worst = []
    for i, a in enumerate(k):
        for b in k[i+1:]:
            h = trimesh.boolean.intersection([A[a], A[b]], engine="manifold")
            if not h.is_empty and h.volume > 0.01: worst.append((a, b, round(h.volume, 2)))
    say("parts that collide when assembled:", worst or "none")
    whole = trimesh.util.concatenate(list(A.values())); whole.export(os.path.join(OUT, "_ch_assembled.stl")); say("assembled size", whole.extents.round(0))
    # lay everything out on one plate
    lay = lambda n: at(n, X(-90))
    plate = [("Frame", P["frame"], -72, 0), ("Wheel half 1", P["wheel_half"], -60, 112), ("Wheel half 2", P["wheel_half"], 60, 112), ("Axle", lay("axle"), 88, -45),
             ("Spindle", P["spindle"], 104, -45), ("Crank", P["crank"], 122, -30), ("Cap", P["cap"], 124, 0), ("Pulley", P["pulley"], 124, 24)]
    from make_snow_letters import write_3mf
    import re, zipfile
    items = []
    for n, m, x, y in plate:
        m = m.copy(); m.apply_translation([x, y, -m.bounds[0][2]]); items.append((n, m, "#8a5a2b"))
    f = os.path.join(OUT, "charkha.3mf"); write_3mf(f, items)
    z = zipfile.ZipFile(f); files = {q: z.read(q) for q in z.namelist()}; z.close(); t = files["3D/3dmodel.model"].decode()
    t = t[:t.index(f'<object id="{len(items)+2}"')] + "</resources><build>" + "".join(f'<item objectid="{i+2}"/>' for i in range(len(items))) + "</build></model>"
    files["3D/3dmodel.model"] = t.encode()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        for q, b in files.items(): z.writestr(q, b)
    allp = trimesh.util.concatenate([m for _, m, _ in items]); allp.export(os.path.join(OUT, "_ch_plate.stl"))
    N, cz, a = allp.face_normals, allp.triangles_center[:, 2], allp.area_faces
    say("plate size", allp.extents.round(0), "| flat ceilings %.0f mm2, shallower than 30deg %.0f mm2" % (a[(N[:, 2] < -.98) & (cz > .05)].sum(), a[(N[:, 2] < -.866) & (cz > .05)].sum()))


if __name__ == "__main__":
    build(); finish()
