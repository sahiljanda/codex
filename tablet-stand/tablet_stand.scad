// ==================================================================
//  SSAT second-camera tablet stand  -  parametric OpenSCAD
//  Galaxy Tab S9 FE / S10 FE in a UAG Metropolis SE case
//  All sizes in mm, all angles in degrees.
//
//  Export from the command line:
//    openscad -D 'part="test"'  -o test_slot.stl    tablet_stand.scad
//    openscad -D 'part="stand"' -o tablet_stand.stl tablet_stand.scad
//  Or open it in OpenSCAD, set `part` below, press F6 (Render),
//  then File > Export > Export as STL.
//
//  Prints exactly as modelled: base down on the plate, no supports.
// ==================================================================

// What to build / show
part = "stand"; // [stand, test, view_stand, view_landscape, view_portrait, view_side, view_test]


// ---------- Tablet, measured WITH the case ----------
case_long  = 266;   // long side
case_short = 185;   // short side
case_thick = 18;    // thickness at the thickest point


// ---------- Fit and angle ----------
tilt     = 15;   // lean-back angle from vertical (10-30 checked; max 40 for no supports)
slot_gap = 22;   // front-to-back opening of the slot = case_thick + 4 mm play
lip_h    = 10;   // how far the front hooks rise up the tablet face
lip_lead = 1.5;  // chamfer on the hooks' inner top edge, guides the tablet in


// ---------- USB-C (bottom short edge in portrait) ----------
usb_gap   = 40;  // centred gap between the two hooks
hook_w    = 35;  // width of each hook, either side of the gap
plug_room = 40;  // clear room below the tablet edge, measured along the plug
cable_w   = 12;  // cable tunnel out the back: width
cable_h   = 10;  //   ... height of its straight sides (45-degree peak on top)


// ---------- Cameras and screen (used for checks + preview) ----------
cam_zone  = 45;  // keep-out square at the rear-camera corner
bare_long  = 254.3;  // bare tablet, for the screen-edge check
bare_short = 165.8;
bezel      = 9.4;    // screen bezel of the bare tablet


// ---------- Stand body ----------
stand_w  = 140;  // overall width; narrower than case_short so ports + camera stay clear
back_h   = 90;   // backrest height above the slot floor, measured along the tablet
back_t   = 4;    // backrest thickness
lip_t    = 4;    // front hook thickness
floor_t  = 3;    // slot floor thickness (thinnest point)
wall     = 2.4;  // walls of the hollow hooks
base_t   = 3.2;  // rear foot plate thickness
rear_margin = 58; // feet reach this far behind the tablet's centre of mass (grows with tilt)

fin_t     = 4;   // stiffening fins behind the backrest
fin_h     = 40;  // fin height above the desk
fin_len   = 45;  // fin length along the foot
post_w    = 16;  // solid centre post of the backrest
frame_w   = 8;   // backrest frame around the windows
rib_w     = 5;   // rib between neighbouring windows
win_cols  = 2;   // windows per side
win_low   = 6;   // windows start this far above the slot floor
win_roof  = 55;  // pointed window tops, degrees from horizontal (keeps bridges out)
foot_edge = 6;   // frame left around the foot-plate windows


// ---------- Test piece ----------
test_w     = 40;   // width of the slot test piece
test_floor = 6;    // floor height (no USB pocket in the test)
test_back  = 30;   // backrest height along the tablet
test_rear  = 26;   // foot behind the backrest
test_base  = 2.4;


$fn = 48;


// ==================================================================
//  Derived values  (no need to edit below here)
// ==================================================================

// Slot floor height (back corner) so the plug has plug_room before the desk
floor_z  = plug_room * cos(tilt) + 2;

front_d  = slot_gap + lip_t;                          // floor + hook depth
function y_back_plane(fz) = -fz * tan(tilt);          // back plane at desk level
function y_back_face(fz)  = back_t / cos(tilt) - fz * tan(tilt);
y_bp     = y_back_plane(floor_z);
y_bf     = y_back_face(floor_z);
y_front  = -front_d / cos(tilt) - floor_z * tan(tilt);


// screen starts this far in from the case edge (smaller of the two sides)
screen_edge = min((case_short - bare_short)/2, (case_long - bare_long)/2) + bezel;

