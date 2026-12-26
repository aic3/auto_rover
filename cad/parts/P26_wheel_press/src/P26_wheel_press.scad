// P26 wheel press, rA. A workshop tool, not part of the rover. Joint D.
//
//   openscad --hardwarnings -D 'piece="stand"' -o P26_stand_rA_PLA.stl P26_wheel_press.scad
//   openscad --hardwarnings -D 'piece="pusher"' -o P26_pusher_rA_PLA.stl P26_wheel_press.scad
//
// It pushes a P05 hub out of its P06 tire. The hub's face flange sits in the
// tire's outboard counterbore and is wider than the tire's bore, so the hub
// can only leave toward its outboard face, and the side ring must come off
// first. The stand is a tube that holds the tire's outboard face while the hub
// drops through it. The pusher is a cup that goes into the tire's bore and
// presses on the rim's open end. Press it down with a vise or a clamp, or tap
// it with a mallet.
//
// Both pieces print open end up, the stand on its foot and the pusher on its
// cap. No supports.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_D.scad>

piece = "stand";             // stand or pusher
$fn = 128;

WALL = 2.4;                  // six perimeters, solid
CLEAR = 1;                   // radial gap to what passes through

// The stand holds the tire's outboard face outside its counterbore, and the
// hub's flange and lugs pass through its bore. Its top is a flange the width
// of the tire's face, with a collar around the tread that centers the tire. Off
// center by more than 1 mm, the hub's flange would land on the stand's edge.
STAND_IN_R = SIDE_R + CLEAR;                     // 46
STAND_OUT_R = STAND_IN_R + WALL;                 // 48.4, the tube
HUB_LEN = SIDE_DEPTH + CENTER_W;                 // 33, flange and rim
STAND_H = HUB_LEN + 7;                           // to the face the tire sits on: the hub drops 33 mm and stops above the bench
COLLAR_IN_R = wheel_radius + 0.5;                // 50.5, around the tread
COLLAR_OUT_R = COLLAR_IN_R + 2;
COLLAR_H = 4;
TOP_T = 3;                                       // the flange the tire sits on
function stand_face_h() = STAND_H;

// The pusher goes into the tire's bore and presses on the rim's end and the
// side ring's bosses. It stands above the tire when the hub is out.
PUSHER_OUT_R = TIRE_IN_R - CLEAR;                // 41
PUSHER_IN_R = PUSHER_OUT_R - WALL;               // 38.6
PUSHER_CAP = 6;                                  // a mallet or a vise jaw presses its middle
PUSHER_H = TIRE_W + 9;                           // 45
function pusher_h() = PUSHER_H;

assert(STAND_IN_R > FLANGE_R && STAND_IN_R > RIM_R + KEY_H, "the hub doesn't pass through the stand");
assert(STAND_IN_R < TIRE_BASE_R, "the stand misses the tire's face");
assert(PUSHER_OUT_R < TIRE_IN_R, "the pusher doesn't fit the tire's bore");
assert(PUSHER_OUT_R > RIM_R - RIM_WALL + 1, "the pusher misses the rim's end");
assert(PUSHER_H >= TIRE_W + 5, "the pusher is too short to push the hub clear of the tire");
assert(FLANGE_R + (COLLAR_IN_R - wheel_radius) < STAND_IN_R, "the collar doesn't center the tire well enough to keep the flange off the stand");

module stand() {
    difference() {
        union() {
            cylinder(r = STAND_OUT_R, h = STAND_H);
            // A 45 degree cone under the top flange, so it prints without supports.
            translate([0, 0, STAND_H - TOP_T - (COLLAR_OUT_R - STAND_OUT_R)])
                cylinder(r1 = STAND_OUT_R, r2 = COLLAR_OUT_R, h = COLLAR_OUT_R - STAND_OUT_R);
            translate([0, 0, STAND_H - TOP_T]) cylinder(r = COLLAR_OUT_R, h = TOP_T + COLLAR_H);
        }
        translate([0, 0, -1]) cylinder(r = STAND_IN_R, h = STAND_H + 2);
        translate([0, 0, STAND_H]) cylinder(r = COLLAR_IN_R, h = COLLAR_H + 1);
    }
}

module pusher() {
    difference() {
        cylinder(r = PUSHER_OUT_R, h = PUSHER_H);
        translate([0, 0, PUSHER_CAP]) cylinder(r = PUSHER_IN_R, h = PUSHER_H);
    }
}

if (piece == "stand") stand();
else if (piece == "pusher") pusher();
else assert(false, str("piece must be stand or pusher, not ", piece));
