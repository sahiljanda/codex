# SSAT tablet arm (PETG, Bambu Lab H2D)

A clamp-on arm for a Galaxy Tab S9 FE / S10 FE in a UAG Metropolis SE case
(about 266 x 185 x 18 mm and 0.9 kg, from retail listings, not measured). It
holds the tablet 40-50 cm above the table as the second camera for the SSAT.
It replaces the desk stand in `../tablet-stand`.

**Status: step 1, the arm-joint test print.** The case frame, quick release,
post and clamp come after you measure the case and table (list at the bottom)
and after both test prints pass.

![Joint test preview](joint_test_preview.png)

## The plan for the full arm

1. **Table clamp**: a PETG C-clamp for tables up to 50 mm, printed lying flat so
   its layers run along the jaw. It has an M8 clamp screw and a wide pad.
2. **Upright post**: printed in sections. A full-length M8 threaded rod squeezes
   the sections together, so the layer lines stay in compression and can't
   crack or bend open.
3. **Toothed joints**, the one you are testing here:
   - pan at the clamp
   - height (shoulder)
   - tilt
   - portrait/landscape
4. **Quick release**: an Arca-style dovetail with a lock knob. The tablet comes
   off in one turn for the 360-degree room scan and goes back at the same angle.
5. **Case frame**: wraps the case edges at 0.3 mm clearance per side, with the
   screen, cameras, buttons and USB-C (plus cable room) left open.

## Joint test files

| File | What it is |
|---|---|
| `joint_test_a.stl` | Stub A, the knob side (labelled KNOB) |
| `joint_test_b.stl` | Stub B, the nut side, with the captive nut pocket (labelled NUT) |
| `joint_knob.stl` | Lobed knob that grips the bolt head |
| `tablet_arm.scad` | Parametric source. Change the numbers at the top. |
| `joint_test_preview.png` | Preview sheet |

To export from the source:

```
openscad -D 'part="joint_a"' -o joint_test_a.stl tablet_arm.scad
openscad -D 'part="joint_b"' -o joint_test_b.stl tablet_arm.scad
openscad -D 'part="knob"'    -o joint_knob.stl   tablet_arm.scad
```

## How the joint stays locked

- The two faces have 36 matching radial teeth (a Hirth coupling). When the
  knob is tight, the teeth wedge together and centre themselves, so there is
  no play in any direction. The angle moves in 10-degree steps.
- The teeth hold the angle, not friction. Friction can slip; teeth can only
  move if they are forced apart, and the bolt holds them together far harder
  than the load can push them apart.
- To adjust, loosen the knob about 2.5 turns (3 mm), turn the joint, and
  tighten it again.

## Print settings (Bambu Studio, H2D, PETG)

| Setting | Value |
|---|---|
| Filament | Bambu PETG HF or Generic PETG. Use one nozzle. |
| Nozzle | 0.4 mm |
| Plate | Textured PEI. On smooth PEI, use glue stick so PETG doesn't tear the surface. |
| Layer height | **0.16 mm**. Finer steps on the 45-degree tooth flanks make the teeth mesh better. |
| Wall loops | **6** |
| Top / bottom shell layers | 6 / 6 |
| Sparse infill | **60 % gyroid**. 100 % is also fine and adds about 30 g. |
| Supports | **Off** |
| Ironing | **Off**. It would flatten the teeth. |
| Brim | Off. Add a 5 mm brim only if corners lift. |
| Orientation | As loaded: flat faces down, teeth up. Don't rotate the parts. |

Use the same settings for all three parts on one plate.

**Filament:** about 135 g of PETG at 60 % infill (about 165 g fully solid).
Bambu Studio gives the exact weight and time after slicing.

## Hardware for the joint test

| Qty | Part | Notes |
|---|---|---|
| 1 | M8 x 35 hex bolt, fully threaded | DIN 933 / ISO 4017, steel, grade 8.8, zinc-plated |
| 1 | M8 hex nut | DIN 934 / ISO 4032 |
| 1 | M8 large washer, 8.4 x 24 x 2 mm | DIN 9021 / ISO 7093 ("penny" or "fender" washer) |
| - | CA glue or 5-minute epoxy | Only if the knob is loose on the bolt head |

For the load test you also need:

- a C-clamp or vise
- about 5 kg of weight that can hang, such as a 5 L water bottle with a cord
- any spare M8 bolt to use as a handle

## Assembly

1. **Nut into B.** Press the M8 nut into the hex pocket in B's flat (bottom)
   face until it bottoms out. If it's tight, tap it in. Or pull it in: put a
   bolt and washer through from the teeth side and tighten.
2. **Bolt into the knob.** Push the bolt head into the knob's hex socket and tap
   it home. If it wobbles, glue it.
