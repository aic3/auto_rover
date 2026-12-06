// P06 tire, rA. Joint D (docs/parts.md, cad/joints/joint_D.scad).
//
//   openscad --hardwarnings -o P06_tire_rA_PLA.stl P06_tire.scad
//
// Drawn for the profile's flexible material. In PLA (ADR 0009) it's a rigid
// ring: six key slots in the bore take the hub's lugs with latch_clearance
// (one is wider, so it goes on one way), a hole lines up with the hub's set screw,
// and two grooves in the tread take 3 mm O-rings if the tire slips. Print it
// flat on its side, no supports.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_D.scad>

$fn = 128;

assert(flexible_material == "PLA",
       str("P06 rA is drawn for PLA (ADR 0009); the ", flexible_material, " tire needs key_clearance and is still to draw"));

TREAD_LUGS = 18;
TREAD_LUG_W = 6;             // along the circumference, at the tread
ORING_D = 3;                 // groove for a 3 mm cord O-ring
ORING_OFFSET = 9;            // groove centers, from the tire's center plane

module tire() {
    slot_h = KEY_H + latch_clearance / 2;
    difference() {
        union() {
            cylinder(r = TIRE_BASE_R, h = TIRE_W);
            // Transverse lugs, the full width.
            for (i = [0:TREAD_LUGS - 1]) rotate(i * 360 / TREAD_LUGS)
                translate([TIRE_BASE_R - 1, -TREAD_LUG_W / 2, 0]) cube([TREAD_H + 1, TREAD_LUG_W, TIRE_W]);
        }
        // Bore, and the counterbores the hub's flange and side ring sit in.
        translate([0, 0, -1]) cylinder(r = TIRE_IN_R, h = TIRE_W + 2);
        translate([0, 0, -1]) cylinder(r = SIDE_R, h = SIDE_DEPTH + 1);
        translate([0, 0, TIRE_W - SIDE_DEPTH]) cylinder(r = SIDE_R, h = SIDE_DEPTH + 1);
        // Key slots for the hub's lugs.
        for (i = [0:KEYS - 1]) rotate(i * 360 / KEYS)
            translate([TIRE_IN_R - 1, -(key_w(i) + latch_clearance) / 2, -1]) cube([slot_h + 1, key_w(i) + latch_clearance, TIRE_W + 2]);
        // Hex key access to the hub's set screw, on the hub's hole when the index keys line up.
        rotate(SET_SCREW_ANGLE) translate([0, 0, SIDE_DEPTH + SHAFT_ENGAGE / 2]) rotate([0, 90, 0])
            cylinder(d = ACCESS_D, h = wheel_radius + 1);
        // O-ring grooves, cut through the lugs and 1 mm into the base.
        for (z = [TIRE_W / 2 - ORING_OFFSET, TIRE_W / 2 + ORING_OFFSET])
            translate([0, 0, z - ORING_D / 2]) difference() {
                cylinder(r = wheel_radius + 1, h = ORING_D);
                translate([0, 0, -1]) cylinder(r = TIRE_BASE_R - 1, h = ORING_D + 2);
            }
    }
}

if (fits_are_placeholders) echo("P06: fits are placeholders until the coupon is measured");
tire();
