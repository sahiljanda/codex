// ==================================================================
//  SSAT tablet arm - the full arm (PETG, Bambu Lab H2D)
//  Table clamp -> tension post -> pan -> shoulder -> arm -> tilt ->
//  dovetail quick release -> case frame.
//
//  The toothed joints are the ones in tablet_arm.scad (same teeth,
//  same M8 hardware, same nut geometry), so the joint test print
//  covers them.
//
//  Case sizes are the retail numbers (not measured). Change them in
//  the first block. All sizes in mm, angles in degrees.
//
//  Export one part (print orientation):
//    openscad -D 'part="clamp"' -o clamp.stl tablet_arm_full.scad
//  parts: clamp clamp_pad post_lower post_upper arm tilt_head
//         boss tray clip knob corner_test_clip corner_test_plate
//  (print 4 clips and 4 knobs; joint_knob.stl is the knob)
//  Assembly pieces (assembly orientation, used for checks):
//    part = "asm_clamp" "asm_post_lower" "asm_post_upper"
// ==================================================================

use <tablet_arm.scad>   // knob()

part = "assembly";

// ---------- Case (retail listing, NOT measured) ----------
case_w   = 185;   // short side
case_l   = 266;   // long side
case_t   = 18;    // thickness with case
corner_r = 14;    // corner radius of the case (guess)
clr      = 0.3;   // clearance per side
clr_z    = 0.3;   // clearance front and back

// ---------- Frame ----------
tray_t   = 6;     // tray plate thickness
foot_t   = 4;     // clip foot thickness (under the tray)
wall     = 4;     // clip wall thickness
lip_t    = 4;     // lip thickness over the screen side
lip_w    = 7;     // how far the lip reaches over the case front
leg      = 64;    // clip leg length along each edge
cam      = 48;    // rear camera corner kept open (square, from the corner)
foot_s0  = 50;    // foot pads start this far from the corner
foot_w   = 20;    // foot pad width (measured from the case edge inward)
scr_s    = 57;    // clip screw distance from the corner
scr_o    = 11;    // clip screw distance from the case edge
btn_from = 0;     // optional window in each clip's wall and lip, measured along the leg from the
btn_to   = 0;     // corner (power/volume buttons). 0 and 0 = no window. Keep it below 50.
m4_nut_af = 7.0;  m4_nut_h = 3.2;

// ---------- Joint (same as tablet_arm.scad) ----------
hole_d = 8.6; nut_af = 13; nut_h = 6.5; head_h = 5.3; washer_t = 2; hex_fit = 0.15;
kn_r = 25; kn_t = 18; teeth = 36; flank = 45; tip_cut = 0.15; nut_inset = 3.2;
tooth_a   = PI * kn_r / teeth * tan(flank) / 2;
bar_t     = kn_t - tooth_a - 0.5;
nut_floor = nut_inset + nut_h;

// ---------- Post / clamp ----------
H1 = 190;          // lower post section (centre of the pan teeth at its top)
Hu = 130;          // upper post section above the pan teeth
post_r = 25;
spig_h = 5.5;  spig_af = 36;      // hex key between clamp/post
cl_w = 64; cl_gap = 62; jaw_t = 22; low_t = 24; cl_reach = 82;
cl_x = 45;         // post axis, from the table edge
rod_len = 350;

// ---------- Arm ----------
arm_len = 200;
zs_loc  = Hu - 15;     // shoulder axis height above the pan mid-plane
head_x  = 25;          // back face of the shoulder knuckle (world x)

// ---------- Tilt head + quick release ----------
t1_e   = 90;           // block front face (print x) = distance from the tilt axis
t1_bx0 = 60;           // block back face
t1_bw  = 80;           // block width
t1_bz  = 82;           // block length along the tilt axis
t1_stop = 16;          // end wall of the channel
neck_d = 42; wide_d = 60; boss_h = 9; boss_base_d = 84; boss_base_t = 4;
boss_g = 1;            // gap between the block face and the boss base
dv_cd  = 0.35;         // dovetail clearance per side
dch    = boss_h - boss_g + 1;                  // channel depth (floor 1 mm past the boss tip)
t1_zc  = t1_stop + wide_d / 2 + dv_cd + 0.4;   // centre of the boss along the tilt axis

$fn = 72;

// ==================================================================
//  Helpers
// ==================================================================
module place(o, ex, ez) {
    ey = cross(ez, ex);
    multmatrix([[ex[0], ey[0], ez[0], o[0]],
                [ex[1], ey[1], ez[1], o[1]],
                [ex[2], ey[2], ez[2], o[2]],
                [0, 0, 0, 1]]) children();
}
module hexp(af, h, fit = hex_fit) { cylinder(d = (af + 2 * fit) / cos(30), h = h, $fn = 6); }
module rrect(w, l, r) { offset(r = r) square([w - 2 * r, l - 2 * r], center = true); }

