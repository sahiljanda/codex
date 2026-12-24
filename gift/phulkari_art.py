"""2D artwork for the phulkari lantern: one wall panel, cut with patterns based on
phulkari, the flower embroidery of Punjab. All in mm."""
import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

SIDES = 6
SIDE = 52.0          # outer width of one wall
WALL = 2.1
H_EDGE = 121.0       # wall height at the corners
H_PEAK = 136.0       # height of the pointed arch in the middle of each wall
RIB = 1.5            # thinnest strip of plastic between two holes


def poly(*pts): return Polygon(pts)


def diamond(cx, cy, w, h): return poly((cx - w/2, cy), (cx, cy - h/2), (cx + w/2, cy), (cx, cy + h/2))


def flower(cx, cy, R):
    """Eight-petalled phulkari flower with a ring of small stitches round it.
    Sideways petals are fuller and the stitches stand upright, so every opening
    closes gradually and prints without supports."""
    holes = []
    for k in range(8):
        a = np.pi/2 + k*np.pi/4
        base = a
        side, up, diag = k in (2, 6), k in (0, 4), k % 2 == 1
        if diag: a = np.arctan2(np.sin(a)*1.32, np.cos(a))   # lean the slanted petals upright
        r = R*(0.92 if side else 0.96 if diag else 1.0)
        half = 0.285 if side else 0.185 if up else 0.130      # petal half-width
        mid = 0.60 if side else 0.56 if up else 0.64         # where it is widest
        ur, ut = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        petal = [ur*r*(0.20 if not diag else 0.30), ur*r*mid + ut*r*half, ur*r, ur*r*mid - ut*r*half]
        holes.append(affinity.translate(Polygon(petal), cx, cy))
        b = base + np.pi/8
        holes.append(diamond(cx + 0.90*R*np.cos(b), cy + 0.90*R*np.sin(b), 2.9, 4.6))
    return holes


def panel(flat=None):
    """One wall. flat=height gives a straight top for the version with a roof."""
    half = SIDE/2; inner = half - 5.2
    # wall outline with a cusped, pointed arch on top (like a palace window)
    xs = np.linspace(-1, 1, 121); u = np.abs(xs)
    rise = (1 - u)**1.0*0.42 + np.where(u < 1, np.sqrt(np.clip(1 - u**1.7, 0, 1)), 0)*0.58
    top = H_EDGE + (H_PEAK - H_EDGE)*rise
    outline = Polygon([(-half, 0), (half, 0)] + [(x*half, y) for x, y in zip(xs[::-1], top[::-1])])
    if flat: outline = box(-half, 0, half, flat)

    holes = []
    R = 20.0; c1, c2 = 34.8, 87.2
    for cy in (c1, c2): holes += flower(0, cy, R)
    # corner fans around each flower
    for cy in (c1, c2):
        for sx in (-1, 1):
            for sy in (-1, 1):
                holes.append(diamond(sx*(inner - 2.4), cy + sy*18.4, 4.6, 6.4))
    # bands of small stitches: bottom, middle, top
    def band(y, n, w, h):
        step = 2*inner/n
        return [diamond(-inner + step*(i + .5), y, w, h) for i in range(n)]
    holes += band(8.2, 7, 4.2, 6.4) + band((c1 + c2)/2, 7, 4.2, 6.4) + band(113.8, 7, 4.2, 6.4)
    # a small bud in the arch
    if not flat: holes += [diamond(0, 125.0, 5.6, 9.6), diamond(-8.4, 122.8, 4.2, 6.4), diamond(8.4, 122.8, 4.2, 6.4)]
    return outline, holes


def box_panel():
    """One wall of the keepsake box: a single flower with a row of stitches above and below."""
    inner = SIDE/2 - 5.2; cy = 34.8; step = 2*inner/7
    holes = flower(0, cy, 20.0)
    holes += [diamond(sx*(inner - 2.4), cy + sy*18.4, 4.6, 6.4) for sx in (-1, 1) for sy in (-1, 1)]
    holes += [diamond(-inner + step*(i + .5), y, 4.2, 6.4) for y in (9.4, 60.2) for i in range(7)]
    return holes


def check(outline, holes):
    gaps = [a.distance(b) for i, a in enumerate(holes) for b in holes[i+1:]]
    edge = min(outline.exterior.distance(h) for h in holes)
    return min(gaps), edge


if __name__ == "__main__":
    import sys
    from PIL import Image, ImageDraw
    o, hs = panel(); g, e = check(o, hs)
    print("holes per wall", len(hs), "| thinnest strip %.2f mm" % g, "| closest to edge %.2f mm" % e, "| open area %.0f%%" % (100*sum(h.area for h in hs)/o.area))
    k = 7; im = Image.new("RGB", (int(SIDE*k)*2 + 60, int(H_PEAK*k) + 40), (30, 24, 34)); d = ImageDraw.Draw(im)
    for n in (0, 1):
        t = lambda p: (20 + (p[0] + SIDE/2 + n*SIDE)*k, im.height - 20 - p[1]*k)
        d.polygon([t(p) for p in o.exterior.coords], fill=(226, 84, 146), outline=(120, 30, 70))
        for h in hs: d.polygon([t(p) for p in h.exterior.coords], fill=(255, 226, 150))
    im.save(sys.argv[1])