// local (tablet) frame -> world, for a point [x, y, z]
function to_world(p, fz = floor_z) =
    [p[0], p[1]*cos(tilt) + p[2]*sin(tilt), fz - p[1]*sin(tilt) + p[2]*cos(tilt)];

// Tablet centre of mass (portrait, worst case) and tipping margins
com_y        = to_world([0, -case_thick/2, case_long/2])[1];
y_back       = com_y + rear_margin;
margin_back  = y_back - com_y;
margin_front = com_y - y_front;


// ---------- Sanity checks ----------
assert(slot_gap > case_thick, "slot_gap must be bigger than case_thick");
assert(lip_h < screen_edge, "lip_h would cover the screen");
assert(stand_w/2 <= case_long/2 - cam_zone,
       "stand too wide: it would cover the rear camera in landscape");
assert(stand_w < case_short, "stand wider than the tablet in portrait");
assert(back_h < case_long - cam_zone, "backrest reaches the rear camera in portrait");
assert(hook_w >= 20, "hooks too narrow");
assert(usb_gap/2 + hook_w <= stand_w/2, "hooks stick out past stand_w");
assert(tilt > 0 && tilt <= 40, "keep tilt between 0 and 40 for a support-free print");
assert(rear_margin > 30, "not enough foot behind the tablet: raise rear_margin");

echo(str("STAND  ", stand_w, " W x ", round(y_back - y_front), " D x ",
         round(to_world([0, back_t, back_h])[2]), " H mm"));
echo(str("slot floor ", floor_z, " mm above desk;  screen starts ",
         screen_edge, " mm up, hooks rise ", lip_h, " mm"));
echo(str("tipping margin: ", round(margin_back), " mm behind, ",
         round(margin_front), " mm in front of the tablet's centre of mass"));


// ==================================================================
//  Building blocks
// ==================================================================

module above_desk() {
    intersection() {
        children();
        translate([-500, -500, 0]) cube([1000, 1000, 500]);
    }
}

// Puts children into the tablet frame:
//   z = up along the tablet's back face, y = 0 on that face,
//   -y = toward the screen side,  z = 0 on the slot floor.
module tablet_frame(fz = floor_z) {
    translate([0, 0, fz]) rotate([-tilt, 0, 0]) children();
}

// Side profile of the slot, in tablet-frame (y, z)
module cradle_profile(bh) {
    deep = 300;   // runs down past the desk; trimmed later
    // backrest with a fully rounded top
    hull() {
        translate([0, -deep]) square([back_t, 1]);
        translate([back_t/2, bh - back_t/2]) circle(d = back_t);
    }
    // block under the slot floor
    translate([-front_d, -deep]) square([front_d + 0.01, deep]);
    // front hook with a lead-in chamfer
    polygon([
        [-slot_gap,            0],
        [-slot_gap,            lip_h - lip_lead],
        [-slot_gap - lip_lead, lip_h],
        [-front_d,             lip_h],
        [-front_d,             0]
    ]);
}

module cradle(w, fz, bh) {
    above_desk() tablet_frame(fz)
        rotate([90, 0, 90]) linear_extrude(height = w, center = true)
            cradle_profile(bh);
}

module rear_foot() {
    r = 8;
    hull() {
        translate([-stand_w/2, y_bp - 1, 0]) cube([stand_w, 1, base_t]);
        for (s = [-1, 1])
            translate([s * (stand_w/2 - r), y_back - r, 0]) cylinder(r = r, h = base_t);
    }
}

fin_xs = [stand_w/2 - fin_t, -stand_w/2, cable_w/2, -cable_w/2 - fin_t];

module fins() {
    for (x0 = fin_xs)
        translate([x0, 0, 0]) rotate([90, 0, 90]) linear_extrude(fin_t)
            polygon([
                [y_bf - 3,                        0],
                [y_bf - 3 + fin_h * tan(tilt),    fin_h],
                [y_bf + fin_len,                  0]
            ]);
}

// Hollow the two hook blocks: open bottom and front, ceiling bridged between the side walls
module hook_cavities() {
    ceil = floor_z - floor_t;
    for (s = [-1, 1])
        intersection() {
            tablet_frame()
                translate([s > 0 ? usb_gap/2 + wall : -usb_gap/2 - hook_w + wall, -400, -400])
                    cube([hook_w - 2*wall, 400, 400]);
            translate([-500, -500, -1]) cube([1000, 1000, ceil + 1]);
        }
}

