# SSAT tablet arm (PETG, Bambu Lab H2D)

A table-clamped arm for a Galaxy Tab S9 FE / S10 FE in a UAG Metropolis SE case
(about 266 x 185 x 18 mm, 0.9 kg, retail figures, not measured). It holds the
tablet 32-56 cm above the table as the second camera for the SSAT. It replaces
the desk stand in `../tablet-stand`.

**Status: the full design is done and checked in software. Nothing is test
printed yet.** Print the two small tests first (joint, corner) and check them
before committing about 1.5 kg of filament to the rest. The model is built on
the retail numbers; no measuring is needed to start.

![Full arm preview](full_preview.png)
![Parts and corner test](parts_and_corner_test.png)

## How it works

- **Clamp** (C-clamp, printed on its side, M8 screw plus a rubber pad) takes
  tables up to 50 mm. A hex spigot keys the post into it.
- **Post**: two solid O50 sections held in compression by one M8 threaded rod
  (350 mm). The layers never carry bending; the rod preload does. The pan joint
  is a 36-tooth Hirth coupling at the mid-post interface, locked by the rod nut
  (use a spanner).
- **Shoulder** (height) and **tilt**: M8 bolt + knob through 36-tooth Hirth
  couplings, 10 degree steps, self-centring, so they cannot creep or rattle.
- **Quick release**: a round dovetail boss on the frame slides into a channel
  on the tilt head and is wedged by an M8 lock screw. Slide it out for the
  360 degree room scan; it returns to the same position. Rolling the boss
  (lock loosened) switches portrait/landscape.
- **Frame**: a 6 mm tray plus four identical corner clips, bolted on from the
  back with M4 flat-head screws into pre-seated nuts. 0.3 mm clearance per side.
  Screen, both cameras, buttons and USB-C stay open.

## What to print first (wait for your OK before the rest)

1. **Joint test**: `joint_test_a.stl`, `joint_test_b.stl`, `joint_knob.stl`.
   Procedure is in "Joint test files" below.
2. **Corner test**: `corner_test_clip.stl` plus `corner_test_plate.stl` (68 mm
   coupon, two M4 nut pockets). Slide it onto a case corner and check:
   - it slides on with light force and does not rattle;
   - the lip does not cover the active screen;
   - the corner radius matches;
   - the screws line up.

   If anything is off, change `clr`, `corner_r`, `lip_w` or `lip_t` in
   `tablet_arm_full.scad` and re-export. There is also an optional button window
   (`btn_from`/`btn_to`, 0 = none) if a clip covers a side button.

## Parts (STLs in `full/`, already in print orientation)

| Part | Qty | Layer | Infill | Plate |
|---|---|---|---|---|
| arm | 1 | 0.16 | 50-60% gyroid | 1 |
| tilt_head | 1 | 0.16 | 50-60% | 1 |
| boss | 1 | 0.16 | 100% or 60% | 1 |
| knob (`joint_knob.stl`) | 4 | 0.2 | 40% | 1 |
| tray | 1 | 0.2 | 30% | 2 |
| clip | 4 | 0.2 | 50% | 2 |
| clamp_pad | 1 | 0.2 | 30% | 2 |
| clamp | 1 | 0.2 | 40% gyroid | 3 |
| post_lower | 1 | 0.16 | 25% | 4 |
| post_upper | 1 | 0.16 | 25% | 4 |

PETG, 6 walls on every load part, 4+ top and bottom layers, supports off (the
parts are oriented so only small bridges remain). Total is about 1.5 kg and
roughly 60-90 hours, estimated.

## Hardware list

- M8 threaded rod, 350 mm (cut from a longer length)
- M8 bolts: 2 x M8x35 (shoulder, tilt), 1 x M8x25 (lock screw), 1 x M8x80 fully
  threaded (clamp screw)
- 6 x M8 nuts (shoulder, tilt, lock, clamp screw, rod top and bottom; nyloc at
  the rod top)
- 4 x M8 washers, 24 mm (DIN 9021): shoulder, tilt, rod top, rod bottom
- 12 x M4x10 countersunk screws and 12 x M4 nuts (8 clips, 4 boss)
- A rubber disc for the clamp pad
- Optional: 2 mm EPDM or felt for the clamp jaws, thin foam in the tray
- Tools: 13 mm spanner, 2.5 mm hex key

## Assembly

1. Press the nuts into the tray and boss pockets; bolt the four clips and the
   boss on from the back.
2. Seat the clamp on the table edge, pad on the underside, and tighten the
   clamp screw by hand plus a quarter turn.
3. Drop the lower post onto the spigot, thread the rod through both sections,
   and tighten the rod nuts to preload the post.
4. Bolt the arm to the post_upper shoulder knuckle and the tilt head to the arm.
5. Slide the boss into the dovetail and tighten the lock screw hand-firm.

Adjustment: shoulder and tilt in 10 degree steps. Tilt limit is
tilt <= shoulder + 20 degrees (portrait) or + 30 (landscape) before the arm
touches the tilt head. Retighten the nuts after the first day (PETG creeps).

## Checks done in software

- All parts watertight; no overhangs past 45 degrees beyond small bridges
  (largest: clip lip underside, 7 mm span).
- Tooth meshes: overlap only numerical noise (<0.12 mm^3) at tested poses.
- Dovetail boss in channel: no overlap, 0.25 mm minimum gap, at roll 0 and 90.
- Case vs tray and clips: no overlap, closest approach 0.29 mm.
- Collision sweep of the full arm: shoulder -40..60, tilt -20..80, both
  orientations. Tablet centre height 32-56 cm; for example shoulder 30 / tilt
  50 portrait is about 42 cm.
- Hand calculations (not tested): shoulder moment about 4.5 N.m; teeth slip
  margin about 3x at a weak 500 N preload and about 10x at 1.5 kN; post bending
  stress about 0.4 MPa against about 1.3 MPa preload; clamp overturning capacity
  about 20 N.m against about 5 N.m.

## Weak spots to watch

- Nuts bear directly on PETG in the pockets and may creep: retighten.
- The lock is hand-firm line contact (about 18 MPa peak at 500 N); do not crank.
- The pan joint needs a spanner on the rod nut.
- The tablet hangs about 72 mm beside the post axis, so keep the clamp snug.
- The bridges (hex recess roof, nut-pocket roofs) are small but should be
  checked on first layers.
- All of this is analysis and CAD checks; real prints may need small
  clearance tweaks, which is why the two tests come first.

Source: `tablet_arm_full.scad` (set `part=` to any part name). The joint test
is from `tablet_arm.scad`.

---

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
