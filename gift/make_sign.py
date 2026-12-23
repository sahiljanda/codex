#!/usr/bin/env python3
"""Standing heart sign that says "Grandma": a heart with raised lettering plus a
foot with a slot. Print both flat (text side up). All sizes are parameters."""
import os

import numpy as np
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from PIL import Image, ImageDraw
from shapely import affinity
from shapely.geometry import Polygon, box
from trimesh.creation import extrude_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"

WORD = "Grandma"
HEART_W = 110.0       # heart width (mm)
THICK = 4.0           # heart plate thickness
TEXT_H = 1.4          # raised lettering height
TEXT_W = 76.0         # lettering width
TIP_CUT_W = 24.0      # heart is cut flat here so it can sit in the foot
INSERT = 12.0         # how far the heart goes into the foot
CLEAR = 0.3           # fit gap on each side
FOOT_L, FOOT_D, FOOT_H = 90.0, 32.0, 16.0

# --- heart outline -----------------------------------------------------------
t = np.linspace(0, 2 * np.pi, 400, endpoint=False)
hx = 16 * np.sin(t) ** 3
hy = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
s = HEART_W / (hx.max() - hx.min())
heart = Polygon(np.c_[hx * s, hy * s]).buffer(0)
# cut the pointed tip flat, TIP_CUT_W wide
ys = np.linspace(heart.bounds[1], heart.bounds[1] + 40, 400)
cut_y = next(y for y in ys if heart.intersection(box(-99, y, 99, y + 0.01)).bounds[2] -
             heart.intersection(box(-99, y, 99, y + 0.01)).bounds[0] >= TIP_CUT_W)
heart = heart.intersection(box(-99, cut_y, 99, 99))
heart = affinity.translate(heart, 0, -cut_y)           # tip sits at y = 0

# --- lettering -----------------------------------------------------------------
tp = TextPath((0, 0), WORD, size=10, prop=FontProperties(fname=FONT))
text = None
for ring in tp.to_polygons():
    p = Polygon(ring).buffer(0)
    text = p if text is None else text.symmetric_difference(p)
minx, miny, maxx, maxy = text.bounds
text = affinity.scale(text, TEXT_W / (maxx - minx), TEXT_W / (maxx - minx), origin=(minx, miny))
minx, miny, maxx, maxy = text.bounds
hb = heart.bounds
cy = hb[1] + (hb[3] - hb[1]) * 0.58                      # a bit above the middle
text = affinity.translate(text, -(minx + maxx) / 2, cy - (miny + maxy) / 2)
assert text.within(heart.buffer(-4)), "lettering does not fit inside the heart"

parts = list(text.geoms) if hasattr(text, "geoms") else [text]
heart_mesh = extrude_polygon(heart, THICK)
for g in parts:
    m = extrude_polygon(g, TEXT_H + 0.4)     # sinks 0.4 mm into the plate so they fuse
    m.apply_translation((0, 0, THICK - 0.4))
    heart_mesh = heart_mesh.union(m, engine="manifold")

# --- foot ------------------------------------------------------------------------
foot = trimesh.creation.box(extents=(FOOT_L, FOOT_D, FOOT_H))
foot.apply_translation((0, 0, FOOT_H / 2))
slot_w = THICK + 2 * CLEAR
# the slot follows the heart's own outline, so the heart seats fully
wedge = heart.intersection(box(-99, 0, 99, INSERT + 1)).buffer(CLEAR, join_style=2)
assert wedge.bounds[2] - wedge.bounds[0] < FOOT_L - 16, "foot too short for the heart's lower part"
slot = extrude_polygon(wedge, slot_w)                       # polygon in x,y; thickness in z
slot.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (1, 0, 0)))  # y->z, z->-y
slot.apply_translation((0, slot_w / 2, FOOT_H - INSERT))   # tip at the slot bottom (1 mm of slot pokes out the top)
foot = foot.difference(slot, engine="manifold")

os.makedirs(OUT, exist_ok=True)
for name, m in (("sign_heart", heart_mesh), ("sign_foot", foot)):
    # heart prints flat (z up); the foot prints with the slot opening up
    assert m.is_watertight and m.volume > 0, name
    m.export(os.path.join(OUT, name + ".3mf"))
    print(f"{name}: {m.extents.round(1).tolist()} mm, {m.volume / 1000:.1f} cm3 (~{m.volume / 1000 * 1.24:.0f} g), watertight OK")

# --- 2D preview ----------------------------------------------------------------------
sc, pad = 6, 20
W = int(heart.bounds[2] * 2 * sc) + 2 * pad
H = int(heart.bounds[3] * sc) + 2 * pad
img = Image.new("RGB", (W, H), (22, 18, 20)); d = ImageDraw.Draw(img)
pt = lambda x, y: (pad + (x + heart.bounds[2]) * sc, H - pad - y * sc)
d.polygon([pt(*p) for p in heart.exterior.coords], fill=(236, 120, 170))
for g in (text.geoms if hasattr(text, "geoms") else [text]):
    d.polygon([pt(*p) for p in g.exterior.coords], fill=(255, 215, 235))
    for r in g.interiors:
        d.polygon([pt(*p) for p in r.coords], fill=(236, 120, 170))
img.save(os.path.join(OUT, "sign_preview.png"))