// In front of the backrest: open the centre gap and trim outside the hooks
module front_cuts() {
    tablet_frame() {
        translate([-usb_gap/2, -400, -400]) cube([usb_gap, 400, 800]);
        for (s = [-1, 1]) translate([s > 0 ? usb_gap/2 + hook_w : -500, -400, -400])
            cube([500 - usb_gap/2 - hook_w, 400, 800]);
    }
}

module cable_tunnel() {
    y0 = y_bp - 8;
    translate([0, y0, 0]) rotate([-90, 0, 0]) linear_extrude(y_back - y0 + 1)
        polygon([
            [-cable_w/2, 1], [cable_w/2, 1],
            [cable_w/2, -cable_h], [0, -cable_h - cable_w/2], [-cable_w/2, -cable_h]
        ]);
}

module backrest_windows() {
    x_in  = post_w/2;
    x_out = stand_w/2 - frame_w;
    ww    = (x_out - x_in - (win_cols - 1) * rib_w) / win_cols;
    z0    = win_low;
    z1    = back_h - frame_w;
    rise  = ww/2 * tan(win_roof);
    for (s = [-1, 1], i = [0 : win_cols - 1])
        translate([0, back_t + 1, 0]) rotate([90, 0, 0]) linear_extrude(back_t + 2)
            mirror([s < 0 ? 1 : 0, 0])
                translate([x_in + i * (ww + rib_w), 0])
                    polygon([
                        [0, z0 + rise], [ww/2, z0], [ww, z0 + rise],
                        [ww, z1 - rise], [ww/2, z1], [0, z1 - rise]
                    ]);
}

module foot_windows() {
    xa = cable_w/2 + fin_t + foot_edge;
    xb = stand_w/2 - fin_t - foot_edge;
    ya = y_bf + foot_edge + 3;
    yb = y_back - foot_edge;
    for (s = [-1, 1])
        translate([0, 0, -1]) linear_extrude(base_t + 2)
            translate([s > 0 ? xa : -xb, ya])
                offset(r = 6) offset(delta = -6) square([xb - xa, yb - ya]);
}


// ==================================================================
//  Parts
// ==================================================================

module stand() {
    difference() {
        union() {
            cradle(stand_w, floor_z, back_h);
            rear_foot();
            fins();
        }
        front_cuts();
        hook_cavities();
        cable_tunnel();
        tablet_frame() backrest_windows();
        foot_windows();
    }
}

module test_piece() {
    ybf = y_back_face(test_floor);
    difference() {
        union() {
            cradle(test_w, test_floor, test_back);
            translate([-test_w/2, y_back_plane(test_floor) - 1, 0])
                cube([test_w, ybf - y_back_plane(test_floor) + test_rear + 1, test_base]);
        }
        // label: slot gap / tilt, so test versions are easy to tell apart
        translate([0, ybf + test_rear/2 + 1, test_base - 0.6])
            linear_extrude(1)
                text(str(slot_gap, " / ", tilt, "°"), size = 6,
                     font = "Liberation Sans:style=Bold",
                     halign = "center", valign = "center");
    }
}


// ==================================================================
//  Preview helpers (not printed)
// ==================================================================

stand_col  = [0.95, 0.55, 0.15];
case_col   = [0.16, 0.17, 0.19, 0.60];
screen_col = [0.10, 0.22, 0.42, 0.85];

module rbox(w, t, l, r) {   // x centred, y in [-t, 0], z in [0, l]
    hull() for (x = [-w/2 + r, w/2 - r], z = [r, l - r])
        translate([x, 0, z]) rotate([90, 0, 0]) cylinder(r = r, h = t);
}

module usb_plug(l = "all") {   // plug pointing down -z from the origin
    if (l != "body") color([0.85, 0.85, 0.88]) translate([0, 0, -8]) hull() for (x = [-3, 3])
        translate([x, 0, 0]) cylinder(d = 3, h = 8);
    if (l != "metal") color([0.22, 0.22, 0.24]) translate([0, 0, -30]) hull() for (x = [-3.5, 3.5])
        translate([x, 0, 0]) cylinder(d = 7, h = 22);
}

