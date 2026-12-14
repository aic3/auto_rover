// P02 lid deck, rA. Joints A and J (docs/parts.md).
//
//   openscad --hardwarnings -o P02_lid_deck_rA_PLA.stl P02_lid_deck.scad
//
// A flat plate the size of the tub's top, tub[0] x tub[1] mm and the profile's
// lid_thickness, 190 x 160 x 4 mm for twinrover_v1. Ten M3 holes line up with
// the tub's lid inserts (joint A). An M3 grid at 10 mm pitch, with captive nut
// pockets underneath, takes the add-ons (joint J). A slot lets their cables
// into the tub.
//
// rA is for iteration 1. The mast socket (joint F, iteration 2), the shell's
// latch bosses and locating pins (joint E, iteration 4) and the gasket groove
// (joint A's P03, iteration 7) come in later revisions.
//
// Drawn as printed: the deck's top face on the bed, underside up, so the nut
// pockets open upward. No supports. Flip it over to fit it.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_C.scad>
include <../../../joints/joint_A.scad>
include <../../../joints/joint_J.scad>

$fn = 32;

CORNER_R = 4;                // matches the tub's outer corners

module footprint() {
    offset(r = CORNER_R) offset(delta = -CORNER_R) square([tub[0], tub[1]], center = true);
}

module stadium(size) {
    hull() for (sx = [-1, 1]) translate([sx * (size[0] - size[1]) / 2, 0]) circle(d = size[1]);
}

// As fitted: the underside at z = 0, the top at z = lid_thickness.
module lid() {
    difference() {
        linear_extrude(lid_thickness) footprint();
        // Joint A: clearance holes for the M3 x 12 screws into the tub's inserts.
        for (s = LID_SCREWS) translate([s[0], s[1], -1]) cylinder(d = M3_CLEAR + hole_offset, h = lid_thickness + 2);
        // Joint J: the grid's holes, and the captive nut pockets underneath.
        for (p = GRID_POINTS) translate([p[0], p[1], 0]) {
            translate([0, 0, -1]) cylinder(d = M3_CLEAR + hole_offset, h = lid_thickness + 2);
            translate([0, 0, -1]) cylinder(d = (NUT_POCKET_AF + hole_offset) / cos(30), h = NUT_POCKET_DEPTH + 1, $fn = 6);
        }
        // The cable slot.
        translate([CABLE_SLOT_AT[0], CABLE_SLOT_AT[1], -1]) linear_extrude(lid_thickness + 2) stadium(CABLE_SLOT);
    }
}

if (fits_are_placeholders) echo("P02: fits are placeholders until the coupon is measured");
echo(str("P02: ", len(GRID_POINTS), " grid points"));
// Turn it over, so the deck's top face sits on the bed.
translate([0, 0, lid_thickness]) mirror([0, 0, 1]) lid();