3. Slide the 24 mm washer onto the bolt.
4. Push the bolt through A from its flat face. Set B's teeth onto A's teeth,
   then thread the bolt into the nut. Tighten the knob firmly by hand.
5. Check: when it's tight, the bolt tip should sit about 3 mm below B's outer
   face, not sticking out.

## Tests: please tell me how each one goes

1. **Fit.**
   - The nut and the bolt head go in.
   - Mesh the teeth at four or five different angles. They should drop fully
     together at each one, with no tooth riding on another.
2. **Zero play.**
   - Hand-tighten the knob.
   - Hold A and try to twist, rock, push and pull B.
   - You should feel no click and no movement.
3. **Lock under load.**
   - Clamp A to the table with B sticking out.
   - Hang about 5 kg from B's loading hole. That is about half the worst-case
     load on the real shoulder joint.
   - Then press hard on the end of B with your palm. About 10 kg of push equals
     the full worst case.
   - Then try to force B round by hand.
   - It should not move or skip a tooth.
4. **Overnight check.**
   - Leave the weight hanging overnight.
   - The next day, check whether the knob is still tight. PETG under the nut can
     settle slightly.
   - If it took more than about a quarter turn to tighten again, tell me. I'll
     spread the nut load over a bigger area.
5. **Step size.** Is 10 degrees fine enough for the tilt?
   - If not, I can use 48 teeth for 7.5-degree steps (`teeth = 48`).
6. **Knob.** Could you tighten it hard enough without it hurting your hand?

If anything cracks, strips or slips, send a photo.

## Checks done on the design

- **Meshes:** all three parts are a single closed body, ready to slice.
- **Tooth mesh:**
  - Checked at 0, 60 and 130 degrees: the teeth don't intersect at any of
    them.
  - 93 % of the flank area is in contact (within 0.02 mm). The rest is the
    trimmed tips, which are meant not to touch.
- **Hardware fit:**
  - The bolt, nut, washer and knob clear the printed parts.
  - The knob sits 0.5 mm off the washer, so the clamping force goes through
    bolt, washer and part, not through the knob.
  - The two arm bars clear each other at every angle: there is 0.5 mm between
    each bar and the other part's teeth.
- **Overhangs:**
  - A and the knob have none past 45 degrees.
  - B has one 13 mm bridge (the nut-pocket ceiling), which PETG bridges easily.
- **Strength.** The worst-case joint torque is about 5 N·m: the tablet plus
  frame at up to 40 cm of reach.
  - **Teeth:**
    - That torque puts about 300 N on the teeth, which tries to push them
      apart with about 180 N.
    - A hand-tight knob clamps with about 1.5 to 2 kN, roughly 8 times more.
  - **Arm bar:** the bending stress is about 1.4 MPa. PETG yields around
    45 MPa, and the layers run along the bar.
  - **Nut:**
    - The nut bears directly on PETG at about 17 MPa, because no washer fits
      through a hex pocket.
    - That's well within PETG's strength. It may creep slightly over time,
      and test 4 checks for that.

## Next: measurements I need before designing the frame and clamp

Measure the case with it on the tablet. Use calipers if you have them, or a
ruler to the nearest 0.5 mm.

**Case**

1. Overall width and height at the widest points.
2. Thickness in three places: at a corner, in the middle of a long edge, and in
   the middle of a short edge. The Metropolis has raised corners, so these
   differ.
3. Corner radius, or how far from the corner the straight edge starts.
4. Screen lip:
   - the distance from the outer edge to where the glass starts, on a long and
     a short edge;
   - how high the lip stands above the glass.
5. Edge profile: flat, rounded or tapered. A side photo next to a ruler is the
   easiest way to show this.
6. Openings. For each one, measure from a named corner (for example "top-left,
   seen from the front"):
   - USB-C: centre and width
   - power and volume buttons: start and end
   - front camera: centre
   - rear camera cutout: size, and distance from the two nearest edges
   - speaker and microphone holes
   - S Pen holder, if there is one
7. Is it the folio version with a cover? If so, which edge has the hinge, and
   will the cover fold back or come off during the test?
8. Optional: the weight with the case, from a kitchen scale.

Photos of all four edges and the back, each next to a ruler, help a lot.

**Table**

1. Tabletop thickness at the edge where the clamp goes.
2. Clear space under that edge before you hit an apron, frame, drawer or
   crossbar. The clamp needs about 60 mm.
3. Edge shape (square, rounded or bevelled) and material (wood, laminate or
   glass). Glass needs different pads.
4. Which edge the clamp goes on (side or back of the desk), and roughly how far
   that is from where you sit.