// One layer of the cased tablet, modelled in portrait (USB-C at the bottom),
// in the tablet frame: back face on y = 0, bottom edge on z = 0.
module tablet_layer(l) {
    W = case_short; L = case_long; T = case_thick;
    scr_w = bare_short - 2*bezel;
    scr_l = bare_long  - 2*bezel;
    if (l == "case")   rbox(W, T, L, 12);
    if (l == "screen") translate([-scr_w/2, -T - 0.4, (L - scr_l)/2]) cube([scr_w, 0.5, scr_l]);
    // front camera: middle of a long edge
    if (l == "fcam")   translate([W/2 - (W - bare_short)/2 - bezel/2, -T - 0.5, L/2])
                           rotate([90, 0, 0]) cylinder(d = 6, h = 0.6);
    // rear camera: top-left seen from the back, and its keep-out zone
    if (l == "rcam")   translate([W/2 - 22, 0, L - 22]) rotate([-90, 0, 0]) cylinder(d = 16, h = 2);
    if (l == "rzone")  translate([W/2 - cam_zone, 0.2, L - cam_zone]) cube([cam_zone, 0.6, cam_zone]);
    if (l == "plug")   translate([0, -T/2, 0]) usb_plug();
}

module tablet_portrait(show_plug = true) {
    color(case_col)                tablet_layer("case");
    color(screen_col)              tablet_layer("screen");
    color("white")                 tablet_layer("fcam");
    color([0.05, 0.05, 0.05])      tablet_layer("rcam");
    color([1, 0.15, 0.15, 0.45])   tablet_layer("rzone");
    if (show_plug)                 tablet_layer("plug");
}

module landscape_xform() {   // portrait -> landscape, USB-C on the right edge
    translate([case_long/2, 0, case_short/2]) rotate([0, -90, 0]) children();
}

module landscape2_xform() {  // the other way round: USB-C on the left edge
    translate([-case_long/2, 0, case_short/2]) rotate([0, 90, 0]) children();
}

module tablet_landscape() { landscape_xform() tablet_portrait(); }

module desk(w = 420, d = 340) {
    color([0.90, 0.88, 0.84]) translate([-w/2, -d/2 + 30, -3]) cube([w, d, 3]);
}

module cable_portrait() {
    tip = to_world([0, -case_thick/2, -30]);
    pts = [tip,
           [0, tip[1] + 3, tip[2] - 8],
           [0, y_bp + 2, 3.5],
           [0, y_back + 60, 2]];
    color([0.15, 0.15, 0.17])
        for (i = [0 : len(pts) - 2])
            hull() { translate(pts[i]) sphere(d = 4); translate(pts[i+1]) sphere(d = 4); }
}

module cable_landscape() {
    A = to_world([case_long/2 + 30, -case_thick/2, case_short/2]);
    B = to_world([case_long/2 + 44, -case_thick/2, case_short/2 - 14]);
    pts = [A, B, [B[0] + 4, B[1] + 4, 2], [B[0] + 4, y_back + 60, 2]];
    color([0.15, 0.15, 0.17])
        for (i = [0 : len(pts) - 2])
            hull() { translate(pts[i]) sphere(d = 4); translate(pts[i+1]) sphere(d = 4); }
}

// green box: the clear space kept for the plug
module plug_zone_shape() {
    tablet_frame() translate([-usb_gap/2, -slot_gap, -plug_room]) cube([usb_gap, slot_gap, plug_room]);
}
module plug_zone() { color([0.2, 0.8, 0.35, 0.35]) plug_zone_shape(); }

module label2d(s, size = 7, h = "left") {
    text(s, size = size, font = "Liberation Sans:style=Bold", halign = h, valign = "center");
}

// 2D helpers for the cutaway drawing (world y, z)
function lw(p) = [p[0]*cos(tilt) + p[1]*sin(tilt), floor_z - p[0]*sin(tilt) + p[1]*cos(tilt)];
module seg(a, b, w = 0.9) hull() { translate(a) circle(d = w, $fn = 12); translate(b) circle(d = w, $fn = 12); }
module dim(a, b, tick = 6) {
    d = b - a; t = [-d[1], d[0]] / norm(d) * tick/2;
    seg(a, b); seg(a - t, a + t); seg(b - t, b + t);
}