// Hirth teeth with a phase: ph = 0 (type A) or 180/teeth (type B).
// An A face and a B face turned toward each other mesh exactly.
module hirth2(ph = 0, depth = 3) {
    n = 2 * teeth;
    ring = [for (j = [0 : n - 1])
        [kn_r * cos(j * 180 / teeth + ph), kn_r * sin(j * 180 / teeth + ph),
         (j % 2 == 0) ? tooth_a : -tooth_a]];
    base = [for (j = [0 : n - 1])
        [kn_r * cos(j * 180 / teeth + ph), kn_r * sin(j * 180 / teeth + ph), -depth]];
    pts = concat([[0, 0, 0]], ring, base, [[0, 0, -depth]]);
    B = 1 + n;  C = 1 + 2 * n;
    faces = concat(
        [for (j = [0 : n - 1]) [0, 1 + (j + 1) % n, 1 + j]],
        [for (j = [0 : n - 1]) [1 + j, 1 + (j + 1) % n, B + (j + 1) % n, B + j]],
        [for (j = [0 : n - 1]) [C, B + j, B + (j + 1) % n]]);
    difference() {
        polyhedron(pts, faces, convexity = 10);
        rotate_extrude($fn = 4 * teeth)
            polygon([[0, 0], [kn_r + 2, (1 - tip_cut) * tooth_a * (kn_r + 2) / kn_r],
                     [kn_r + 2, 10], [0, 10]]);
        translate([0, 0, -0.4]) cylinder(r = 6, h = 5);
    }
}
// flat face on z=0, teeth mid-plane at z=kn_t
module knuckle2(ph = 0) {
    cylinder(r = kn_r, h = kn_t - tooth_a, $fn = 2 * teeth);
    translate([0, 0, kn_t]) hirth2(ph, tooth_a + 1);
}

// ==================================================================
//  1. Table clamp   (assembly orientation: table edge at x = 0, table
//     below z = 0, post axis at x = cl_x, y = cl_w/2)
//     Printed lying on its side (y up), so the layers run in the plane
//     of the C and the spine is never pulled across the layers.
// ==================================================================
module clamp_profile() {
    offset(r = 4) offset(delta = -4)
    offset(r = -6) offset(delta = 6)
    union() {
        translate([-32, -(cl_gap + low_t)]) square([30, cl_gap + low_t + jaw_t]);   // spine
        translate([-32, 0]) square([32 + cl_reach, jaw_t]);                          // top jaw
        translate([-32, -(cl_gap + low_t)]) square([32 + cl_reach, low_t]);          // lower jaw
    }
}
module clamp_native() {
    difference() {
        translate([0, cl_w, 0]) rotate([90, 0, 0]) linear_extrude(cl_w) clamp_profile();
        // M8 rod through the top jaw
        translate([cl_x, cl_w / 2, -1]) cylinder(d = hole_d, h = jaw_t + 2);
        // hex key recess for the post foot
        translate([cl_x, cl_w / 2, jaw_t - spig_h - 0.5]) hexp(spig_af, spig_h + 1, 0.2);
        // washer + nut slide in from the side (slots run along y: no overhangs when printed)
        translate([cl_x - 12.2, -1, 9.6]) cube([24.4, cl_w + 2, 2.2]);
        translate([cl_x - 6.7, -1, 2.8]) cube([13.4, cl_w + 2, 6.81]);
        // clamp screw: M8 nut seats from above in the lower jaw
        translate([cl_x, cl_w / 2, -(cl_gap + low_t) - 1]) cylinder(d = hole_d, h = low_t + 2);
        translate([cl_x, cl_w / 2, -cl_gap - nut_h - 0.4]) hexp(nut_af, nut_h + 0.5);
    }
}
module clamp() { rotate([90, 0, 0]) clamp_native(); }     // print orientation

// Foot for the clamp screw (glue a rubber disc on it)
module clamp_pad() {
    difference() {
        cylinder(d = 36, h = 6);
        translate([0, 0, 3.5]) cylinder(d = 12, h = 3);
    }
}

// ==================================================================
//  2. Post   (solid, M8 rod through the middle holds it in compression)
// ==================================================================
// native: spigot bottom at z = 0, teeth mid-plane at z = spig_h + H1
module post_lower_native() {
    zm = spig_h + H1;
    difference() {
        union() {
            cylinder(d = spig_af / cos(30), h = spig_h + 0.01, $fn = 6);
            translate([0, 0, spig_h]) cylinder(r = post_r, h = H1 - tooth_a);
            translate([0, 0, zm]) hirth2(0, tooth_a + 1);
        }
        translate([0, 0, -1]) cylinder(d = hole_d, h = zm + 10);
    }
}
module post_lower() { post_lower_native(); }

