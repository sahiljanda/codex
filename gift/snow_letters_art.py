"""2D artwork for the snowy "Grandma" letters: letters, snow caps, Santa hat, heart.
All in mm, y = 0 is the shelf the letters stand on."""
import os
import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Fredoka-Bold.ttf")
WORD = "Grandma"
CAP = 40.0          # height of the capital G
GAP = 2.6           # clear gap between letters, so the word reads easily
FLAT = 0.9          # round bottoms are cut here so everything stands flat
_f = TTFont(FONT)
_gs, _cmap = _f.getGlyphSet(), _f.getBestCmap()
SCALE = CAP / _f["OS/2"].sCapHeight


def glyph(ch, n=24):
    pen = DecomposingRecordingPen(_gs); _gs[_cmap[ord(ch)]].draw(pen)
    rings, cur = [], []
    for op, a in pen.value:
        if op == "moveTo": cur = [a[0]]
        elif op == "lineTo": cur.append(a[0])
        elif op == "curveTo":
            p0 = np.array(cur[-1]); p = [np.array(q) for q in a]
            for t in np.linspace(0, 1, n + 1)[1:]:
                cur.append(tuple((1-t)**3*p0 + 3*(1-t)**2*t*p[0] + 3*(1-t)*t*t*p[1] + t**3*p[2]))
        elif op == "qCurveTo":
            pts = [np.array(q) for q in a]; p0 = np.array(cur[-1])
            for i in range(len(pts) - 1):
                c = pts[i]; e = pts[i+1] if i == len(pts) - 2 else (pts[i] + pts[i+1]) / 2
                for t in np.linspace(0, 1, n + 1)[1:]:
                    cur.append(tuple((1-t)**2*p0 + 2*(1-t)*t*c + t*t*e))
                p0 = e
        elif op in ("closePath", "endPath"): rings.append(cur); cur = []
    polys = sorted((Polygon(r).buffer(0) for r in rings if len(r) > 2), key=lambda p: -p.area)
    out = polys[0]
    for p in polys[1:]:
        out = out.difference(p) if out.contains(p.representative_point()) else out.union(p)
    return affinity.scale(out, SCALE, SCALE, origin=(0, 0))


def smooth(g, r):
    """Round every corner, inside and out."""
    return g.buffer(r, 32).buffer(-2 * r, 32).buffer(r, 32)


def biggest(g):
    return max(g.geoms, key=lambda p: p.area) if hasattr(g, "geoms") else g


def top_of(shape, x):
    hit = shape.intersection(LineString([(x, -50), (x, 200)]))
    return hit.bounds[3] if not hit.is_empty else None


def loop(points, n=16):
    """Smooth closed curve through the points (Catmull-Rom)."""
    P = np.array(points, float); m = len(P); out = []
    for i in range(m):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % m], P[(i + 2) % m]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * (2*p1 + (p2-p0)*t + (2*p0-5*p1+4*p2-p3)*t*t + (3*p1-p0-3*p2+p3)*t**3))
    return Polygon(out).buffer(0)


def snow_cap(shape, drips, up=2.0, side=0.8, base=2.6, reach=3.6):
    """Snow lying on top of a shape. drips = [(position 0..1, length, half-width)]"""
    x0, _, x1, ytop = shape.bounds
    xs = np.linspace(x0 + 0.05, x1 - 0.05, 300)
    tops = np.array([top_of(shape, x) for x in xs])
    keep = tops > ytop - reach
    xs, tops = xs[keep], tops[keep]
    run = xs[-1] - xs[0]; u = (xs - xs[0]) / run
    depth = np.full_like(xs, base)
    for c, length, w in drips:
        depth = np.maximum(depth, base + length * np.exp(-(((u - c) * run) / w) ** 4))
    band = Polygon(np.r_[np.c_[xs, tops], np.c_[xs, tops - depth][::-1]]).buffer(0)
    pile = unary_union([affinity.translate(band, 0, d) for d in np.linspace(0, up, 8)]).buffer(side, 32)
    return biggest(smooth(pile, 1.15))


def side_by_side(prev, g, gap):
    g = affinity.translate(g, prev.bounds[2] + gap + 5 - g.bounds[0], 0)
    while prev.distance(g) > gap + 0.01:
        g = affinity.translate(g, -(prev.distance(g) - gap), 0)
    return g


