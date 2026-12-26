// P25 Pi mount, rA. Joint J (docs/parts.md).
//
//   openscad --hardwarnings -o P25_pi_mount_rA_PLA.stl P25_pi_mount.scad
//
// Holds the Raspberry Pi 5 with its Active Cooler on top of the lid, ahead of
// the lidar mast's place. There's no room for it in the tub: above the pack
// 14 mm are left under P19 (issue 164). On the lid it gets fresh air, and its
// SD card and USB ports stay in reach. The Pi stands on four 6 mm posts, with
// M2.5 x 10 screws from above into nuts in the plate's underside.
//
// Coordinates: the lid's, x forward and y left from its center, z = 0 on the
// lid's top. Drawn as printed, underside on the bed. No supports.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_C.scad>
include <../../../joints/joint_A.scad>
include <../../../joints/joint_J.scad>

$fn = 48;

// The Pi 5: 85 x 56 mm, long side across the rover. Its four holes are 58 x
// 49 mm apart, 3.5 mm in from the edges at the SD card's end, as on every
// full-size Pi since the B+.
PI = [56, 85, 1.6];          // [x, y, board]
PI_AT = [48, 0];             // the board's center
PI_HOLES = [for (x = [-24.5, 24.5]) for (y = [-39, 19]) [PI_AT[0] + x, PI_AT[1] + y]];

PLATE_T = 3;
POST_H = 6;
POST_D = 7;
M25_CLEAR = 2.5;
M25_NUT_AF = 5 + NUT_CLEARANCE;
M25_NUT_T = 2;
M25_SCREW_L = 10;
M25_POCKET = 2.8;            // from the underside, a whole number of 0.2 mm layers
// For tools/test_parts.py, which checks the membranes.
function pi_holes() = PI_HOLES;
function pi_nut_roof_z() = M25_POCKET;
// The screw goes from the board's top through its nut and must not touch the lid.
assert(PI[2] + POST_H + PLATE_T >= M25_SCREW_L, "the Pi's screws reach the lid");
assert(M25_SCREW_L - PI[2] >= POST_H + PLATE_T - M25_POCKET + M25_NUT_T, "the Pi's screws don't reach through their nuts");

// M3 x 8 screws into nuts in the lid's grid pockets, outside the Pi's outline,
// so the mount comes off with the Pi on it. P19's own screws are at (70, +-50).
MOUNTS = [[30, -50], [50, -50], [30, 50], [50, 50]];
MOUNT_SCREW_L = 8;
assert(MOUNT_SCREW_L >= PLATE_T + lid_thickness && MOUNT_SCREW_L - PLATE_T - lid_thickness <= GRID_SCREW_BELOW_MAX,
       "the mount screws are too short or too long");
for (m = MOUNTS) {
    assert(len([for (p = GRID_POINTS) if (p == m) p]) == 1, str("mount ", m, " isn't a lid grid point"));
    assert(abs(m[1]) - 3 >= PI[1] / 2, str("the Pi covers mount ", m));
}
RIM = 9;

module bar(a, b, w) { hull() { translate(a) circle(d = w); translate(b) circle(d = w); } }

module pi_mount() {
    difference() {
        union() {
            // A frame, open in the middle for the air.
            linear_extrude(PLATE_T) {
                bar(PI_HOLES[0], PI_HOLES[1], RIM);
                bar(PI_HOLES[2], PI_HOLES[3], RIM);
                bar(PI_HOLES[0], PI_HOLES[2], RIM);
                bar(PI_HOLES[1], PI_HOLES[3], RIM);
                bar(MOUNTS[0], MOUNTS[1], RIM);
                bar(MOUNTS[2], MOUNTS[3], RIM);
                for (i = [0, 1]) {
                    bar(MOUNTS[i], [MOUNTS[i][0], PI_HOLES[0][1]], RIM);
                    bar(MOUNTS[2 + i], [MOUNTS[2 + i][0], PI_HOLES[1][1]], RIM);
                }
            }
            for (h = PI_HOLES) translate([h[0], h[1], 0]) cylinder(d = POST_D, h = PLATE_T + POST_H);
        }
        for (h = PI_HOLES) translate([h[0], h[1], -1]) {
            // The hole starts above a membrane over the nut's pocket (fits.scad).
            translate([0, 0, 1 + M25_POCKET + NUT_ROOF_MEMBRANE])
                cylinder(d = M25_CLEAR + 0.2 + hole_offset, h = PLATE_T + POST_H);
            cylinder(d = (M25_NUT_AF + hole_offset) / cos(30), h = M25_POCKET + 1, $fn = 6);
        }
        for (m = MOUNTS) translate([m[0], m[1], -1]) cylinder(d = M3_CLEAR + hole_offset, h = PLATE_T + 2);
    }
}

pi_mount();
