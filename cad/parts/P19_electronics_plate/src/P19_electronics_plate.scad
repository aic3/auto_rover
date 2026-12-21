// P19 electronics plate, rA. Hangs under the P02 lid from its M3 grid (joint J,
// docs/parts.md).
//
//   openscad --hardwarnings -o P19_electronics_plate_rA_PLA.stl P19_electronics_plate.scad
//
// P18 covers the tub's floor grid, and above the pack only 19 mm is left under
// the lid, so the owner chose on 2026-12-20 to hang the electronics under the
// lid (issue 164). The plate's top face sits flat against the lid's underside.
// Four countersunk M3 screws come up through it into the lid's captive nuts,
// so the plate and its boards lift off with the lid.
//
// The boards hang below the plate. Its holes line up with the lid's grid, and
// a shallow channel on its top face runs along each row of holes, so a cable
// tie can go down one hole, around a board or standoff, and up another. The
// IMU sits at the plate's center on four posts, held by one cable tie. The
// profile's IMU pose comes from these posts, and an assert keeps the two in step.
//
// Room below the plate: 14 mm over the pack and its straps, and 24 mm over the
// front pods' motors, from x = 49 mm forward.
//
// Coordinates: the lid's, x forward and y left from its center. Drawn as
// printed: the top face (against the lid) on the bed at z = 0, the board side
// up. No supports. In the rover, z here is tub[2] - z in the tub's frame.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_C.scad>
include <../../../joints/joint_A.scad>
include <../../../joints/joint_J.scad>

$fn = 48;

PLATE_T = 3;
PLATE_X = [-42, 82];         // stops short of the lid's cable slot behind and its end bosses ahead
PLATE_Y = 66;                // +-, clear of the side walls' lid bosses and the pods' flanges
PLATE_R = 4;

// The lid grid points the plate screws to, with M3 x 6 countersunk screws
// into the lid's captive nuts.
MOUNTS = [[-30, -50], [-30, 50], [70, -50], [70, 50]];

GRID_HOLE = M3_CLEAR + hole_offset + 0.2;   // fits a 2.5 mm cable tie as well as an M3 screw
CHANNEL = [3, 1.2];          // [width, depth] of the top face's channels

// The IMU: the Adafruit 4754 BNO085 board, 25.6 x 22.7 mm from Adafruit's
// listing, 1.6 mm thick. It hangs on four corner posts, components up toward
// the plate, and one cable tie across its middle holds it against them. L-shaped
// lips at the corners keep it from sliding.
IMU_BOARD = [25.6, 22.7, 1.6];
IMU_GAP = 0.3;               // around the board, inside the lips
IMU_POST_H = 6;              // clears the STEMMA QT connectors, about 3 mm tall
IMU_POST_D = 4;
IMU_LIP = 1;                 // the lips' wall
IMU_CHIP_H = 0.55;           // the BNO085's center above the board's top face (its package is 1.1 mm tall)
IMU_TIE_SLOT = [2, 5];       // [x, y]
IMU_TIE_X = IMU_BOARD[0] / 2 + IMU_GAP + IMU_LIP + 1.5;

// The IMU's center in base_link, from the posts. v (up from the axle) is the
// tub's z plus TUB_BOTTOM_V.
IMU_V = tub[2] - PLATE_T - IMU_POST_H + IMU_CHIP_H + TUB_BOTTOM_V;   // 31.55

assert(abs(sensor_imu_xyz[0]) < 0.5 && abs(sensor_imu_xyz[1]) < 0.5 && abs(sensor_imu_xyz[2] - IMU_V) < 0.5,
       str("the profile's IMU pose ", sensor_imu_xyz, " doesn't match P19's posts at [0, 0, ", IMU_V, "]"));
assert(sensor_imu_rpy == [0, 0, 0], "P19 holds the IMU flat, components up");
for (m = MOUNTS) assert(len([for (p = GRID_POINTS) if (p == m) p]) == 1, str("mount ", m, " isn't a lid grid point"));
// Clear of the lid's cable slot, end bosses and side bosses, and the pods' flanges.
assert(CABLE_SLOT_AT[0] + CABLE_SLOT[0] / 2 + 1 <= PLATE_X[0],
       "the plate covers the lid's cable slot");
