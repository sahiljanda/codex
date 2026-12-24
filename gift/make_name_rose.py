#!/usr/bin/env python3
"""A rose on a small slanted base with a name, all one piece, no supports.
Usage: python3 make_name_rose.py NAME [NAME ...]"""
import os
import sys

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import box
from trimesh.creation import extrude_polygon
from trimesh.transformations import rotation_matrix as rot

import punjabi_word_art as art
from make_snow_letters import write_3mf

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
SCRIPT = os.path.join(HERE, "fonts", "Pacifico-Regular.ttf")
PINK = "#ea5a9c"
Z0 = 40.0                      # where the petals start
STEM_Y = 13.0                  # the rose stands towards the back of the base
UNION = lambda ms: trimesh.boolean.union(ms, engine="manifold")


def shell(P, N, t):
    """Close a grid of points P (nu, nv, 3) into a solid of thickness t along N."""
    nu, nv = P.shape[:2]; A = P + N*t/2; B = P - N*t/2; V = np.vstack([A.reshape(-1, 3), B.reshape(-1, 3)]); n = nu*nv
    g = np.arange(n).reshape(nu, nv); F = []
    a, b, c, d = g[:-1, :-1].ravel(), g[1:, :-1].ravel(), g[1:, 1:].ravel(), g[:-1, 1:].ravel()
    F += [np.c_[a, b, c], np.c_[a, c, d], np.c_[a, c, b] + n, np.c_[a, d, c] + n]
    rim = np.r_[g[:, 0], g[-1, 1:], g[-2::-1, -1], g[0, -2:0:-1]]; r2 = np.roll(rim, -1)
    F += [np.c_[rim, r2 + n, r2], np.c_[rim, rim + n, r2 + n]]
    m = trimesh.Trimesh(V, np.vstack(F), process=True); m.fix_normals()
    if m.volume < 0: m.invert()
    return m


def petal(ang, half, r0, r1, h, z0, curl, twist, t=1.25, wave=0.0, tip=0.10):
    """One petal. r0/r1: radius at the foot and near the rim; curl: extra outward roll at the
    rim; twist: one side tucks in and the other lies over its neighbour, as on a real rose."""
    u = np.linspace(-1, 1, 41); v = np.linspace(0, 1, 26); U, V = np.meshgrid(u, v, indexing="ij")
    edge = (1 - np.abs(U)**2.6)**0.6*0.60 + 0.40 + tip*np.exp(-(U/.22)**2)*.6       # rounded top with a soft point
    f = V*edge; z = z0 + h*f                       # f: height as a fraction of the full petal
    r = r0 + (r1 - r0)*np.sin(np.pi/2*np.clip(f, 0, 1))**1.1 + curl*np.clip((f - .55)/.45, 0, 1.2)**2 + twist*U*(.35 + .65*f) + wave*np.sin(3*U*np.pi/2 + ang)*f**2
    a = ang + half*U
    P = np.stack([r*np.cos(a), r*np.sin(a), z], -1)
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    return shell(P, N, t)


def bloom():
    rad = np.radians; ps = []
    # tight spiral heart
    th = np.linspace(0, 3.6*np.pi, 150); v = np.linspace(0, 1, 16); T, V = np.meshgrid(th, v, indexing="ij")
    R = 1.6 + 5.6*T/th[-1] + .9*V; z = 6 + (27.5 - 3.4*T/th[-1] + .8*np.sin(T*1.5))*V
    P = np.stack([R*np.cos(T), R*np.sin(T), z], -1); N = np.stack([np.cos(T), np.sin(T), np.zeros_like(T)], -1); ps.append(shell(P, N, 1.1))
    rings = [  # count, start angle, half width, foot radius, rim radius, height, start z, curl, twist
        (3, 20, 78, 5.5, 10.8, 31.5, 3, 0.6, .9), (4, 65, 66, 7, 15.6, 32.5, 1, 1.6, 1.1),
        (5, 10, 60, 8, 20.5, 32.0, 0, 3.6, 1.2), (5, 46, 60, 8.5, 25.0, 28.5, -1, 6.0, 1.4)]
    for n, a0, hw, r0, r1, h, z0, c, tw in rings:
        for i in range(n):
            j = np.sin(i*2.4 + n)                     # small natural differences
            ps.append(petal(rad(a0 + 360*i/n + 4*j), rad(hw), r0, r1 + .5*j, h + 1.1*j, z0, c + .5*j, tw, wave=.35 if n > 4 else 0))
    prof = np.array([[0, -11], [4.2, -11], [5.2, -8], [7.6, -4.6], [10.6, -1], [13.4, 3], [14.2, 6.5], [11, 9.5], [0, 11]])   # solid heart that everything grows from
    ps.append(trimesh.creation.revolve(prof, sections=96))
    m = UNION(ps); m.apply_translation([0, 0, Z0]); return m