// native: pan mid-plane at z = 0 (teeth pointing down), flat top at z = Hu.
// The shoulder knuckle hangs off the side at the top. A-type face, its
// nut sits in a slit that opens to the top (prints open to the bed).
module post_upper_native() {
    difference() {
        intersection() {
            union() {
                translate([0, 0, tooth_a]) cylinder(r = post_r, h = Hu - tooth_a);
                rotate([180, 0, 0]) hirth2(180 / teeth, tooth_a + 1);
                place([head_x, 0, zs_loc], [0, 0, 1], [1, 0, 0]) {
                    translate([0, 0, -6]) cylinder(r = kn_r, h = 6.01);
                    knuckle2(0);
                }
            }
            translate([-60, -60, -10]) cube([200, 120, Hu + 10]);      // flat top at z = Hu
        }
        translate([0, 0, -10]) cylinder(d = hole_d, h = Hu + 20);       // rod
        place([head_x, 0, zs_loc], [0, 0, 1], [1, 0, 0]) {
            translate([0, 0, 1]) cylinder(d = hole_d, h = 25);           // shoulder bolt
            translate([-7.7, -6.7, nut_inset - 0.2]) cube([60, 13.4, nut_h + 0.4]);  // nut slit
        }
    }
}
module post_upper() { translate([0, 0, Hu]) rotate([180, 0, 0]) post_upper_native(); }

// ==================================================================
//  3. Arm  (B-type teeth at both ends, bolt heads + knobs on the flat face)
// ==================================================================
module arm() {
    difference() {
        union() {
            knuckle2(180 / teeth);
            translate([arm_len, 0, 0]) knuckle2(180 / teeth);
            linear_extrude(bar_t) hull() {
                circle(r = kn_r - 3);
                translate([arm_len, 0]) circle(r = kn_r - 3);
            }
        }
        translate([0, 0, -1]) cylinder(d = hole_d, h = 2 * kn_t + 5);
        translate([arm_len, 0, -1]) cylinder(d = hole_d, h = 2 * kn_t + 5);
    }
}

// ==================================================================
//  4. Tilt head with the dovetail channel   (A-type teeth, nut side)
//     Print: flat face down, teeth up. The block rises from the plate.
// ==================================================================
module dovetail_cut(d = dch) {
    wo = neck_d / 2 + boss_g + dv_cd;     // the boss is neck_d + 2*boss_g wide at the block face
    polygon([[t1_e + 1, -wo], [t1_e, -wo], [t1_e - d, -wo - d],
             [t1_e - d,  wo + d], [t1_e, wo], [t1_e + 1, wo]]);
}
module tilt_head() {
    difference() {
        union() {
            knuckle2(0);
            linear_extrude(bar_t) hull() {
                circle(r = kn_r - 3);
                translate([t1_bx0 + 5, 0]) square([1, 2 * (kn_r - 3)], center = true);
            }
            // carrier block
            translate([t1_bx0, -t1_bw / 2, 0]) cube([t1_e - t1_bx0, t1_bw, t1_bz]);
        }
        // tilt bolt + captive nut in the flat face
        translate([0, 0, -1]) cylinder(d = hole_d, h = 2 * kn_t + 5);
        translate([0, 0, -1]) hexp(nut_af, nut_floor + 1);
        // dovetail channel along the tilt axis, open at the top end
        translate([0, 0, t1_stop]) linear_extrude(t1_bz) dovetail_cut();
        // lock screw (M8) from the back, its nut drops in from the channel side
        translate([0, 0, t1_zc]) rotate([0, 90, 0]) {
            translate([0, 0, t1_bx0 - 1]) cylinder(d = hole_d, h = t1_e - t1_bx0 + 2);
            rotate([0, 0, 30]) translate([0, 0, t1_e - dch - 7.2]) hexp(nut_af, 7.2 + 0.5);
        }
    }
}

// ==================================================================
//  5. Boss (male dovetail, bolts to the tray)   print: tray face down
// ==================================================================
module boss() {
    difference() {
        union() {
            cylinder(d = boss_base_d, h = boss_base_t);
            translate([0, 0, boss_base_t]) cylinder(d1 = neck_d, d2 = wide_d, h = boss_h);
        }
        for (i = [0 : 3]) rotate(90 * i) translate([36, 0, 0]) {
            translate([0, 0, -1]) cylinder(d = 4.5, h = boss_base_t + 2);
            translate([0, 0, boss_base_t - 2.2]) cylinder(d1 = 4.5, d2 = 8.6, h = 2.21);
        }
    }
}

