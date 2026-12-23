#!/usr/bin/env python3
"""Build the snowy "Grandma" letters in SolidCraft (pip install solidcraft).

No backplate: thick letters stand in a low snowdrift, with snow on top, a Santa
hat on the G and a snowy heart. Modelled lying on its back, which is how it
prints. Pink parts and white parts are separate bodies, so they can be printed
in two colours, or all in one."""
import os
import time

import solidcraft as sc

from snow_letters_art import WORD, art

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
T = 16.0            # letter thickness (front to back)
PROUD = 2.0         # snow sticks out this far in front of the letters
DRIFT_OUT = 7.0     # the snowdrift reaches this far in front, as a foot
PINK, WHITE = "#f27ab0", "#fbfbfd"
START = time.time()


def say(*a):
    print(f"[{time.time() - START:5.1f}s]", *a, flush=True)


def contour(ring, step=0.35):
    n = int(ring.length / step)
    return [[round(p.x, 4), round(p.y, 4)] for p in (ring.interpolate(i / n, normalized=True) for i in range(n))]


def main():
    _, _, snow, drift, hat, band, pom, raw = art()
    os.makedirs(OUT, exist_ok=True)
    with sc.session(report=False) as d:
        c = d.cmd

        def part(name, poly, height, color, radii):
            """Smooth outline -> solid with a rounded front edge."""
            rings = [poly.exterior] + list(poly.interiors)
            c.sketch.create(plane="XY")
            for ring in rings:
                c.sketch.spline.fit_tolerance(points=contour(ring), tolerance=0.03, periodic=True)
            c.sketch.finish()
            c.solid.extrude(distance=height, body_name=name, operation="new")
            c.appearance.assign(bodies=[name], color=color)
            got = []
            for ring in rings:
                p = ring.interpolate(0.4, normalized=True)
                for r in radii:
                    try:
                        c.solid.fillet(edges=[[p.x, p.y, height]], radius=r, body=name); got.append(r); break
                    except sc.SolidCraftError:
                        continue
                else:
                    got.append(0)
            say(name, "front edges rounded (mm):", got)

        pink = [f"{i+1} {ch}" for i, ch in enumerate(WORD)] + ["Heart"]
        for name, poly in zip(pink, raw): part(name, poly, T, PINK, (0.8, 0.5))
        part("Hat", hat, T, PINK, (1.0, 0.6)); pink.append("Hat")
        white = []
        for i, s in enumerate(snow):
            white.append(f"Snow {i+1}"); part(white[-1], s, T + PROUD, WHITE, (1.0, 0.8, 0.5))
        part("Hat fur", band, T + PROUD, WHITE, (1.0, 0.6)); part("Pompom", pom, T + PROUD, WHITE, (1.0, 0.6))
        white += ["Hat fur", "Pompom"]

        # snowdrift: a smooth top edge closed by straight sides and a flat bottom
        x0, x1 = drift.bounds[0], drift.bounds[2]
        top = sorted([list(map(float, p)) for p in drift.exterior.coords if p[1] > 0.5], key=lambda p: p[0])
        c.sketch.create(plane="XY")
        c.sketch.spline.fit_tolerance(points=top, tolerance=0.03)
        c.sketch.line(points=[top[-1], [x1, 0], [x0, 0], top[0]])
        c.sketch.finish()
        c.solid.extrude(distance=T + DRIFT_OUT, body_name="Snowdrift", operation="new")
        c.appearance.assign(bodies=["Snowdrift"], color=WHITE)
        mid = min(top, key=lambda p: abs(p[0] - 130))
        for r in (2.5, 1.5, 0.8):
            try:
                c.solid.fillet(edges=[[mid[0], mid[1], T + DRIFT_OUT]], radius=r, body="Snowdrift"); say("Snowdrift rounded", r); break
            except sc.SolidCraftError:
                pass

        c.solid.box(length=400, width=20, height=60, corner=[-60, -20, -10], operation="cut", targets=pink); say("feet cut flat")
        white.append("Snowdrift")
        c.file.save(path=os.path.join(OUT, "grandma_snow_letters.sc"), overwrite=True)
        parts = os.path.join(OUT, "snow_letters_parts.3mf")
        c.file.export(path=parts); say("SolidCraft design saved, parts exported")
        d.screenshot(path=os.path.join(OUT, "snow_letters_solidcraft.png"), source="model", width=1500, height=620, grid=False, axes=False,
                     camera={"eye": [70, 130, 520], "target": [128, 29, 8], "up": [0, 1, 0], "fov": 0.55})
        say("rendered")
    fuse(parts, pink, white)


def fuse(parts, pink, white):
    """Fuse the overlapping parts into clean solids and write the files to print."""
    import trimesh
    g = trimesh.load(parts).geometry
    for m in g.values(): m.merge_vertices()
    bad = [k for k, m in g.items() if not m.is_watertight]
    assert not bad, f"open parts: {bad}"
    join = lambda names: trimesh.boolean.union([g[n] for n in names], engine="manifold")
    P, S = join(pink), join(white)
    one = trimesh.boolean.union([P, S], engine="manifold")
    P = trimesh.boolean.difference([P, S], engine="manifold")
    write_3mf(os.path.join(OUT, "grandma_snow_letters_ONE_COLOR.3mf"), [("Grandma", one, PINK)])
    write_3mf(os.path.join(OUT, "grandma_snow_letters_TWO_COLOR.3mf"), [("Pink letters", P, PINK), ("White snow", S, WHITE)])
    say("fused and written: whole %.0f g solid, pink %.0f g, white %.0f g" % tuple(m.volume / 1000 * 1.24 for m in (one, P, S)))


def write_3mf(path, parts):
    """One object made of one or more coloured parts, so a slicer keeps them together."""
    import zipfile
    x = ['<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources><basematerials id="1">']
    x += [f'<base name="{n}" displaycolor="{c.upper()}FF"/>' for n, _, c in parts] + ["</basematerials>"]
    for i, (n, m, _) in enumerate(parts):
        x.append(f'<object id="{i+2}" name="{n}" type="model" pid="1" pindex="{i}"><mesh><vertices>')
        x += ['<vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(v) for v in m.vertices] + ["</vertices><triangles>"]
        x += ['<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in m.faces] + ["</triangles></mesh></object>"]
    top = 2
    if len(parts) > 1:
        top = len(parts) + 2
        x.append(f'<object id="{top}" name="Grandma" type="model"><components>' + "".join(f'<component objectid="{i+2}"/>' for i in range(len(parts))) + "</components></object>")
    x.append(f'</resources><build><item objectid="{top}"/></build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", "\n".join(x))


if __name__ == "__main__":
    main()
