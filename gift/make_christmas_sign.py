#!/usr/bin/env python3
"""Flat Christmas sign: "Grandma" with a heart beside it, little stars along the
top and a raised rim, on a plaque with a foot so it stands. Print both flat."""
import os

import numpy as np
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from PIL import Image, ImageDraw
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from trimesh.creation import extrude_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"

W, H, R = 130.0, 56.0, 9.0            # plaque size and top-corner radius
BASE_T, RAISE = 3.0, 1.6              # plaque thickness, height of lettering/rim/shapes
RIM = 2.2                             # rim width
CLEAR = 0.3
FOOT_L, FOOT_D, FOOT_H, SLOT_DEPTH = W + 16, 28.0, 12.0, 8.0

def heart(width):
    t = np.linspace(0, 2 * np.pi, 300, endpoint=False)
    x = 16 * np.sin(t) ** 3
    y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    s = width / (x.max() - x.min())
    p = Polygon(np.c_[x * s, y * s]).buffer(0)
    b = p.bounds
    return affinity.translate(p, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)

def star(r_out, r_in=None):
    r_in = r_in or r_out * 0.42
    pts = [((r_out if i % 2 == 0 else r_in) * np.cos(np.pi / 2 + i * np.pi / 5),
            (r_out if i % 2 == 0 else r_in) * np.sin(np.pi / 2 + i * np.pi / 5)) for i in range(10)]
    return Polygon(pts)

# plaque: square bottom corners (so it sits flat in the foot), rounded top corners
from shapely.geometry import Point
plaque = unary_union([box(-W / 2, -H / 2, W / 2, H / 2 - R),
                      box(-W / 2 + R, -H / 2, W / 2 - R, H / 2),
                      Point(-(W / 2 - R), H / 2 - R).buffer(R, 64),
                      Point(W / 2 - R, H / 2 - R).buffer(R, 64)])
rim = plaque.difference(plaque.buffer(-RIM))

# lettering
tp = TextPath((0, 0), "Grandma", size=10, prop=FontProperties(fname=FONT))
text = None
for ring in tp.to_polygons():
    p = Polygon(ring).buffer(0)
    text = p if text is None else text.symmetric_difference(p)
x0, y0, x1, y1 = text.bounds
TEXT_W = 76.0
text = affinity.scale(text, TEXT_W / (x1 - x0), TEXT_W / (x1 - x0), origin=(x0, y0))
x0, y0, x1, y1 = text.bounds
text = affinity.translate(text, -19 - (x0 + x1) / 2, -4 - (y0 + y1) / 2)
tb = text.bounds

h = affinity.translate(heart(30.0), 40, -2)        # heart beside the lettering
stars = [affinity.translate(star(4.6), sx, H / 2 - RIM - 7.5) for sx in (-34, -17, 0, 17, 34)]

inner = plaque.buffer(-RIM - 2.0)
for name, g in (("text", text), ("heart", h), *[(f"star{i}", s) for i, s in enumerate(stars)]):
    assert g.within(inner), f"{name} does not fit inside the rim"
items = [text, h] + stars
for i in range(len(items)):
    for j in range(i + 1, len(items)):
        assert items[i].distance(items[j]) > 1.5, "shapes too close together"

def raised(poly, z0, height):
    parts = list(poly.geoms) if hasattr(poly, "geoms") else [poly]
    out = []
    for g in parts:
        m = extrude_polygon(g, height + 0.4)
        m.apply_translation((0, 0, z0 - 0.4))
        out.append(m)
    return out

mesh = extrude_polygon(plaque, BASE_T)
for part in raised(rim, BASE_T, RAISE) + raised(text, BASE_T, RAISE) + raised(h, BASE_T, RAISE) + \
        sum([raised(s, BASE_T, RAISE) for s in stars], []):
    mesh = mesh.union(part, engine="manifold")

# foot: plaque stands on its flat bottom edge in a straight slot
slot_w = BASE_T + RAISE + 2 * CLEAR + 0.4
foot = trimesh.creation.box(extents=(FOOT_L, FOOT_D, FOOT_H))
foot.apply_translation((0, 0, FOOT_H / 2))
slot = trimesh.creation.box(extents=(W + 2 * CLEAR, slot_w, SLOT_DEPTH + 1))
slot.apply_translation((0, 0, FOOT_H - SLOT_DEPTH / 2 + 0.5))
foot = foot.difference(slot, engine="manifold")

os.makedirs(OUT, exist_ok=True)
for name, m in (("grandma_christmas_sign", mesh), ("grandma_christmas_sign_foot", foot)):
    assert m.is_watertight and m.volume > 0, name
    m.export(os.path.join(OUT, name + ".3mf"))
    print(f"{name}: {m.extents.round(1).tolist()} mm, {m.volume/1000:.1f} cm3 solid (~{m.volume/1000*1.24:.0f} g), watertight OK")

# preview
sc, pad = 6, 20
img = Image.new("RGB", (int(W * sc) + 2 * pad, int(H * sc) + 2 * pad), (22, 18, 20)); d = ImageDraw.Draw(img)
pt = lambda x, y: (pad + (x + W / 2) * sc, pad + (H / 2 - y) * sc)
def fill(g, col):
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        d.polygon([pt(*p) for p in q.exterior.coords], fill=col)
        for r in q.interiors:
            d.polygon([pt(*p) for p in r.coords], fill=(236, 120, 170))
fill(plaque, (236, 120, 170)); fill(rim, (255, 205, 228)); fill(text, (255, 205, 228)); fill(h, (255, 205, 228))
for s in stars: fill(s, (255, 205, 228))
img.save(os.path.join(OUT, "christmas_sign_preview.png"))
