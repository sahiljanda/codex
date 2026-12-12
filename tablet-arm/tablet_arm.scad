// ==================================================================
//  SSAT tablet arm  -  parametric OpenSCAD, PETG on a Bambu Lab H2D
//  Step 1: the toothed M8 arm joint (test print).
//  The case frame, quick release, post and clamp come after the
//  case measurements and the joint test.
//  All sizes in mm, angles in degrees.
//
//  Export:
//    openscad -D 'part="joint_a"' -o joint_test_a.stl tablet_arm.scad
//    openscad -D 'part="joint_b"' -o joint_test_b.stl tablet_arm.scad
//    openscad -D 'part="knob"'    -o joint_knob.stl   tablet_arm.scad
//  All parts print exactly as modelled (flat face down, teeth up).
// ==================================================================

part = "joint_a"; // [joint_a, joint_b, knob, view_joint, view_exploded]


// ---------- Hardware (M8) ----------
bolt_len   = 35;    // M8 x 35 hex bolt, fully threaded (DIN 933 / ISO 4017)
hole_d     = 8.6;   // clearance hole for M8
nut_af     = 13;    // M8 nut across flats (DIN 934)
nut_h      = 6.5;
head_af    = 13;    // M8 bolt head across flats
head_h     = 5.3;
washer_d   = 24;    // large washer under the bolt head (DIN 9021, 8.4 x 24 x 2)
washer_t   = 2;
hex_fit    = 0.15;  // clearance per side in hex pockets


// ---------- Toothed joint (Hirth coupling) ----------
kn_r       = 25;    // knuckle radius
kn_t       = 18;    // knuckle thickness: flat face to tooth mid-plane
teeth      = 36;    // 36 teeth = 10-degree steps
flank      = 45;    // flank angle from the joint face (90-degree teeth)
tip_cut    = 0.15;  // trim 15% off the tips so the flanks carry the load
nut_inset  = 3.2;   // nut's outer face sits this far inside the knuckle face


// ---------- Arm bar ----------
bar_w      = 36;    // arm width (in the plane the joint turns in)
bar_gap    = 0.5;   // bar top stays this far below the tooth valleys
test_len   = 50;    // test stub: joint centre to the loading hole


// ---------- Knob ----------
knob_d     = 54;
knob_h     = 16;
knob_lobes = 6;


$fn = 72;


// ==================================================================
//  Derived values
// ==================================================================

tooth_a  = PI * kn_r / teeth * tan(flank) / 2;   // half tooth height at kn_r
bar_t    = kn_t - tooth_a - bar_gap;              // arm bar thickness
// bolt end, measured inward from the nut-side knuckle face (tight joint)
bolt_end = 2 * kn_t + washer_t - bolt_len;
nut_floor = nut_inset + nut_h;                    // depth of the nut pocket

assert(bolt_end <= nut_inset, "bolt too short: it does not pass through the whole nut");
assert(bolt_end >= 0, "bolt too long: it sticks out of the nut-side knuckle");
assert(nut_floor + 2*tooth_a + 2 < kn_t, "nut pocket too deep for the knuckle");

echo(str("tooth height ", 2*tooth_a, " mm, arm bar ", bar_w, " x ", bar_t, " mm"));
echo(str("bolt end sits ", bolt_end, " mm inside the nut side when tight; ",
         nut_floor - bolt_end - 3, " mm of thread still engaged after loosening 3 mm"));


// ==================================================================
//  Toothed face
// ==================================================================

// Conical Hirth teeth: every flank is a flat triangle through the
// centre, so two identical parts mesh exactly (one flipped and turned
// half a tooth). Local z = 0 is the tooth mid-plane.
module hirth(depth = 3) {
    n  = 2 * teeth;
    ring = [for (j = [0 : n - 1])
        [kn_r * cos(j * 180 / teeth), kn_r * sin(j * 180 / teeth),
         (j % 2 == 0) ? tooth_a : -tooth_a]];
    base = [for (j = [0 : n - 1])
        [kn_r * cos(j * 180 / teeth), kn_r * sin(j * 180 / teeth), -depth]];
    pts = concat([[0, 0, 0]], ring, base, [[0, 0, -depth]]);
    B = 1 + n;  C = 1 + 2 * n;
    faces = concat(
        [for (j = [0 : n - 1]) [0, 1 + (j + 1) % n, 1 + j]],                       // teeth
        [for (j = [0 : n - 1]) [1 + j, 1 + (j + 1) % n, B + (j + 1) % n, B + j]],  // side
        [for (j = [0 : n - 1]) [C, B + j, B + (j + 1) % n]]                        // bottom
    );
    difference() {
        polyhedron(pts, faces, convexity = 10);
        // trim the tips
        rotate_extrude($fn = 4 * teeth)
            polygon([[0, (1 - tip_cut) * tooth_a * 0.0],
                     [kn_r + 2, (1 - tip_cut) * tooth_a * (kn_r + 2) / kn_r],
                     [kn_r + 2, 10], [0, 10]]);
        // tiny teeth at the very centre are not useful
        translate([0, 0, -0.4]) cylinder(r = 6, h = 5);
    }
}

// Knuckle: flat face on z = 0, teeth on top (mid-plane at z = kn_t)
module knuckle() {
    cylinder(r = kn_r, h = kn_t - tooth_a, $fn = 2 * teeth);
    translate([0, 0, kn_t]) hirth(depth = tooth_a + 1);
}

module hex_pocket(af, depth) {
    cylinder(d = (af + 2 * hex_fit) / cos(30), h = depth, $fn = 6);
}


