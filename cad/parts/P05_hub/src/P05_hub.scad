// P05 dished wheel hub, rA. Joint D (docs/parts.md, cad/joints/joint_D.scad).
//
//   openscad --hardwarnings -o P05_hub_rA_PLA.stl P05_hub.scad
//   openscad --hardwarnings -D 'piece="ring"' -o P05_side_ring_rA_PLA.stl P05_hub.scad
//
// The hub is a cup: the face flange on the outboard side, with the D-bore boss
// in its center, and a rim the tire slides onto. The motor pod (P04) nests
// inside the rim. The side ring screws onto the rim's open end and holds the
// tire. Print the hub face down (dish up) and the ring flat. No supports.
// The set screw is under the access hole in the rim; turn the wheel until the
// tire's hole lines up with it.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_D.scad>

piece = "hub";               // hub or ring
$fn = 96;

BOSS_D = 16;                 // wide enough for a radial M3 insert beside the shaft
SET_SCREW_Z = SIDE_DEPTH + SHAFT_ENGAGE / 2;   // the set screw's height above the face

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
            for (i = [0:RING_SCREWS - 1]) rotate(30 + i * 360 / RING_SCREWS)
                translate([RING_SCREW_R, 0, 0]) cylinder(d = RING_BOSS_D, h = SIDE_DEPTH + rim_len);
            // Shaft boss.
            cylinder(d = BOSS_D, h = SIDE_DEPTH + SHAFT_ENGAGE);
        }
        // D-bore, through the face so the shaft end shows.
        rotate(SET_SCREW_ANGLE) {
            translate([0, 0, -1]) d_shaft_hole(SIDE_DEPTH + SHAFT_ENGAGE + 2);
            // Radial insert for the M3 set screw, onto the flat.
            translate([BOSS_D / 2 - INSERT_DEPTH, 0, SET_SCREW_Z]) rotate([0, 90, 0]) cylinder(d = insert_bore, h = INSERT_DEPTH + 1);
            translate([0, 0, SET_SCREW_Z]) rotate([0, 90, 0]) cylinder(d = M3_CLEAR + hole_offset, h = BOSS_D);
            // Hex key access through the rim.
            translate([0, 0, SET_SCREW_Z]) rotate([0, 90, 0]) cylinder(d = ACCESS_D, h = RIM_R + KEY_H + 1);
        }
        // Inserts in the ring bosses, from the rim's open end.
        for (i = [0:RING_SCREWS - 1]) rotate(30 + i * 360 / RING_SCREWS)
            translate([RING_SCREW_R, 0, SIDE_DEPTH + rim_len - INSERT_DEPTH]) cylinder(d = insert_bore, h = INSERT_DEPTH + 1);
    }
}

module side_ring() {
    difference() {
        cylinder(r = FLANGE_R, h = SIDE_DEPTH);
        translate([0, 0, -1]) cylinder(r = RING_IN_R, h = SIDE_DEPTH + 2);
        for (i = [0:RING_SCREWS - 1]) rotate(30 + i * 360 / RING_SCREWS)
            translate([RING_SCREW_R, 0, -1]) cylinder(d = M3_CLEAR + hole_offset, h = SIDE_DEPTH + 2);
    }
}

if (fits_are_placeholders) echo("P05: fits are placeholders until the coupon is measured");
if (piece == "hub") hub();
else if (piece == "ring") side_ring();
else assert(false, str("piece must be hub or ring, not ", piece));
