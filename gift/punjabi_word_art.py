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


def outline(word):
    f = TTFont(FONT); gs, order = f.getGlyphSet(), f.getGlyphOrder()
    b = hb.Buffer(); b.add_str(word); b.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(hb.Blob.from_file_path(FONT))), b)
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
        out = shape if out is None else out.union(shape); x += pos.x_advance
    k = WIDTH / (out.bounds[2] - out.bounds[0])
    out = affinity.scale(out, k, k, origin=(0, 0))
    out = affinity.translate(out, -out.bounds[0], -out.bounds[1] - FLAT)
    return smooth(out, 0.7)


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


if __name__ == "__main__":
    import sys
    from PIL import Image, ImageDraw
    k = 4; im = Image.new("RGB", (int(WIDTH*k)*2 + 120, 440), (30, 24, 34)); d = ImageDraw.Draw(im)
    for n, w in enumerate(("ਨਾਨੀ", "ਦਾਦੀ")):
        o = outline(w); st = stitches(o); feet = o.intersection(box(0, 0, 400, 0.6))
        print(w, o.geom_type, "size", np.round(o.bounds, 1), "top line", np.round(top_line(o), 1), "stitches", len(st), "feet from x=%.0f to %.0f" % (feet.bounds[0], feet.bounds[2]))
        t = lambda p: (40 + p[0]*k + n*(WIDTH*k + 40), 420 - p[1]*k)
        d.polygon([t(p) for p in o.exterior.coords], fill=(226, 84, 146))
        for r in o.interiors: d.polygon([t(p) for p in r.coords], fill=(30, 24, 34))
        for s in st: d.polygon([t(p) for p in s.exterior.coords], fill=(255, 226, 150))
    im.save(sys.argv[1])