// ==================================================================
//  6. Case frame: tray plate + four corner clips
// ==================================================================
W_i = case_w + 2 * clr;  L_i = case_l + 2 * clr;  R_i = corner_r + clr;
ci_d = case_t + 2 * clr_z;                       // cavity depth
function m4_pos() = concat(
    [for (sx = [-1, 1], sy = [-1, 1]) [sx * (case_w / 2 - scr_s), sy * (case_l / 2 - scr_o)]],
    [for (sx = [-1, 1], sy = [-1, 1]) [sx * (case_w / 2 - scr_o), sy * (case_l / 2 - scr_s)]]);
function boss_pos() = [for (i = [0 : 3]) 36 * [cos(90 * i), sin(90 * i)]];   // on the tray cross-bars

module tray() {                        // print: back face down, nut pockets face up
    difference() {
        linear_extrude(tray_t) difference() {
            rrect(W_i, L_i, R_i);
            for (sx = [-1, 1], sy = [-1, 1])
                translate([sx * (20 + (W_i / 2 - 42) / 2), sy * (20 + (L_i / 2 - 42) / 2)])
                    rrect(W_i / 2 - 42, L_i / 2 - 42, 8);
            // rear camera corner (top-left from the back = +x,+y from the front)
            translate([W_i / 2 - cam, L_i / 2 - cam]) square([cam + 1, cam + 1]);
        }
        for (p = concat(m4_pos(), boss_pos())) translate([p[0], p[1], 0]) {
            translate([0, 0, -1]) cylinder(d = 4.5, h = tray_t + 2);
            translate([0, 0, tray_t - m4_nut_h - 0.4]) hexp(m4_nut_af, m4_nut_h + 1, 0.15);
        }
    }
}

module case2d(ext = 300) {
    hull() {
        translate([corner_r, corner_r]) circle(corner_r);
        translate([ext - 1, 0]) square([1, ext]);
        translate([0, ext - 1]) square([ext, 1]);
    }
}
module cav2d() { offset(r = clr) case2d(); }
module out2d() { offset(r = wall) cav2d(); }

// One corner clip. The case corner sits at the origin, the case lies in +x +y.
// Print: foot face down. All four clips are the same part.
module clip() {
    hh = foot_t + tray_t + ci_d + lip_t;
    module lim() { translate([-20, -20]) square([leg + 20, leg + 20]); }
    difference() {
        union() {
            linear_extrude(hh) intersection() { difference() { out2d(); cav2d(); } lim(); }
            linear_extrude(foot_t) intersection() {
                out2d();
                union() {
                    translate([foot_s0, -20]) square([leg - foot_s0, 20 + foot_w]);
                    translate([-20, foot_s0]) square([20 + foot_w, leg - foot_s0]);
                }
            }
            translate([0, 0, hh - lip_t]) linear_extrude(lip_t) intersection() {
                difference() { cav2d(); offset(delta = -lip_w) case2d(); }
                lim();
            }
        }
        if (btn_to > btn_from)
            translate([btn_from, -wall - clr - 1, foot_t]) cube([btn_to - btn_from, wall + 2 * clr + lip_w + 1, hh]);
        for (p = [[scr_s, scr_o], [scr_o, scr_s]]) translate([p[0], p[1], 0]) {
            translate([0, 0, -1]) cylinder(d = 6.6, h = foot_t + 2);
            translate([0, 0, -0.01]) cylinder(d1 = 9.4, d2 = 6.6, h = 2.4);
        }
    }
}

// Test pieces: one corner clip + a coupon of the tray plate
module corner_test_clip() { clip(); }
module corner_test_plate() {
    difference() {
        intersection() {
            translate([0, 0, 0]) linear_extrude(tray_t) intersection() {
                difference() { cav2d(); }
                translate([0, 0]) square([leg + 4, leg + 4]);
            }
        }
        for (p = [[scr_s, scr_o], [scr_o, scr_s]]) translate([p[0], p[1], 0]) {
            translate([0, 0, -1]) cylinder(d = 4.5, h = tray_t + 2);
            translate([0, 0, tray_t - m4_nut_h - 0.4]) hexp(m4_nut_af, m4_nut_h + 1, 0.15);
        }
    }
}

// ==================================================================
//  Dispatcher
// ==================================================================
if (part == "clamp") clamp();
else if (part == "clamp_pad") clamp_pad();
else if (part == "post_lower") post_lower();
else if (part == "post_upper") post_upper();
else if (part == "arm") arm();
else if (part == "tilt_head") tilt_head();
else if (part == "boss") boss();
else if (part == "tray") tray();
else if (part == "clip") clip();
else if (part == "knob") knob();
else if (part == "corner_test_clip") corner_test_clip();
else if (part == "corner_test_plate") corner_test_plate();
else if (part == "asm_clamp") clamp_native();
else if (part == "asm_post_lower") post_lower_native();
else if (part == "asm_post_upper") post_upper_native();
