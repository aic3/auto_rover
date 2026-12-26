// Joint C: P04 motor pod <-> P01 tub (docs/parts.md). P04 includes this file
// and P01 both include it, so the two sides of the joint can't drift.
//
// The pod is a sleeve around the gearmotor's gearbox. Its nose nests inside the
// P05 hub, and its neck passes through a U-shaped slot in the tub's side wall,
// open at the bottom. The slot's sides carry the motor's torque, and its round
// top carries the wheel's load, since the ground pushes the wheel up. A flange
// inside the tub covers the slot, and four countersunk M3 screws go through the
// wall from outside into nuts in pockets in the flange's inner face. Pod rB has
// heat-set inserts in the same places. The screws only clamp.
// They carry a load only while you hold the rover up by its body.
//
// The pod goes in from below, with its motor fastened in it. The tub's floor
// has a notch under each pod, as wide as the flange, from the wall's inner face
// to past the motor's encoder. The motor can hangs through it.
//
// Coordinates: z runs along the axle from the hub's outboard face (z = 0) in
// toward the tub. v is up from the axle. x is along the rover, forward.
//
// Include the profile's params and cad/lib/fits.scad first.

// The tub's side wall. Its outer face sits wheel_width/2 + 3 mm in from the
// wheel's center plane, so the tire clears it by 3 mm.
WALL_OUT_Z = track / 2 + wheel_width / 2 - tub[1] / 2;   // 39 for twinrover_v1
TUB_WALL = 3;                                            // P01's walls
TUB_BOTTOM_V = ground_clearance - wheel_radius;          // the tub's underside, -10
TUB_FLOOR = 3;                                           // P01's floor
TUB_TOP_V = TUB_BOTTOM_V + tub[2];                       // 40

// The pod's cross-section: a U with a round top and a flat bottom. The tub's
// slot is the same U, latch_clearance wider.
POD_R = 17;
POD_BOTTOM_V = -15;          // 5 mm below the tub, 35 mm above the ground

module pod_profile(grow = 0) {
    intersection() {
        hull() {
            circle(r = POD_R + grow);
            translate([-POD_R - grow, -POD_R - grow]) square([2 * (POD_R + grow), POD_R + grow]);
        }
        translate([-POD_R - grow - 1, POD_BOTTOM_V - grow]) square([2 * (POD_R + grow) + 2, 2 * (POD_R + grow) + 2]);
    }
}

// The slot P01 cuts in its side wall for one pod, open at the bottom.
module tub_slot_profile() {
    pod_profile(grow = latch_clearance / 2);
    translate([-POD_R - latch_clearance / 2, POD_BOTTOM_V - 10]) square([2 * POD_R + latch_clearance, 10]);
}

// The flange, against the wall's inner face. It stays above the tub's floor,
// except where the neck passes through it.
FLANGE_W = 41.8;             // along x, centered on the axle
FLANGE_T = 8;
FLANGE_BOTTOM_V = TUB_BOTTOM_V + TUB_FLOOR;              // -7
FLANGE_TOP_V = 36;
FLANGE_SCREWS = [[-14, 19], [14, 19], [-14, 31], [14, 31]]; // [x, v]: M3 x 8 countersunk, from outside the tub

// The floor notch under one pod, in the floor's plane: x along the rover, and
// z along the axle from the wall's inner face. FLOOR_NOTCH_END_Z is from the
// hub's face, like every z here. P04 checks that the motor ends inside it.
FLOOR_NOTCH_END_Z = 82;

module floor_notch_profile() {
    translate([-(FLANGE_W + latch_clearance) / 2, WALL_OUT_Z + TUB_WALL])
        square([FLANGE_W + latch_clearance, FLOOR_NOTCH_END_Z - WALL_OUT_Z - TUB_WALL]);
}

module flange_profile() {
    translate([-FLANGE_W / 2, FLANGE_BOTTOM_V]) square([FLANGE_W, FLANGE_TOP_V - FLANGE_BOTTOM_V]);
    pod_profile();
}

// The front pods' floor notches, wheelbase / 2 ahead of center, end at least
// 1 mm short of the tub's front wall inside, so P01 keeps a floor edge there.
// The rear ones match.
assert(wheelbase / 2 + (FLANGE_W + latch_clearance) / 2 <= tub[0] / 2 - TUB_WALL - 1, "the floor notch reaches the tub's end wall");
assert(FLANGE_TOP_V < TUB_TOP_V - 2, "the flange is taller than the tub");
// An M3 x 8 screw through the 3 mm wall goes 5 mm into the flange, so the nut's
// far side may be at most that deep.
FLANGE_NUT_ROOF = 2.6;       // plastic between the nut and the wall
assert(FLANGE_NUT_ROOF + M3_NUT_T <= 8 - TUB_WALL, "joint C's screws don't reach through their nuts");
for (s = FLANGE_SCREWS)
    assert(abs(s[0]) + NUT_POCKET_CORNERS / 2 + 1.5 <= FLANGE_W / 2 && s[1] + NUT_POCKET_AF / 2 + 1.5 <= FLANGE_TOP_V
           && norm(s) > POD_R + NUT_POCKET_CORNERS / 2 + 1,
           str("flange screw ", s, " is too close to an edge or to the neck"));
