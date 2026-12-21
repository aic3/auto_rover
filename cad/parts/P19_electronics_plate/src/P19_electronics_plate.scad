// P19 electronics plate, rB. Hangs under the P02 lid from its M3 grid (joint J,
// docs/parts.md).
//
//   openscad --hardwarnings -o P19_electronics_plate_rB_PLA.stl P19_electronics_plate.scad
//
// P18 covers the tub's floor grid, and above the pack only 19 mm is left under
// the lid, so the owner chose on 2026-12-20 to hang the electronics under the
// lid (issue 164). The plate's top face sits flat against the lid's underside.
// Four M3 x 12 screws go down from the lid's top, through its grid holes and
// the plate, into nuts in hex pockets under the plate, so the screws clamp the
// plate to the lid. The plate and its boards lift off with the lid.
//
// The boards hang below the plate. Its holes line up with the lid's grid, and
// grooves on its top face run along each row for up to 40 mm, five holes, laid
// like bricks, so a cable tie can go down one hole, around a board up to 33 mm
// wide, and up another. rA ran each groove the plate's full length, so its
// first 1.2 mm printed as separate 7 mm strips, which peeled off the bed on the
// first print. In rB each row's grooves break every 50 mm, so the first layers
// are one piece. The IMU sits at the plate's center on four posts, held by one
// cable tie. The profile's IMU pose comes from these posts, and an assert keeps
// the two in step.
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
PLATE_X = [-44, 82.5];         // stops short of the lid's cable slot behind and its end bosses ahead
PLATE_Y = 66;                // +-, clear of the side walls' lid bosses and the pods' flanges
PLATE_R = 4;

// The lid grid points the plate screws to. Each has a boss under the plate
// with a hex pocket for an M3 nut. An M3 x 12 screw from the lid's top goes
// through a 0.8 mm washer, the lid's 4 mm and the boss's 6 mm, and ends
// 1.2 mm past the boss, so the nut is fully engaged.
MOUNTS = [[-30, -50], [-30, 50], [70, -50], [70, 50]];
MOUNT_BOSS_D = 10;
MOUNT_BOSS_H = 3;            // under the plate, so the boss is 6 mm in all
MOUNT_SCREW_L = 12;
assert(MOUNT_SCREW_L >= lid_thickness + PLATE_T + MOUNT_BOSS_H, "the mount screws don't reach through the nuts");
assert(PLATE_T + MOUNT_BOSS_H - NUT_POCKET_DEPTH >= 3, "less than 3 mm of plastic above the mount nuts");

GRID_HOLE = M3_CLEAR + hole_offset + 0.2;   // 3.2 mm in PLA: fits a 2.5 mm cable tie as well as an M3 screw
CHANNEL = [3, 1.2];          // [width, depth] of the top face's grooves

// The IMU: the Adafruit 4754 BNO085 board, 25.6 x 22.7 mm from Adafruit's
// listing, 1.6 mm thick. It hangs on four corner posts, components up toward
// the plate, and one cable tie, 5 mm off center between the grid rows, holds it
// against them. L-shaped lips at the corners keep it from sliding.
IMU_BOARD = [25.6, 22.7, 1.6];
IMU_GAP = 0.3;               // around the board, inside the lips
IMU_POST_H = 6;              // clears the STEMMA QT connectors, about 3 mm tall
IMU_POST_D = 4;
IMU_LIP = 1;                 // the lips' wall
IMU_CHIP_H = 0.55;           // the BNO085's center above the board's top face (its package is 1.1 mm tall)
IMU_TIE_SLOT = [2, 5];       // [x, y]
IMU_TIE_X = IMU_BOARD[0] / 2 + IMU_GAP + IMU_LIP + 1.5;
IMU_TIE_Y = GRID_PITCH / 2;  // between grid rows, so the tie keeps clear of the holes at y = 0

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
// Every lid grid point the plate covers gets a hole, so an add-on's screw,
// which may stand 3 mm below the lid (joint J), goes into it. The only points
// left out are those whose hole would cut an IMU post or lip. BLOCKED lists
// them, and docs/parts.md names them.
function hits_imu(p) = abs(p[0]) <= IMU_BOARD[0] / 2 + IMU_GAP + IMU_LIP + GRID_HOLE / 2 + 0.5
                    && abs(p[1]) <= IMU_BOARD[1] / 2 + IMU_GAP + IMU_LIP + GRID_HOLE / 2 + 0.5
                    && (abs(p[0]) >= IMU_BOARD[0] / 2 - IMU_POST_D - GRID_HOLE / 2
                        && abs(p[1]) >= IMU_BOARD[1] / 2 - IMU_POST_D - GRID_HOLE / 2);
