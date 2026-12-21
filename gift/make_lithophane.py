#!/usr/bin/env python3
"""Turn a photo into printable lithophane panels (3MF), split side by side.

Print each panel FLAT with the smooth face on the bed. View it from the smooth
face with a light behind the textured side. Bright areas are thin, dark thick.

Sharpening is ordinary unsharp masking of the photo's own pixels: nothing is
generated or invented.

Usage:
  python3 make_lithophane.py                       # the merged 4-person photo, one panel
  python3 make_lithophane.py --photo family_photo.jpg --crop-x 367 905 1443 1981 \
      --crop-y 240 1000 --height-mm 300           # the 20-person photo as three panels
"""
import argparse
import io
import os
import zipfile

import numpy as np
from PIL import Image, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--photo", default=os.path.join(HERE, "photos", "merged.jpg"))
ap.add_argument("--out", default=os.path.join(HERE, "out"))
ap.add_argument("--crop-x", type=int, nargs="+", default=[190, 1300],
                help="left edge, any cut lines between panels, right edge (photo pixels)")
ap.add_argument("--crop-y", type=int, nargs=2, default=[800, 1900], help="top, bottom (photo pixels)")
ap.add_argument("--height-mm", type=float, default=200.0, help="picture height on each panel")
ARGS = ap.parse_args()
PHOTO, OUT = ARGS.photo, ARGS.out
CROP_X, CROP_Y, IMG_H_MM = ARGS.crop_x, ARGS.crop_y, ARGS.height_mm
PITCH = 0.2                      # mm per grid point
BORDER_MM = 4.0                  # solid frame around each picture
T_MIN, T_MAX = 0.8, 3.2          # thickness range in mm (bright -> thin, dark -> thick)
MU = 1.0                         # light absorption of white PLA per mm (estimate)
NOZZLE_BLUR_MM = 0.2             # preview only: rough blur from a 0.4 mm nozzle


def tone(img):
    """Grayscale crop -> sharpened, contrast-balanced brightness in 0..1."""
    img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=110, threshold=2))  # crisp edges
    img = img.filter(ImageFilter.UnsharpMask(radius=40, percent=30, threshold=0))    # local contrast
    return ImageOps.autocontrast(img, cutoff=0.5)


def thickness(section, w_mm, h_mm):
    nc_i, nr_i = int(round(w_mm / PITCH)), int(round(h_mm / PITCH))
    g = section.resize((nc_i, nr_i), Image.LANCZOS)
    g = g.filter(ImageFilter.UnsharpMask(radius=2, percent=40, threshold=1))
    b = np.asarray(g, dtype=np.float64) / 255.0
    t_hi, t_lo = np.exp(-MU * T_MIN), np.exp(-MU * T_MAX)
    thick = -np.log(t_lo + b * (t_hi - t_lo)) / MU   # even tones through the plastic
    bp = int(round(BORDER_MM / PITCH))
    t = np.full((nr_i + 2 * bp, nc_i + 2 * bp), T_MAX)
    t[bp:bp + nr_i, bp:bp + nc_i] = thick
    return t