// Dimension lines and labels for the cutaway, drawn just in front of x = 0
module side_annotations() {
    P0 = [0, floor_z];
    u  = [sin(tilt), cos(tilt)];
    color([0.12, 0.12, 0.15]) translate([9, 0, 0]) rotate([90, 0, 90]) linear_extrude(0.6) {
        // tilt: vertical reference + arc
        seg(P0, P0 + [0, 150], 0.7);
        translate(P0) difference() {
            polygon(concat([[0, 0]], [for (t = [0 : 1 : tilt]) 131 * [sin(t), cos(t)]]));
            polygon(concat([[0, 0]], [for (t = [-1 : 1 : tilt + 1]) 129 * [sin(t), cos(t)]]));
        }
        translate(P0 + 134 * u + [4, 0]) label2d(str(tilt, "° tilt"), 8);
        // slot opening
        dim(lw([0, lip_h + 9]), lw([-slot_gap, lip_h + 9]));
        translate(lw([-slot_gap, lip_h + 9]) + [-5, 3]) label2d(str(slot_gap, " mm slot"), 7, "right");
        // hook height
        translate(lw([-front_d, lip_h]) + [-5, -1]) label2d(str(lip_h, " mm hooks"), 6, "right");
        // plug room, parallel to the plug
        dim(lw([-slot_gap - 13, 0]), lw([-slot_gap - 13, -plug_room]));
        translate(lw([-slot_gap - 13, -plug_room/2]) + [-5, 0]) label2d(str(plug_room, " mm for plug"), 7, "right");
        // cable
        translate([y_back + 10, 14]) label2d("cable out the back", 6);
    }
}


// ==================================================================
//  Output
// ==================================================================

// Preview only: a pre-rendered mesh draws faster and without CSG glitches
stand_stl = "";
half_stl  = "";
test_stl  = "";

module stand_model() { color(stand_col) if (stand_stl != "") import(stand_stl); else stand(); }
module test_model()  { color(stand_col) if (test_stl  != "") import(test_stl);  else test_piece(); }
module left_half()   { intersection() { children(); translate([-500, -500, -50]) cube([500, 1000, 1000]); } }

if (part == "stand") stand();
else if (part == "test") test_piece();
else if (part == "stand_half") left_half() stand();
else if (part == "view_stand") { stand_model(); desk(); }
else if (part == "view_landscape") {
    stand_model(); desk();
    tablet_frame() tablet_landscape();
    cable_landscape();
}
else if (part == "view_portrait") {
    stand_model(); desk();
    tablet_frame() tablet_portrait();
    cable_portrait(); plug_zone();
}
else if (part == "view_side") {
    color(stand_col) if (half_stl != "") import(half_stl); else left_half() stand();
    desk(560, 360);
    color([0.45, 0.46, 0.50]) left_half() tablet_frame() tablet_layer("case");
    color([0.2, 0.8, 0.35, 0.45]) left_half() plug_zone_shape();
    tablet_frame() tablet_layer("plug");
    cable_portrait();
    side_annotations();
}
else if (part == "view_test") {
    test_model();
    // a 120 mm wide slice of the cased tablet seated in the slot
    color(case_col) tablet_frame(test_floor) intersection() {
        rbox(case_long, case_thick, case_short, 12);
        translate([-60, -50, -1]) cube([120, 60, 80]);
    }
}

// Layers for the external preview renderer: -D 'part="layer"' -D 'layer="P_case"'
layer = "";
if (part == "layer") {
    for (t = ["case", "screen", "fcam", "rcam", "rzone", "plug"]) {
        if (layer == str("P_", t))  tablet_frame() tablet_layer(t);
        if (layer == str("L_", t))  tablet_frame() landscape_xform() tablet_layer(t);
        if (layer == str("L2_", t)) tablet_frame() landscape2_xform() tablet_layer(t);
    }
    if (layer == "P_cable")    cable_portrait();
    if (layer == "L_cable")    cable_landscape();
    if (layer == "P_plugzone") plug_zone_shape();
    if (layer == "S_case")     left_half() tablet_frame() tablet_layer("case");
    if (layer == "S_plugzone") left_half() plug_zone_shape();
    if (layer == "S_annot")    side_annotations();
    if (layer == "T_slice")    tablet_frame(test_floor) intersection() {
                                   rbox(case_long, case_thick, case_short, 12);
                                   translate([-35, -50, -1]) cube([70, 60, 56]);
                               }
}
