# SSAT second-camera tablet stand

> **Superseded** by the clamp-on arm in [`../tablet-arm`](../tablet-arm). Kept for reference.

Parametric stand for a Galaxy Tab S9 FE / S10 FE in a UAG Metropolis SE case
(266 x 185 x 18 mm with the case, from the retail listing). Holds the tablet in
landscape or portrait, tilted back 15°, and leaves the USB-C port, both cameras
and the screen clear. It prints with no supports.

**Status:** test piece ready to print. The full stand is a draft until the test
piece confirms the fit.

| File | What it is |
|---|---|
| `tablet_stand.scad` | Parametric OpenSCAD source (stand, test piece and preview views) |
| `test_slot.stl` | 40 mm wide slot test piece. **Print this first.** |
| `preview.png` | Draft preview of the full stand with the tablet in both orientations |
| `test_slot_preview.png` | Preview of the test piece |

## How it works

- **Slot:** 22 mm front-to-back opening (18 mm case + 4 mm play). The front hooks
  rise 10 mm; the screen starts about 15 mm in from the case edge.
- **Lift-off:** the tablet just rests in the slot. Lift it 10 mm straight up and it is free.
- **USB-C in portrait:** a 40 mm gap between the two hooks, open to the front and
  the desk, leaves 42 mm of clear room below the port for a straight plug. The
  cable runs back under the backrest through a channel.
- **USB-C in landscape:** the port is on a short side. The stand is 140 mm wide and
  the tablet 266 mm, so the port and cable are in open air.
- **Cameras:** the front camera (middle of a long edge) is never covered. The
  rear-camera corner (a 45 mm square keep-out) stays clear in every orientation,
  including landscape flipped so the camera is at a bottom corner.
- **Stability:** the feet reach 58 mm behind the tablet's centre of mass at any tilt.

## Changing it

Open `tablet_stand.scad` in OpenSCAD. The numbers you are most likely to change
are at the top:

| Parameter | Default | Meaning |
|---|---|---|
| `tilt` | 15 | Lean-back angle from vertical (10–30 checked in the model; max 40 for no supports) |
| `slot_gap` | 22 | Front-to-back slot opening |
| `lip_h` | 10 | Height of the front hooks |
| `usb_gap` | 40 | Width of the centre gap for the plug |
| `plug_room` | 40 | Clear room below the tablet edge, along the plug |
| `case_long` / `case_short` / `case_thick` | 266 / 185 / 18 | Tablet in its case |

Everything else follows: the floor height, foot length and checks all update
with these values. The file stops with a clear message if a change would cover
the screen or camera, or make the stand tip.

To export, set `part` to `"stand"` or `"test"`, press F6 (Render), then
File > Export > Export as STL. From the command line:

```
openscad -D 'part="test"'  -o test_slot.stl    tablet_stand.scad
openscad -D 'part="stand"' -o tablet_stand.stl tablet_stand.scad
```

`part = "view_landscape"`, `"view_portrait"`, `"view_side"` and `"view_test"`
show the stand with a ghost tablet in OpenSCAD's preview (F5).

## Print settings (Bambu Lab H2D, Bambu Studio)

| Setting | Value |
|---|---|
| Printer / nozzle | H2D, 0.4 mm, one nozzle only (no prime tower) |
| Plate | Textured PEI |
| Filament | PLA (Basic or Matte). PETG also works. |
| Process | 0.20 mm Standard |
| Wall loops | 3 for the stand (stiffer); 2 is fine for the test piece |
| Infill | 15 %, gyroid or grid |
| Top / bottom shells | Default |
| Supports | **Off.** Overhangs are 35° or less; the longest bridge is 30 mm. |
| Brim | Off. Add a 5 mm brim only if the corners lift. |
| Orientation | As exported: base flat on the plate. Don't rotate it. |

Estimates (Bambu Studio gives the exact numbers):

- Test piece: about 12–15 g, about 30 min.
- Stand: about 70 g with 2 walls, about 95 g with 3 walls, roughly 2–3 h.
- Stand size: 140 x 122 x 127 mm.

## Fit test checklist

1. If your case has a folio cover, fold it the way it will be during the test.
2. Drop the tablet's bottom edge into the test piece. It should slide in without
   force, sit flat on the floor, rest against the backrest and lift straight out.
3. Check the play. About 4 mm is intended. If it binds, raise `slot_gap` by
   1–2 mm. If it rattles too much, lower it.
4. Check the hooks don't reach the screen.
5. Look at the angle. If 15° is wrong for the camera view, change `tilt`.

The gap and tilt are debossed on the test piece (e.g. `22 / 15°`), so different
versions are easy to tell apart.