function is_mount(p) = len([for (m = MOUNTS) if (m == p) m]) > 0;
EDGE_WALL = 1.2;             // the least plastic between a hole and the plate's edge
COVERED = [for (p = GRID_POINTS) if (in_plate(p, -GRID_HOLE / 2)) p];
// A hole too close to the edge for EDGE_WALL opens into a notch instead.
function notch_dir(p) = p[0] > PLATE_X[1] - GRID_HOLE / 2 - EDGE_WALL ? [1, 0]
                      : p[0] < PLATE_X[0] + GRID_HOLE / 2 + EDGE_WALL ? [-1, 0]
                      : p[1] > PLATE_Y - GRID_HOLE / 2 - EDGE_WALL ? [0, 1]
                      : p[1] < -PLATE_Y + GRID_HOLE / 2 + EDGE_WALL ? [0, -1] : [0, 0];
BLOCKED = [for (p = COVERED) if (hits_imu(p)) p];
HOLES = [for (p = COVERED) if (!hits_imu(p) && !is_mount(p)) p];
assert(len([for (p = HOLES) if (notch_dir(p) == [1, 0]) p]) == len([for (p = HOLES) if (p[0] == 80) p]),
       "the holes at x = 80 mm should open into notches");
assert(BLOCKED == [[-10, -10], [-10, 10], [10, -10], [10, 10]], str("P19 now blocks grid points ", BLOCKED, ": update docs/parts.md"));
function is_hole(p) = len([for (h = HOLES) if (h == p) h]) > 0;
function mod(a, n) = ((a % n) + n) % n;
// The grooves are made of 10 mm segments, each from a hole to the next one in
// +x. In every run of five segments along a row the fifth is left out, so each
// groove spans up to four segments, and the gaps shift two columns from one row
// to the next, like bricks. A segment needs a hole at both ends.
BRICK = 5;
function segment(p) = mod(round(p[0] / GRID_PITCH) + 2 * round(p[1] / GRID_PITCH), BRICK) != BRICK - 1;
GROOVES = [for (p = HOLES) if (segment(p) && is_hole(p + [GRID_PITCH, 0])) p];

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
            for (m = MOUNTS) translate([m[0], m[1], PLATE_T]) cylinder(d = MOUNT_BOSS_D, h = MOUNT_BOSS_H);
        }
        for (p = HOLES) translate([p[0], p[1], -1]) hull() {
            cylinder(d = GRID_HOLE, h = PLATE_T + 2);
            translate(5 * notch_dir(p)) cylinder(d = GRID_HOLE, h = PLATE_T + 2);
        }
        // Grooves on the top face, one 10 mm segment per entry in GROOVES.
        for (p = GROOVES) translate([p[0], p[1] - CHANNEL[0] / 2, -1])
            cube([GRID_PITCH, CHANNEL[0], CHANNEL[1] + 1]);
        // The IMU's tie: a channel between its two slots, off the grid rows.
        translate([-IMU_TIE_X - IMU_TIE_SLOT[0] / 2, IMU_TIE_Y - CHANNEL[0] / 2, -1])
            cube([2 * IMU_TIE_X + IMU_TIE_SLOT[0], CHANNEL[0], CHANNEL[1] + 1]);
        for (sx = [-1, 1]) translate([sx * IMU_TIE_X, IMU_TIE_Y, PLATE_T / 2])
            cube([IMU_TIE_SLOT[0], IMU_TIE_SLOT[1], PLATE_T + 2], center = true);
        // The mount screws' holes, and the nuts' hex pockets in the bosses' ends.
        for (m = MOUNTS) translate([m[0], m[1], 0]) {
            translate([0, 0, -1]) cylinder(d = M3_CLEAR + hole_offset, h = PLATE_T + MOUNT_BOSS_H + 2);
            translate([0, 0, PLATE_T + MOUNT_BOSS_H - NUT_POCKET_DEPTH])
                cylinder(d = (NUT_POCKET_AF + hole_offset) / cos(30), h = NUT_POCKET_DEPTH + 1, $fn = 6);
        }
    }
}

// The IMU board as it hangs, for cad/assemblies/clash_check.scad.
module imu_board() {
    translate([-IMU_BOARD[0] / 2, -IMU_BOARD[1] / 2, PLATE_T + IMU_POST_H]) cube(IMU_BOARD);
}

plate();