for (s = LID_SCREWS)
    assert(s[0] - LID_BOSS_D / 2 >= PLATE_X[1] + 1 || s[0] + LID_BOSS_D / 2 <= PLATE_X[0] - 1
           || abs(s[1]) - LID_BOSS_D / 2 >= PLATE_Y + 1, str("the plate reaches lid boss ", s));
assert(PLATE_Y + 1 <= tub[1] / 2 - TUB_WALL - FLANGE_T, "the plate reaches a pod's flange");

function in_plate(p, inset) = p[0] >= PLATE_X[0] + inset && p[0] <= PLATE_X[1] - inset && abs(p[1]) <= PLATE_Y - inset;
function in_imu_zone(p) = abs(p[0]) <= IMU_TIE_X + 4 && abs(p[1]) <= IMU_BOARD[1] / 2 + 4;
HOLES = [for (p = GRID_POINTS) if (in_plate(p, 5) && !in_imu_zone(p) && len([for (m = MOUNTS) if (m == p) m]) == 0) p];
ROWS = [for (y = [-PLATE_Y + 5 : GRID_PITCH : PLATE_Y - 5]) if (len([for (p = HOLES) if (p[1] == round(y / 10) * 10) p]) > 0) round(y / 10) * 10];

module outline() {
    translate([PLATE_X[0] + PLATE_R, -PLATE_Y + PLATE_R])
        offset(PLATE_R) square([PLATE_X[1] - PLATE_X[0] - 2 * PLATE_R, 2 * PLATE_Y - 2 * PLATE_R]);
}

IMU_CORNERS = [for (sx = [-1, 1]) for (sy = [-1, 1]) [sx, sy]];

module imu_mount() {
    for (c = IMU_CORNERS) {
        corner = [c[0] * (IMU_BOARD[0] / 2 - IMU_POST_D / 2 + 0.5), c[1] * (IMU_BOARD[1] / 2 - IMU_POST_D / 2 + 0.5)];
        translate([corner[0], corner[1], PLATE_T]) cylinder(d = IMU_POST_D, h = IMU_POST_H);
        // An L-shaped lip outside the board's corner, 1.6 mm past the post.
        edge = [c[0] * (IMU_BOARD[0] / 2 + IMU_GAP), c[1] * (IMU_BOARD[1] / 2 + IMU_GAP)];
        translate([0, 0, PLATE_T]) linear_extrude(IMU_POST_H + IMU_BOARD[2]) {
            translate([min(edge[0], edge[0] + c[0] * IMU_LIP), min(edge[1] - c[1] * 6, edge[1] + c[1] * IMU_LIP)])
                square([IMU_LIP, 6 + IMU_LIP]);
            translate([min(edge[0] - c[0] * 6, edge[0] + c[0] * IMU_LIP), min(edge[1], edge[1] + c[1] * IMU_LIP)])
                square([6 + IMU_LIP, IMU_LIP]);
        }
    }
}

module plate() {
    difference() {
        union() {
            linear_extrude(PLATE_T) outline();
            imu_mount();
        }
        for (p = HOLES) translate([p[0], p[1], -1]) cylinder(d = GRID_HOLE, h = PLATE_T + 2);
        // Channels on the top face, along each row of holes and through the IMU's tie slots.
        for (y = concat(ROWS, [0])) translate([PLATE_X[0] - 1, y - CHANNEL[0] / 2, -1])
            cube([PLATE_X[1] - PLATE_X[0] + 2, CHANNEL[0], CHANNEL[1] + 1]);
        for (sx = [-1, 1]) translate([sx * IMU_TIE_X, 0, PLATE_T / 2])
            cube([IMU_TIE_SLOT[0], IMU_TIE_SLOT[1], PLATE_T + 2], center = true);
        // Countersunk screws up into the lid's nuts, heads flush with the board side.
        for (m = MOUNTS) translate([m[0], m[1], PLATE_T]) mirror([0, 0, 1]) countersunk_m3(PLATE_T);
    }
}

// The IMU board as it hangs, for cad/assemblies/clash_check.scad.
module imu_board() {
    translate([-IMU_BOARD[0] / 2, -IMU_BOARD[1] / 2, PLATE_T + IMU_POST_H]) cube(IMU_BOARD);
}

plate();
