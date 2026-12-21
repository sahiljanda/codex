#!/usr/bin/env python3
"""Turn a photo into a printable lithophane panel (3MF).

Print it FLAT with the smooth face on the bed. View it from the smooth face
with a light behind the textured side. Bright areas are thin, dark areas thick.

Usage: python3 make_lithophane.py [photo] [outdir]
"""
import io
import os
import sys
import zipfile

import numpy as np
from PIL import Image, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTO = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "family_photo.jpg")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "out")

CROP = (380, 240, 1940, 1125)   # left, top, right, bottom (pixels in the photo)
IMG_W_MM = 300.0                # width of the picture area
PITCH = 0.2                     # mm per pixel; 300 mm / 0.2 = 1500 px, about the photo's own resolution
BORDER_MM = 4.0                 # solid frame around the picture
T_MIN, T_MAX = 0.8, 3.2         # thickness range in mm (bright -> thin, dark -> thick)
MU = 1.0                        # light absorption of white PLA per mm (estimate)
NAME = "grandma_lithophane_panel"

os.makedirs(OUT, exist_ok=True)

# --- image -> brightness map -------------------------------------------------
im = ImageOps.exif_transpose(Image.open(PHOTO)).convert("L").crop(CROP)
iw = int(round(IMG_W_MM / PITCH))
ih = int(round(iw * im.height / im.width))
im = im.resize((iw, ih), Image.LANCZOS)
im = im.filter(ImageFilter.UnsharpMask(radius=60, percent=35, threshold=0))   # local contrast
im = im.filter(ImageFilter.UnsharpMask(radius=1.5, percent=70, threshold=1))  # fine detail
im = ImageOps.autocontrast(im, cutoff=0.5)
b = np.asarray(im, dtype=np.float64) / 255.0

# --- brightness -> thickness, using light absorption so tones stay even -------
t_hi, t_lo = np.exp(-MU * T_MIN), np.exp(-MU * T_MAX)
trans = t_lo + b * (t_hi - t_lo)
thick = -np.log(trans) / MU

bpx = int(round(BORDER_MM / PITCH))
nr, nc = ih + 2 * bpx, iw + 2 * bpx
t = np.full((nr, nc), T_MAX)
t[bpx:bpx + ih, bpx:bpx + iw] = thick

# --- mesh ---------------------------------------------------------------------
# x is mirrored so the picture reads correctly from the smooth (bed) side.
rr, cc = np.mgrid[0:nr, 0:nc]
X = (nc - 1 - cc) * PITCH
Y = (nr - 1 - rr) * PITCH
top = np.stack([X, Y, t], -1).reshape(-1, 3)
idx = np.arange(nr * nc).reshape(nr, nc)

# bottom face only needs the outline vertices
per = np.zeros((nr, nc), bool)
per[0, :] = per[-1, :] = per[:, 0] = per[:, -1] = True
bmap = np.full((nr, nc), -1, np.int64)
bmap[per] = np.arange(per.sum()) + nr * nc
bot = np.stack([X[per], Y[per], np.zeros(per.sum())], -1)
verts = np.concatenate([top, bot])

A, B = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel()
C, D = idx[1:, :-1].ravel(), idx[1:, 1:].ravel()
tris = [np.stack([A, B, D], 1), np.stack([A, D, C], 1)]

# bottom: strips spanning the full height, with fans down the two side edges
L, R = nr - 1, nc - 1
bottom = []
for c in range(1, nc - 2):
    bottom += [(bmap[0, c], bmap[0, c + 1], bmap[L, c + 1]), (bmap[0, c], bmap[L, c + 1], bmap[L, c])]
for col, apex_col, end_col in ((0, 1, 1), (R, R - 1, R - 1)):
    apex = bmap[0, apex_col]
    for r in range(L):
        bottom.append((apex, bmap[r, col], bmap[r + 1, col]))
    bottom.append((apex, bmap[L, col], bmap[L, end_col]))
tris.append(np.array(bottom, np.int64))

def walls(edge_idx, outward):
    top_i = idx[edge_idx]
    bot_i = bmap[edge_idx]
    p, q, r_, s_ = top_i[:-1], top_i[1:], bot_i[:-1], bot_i[1:]
    return [np.stack([p, q, s_], 1), np.stack([p, s_, r_], 1)], outward

wall_sets = [walls((0, slice(None)), (0, 1, 0)), walls((L, slice(None)), (0, -1, 0)),
             walls((slice(None), 0), (1, 0, 0)), walls((slice(None), R), (-1, 0, 0))]
F = np.concatenate(tris).astype(np.int64)

def orient(F, want):
    n = np.cross(verts[F[:, 1]] - verts[F[:, 0]], verts[F[:, 2]] - verts[F[:, 0]])
    flip = (n @ np.asarray(want, float)) < 0
    F = F.copy(); F[flip] = F[flip][:, [0, 2, 1]]
    return F

nb = len(bottom)
F_top, F_bot = F[:-nb], orient(F[-nb:], (0, 0, -1))
F = np.concatenate([F_top, F_bot] + [orient(w, o) for ws, o in wall_sets for w in ws])

# --- checks: watertight, consistent, positive volume ---------------------------
nv = len(verts)
e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
key, rkey = e[:, 0] * nv + e[:, 1], e[:, 1] * nv + e[:, 0]
assert len(np.unique(key)) == len(key), "duplicate directed edge"
assert np.isin(rkey, key).all(), "open edge: mesh not watertight"
assert len(np.unique(F)) == nv, "unused vertices"
v0, v1, v2 = verts[F[:, 0]], verts[F[:, 1]], verts[F[:, 2]]
vol = np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum() / 6.0
assert vol > 0, "inverted mesh"

# --- write 3MF ------------------------------------------------------------------
buf = io.StringIO()
buf.write('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
          'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
          f'<metadata name="Title">{NAME}</metadata>\n<resources>\n'
          f'<object id="1" name="{NAME}" type="model"><mesh><vertices>\n')
np.savetxt(buf, verts, fmt='<vertex x="%.2f" y="%.2f" z="%.3f"/>')
buf.write('</vertices><triangles>\n')
np.savetxt(buf, F, fmt='<triangle v1="%d" v2="%d" v3="%d"/>')
buf.write('</triangles></mesh></object>\n</resources>\n<build><item objectid="1"/></build>\n</model>\n')
path = os.path.join(OUT, NAME + ".3mf")
with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.writestr("[Content_Types].xml",
               '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
               '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr("_rels/.rels",
               '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
               'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr("3D/3dmodel.model", buf.getvalue())

# --- preview: lit from behind, seen from the smooth side (a simulation) ---------
tr = np.exp(-MU * t)
tr = (tr - tr.min()) / (tr.max() - tr.min())
rgb = np.stack([tr ** 0.8 * 255, tr ** 0.95 * 235, tr * 170], -1).astype(np.uint8)
Image.fromarray(rgb).save(os.path.join(OUT, "preview_backlit.png"))

W, H = (nc - 1) * PITCH, (nr - 1) * PITCH
print(f"panel {W:.1f} x {H:.1f} mm, {T_MIN}-{T_MAX} mm thick, {nc}x{nr} points, "
      f"{len(F):,} triangles, {vol / 1000:.0f} cm3 (~{vol / 1000 * 1.24:.0f} g PLA)")
print(f"watertight OK, {os.path.getsize(path) / 1e6:.1f} MB -> {path}")