def art():
    letters = []
    for ch in WORD:
        g = glyph(ch)
        letters.append(side_by_side(letters[-1], g, GAP) if letters else affinity.translate(g, -g.bounds[0], 0))
    # heart at the end
    t = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    hx, hy = 16*np.sin(t)**3, 13*np.cos(t) - 5*np.cos(2*t) - 2*np.cos(3*t) - np.cos(4*t)
    s = 36.0 / 32
    heart = smooth(Polygon(np.c_[hx*s, hy*s]).buffer(0), 1.6)
    heart = side_by_side(letters[-1], affinity.translate(heart, 0, -heart.bounds[1] + 0.6), GAP + 0.4)

    raw = [affinity.translate(smooth(l, 0.9), 0, -FLAT) for l in letters] + [affinity.translate(heart, 0, -FLAT)]
    floor = box(-100, FLAT, 600, 300)
    letters = [affinity.translate(l.intersection(floor), 0, -FLAT) for l in letters]
    heart = affinity.translate(heart.intersection(floor), 0, -FLAT)

    # snow on r a n d m a and the heart (the G wears the hat)
    D = {1: [(.22, 3.6, 1.9)], 2: [(.70, 3.4, 1.9), (.20, 1.4, 1.8)], 3: [(.16, 3.8, 1.9), (.66, 1.9, 1.9)],
         4: [(.62, 3.6, 1.8)], 5: [(.09, 2.4, 1.8), (.45, 1.6, 1.9), (.86, 3.8, 1.9)], 6: [(.25, 1.7, 1.9), (.74, 3.6, 1.9)]}
    snow = [snow_cap(letters[i], D[i]) for i in D]
    snow.append(snow_cap(heart, [(.12, 2.0, 2.1), (.30, 4.4, 2.0), (.66, 2.2, 2.1), (.86, 4.2, 2.0)], reach=5.5))

    # low snowdrift the letters stand in: it joins them into one piece
    x0, x1 = letters[0].bounds[0] + 1.5, heart.bounds[2] - 5
    xs = np.linspace(x0, x1, 500); q = (xs - x0)
    h = 5.5 + 0.9*np.sin(q/7.3) + 0.7*np.sin(q/3.9 + 1) + 0.5*np.sin(q/12.7 + 2)
    ends = np.clip(np.minimum(q, x1 - xs) / 9, 0, 1); h = 1.2 + (h - 1.2) * np.sin(ends*np.pi/2)
    drift = Polygon(np.r_[[(x0, 0)], np.c_[xs, h], [(x1, 0)]]).buffer(0)

    # Santa hat, tipped to the left on the G
    G = letters[0]; gx = (G.bounds[0] + G.bounds[2]) / 2; gt = G.bounds[3]
    bx = np.linspace(-14, 13, 60)
    band = LineString(np.c_[bx, 1.7 - 2.0*(bx/14)**2]).buffer(4.0, 32)
    band = smooth(band.union(unary_union([Point(x, 1.7 - 2.0*(x/14)**2 + .5).buffer(4.25, 32) for x in np.linspace(-13.4, 12.4, 6)])), 0.7)
    hat = loop([(-13.5, 0), (-13, 8), (-13.6, 14), (-17, 17.6), (-21, 16), (-23.6, 11), (-25.6, 6.5), (-29, 7.5),
                (-29, 13), (-26.5, 20), (-21, 26), (-13, 28.6), (-4, 26.6), (3.5, 20.5), (8.5, 11.5), (11.5, 0)])
    hat = smooth(hat, 1.0)
    c = np.linspace(0, 2*np.pi, 9, endpoint=False)
    pom = smooth(unary_union([Point(-27.6, 4.2).buffer(4.6, 48)] + [Point(-27.6 + 3.5*np.cos(a), 4.2 + 3.5*np.sin(a)).buffer(1.95, 32) for a in c]), 0.5)
    put = lambda p: affinity.translate(affinity.rotate(p, 8, origin=(0, 0)), gx - 0.3, gt - 1.6)
    return letters, heart, snow, drift, put(hat), put(band), put(pom), raw


if __name__ == "__main__":
    import sys
    from PIL import Image, ImageDraw
    L, heart, snow, drift, hat, band, pom, _ = art()
    allg = unary_union(L + [heart, hat, band, pom, drift] + snow); x0, y0, x1, y1 = allg.bounds
    k, p = 6, 20
    im = Image.new("RGB", (int((x1-x0)*k)+2*p, int((y1-y0)*k)+2*p), (40, 52, 72)); d = ImageDraw.Draw(im)
    def fill(g, c):
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            d.polygon([(p+(x-x0)*k, im.height-p-(y-y0)*k) for x, y in q.exterior.coords], fill=c)
            for r in q.interiors: d.polygon([(p+(x-x0)*k, im.height-p-(y-y0)*k) for x, y in r.coords], fill=(40, 52, 72))
    for g in L: fill(g, (240, 120, 175))
    fill(heart, (240, 120, 175)); fill(hat, (240, 120, 175))
    for g in snow + [band, pom, drift]: fill(g, (250, 250, 252))
    im.save(sys.argv[1]); print("size mm", round(x1-x0, 1), round(y1-y0, 1), "| all one piece:", allg.geom_type)
    print("smallest gap between snow caps", round(min(a.distance(b) for i, a in enumerate(snow) for b in snow[i+1:]), 2))
