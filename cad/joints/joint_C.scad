// Joint C: P04 motor pod <-> P01 tub (docs/parts.md). P04 includes this file
// now, and P01 will include it too, so the two sides of the joint can't drift.
//
// The pod is a sleeve around the gearmotor's gearbox. Its nose nests inside the
// P05 hub, and its neck passes through a U-shaped slot in the tub's side wall,
// open at the bottom. The slot's sides carry the wheel's load and the motor's
// torque. A flange inside the tub covers the slot, and four countersunk M3
// screws go through the wall from outside into heat-set inserts in the flange.
// The screws only clamp.
//
// Coordinates: z runs along the axle from the hub's outboard face (z = 0) in
// toward the tub. v is up from the axle. x is along the rover, forward.
//
// Include the profile's params, cad/lib/fits.scad and cad/joints/joint_D.scad first.

// The tub's side wall. Its outer face sits wheel_width/2 + 3 mm in from the
// wheel's center plane, so the tire clears it by 3 mm.
WALL_OUT_Z = track / 2 + wheel_width / 2 - tub[1] / 2;   // 39 for twinrover_v1
TUB_WALL = 3;                                            // PROPOSED, P01 isn't drawn yet
TUB_BOTTOM_V = ground_clearance - wheel_radius;          // the tub's underside, -10
TUB_FLOOR = 3;                                           // PROPOSED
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
FLANGE_W = 42;               // along x. The front pods sit 70 mm ahead of center, so 21 mm puts the flange 2 mm short of the tub's 92 mm inner end
FLANGE_T = 8;
FLANGE_BOTTOM_V = TUB_BOTTOM_V + TUB_FLOOR;              // -7
FLANGE_TOP_V = 36;
FLANGE_SCREWS = [[-14, 19], [14, 19], [-14, 31], [14, 31]]; // [x, v]: M3 x 8 countersunk, from outside the tub

module flange_profile() {
    translate([-FLANGE_W / 2, FLANGE_BOTTOM_V]) square([FLANGE_W, FLANGE_TOP_V - FLANGE_BOTTOM_V]);
    pod_profile();
}

// The pod has to clear what turns inside the hub: the side ring's bore and the
// bosses for its screws.
assert(norm([POD_R, POD_BOTTOM_V]) < RING_IN_R - 2 && norm([POD_R, POD_BOTTOM_V]) < RING_SCREW_R - RING_BOSS_D / 2 - 2,
       "the pod rubs on the hub");
assert(FLANGE_TOP_V < TUB_TOP_V - 2, "the flange is taller than the tub");
for (s = FLANGE_SCREWS)
    assert(abs(s[0]) + insert_bore / 2 + 1.5 <= FLANGE_W / 2 && s[1] + insert_bore / 2 + 1.5 <= FLANGE_TOP_V
           && norm(s) > POD_R + insert_bore / 2 + 1,
           str("flange screw ", s, " is too close to an edge or to the neck"));