// ==================================================================
//  Parts
// ==================================================================

// Test stub: a knuckle plus a short piece of arm with a loading hole.
// side = "knob": bolt head + washer sit on the flat face
// side = "nut" : captive M8 nut in the flat face
module joint_stub(side) {
    difference() {
        union() {
            knuckle();
            linear_extrude(bar_t) hull() {
                circle(r = kn_r - 3);
                translate([test_len, 0]) circle(d = bar_w);
            }
        }
        translate([0, 0, -1]) cylinder(d = hole_d, h = 2 * kn_t + 5);
        if (side == "nut") translate([0, 0, -1]) hex_pocket(nut_af, nut_floor + 1);
        // loading hole: hang a weight or bolt it to something
        translate([test_len, 0, -1]) cylinder(d = hole_d, h = bar_t + 2);
        // label which side is which
        translate([test_len - 14, 0, bar_t - 0.6]) linear_extrude(1)
            text(side == "nut" ? "NUT" : "KNOB", size = 5, halign = "center", valign = "center",
                 font = "Liberation Sans:style=Bold");
    }
}

// Knob: printed top-down; the bolt head presses into the hex socket.
// The socket is shallower than the head, so the knob never touches the
// washer: the clamping force goes bolt -> washer -> knuckle, not
// through the knob.
module knob() {
    lobe_r = knob_d * 0.17;
    difference() {
        linear_extrude(knob_h) offset(r = 3) offset(delta = -3) union() {
            circle(d = knob_d - 2 * lobe_r);
            for (i = [0 : knob_lobes - 1]) rotate(i * 360 / knob_lobes)
                translate([knob_d/2 - lobe_r, 0]) circle(r = lobe_r);
        }
        // scallops between lobes
        for (i = [0 : knob_lobes - 1]) rotate((i + 0.5) * 360 / knob_lobes)
            translate([knob_d/2 + 2, 0, -1]) cylinder(r = lobe_r * 0.9, h = knob_h + 2);
        translate([0, 0, knob_h - (head_h - 0.5)]) hex_pocket(head_af, head_h);
        translate([0, 0, 2]) cylinder(d = hole_d, h = knob_h);   // room for the bolt shank
        // chamfer the grip edge (print bed side)
        translate([0, 0, -0.01]) difference() {
            cylinder(d = knob_d + 10, h = 1.0);
            cylinder(d1 = knob_d - 1.6, d2 = knob_d + 0.4, h = 1.0);
        }
    }
}


// ==================================================================
//  Preview helpers (hardware models, not printed)
// ==================================================================

module m8_bolt(len) {
    color([0.75, 0.76, 0.78]) {
        cylinder(d = head_af / cos(30), h = head_h, $fn = 6);
        translate([0, 0, -len]) cylinder(d = 8, h = len, $fn = 32);
    }
}
module m8_nut() { color([0.75, 0.76, 0.78]) difference() {
    cylinder(d = nut_af / cos(30), h = nut_h, $fn = 6);
    translate([0, 0, -1]) cylinder(d = 8, h = nut_h + 2); } }
module washer() { color([0.8, 0.8, 0.82]) difference() {
    cylinder(d = washer_d, h = washer_t);
    translate([0, 0, -1]) cylinder(d = 8.4, h = washer_t + 2); } }

// Assembled joint: stub A (knob side) at the bottom, stub B flipped on top
module joint_assembly(gap = 0, angle = 60) {
    joint_stub("knob");
    translate([0, 0, 2 * kn_t + gap]) rotate([180, 0, 0]) rotate([0, 0, 180 / teeth + angle])
        joint_stub("nut");
}

if (part == "joint_a") joint_stub("knob");
else if (part == "joint_b") joint_stub("nut");
else if (part == "knob") knob();
else if (part == "view_joint") {
    color([0.2, 0.55, 0.85]) joint_assembly();
    translate([0, 0, -washer_t]) mirror([0, 0, 1]) washer();
    translate([0, 0, -washer_t]) rotate([180, 0, 0]) m8_bolt(bolt_len);
}

// ---------- Layers for the external preview renderer ----------
// -D 'part="layer"' -D 'layer="J_A"' ; explode spreads the joint along its axis
layer = "";
explode = 0;
z_knob = -washer_t - head_h - knob_h + (head_h - 0.5);   // knob sits on the bolt head
if (part == "layer") {
    e = explode;
    if (layer == "J_A")      joint_stub("knob");
    if (layer == "J_B")      translate([0, 0, 2 * kn_t + e]) rotate([180, 0, 0])
                                 rotate([0, 0, 180 / teeth + 60]) joint_stub("nut");
    if (layer == "J_nut")    translate([0, 0, 2 * kn_t + 2.2 * e]) rotate([180, 0, 0])
                                 rotate([0, 0, 180 / teeth + 60]) translate([0, 0, nut_inset]) m8_nut();
    if (layer == "J_washer") translate([0, 0, -washer_t - 0.8 * e]) washer();
    if (layer == "J_bolt")   translate([0, 0, -washer_t - 1.6 * e]) rotate([180, 0, 0]) m8_bolt(bolt_len);
    if (layer == "J_knob")   translate([0, 0, z_knob - 2.2 * e]) knob();
    // print plate layout, exactly as the parts go on the bed
    if (layer == "P_A")      translate([-40, -32, 0]) joint_stub("knob");
    if (layer == "P_B")      translate([-40, 32, 0]) joint_stub("nut");
    if (layer == "P_knob")   translate([75, 0, 0]) knob();
}
