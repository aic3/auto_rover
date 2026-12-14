// P01 electronics tub, rA. Joints A, C and the tub floor pattern (docs/parts.md).
//
//   openscad --hardwarnings -o P01_tub_rA_PLA.stl P01_tub.scad
//
// An open box, tub[0] x tub[1] x tub[2] from the profile, 190 x 160 x 50 mm for
// twinrover_v1, with 3 mm walls and floor. Each side wall has two U-slots for
// the P04 pods' necks, open at the bottom, and four countersunk holes for each
// pod's screws (joint C). The floor has a notch under each pod that the pod
// and motor go up through. Ten bosses inside the walls take the lid's inserts
// (joint A), and twelve bosses on the floor take inserts for P18 and P19.
//
// rA is for iteration 1. The ToF pockets (P12), bumper slots (joint H), gland
// bosses (joint B) and the vent (P20) come in later revisions, with the parts
// that use them.
//
// Drawn as printed: open side up, floor on the bed. No supports. The top of
// each pod slot is a 17 mm arch, which prints as a short bridge.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_C.scad>
include <../../../joints/joint_A.scad>
include <../../../joints/tub_floor.scad>

$fn = 64;

CORNER_R = 4;                // outer vertical corners
LID_SCREW_DEPTH = 10;        // below the tub's top: a 6 mm insert, then room for the M3 x 12's tip
POD_X = [-wheelbase / 2, wheelbase / 2];
SIDE_Y = tub[1] / 2;         // the side walls' outer faces are at +-SIDE_Y
WALL_OUT_TO_HUB = WALL_OUT_Z + SIDE_Y;   // from a hub's outboard face to the tub's center line, 119

assert(tub[2] <= 210 && max(tub[0], tub[1]) <= 250 && min(tub[0], tub[1]) <= 210, "the tub doesn't fit the MK3S");

// The rover's v (up from the axle) is z - TUB_BOTTOM_V in the tub, with the
// tub's underside at z = 0.
function tub_z(v) = v - TUB_BOTTOM_V;

module footprint(inset = 0) {
    r = max(CORNER_R - inset, 0.5);
    offset(r = r) offset(delta = -r) square([tub[0] - 2 * inset, tub[1] - 2 * inset], center = true);
}

module shell() {
    difference() {
        linear_extrude(tub[2]) footprint();
        translate([0, 0, TUB_FLOOR]) linear_extrude(tub[2]) footprint(TUB_WALL);
    }
}

module lid_bosses() {
    for (s = LID_SCREWS) translate([s[0], s[1], 0]) cylinder(d = LID_BOSS_D, h = tub[2]);
}

module floor_bosses() {
    for (s = FLOOR_SCREWS) translate([s[0], s[1], 0]) cylinder(d = FLOOR_BOSS_D, h = TUB_FLOOR + FLOOR_BOSS_H);
}

// Everything joint C cuts for one side's pods, drawn for the left wall (+y).
module joint_c_cuts_left() {
    for (px = POD_X) {
        // The neck's slot, through the wall and open at the bottom.
        translate([px, SIDE_Y + 1, tub_z(0)]) rotate([90, 0, 0]) linear_extrude(TUB_WALL + 2) tub_slot_profile();
        // The floor notch, from the wall's inner face toward the center.
        translate([px, WALL_OUT_TO_HUB, -1]) mirror([0, 1, 0]) linear_extrude(TUB_FLOOR + 2) floor_notch_profile();
        // Countersunk holes for the flange's screws, heads flush with the outer face.
        for (s = FLANGE_SCREWS) translate([px + s[0], SIDE_Y, tub_z(s[1])]) rotate([90, 0, 0]) {
            translate([0, 0, -0.01]) cylinder(d1 = 6 + hole_offset, d2 = 0, h = 3 + hole_offset / 2);
            translate([0, 0, -1]) cylinder(d = M3_CLEAR + hole_offset, h = TUB_WALL + 2);
        }
    }
}

module tub_body() {
    difference() {
        union() {
            shell();
            intersection() {
                // Bosses stay inside the outer wall.
                linear_extrude(tub[2]) footprint();
                union() { lid_bosses(); floor_bosses(); }
            }
        }
        joint_c_cuts_left();
        mirror([0, 1, 0]) joint_c_cuts_left();
        // Inserts for the lid's screws, from the top.
        for (s = LID_SCREWS) translate([s[0], s[1], tub[2] - LID_SCREW_DEPTH]) {
            translate([0, 0, LID_SCREW_DEPTH - INSERT_DEPTH]) cylinder(d = insert_bore, h = INSERT_DEPTH + 1);
            cylinder(d = M3_CLEAR + hole_offset, h = LID_SCREW_DEPTH + 1);
        }
        // Inserts for P18 and P19, from the bosses' tops.
        for (s = FLOOR_SCREWS) translate([s[0], s[1], TUB_FLOOR + FLOOR_BOSS_H - INSERT_DEPTH])
            cylinder(d = insert_bore, h = INSERT_DEPTH + 1);
    }
}

if (fits_are_placeholders) echo("P01: fits are placeholders until the coupon is measured");
tub_body();
