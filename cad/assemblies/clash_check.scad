// Clash check for the parts drawn so far: what's left after intersecting parts
// that must not overlap. It renders empty when nothing clashes.
// tools/test_parts.py renders it in CI.
//
//   openscad -o clash.stl clash_check.scad   (prints "Current top level object is empty")
//
// Frames: the tub's, with x forward, y left and z up from the tub's underside.
// The pods and hubs are drawn in joint C's frame, z along the axle from the
// hub's outboard face, so place_wheel() turns them onto each axle.

use <../parts/P01_tub/src/P01_tub.scad>
use <../parts/P04_motor_pod/src/P04_motor_pod.scad>
use <../parts/P05_hub/src/P05_hub.scad>
include <../params/twinrover_v1.scad>

// The hub's outboard face is wheel_width / 2 outside the wheel's center line,
// and the axle is wheel_radius - ground_clearance above the tub's underside.
module place_wheel(px, side) {
    mirror([0, side < 0 ? 1 : 0, 0])
        translate([px, track / 2 + wheel_width / 2, wheel_radius - ground_clearance])
            multmatrix([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]]) children();
}

// The test moves the pods this far outboard, into the tub's walls, to show
// that the check can fail.
pod_shift = 0;

AXLES = [for (px = [-wheelbase / 2, wheelbase / 2]) for (side = [-1, 1]) [px, side]];

// The tub against the four pods.
intersection() {
    tub_body();
    union() for (a = AXLES) place_wheel(a[0], a[1]) translate([0, 0, -pod_shift]) pod();
}
// Each pod against its hub, turned to a few angles, since the hub turns.
for (a = AXLES) place_wheel(a[0], a[1]) for (r = [0, 20, 40]) intersection() { rotate(r) hub(); pod(); }
