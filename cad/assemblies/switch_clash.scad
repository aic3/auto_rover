// Clash check for the switches that hang from the P24 service panel through the
// lid's window into the bay behind the pack: what they overlap among the lid,
// the tub, the rear motors, the battery tray and the packs. It renders empty when
// nothing clashes. It's apart from clash_check.scad so both stay quick, and it
// draws the lid without its grid of holes for the same reason.
//
//   openscad -o clash.stl switch_clash.scad
//
// Frames as in clash_check.scad.

use <../parts/P01_tub/src/P01_tub.scad>
use <../parts/P18_battery_tray/src/P18_battery_tray.scad>
use <../parts/P24_service_panel/src/P24_service_panel.scad>
include <../params/twinrover_v1.scad>
include <../lib/fits.scad>
include <../joints/joint_C.scad>
include <../joints/joint_A.scad>
include <../joints/joint_J.scad>
include <../joints/tub_floor.scad>

// The test moves the switches this far forward, to show that the check can fail.
switch_shift = 0;

// Everything around the bay.
intersection() {
    translate([switch_shift, 0, tub[2] + lid_thickness]) switch_bodies();
    union() {
        tub_body();
        translate([0, 0, TUB_FLOOR + FLOOR_BOSS_H]) { tray(); pack(); }
        translate([0, 0, tub[2]]) linear_extrude(lid_thickness) difference() {
            tub_footprint();
            translate([WINDOW_X[0], WINDOW_Y[0]]) square([WINDOW_X[1] - WINDOW_X[0], WINDOW_Y[1] - WINDOW_Y[0]]);
        }
        // The rear motors, as boxes from the walls in to their encoders' ends.
        for (s = [-1, 1]) translate([-wheelbase / 2 - FLANGE_W / 2, s > 0 ? WALL_OUT_Z + tub[1] / 2 - FLOOR_NOTCH_END_Z : -tub[1] / 2, 0])
            cube([FLANGE_W, tub[1] / 2 - (WALL_OUT_Z + tub[1] / 2 - FLOOR_NOTCH_END_Z), TUB_TOP_V - TUB_BOTTOM_V - 1]);
    }
}