def leaf(ang, z0, L=25.0, rise=46.0):
    """Curved leaf growing up and out from the stem, steep enough to print without support."""
    s = np.linspace(0, 1, 30); w = np.linspace(-1, 1, 15); W, Sg = np.meshgrid(w, s, indexing="ij")
    half = 9.2*np.sin(np.pi*Sg**.8)**.85 + 1.3*(1 - Sg) + .25; a = np.radians(rise + 12*Sg)
    x = 2.0 + L*Sg*np.cos(a); z = z0 + L*Sg*np.sin(a) + .30*np.abs(W)*half; y = W*half
    P = np.stack([x*np.cos(ang) - y*np.sin(ang), x*np.sin(ang) + y*np.cos(ang), z], -1)
    N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    return shell(P, N, 1.5)


def base(name):
    """Soft-cornered block with a slanted front for the name."""
    word = art.outline(name, SCRIPT, 50.0, 0); x0, y0, x1, y1 = word.bounds; k = min(14.0/(y1 - y0), 62/(x1 - x0))
    word = affinity.scale(word, k, k, origin=(x0, y0)); x0, y0, x1, y1 = word.bounds; word = affinity.translate(word, -(x0 + x1)/2, -(y0 + y1)/2)
    w = max(x1 - x0 + 14, 58)/2; tilt = np.radians(30); y_f, y_b, low, TOP = -26.0, 23.0, 3.4, 13.0
    plan = lambda c: box(-w + 9, y_f + 9, w - 9, y_b - 9).buffer(9 - c, 24)
    slabs = [extrude_polygon(plan(.6 - .2*i), .21) for i in range(3)]
    for i, s in enumerate(slabs): s.apply_translation([0, 0, .2*i])
    b = extrude_polygon(plan(0), TOP - 1.4); b.apply_translation([0, 0, .6]); crown = [extrude_polygon(plan(c), .21) for c in (.25, .55, .95, 1.5)]
    for i, q in enumerate(crown): q.apply_translation([0, 0, TOP - .81 + .2*i])
    b = UNION(slabs + [b] + crown)
    cut = trimesh.creation.box(extents=(200, 100, 60)); cut.apply_translation([0, 50, 30]); cut.apply_transform(rot(tilt, [1, 0, 0])); cut.apply_translation([0, y_f, low])
    b = trimesh.boolean.difference([b, cut], engine="manifold")
    L = (TOP - low)/np.sin(tilt)                            # length of the slope
    txt = UNION([extrude_polygon(p, 2.3) for p in (word.geoms if hasattr(word, "geoms") else [word]) if p.area > .2])
    txt.apply_translation([0, L/2 + .2, -.8]); txt.apply_transform(rot(tilt, [1, 0, 0])); txt.apply_translation([0, y_f, low])
    return b, txt


def rose(name):
    b, txt = base(name)
    stem = trimesh.creation.revolve(np.array([[0, 9], [8.5, 9], [8.5, 12.6], [6.4, 14.4], [5.2, 17], [4.6, 21], [4.6, Z0 - 6], [0, Z0 - 6]]), sections=72)
    top = [bloom(), stem, leaf(np.radians(-14), 15), leaf(np.radians(194), 17)]
    for m in top: m.apply_translation([0, STEM_Y - 6, 0])
    return UNION(top + [b, txt])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:]:
        m = rose(n); p = m.split(only_watertight=False)
        if len(p) > 1: m = max(p, key=lambda q: abs(q.volume))
        N, c, a = m.face_normals, m.triangles_center[:, 2], m.area_faces
        print(n, "size", m.extents.round(0), "watertight", m.is_watertight, "pieces", len(p), "%.0f g solid" % (m.volume/1000*1.24),
              "| flat ceilings %.0f mm2, steeper than 60deg overhang %.0f mm2" % (a[(N[:, 2] < -.98) & (c > .05)].sum(), a[(N[:, 2] < -.866) & (c > .05)].sum()))
        write_3mf(os.path.join(OUT, f"rose_{n}.3mf"), [(f"{n} rose", m, PINK)]); m.export(os.path.join(OUT, "_v_rose.stl"))