def mesh(t):
    """Watertight heightmap solid. x is mirrored so it reads from the smooth side."""
    nr, nc = t.shape
    rr, cc = np.mgrid[0:nr, 0:nc]
    X, Y = (nc - 1 - cc) * PITCH, (nr - 1 - rr) * PITCH
    idx = np.arange(nr * nc).reshape(nr, nc)
    per = np.zeros((nr, nc), bool)
    per[0, :] = per[-1, :] = per[:, 0] = per[:, -1] = True
    bmap = np.full((nr, nc), -1, np.int64)
    bmap[per] = np.arange(per.sum()) + nr * nc
    verts = np.concatenate([np.stack([X, Y, t], -1).reshape(-1, 3),
                            np.stack([X[per], Y[per], np.zeros(per.sum())], -1)])

    A, B = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel()
    C, D = idx[1:, :-1].ravel(), idx[1:, 1:].ravel()
    top = np.concatenate([np.stack([A, B, D], 1), np.stack([A, D, C], 1)])

    L, R = nr - 1, nc - 1
    bot = []
    for c in range(1, nc - 2):
        bot += [(bmap[0, c], bmap[0, c + 1], bmap[L, c + 1]), (bmap[0, c], bmap[L, c + 1], bmap[L, c])]
    for col, apex_col in ((0, 1), (R, R - 1)):
        apex = bmap[0, apex_col]
        bot += [(apex, bmap[r, col], bmap[r + 1, col]) for r in range(L)]
        bot.append((apex, bmap[L, col], bmap[L, apex_col]))

    def orient(F, want):
        n = np.cross(verts[F[:, 1]] - verts[F[:, 0]], verts[F[:, 2]] - verts[F[:, 0]])
        flip = (n @ np.asarray(want, float)) < 0
        F = F.copy(); F[flip] = F[flip][:, [0, 2, 1]]
        return F

    parts = [top, orient(np.array(bot, np.int64), (0, 0, -1))]
    for sel, out in (((0, slice(None)), (0, 1, 0)), ((L, slice(None)), (0, -1, 0)),
                     ((slice(None), 0), (1, 0, 0)), ((slice(None), R), (-1, 0, 0))):
        ti, bi = idx[sel], bmap[sel]
        for F in (np.stack([ti[:-1], ti[1:], bi[1:]], 1), np.stack([ti[:-1], bi[1:], bi[:-1]], 1)):
            parts.append(orient(F, out))
    F = np.concatenate(parts).astype(np.int64)

    nv = len(verts)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key, rkey = e[:, 0] * nv + e[:, 1], e[:, 1] * nv + e[:, 0]
    assert len(np.unique(key)) == len(key), "duplicate directed edge"
    assert np.isin(rkey, key).all(), "open edge: mesh not watertight"
    assert len(np.unique(F)) == nv, "unused vertices"
    vol = np.einsum("ij,ij->i", verts[F[:, 0]], np.cross(verts[F[:, 1]], verts[F[:, 2]])).sum() / 6
    assert vol > 0, "inverted mesh"
    return verts, F, vol


def write_3mf(path, name, verts, F):
    buf = io.StringIO()
    buf.write('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
              'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
              f'<metadata name="Title">{name}</metadata>\n<resources>\n'
              f'<object id="1" name="{name}" type="model"><mesh><vertices>\n')
    np.savetxt(buf, verts, fmt='<vertex x="%.2f" y="%.2f" z="%.3f"/>')
    buf.write('</vertices><triangles>\n')
    np.savetxt(buf, F, fmt='<triangle v1="%d" v2="%d" v3="%d"/>')
    buf.write('</triangles></mesh></object>\n</resources>\n<build><item objectid="1"/></build>\n</model>\n')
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


def preview(t):
    """Simulated backlit view from the smooth side, with a rough nozzle blur."""
    tr = np.exp(-MU * t)
    tr = (tr - np.exp(-MU * T_MAX)) / (np.exp(-MU * T_MIN) - np.exp(-MU * T_MAX))
    rgb = np.stack([tr ** 0.8 * 255, tr ** 0.95 * 235, tr * 170], -1).clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgb).filter(ImageFilter.GaussianBlur(NOZZLE_BLUR_MM / PITCH))


def main():
    os.makedirs(OUT, exist_ok=True)
    x0, x3 = CROP_X[0], CROP_X[-1]
    whole = ImageOps.exif_transpose(Image.open(PHOTO)).convert("L").crop((x0, CROP_Y[0], x3, CROP_Y[1]))
    whole = tone(whole)                     # one tone pass, so all panels match
    mm_per_px = IMG_H_MM / whole.height
    previews = []
    for i in range(len(CROP_X) - 1):
        a, b = CROP_X[i] - x0, CROP_X[i + 1] - x0
        section = whole.crop((a, 0, b, whole.height))
        t = thickness(section, section.width * mm_per_px, IMG_H_MM)
        verts, F, vol = mesh(t)
        n_p = len(CROP_X) - 1
        name = "grandma_lithophane_panel" + (f"_{i + 1}_of_{n_p}" if n_p > 1 else "")
        path = os.path.join(OUT, name + ".3mf")
        write_3mf(path, name, verts, F)
        h, w = (np.array(t.shape) - 1) * PITCH
        print(f"{name}: {w:.1f} x {h:.1f} mm, {len(F):,} triangles, ~{vol / 1000 * 1.24:.0f} g PLA, "
              f"{os.path.getsize(path) / 1e6:.1f} MB, watertight OK")
        previews.append(preview(t))
    gap = int(round(12 / PITCH))
    W = sum(p.width for p in previews) + gap * (len(previews) - 1)
    sheet = Image.new("RGB", (W, previews[0].height), (20, 16, 12))
    x = 0
    for p in previews:
        sheet.paste(p, (x, 0)); x += p.width + gap
    sheet.save(os.path.join(OUT, "preview_backlit.png"))
    print(f"{mm_per_px:.3f} mm per photo pixel")


if __name__ == "__main__":
    main()
