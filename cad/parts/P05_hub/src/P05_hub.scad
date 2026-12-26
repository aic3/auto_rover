// P05 dished wheel hub, rC. Joint D (docs/parts.md, cad/joints/joint_D.scad).
//
//   openscad --hardwarnings -o P05_hub_rC_PLA.stl P05_hub.scad
//   openscad --hardwarnings -D 'piece="ring"' -o P05_side_ring_rC_PLA.stl P05_hub.scad
//
// The hub is a cup: the face flange on the outboard side, with the D-bore boss
// in its center, and a rim the tire slides onto. The motor pod (P04) nests
// inside the rim. The side ring screws onto the rim's open end and holds the
// tire. Print the hub face down (dish up) and the ring flat. No supports.
// The set screw is under the access hole in the rim; turn the wheel until the
// tire's hole lines up with it. Since rC every screw goes into a captured M3
// nut, not a heat-set insert, so nothing needs a soldering iron.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_D.scad>

piece = "hub";               // hub or ring
$fn = 96;


module d_shaft_hole(h) {
    d = SHAFT_D + hole_offset;
    flat = SHAFT_FLAT + hole_offset;
    intersection() {
        cylinder(d = d, h = h);
        // The flat faces +x. hub() turns it to face the set screw.
        translate([-d / 2, -d / 2, 0]) cube([flat, d, h]);
    }
}

module hub() {
    rim_len = CENTER_W;
    difference() {
        union() {
            // Face flange: sits in the tire's outboard counterbore.
            cylinder(r = FLANGE_R, h = SIDE_DEPTH);
            // Rim, the length of the tire's bore.
            difference() {
                cylinder(r = RIM_R, h = SIDE_DEPTH + rim_len);
                translate([0, 0, SIDE_DEPTH]) cylinder(r = RIM_R - RIM_WALL, h = rim_len + 1);
            }
            // Drive lugs on the rim, into the tire's key slots.
            for (i = [0:KEYS - 1]) rotate(i * 360 / KEYS)
                translate([RIM_R - 0.5, -key_w(i) / 2, SIDE_DEPTH]) cube([KEY_H + 0.5, key_w(i), rim_len]);
            // Bosses inside the rim for the side ring's screws.
            for (a = RING_SCREW_ANGLES) rotate(a)
                translate([RING_SCREW_R, 0, 0]) cylinder(d = RING_BOSS_D, h = SIDE_DEPTH + rim_len);
            // Shaft boss.
            cylinder(d = BOSS_D, h = SIDE_DEPTH + SHAFT_ENGAGE);
        }
        // D-bore, through the face so the shaft end shows.
        rotate(SET_SCREW_ANGLE) {
            translate([0, 0, -1]) d_shaft_hole(SIDE_DEPTH + SHAFT_ENGAGE + 2);
            // Radial hole for the M3 set screw, onto the flat.
            translate([0, 0, SET_SCREW_Z]) rotate([0, 90, 0]) cylinder(d = M3_CLEAR + hole_offset, h = BOSS_D);
            // The set screw's nut drops into a slot from the boss's top, the
            // side the pod faces, and stops on a corner, centered on the screw.
            translate([SET_NUT_X, -NUT_SLOT_W / 2, SET_SCREW_Z - NUT_CORNERS / 2])
                cube([NUT_SLOT_T, NUT_SLOT_W, SIDE_DEPTH + SHAFT_ENGAGE - SET_SCREW_Z + NUT_CORNERS / 2 + 1]);
            // Hex key access through the rim, from the boss's surface out.
            translate([BOSS_D / 2, 0, SET_SCREW_Z]) rotate([0, 90, 0]) cylinder(d = ACCESS_D, h = RIM_R + KEY_H + 1 - BOSS_D / 2);
        }
        // The ring screws' holes, from the rim's open end, and a pocket in each
        // boss for its nut. The nut slides in from the cup's inside and stops on
        // a corner, centered on the screw. Tightening pulls it toward the ring,
        // so the 1.2 mm of plastic above it is pressed, not pulled.
        top = SIDE_DEPTH + rim_len;
        for (a = RING_SCREW_ANGLES) rotate(a) {
            translate([RING_SCREW_R, 0, top - (RING_SCREW_L - SIDE_DEPTH) - 1.5])
                cylinder(d = M3_CLEAR + hole_offset, h = RING_SCREW_L - SIDE_DEPTH + 2.5);
            translate([RING_SCREW_R - RING_BOSS_D, -NUT_SLOT_W / 2, top - RING_NUT_ROOF - NUT_SLOT_T])
                cube([RING_BOSS_D + NUT_CORNERS / 2, NUT_SLOT_W, NUT_SLOT_T]);
        }
    }
}

module side_ring() {
    difference() {
        cylinder(r = RING_R, h = SIDE_DEPTH);
        translate([0, 0, -1]) cylinder(r = RING_IN_R, h = SIDE_DEPTH + 2);
        for (a = RING_SCREW_ANGLES) rotate(a)
            translate([RING_SCREW_R, 0, -1]) cylinder(d = M3_CLEAR + hole_offset, h = SIDE_DEPTH + 2);
    }
}

if (fits_are_placeholders) echo("P05: fits are placeholders until the coupon is measured");
if (piece == "hub") hub();
else if (piece == "ring") side_ring();
else assert(false, str("piece must be hub or ring, not ", piece));
