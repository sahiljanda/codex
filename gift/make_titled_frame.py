#!/usr/bin/env python3
"""The slide-on frame with a title set flush into a taller top bar. Prints face down in
two colours; the title is only the first few layers.
Usage: python3 make_titled_frame.py grandma|punjabi"""
import os
import sys

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

import make_frame as F
import punjabi_word_art as art
from make_snow_letters import write_3mf

SCRIPT = os.path.join(F.HERE, "fonts", "Pacifico-Regular.ttf")
RISE = 13.0                     # extra height of the straight top bar
INLAY = 0.6                     # depth of the white title: three 0.2 mm layers


def place(shape, width, height, cx, cy):
    x0, y0, x1, y1 = shape.bounds; k = min(width/(x1 - x0), height/(y1 - y0))
    s = affinity.scale(shape, k, k, origin=(x0, y0)); x0, y0, x1, y1 = s.bounds
    return affinity.translate(s, cx - (x0 + x1)/2, cy - (y0 + y1)/2)


def words(parts, font, gap):
    """Words side by side at one letter size, sitting on the same line."""
    out, x = [], 0
    for p in parts:
        g = art.outline(p, font, rounding=0, scale=0.03); g = affinity.translate(g, x - g.bounds[0], art_base(p, font)); out.append(g); x = g.bounds[2] + gap
    return unary_union(out)


def art_base(p, font):
    """outline() drops each word onto y = 0; this puts back its real height on the line."""
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    from fontTools.pens.boundsPen import BoundsPen
    f = TTFont(font); gs, order = f.getGlyphSet(), f.getGlyphOrder(); b = hb.Buffer(); b.add_str(p); b.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(hb.Blob.from_file_path(font))), b); low = []
    for g, q in zip(b.glyph_infos, b.glyph_positions):
        n = BoundsPen(gs); gs[order[g.codepoint]].draw(n)
        if n.bounds: low.append(n.bounds[1] + q.y_offset)
    return min(low)*0.03 + art.FLAT


def heart(w):
    t = np.linspace(0, 2*np.pi, 120, endpoint=False); x = 16*np.sin(t)**3; y = 13*np.cos(t) - 5*np.cos(2*t) - 2*np.cos(3*t) - np.cos(4*t)
    return Polygon(np.c_[x, y]*w/32).buffer(0)


def title(kind):
    if kind == "grandma": w = words(["Love", "you,", "Grandma"], SCRIPT, 7.5)
    else: w = words(["ਬਹੁਤ", "ਸਾਰਾ", "ਪਿਆਰ"], art.FONT, 8.0)     # "lots of love"
    cy = F.H + (RISE - F.BORDER)/2
    w = place(w, 128, 16.0 if kind == "grandma" else 15.0, 0, cy)
    return unary_union([w] + [affinity.translate(heart(8.5), s*(w.bounds[2] + 12), cy + .4) for s in (-1, 1)])


def build(kind):
    head = box(-F.W/2, F.H - F.WALL, F.W/2, F.H + RISE); word = title(kind)
    room = box(-F.W/2, F.H - F.BORDER, F.W/2, F.H + RISE).buffer(-2.2)
    assert word.within(room), "title does not fit in the top bar"
    parts = [F.slab(box(-F.W/2 + c, F.H - F.WALL, F.W/2 - c, F.H + RISE - c), 0.2*i, 0.21) for i, c in enumerate((.6, .4, .2))]
    # the plain frame's bevelled top edge is filled in, since the bar carries on above it
    parts += [F.frame(), F.slab(head, 0.6, 4.4)]
    body = trimesh.boolean.union(parts, engine="manifold")
    # drawn mirrored, because the frame is printed on its face
    m = affinity.scale(word, -1, 1, origin=(0, 0)).buffer(.02).buffer(-.02).simplify(.01)
    text = trimesh.boolean.union([F.slab(p, 0, INLAY) for p in (m.geoms if hasattr(m, "geoms") else [m]) if p.area > .05], engine="manifold")
    body = trimesh.boolean.difference([body, text], engine="manifold")
    assert body.is_watertight and text.is_watertight and len(body.split(only_watertight=False)) == 1
    return body, text, word


if __name__ == "__main__":
    k = sys.argv[1]; body, text, word = build(k)
    trimesh.boolean.union([body, text], engine="manifold").export(os.path.join(F.OUT, f"_v_{k}_solid.stl"))
    write_3mf(os.path.join(F.OUT, f"frame_{k}.3mf"), [("Frame (black)", body, "#1a1a1a"), ("Title (white)", text, "#fbfbfd")])
    thin = 2*next(r for r in np.arange(2, 0, -.05) if word.buffer(-r).area > word.area*.02)
    print(k, "frame", body.extents.round(1), "| title %.0f x %.0f mm" % (word.bounds[2]-word.bounds[0], word.bounds[3]-word.bounds[1]), "| strokes up to %.1f mm" % thin, "| pieces in title", len(text.split(only_watertight=False)))
    from make_nice_stand import H, L, SLOT_Y, block, stand
    from trimesh.transformations import rotation_matrix as rot
    front = SLOT_Y + 0.4; st = stand(); y0 = None
    for n, q in (("fr", body), ("tx", text)):
        u = q.copy(); u.apply_transform(rot(np.pi/2, [1, 0, 0])); u.apply_transform(rot(np.pi, [0, 0, 1]))
        if y0 is None: y0 = u.bounds[0][1]
        u.apply_translation([L/2, front - F.FACE - .1 - y0, H]); u.export(os.path.join(F.OUT, f"_v_{k}_{n}.stl"))
        if n == "fr":
            p = block(L/2 - F.PANEL_W/2, L/2 + F.PANEL_W/2, front, front + F.PANEL_T, H - F.IN_STAND, H - F.IN_STAND + F.PANEL_H)
            for o, w in ((p, "panel"), (st, "stand")):
                h = trimesh.boolean.intersection([u, o], engine="manifold"); print("  overlap with", w, 0 if h.is_empty else round(h.volume, 2))
    st.export(os.path.join(F.OUT, "_v_st.stl"))
