#!/usr/bin/env python3
"""Turn a photo into a printable lithophane panel (binary STL).

Print it FLAT with the smooth face on the bed. View it from the smooth face
with a light behind the textured side. Bright areas are thin, dark areas thick.

Usage: python3 make_lithophane.py [photo] [outdir]
"""
import sys, os
import numpy as np
from PIL import Image, ImageOps, ImageFilter

PHOTO = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "family_photo.jpg")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "out")

CROP = (380, 240, 1940, 1125)   # left, top, right, bottom (pixels in the photo)
IMG_W_MM = 272.0                # width of the picture area
PITCH = 0.4                     # mm per pixel (matches a 0.4 mm nozzle)
BORDER_MM = 4.0                 # solid frame around the picture
T_MIN, T_MAX = 0.8, 3.0         # thickness range in mm (bright -> thin, dark -> thick)
GAMMA = 1.0

os.makedirs(OUT, exist_ok=True)
im = Image.open(PHOTO).convert("L").crop(CROP)
iw = int(round(IMG_W_MM / PITCH))
ih = int(round(iw * im.height / im.width))
im = im.resize((iw, ih), Image.LANCZOS)
g = ImageOps.autocontrast(im, cutoff=1)
e = ImageOps.equalize(g)
im = Image.blend(g, e, 0.6).filter(ImageFilter.UnsharpMask(radius=2, percent=90, threshold=2))
v = np.asarray(im, dtype=np.float32) / 255.0

b = int(round(BORDER_MM / PITCH))
nr, nc = ih + 2 * b, iw + 2 * b
t = np.full((nr, nc), T_MAX, dtype=np.float32)
t[b:b + ih, b:b + iw] = T_MIN + (1.0 - v) ** GAMMA * (T_MAX - T_MIN)

# vertices: x mirrored so the picture reads correctly from the smooth (bed) side
rr, cc = np.mgrid[0:nr, 0:nc]
X = ((nc - 1 - cc) * PITCH).astype(np.float32)
Y = ((nr - 1 - rr) * PITCH).astype(np.float32)
top = np.stack([X, Y, t], -1).reshape(-1, 3)
bot = np.stack([X, Y, np.zeros_like(t)], -1).reshape(-1, 3)
verts = np.concatenate([top, bot]).astype(np.float32)
N = nr * nc
idx = np.arange(N).reshape(nr, nc)

A, B = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel()
C, D = idx[1:, :-1].ravel(), idx[1:, 1:].ravel()
tris = [np.stack([A, B, D], 1), np.stack([A, D, C], 1),            # top
        np.stack([A + N, D + N, B + N], 1), np.stack([A + N, C + N, D + N], 1)]  # bottom

def wall(i0, i1, outward):
    p, q = i0[:-1], i0[1:]
    r_, s_ = i1[:-1], i1[1:]
    t1 = np.stack([p, q, s_], 1)   # top p, top q, bottom q
    t2 = np.stack([p, s_, r_], 1)
    out = []
    for tri in (t1, t2):
        v0, v1, v2 = verts[tri[:, 0]], verts[tri[:, 1]], verts[tri[:, 2]]
        n = np.cross(v1 - v0, v2 - v0)
        flip = (n @ np.array(outward, np.float32)) < 0
        tri = tri.copy(); tri[flip] = tri[flip][:, [0, 2, 1]]
        out.append(tri)
    return out

tris += wall(idx[0, :], idx[0, :] + N, (0, 1, 0))
tris += wall(idx[-1, :], idx[-1, :] + N, (0, -1, 0))
tris += wall(idx[:, 0], idx[:, 0] + N, (1, 0, 0))
tris += wall(idx[:, -1], idx[:, -1] + N, (-1, 0, 0))
F = np.concatenate(tris).astype(np.int64)

# checks: watertight (every directed edge has exactly one reverse) and positive volume
e_ = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
key = e_[:, 0] * len(verts) + e_[:, 1]
rkey = e_[:, 1] * len(verts) + e_[:, 0]
ks = np.sort(key)
assert len(np.unique(key)) == len(key), "duplicate directed edge"
assert np.isin(rkey, ks).all(), "open edge: mesh not watertight"
v0, v1, v2 = verts[F[:, 0]].astype(np.float64), verts[F[:, 1]].astype(np.float64), verts[F[:, 2]].astype(np.float64)
vol = np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum() / 6.0
assert vol > 0, "inverted mesh"
W, H = (nc - 1) * PITCH, (nr - 1) * PITCH

stl = np.zeros(len(F), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
stl["v"] = verts[F]
nrm = np.cross(verts[F[:, 1]] - verts[F[:, 0]], verts[F[:, 2]] - verts[F[:, 0]])
ln = np.linalg.norm(nrm, axis=1, keepdims=True); ln[ln == 0] = 1
stl["n"] = nrm / ln
path = os.path.join(OUT, "grandma_lithophane_panel.stl")
with open(path, "wb") as f:
    f.write(b"Grandma lithophane panel".ljust(80, b"\0"))
    f.write(np.uint32(len(F)).tobytes())
    stl.tofile(f)

# preview: how it looks lit from behind, viewed from the smooth side
tr = np.exp(-0.95 * t)
tr = (tr - tr.min()) / (tr.max() - tr.min())
rgb = np.stack([tr ** 0.8 * 255, tr ** 0.95 * 235, tr * 170], -1).astype(np.uint8)
Image.fromarray(rgb).resize((nc * 2 // 2, nr * 2 // 2), Image.LANCZOS).save(os.path.join(OUT, "preview_backlit.png"))
Image.open(PHOTO).crop(CROP).save(os.path.join(OUT, "crop_used.jpg"), quality=90)
print(f"panel {W:.1f} x {H:.1f} mm, thickness {T_MIN}-{T_MAX} mm, {len(F):,} triangles, volume {vol/1000:.1f} cm3")
print(f"watertight OK, file {os.path.getsize(path)/1e6:.1f} MB -> {path}")
