// Joint A: P02 lid <-> P01 tub (docs/parts.md). P01 includes this file now, and
// P02 will include it too, so the lid's holes land on the tub's inserts.
//
// Ten M3 x 12 screws go down through the lid into heat-set inserts at the top
// of ten bosses inside the tub's wall. The wall's 3 mm top is the land for the
// TPU gasket that iteration 7 adds (P03). The screws only clamp.
//
// Coordinates: x forward and y left, from the tub's center. Include the
// profile's params, cad/lib/fits.scad and cad/joints/joint_C.scad first.

// The tub's outline, which the lid matches: tub[0] x tub[1] with
// TUB_CORNER_R outer corners, inset by `inset` on every side.
TUB_CORNER_R = 4;
module tub_footprint(inset = 0) {
    r = max(TUB_CORNER_R - inset, 0.5);
    offset(r = r) offset(delta = -r) square([tub[0] - 2 * inset, tub[1] - 2 * inset], center = true);
}

LID_BOSS_D = 9;
// Boss centers sit against the wall's inner face.
_LID_BOSS_IN = TUB_WALL + LID_BOSS_D / 2 - 0.5;
_LID_X_END = tub[0] / 2 - _LID_BOSS_IN;   // 88 for twinrover_v1
_LID_Y_SIDE = tub[1] / 2 - _LID_BOSS_IN;  // 73
LID_SCREWS = [
    // Three on each end wall. They stay off the side walls, where the pods'
    // flanges are, and inside the floor notches' reach, so each boss stands
    // on the floor.
    [_LID_X_END, 30], [_LID_X_END, 0], [_LID_X_END, -30],
    [-_LID_X_END, 30], [-_LID_X_END, 0], [-_LID_X_END, -30],
    // Two on each side wall, between the front and rear pods.
    [30, _LID_Y_SIDE], [-30, _LID_Y_SIDE], [30, -_LID_Y_SIDE], [-30, -_LID_Y_SIDE],
];

// Each side boss must stay clear of the pods' flanges, which run from
// wheelbase / 2 - FLANGE_W / 2 to wheelbase / 2 + FLANGE_W / 2 along x.
for (s = LID_SCREWS) if (abs(s[1]) > tub[1] / 2 - LID_BOSS_D - TUB_WALL - FLANGE_T)
    assert(abs(s[0]) + LID_BOSS_D / 2 + 1 <= wheelbase / 2 - FLANGE_W / 2,
           str("lid boss ", s, " hits a pod's flange"));
// The end-wall bosses run down to the floor, so they must stay off the floor
// notches, which reach from the side walls to |y| = WALL_OUT_Z + tub[1] / 2 -
// FLOOR_NOTCH_END_Z (37 mm). Otherwise a boss hangs in the air and needs supports.
for (s = LID_SCREWS) if (abs(s[0]) + LID_BOSS_D / 2 + 1 > wheelbase / 2 - (FLANGE_W + latch_clearance) / 2)
    assert(abs(s[1]) + LID_BOSS_D / 2 + 1 <= WALL_OUT_Z + tub[1] / 2 - FLOOR_NOTCH_END_Z,
           str("lid boss ", s, " stands over a floor notch"));

// The screws: M3 x 12 through the lid, the profile's lid_thickness, into an
// insert at the top of each boss. The hole goes deeper than the screw's tip.
LID_SCREW_L = 12;
LID_SCREW_DEPTH = 10;        // the hole's depth below the tub's top
assert(INSERT_DEPTH <= LID_SCREW_DEPTH, "the lid's insert doesn't fit its boss's hole");
assert(LID_SCREW_L - lid_thickness + 1 <= LID_SCREW_DEPTH, "the lid's screws bottom out in their holes");
assert(LID_SCREW_L - lid_thickness >= INSERT_DEPTH - 1, "the lid's screws don't reach through their inserts");
