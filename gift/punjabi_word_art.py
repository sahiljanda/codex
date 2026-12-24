"""2D outline of a Punjabi (Gurmukhi) word. The line along the top joins the letters,
so the word is one piece with no backplate. All in mm, y = 0 is the shelf."""
import os
import numpy as np
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from shapely import affinity
from shapely.geometry import LineString, Polygon, box

from snow_letters_art import smooth

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "BalooPaaji2-ExtraBold.ttf")
WIDTH = 150.0
FLAT = 1.0


def outline(word, font=FONT, width=None, rounding=0.7, spacing=0, scale=None):
    f = TTFont(font); gs, order = f.getGlyphSet(), f.getGlyphOrder()
    b = hb.Buffer(); b.add_str(word); b.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(hb.Blob.from_file_path(font))), b)
    out, x = None, 0
    for g, pos in zip(b.glyph_infos, b.glyph_positions):
        pen = DecomposingRecordingPen(gs); gs[order[g.codepoint]].draw(pen)
        rings, cur = [], []
        for op, a in pen.value:
            if op == "moveTo": cur = [a[0]]
            elif op == "lineTo": cur.append(a[0])
            elif op in ("curveTo", "qCurveTo"):
                P = [np.array(cur[-1], float)] + [np.array(q, float) for q in a]
                if op == "curveTo": segs = [P]
                else:
                    segs, s = [], P[0]
                    for i in range(1, len(P) - 1):
                        e = P[i+1] if i == len(P) - 2 else (P[i] + P[i+1]) / 2
                        segs.append([s, P[i], e]); s = e
                for q in segs:
                    for t in np.linspace(0, 1, 21)[1:]:
                        r = q
                        while len(r) > 1: r = [(1-t)*r[i] + t*r[i+1] for i in range(len(r) - 1)]
                        cur.append(tuple(r[0]))
            else: rings.append(cur); cur = []
        shape = None
        for p in sorted((Polygon(r).buffer(0) for r in rings if len(r) > 2), key=lambda p: -p.area):
            shape = p if shape is None else (shape.difference(p) if shape.contains(p.representative_point()) else shape.union(p))
        shape = affinity.translate(shape, x + pos.x_offset, pos.y_offset)
        out = shape if out is None else out.union(shape); x += pos.x_advance + spacing
    k = scale or (width or WIDTH) / (out.bounds[2] - out.bounds[0])
    out = affinity.scale(out, k, k, origin=(0, 0))
    out = affinity.translate(out, -out.bounds[0], -out.bounds[1] - FLAT)
    return smooth(out, rounding) if rounding else out


def top_line(shape):
    """Find the bar along the top: its lower and upper edge, measured near the left end."""
    hit = shape.intersection(LineString([(3.0, 0), (3.0, 300)]))
    hit = max(hit.geoms, key=lambda g: g.bounds[1]) if hasattr(hit, "geoms") else hit
    return hit.bounds[1], hit.bounds[3]


def stitches(shape):
    """A row of phulkari diamonds along the top line."""
    y0, y1 = top_line(shape); cy, h = (y0 + y1) / 2, (y1 - y0) - 3.4
    n = int((WIDTH - 8) // 9.2); step = (WIDTH - 8) / n
    ds = [Polygon([(x-2.6, cy), (x, cy-h/2), (x+2.6, cy), (x, cy+h/2)]) for x in (4 + step*(i+.5) for i in range(n))]
    return [d for d in ds if d.within(shape.buffer(-1.0))]


LATIN = os.path.join(os.path.dirname(FONT), "BalooPaaji2-Latin-ExtraBold.ttf")
BAR = 10.4


def grandma(width=196.0):
    """GRANDMA in English, hung from a top line like Gurmukhi, with a phulkari flower on it.
    Returns the whole outline, the stitches cut into the line, those cut into the flower,
    and the separate overlapping parts (letters, line, flower) to build it from."""
    from shapely.ops import unary_union
    w = outline("GRANDMA", LATIN, width - 10, 0, spacing=26)
    w = affinity.translate(w, 5, 0); top = w.bounds[3]
    y0 = top - 2.6; y1 = y0 + BAR; cx = width / 2
    bar = box(1.5, y0 + 1.5, width - 1.5, y1 - 1.5).buffer(1.5, 32)
    petals, cuts = [], []
    for deg, L, half in ((90, 27, 5.2), (62, 24.5, 4.9), (118, 24.5, 4.9), (34, 21.5, 4.6), (146, 21.5, 4.6)):
        a = np.radians(deg); u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        rim = lambda s, h: Polygon([u*L*.02, u*L*.58 + v*h, u*L*s, u*L*.58 - v*h])
        petals.append(affinity.translate(rim(1.0, half), cx, y1 - 2.0))
        inner = Polygon([u*L*.40, u*L*.60 + v*half*.42, u*L*.82, u*L*.60 - v*half*.42])
        cuts.append(affinity.translate(inner, cx, y1 - 2.0))
    hub = Polygon([(cx + 9.5*np.cos(t), y1 - 2 + 9.5*np.sin(t)) for t in np.linspace(0, np.pi, 40)])
    shape = smooth(unary_union([w, bar, hub] + petals), 0.7)
    n = 21; step = (width - 8) / n
    cy, h = (y0 + y1) / 2 + 0.3, BAR - 3.6
    st = [Polygon([(x-2.6, cy), (x, cy-h/2), (x+2.6, cy), (x, cy+h/2)]) for x in (4 + step*(i+.5) for i in range(n))]
    letters = sorted(w.geoms, key=lambda g: g.bounds[0])
    parts = [smooth(g, 0.7) for g in letters] + [bar, smooth(unary_union([hub] + petals), 0.7)]
    return shape, st, cuts, parts


if __name__ == "__main__":
    import sys
    from PIL import Image, ImageDraw
    k = 7; o, st, cuts, _ = grandma(); x0, y0, x1, y1 = o.bounds
    im = Image.new("RGB", (int(x1*k) + 60, int(y1*k) + 60), (30, 24, 34)); d = ImageDraw.Draw(im)
    t = lambda p: (30 + p[0]*k, im.height - 30 - p[1]*k)
    d.polygon([t(p) for p in o.exterior.coords], fill=(226, 84, 146))
    for r in o.interiors: d.polygon([t(p) for p in r.coords], fill=(30, 24, 34))
    for s in st + cuts: d.polygon([t(p) for p in s.exterior.coords], fill=(255, 226, 150))
    gaps = min(a.distance(b) for i, a in enumerate(st + cuts) for b in (st + cuts)[i+1:])
    print(o.geom_type, "size", np.round(o.bounds, 1), "| cuts inside the shape:", all(c.within(o.buffer(-0.8)) for c in st + cuts), "| closest cuts %.1f mm" % gaps)
    im.save(sys.argv[1])
