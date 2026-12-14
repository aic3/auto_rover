// Joint A: P02 lid <-> P01 tub (docs/parts.md). P01 includes this file now, and
// P02 will include it too, so the lid's holes land on the tub's inserts.
//
// Ten M3 x 12 screws go down through the lid into heat-set inserts at the top
// of ten bosses inside the tub's wall. The wall's 3 mm top is the land for the
// TPU gasket that iteration 7 adds (P03). The screws only clamp.
//
// Coordinates: x forward and y left, from the tub's center. Include the
// profile's params, cad/lib/fits.scad and cad/joints/joint_C.scad first.

LID_BOSS_D = 9;
// Boss centers sit against the wall's inner face.
_LID_BOSS_IN = TUB_WALL + LID_BOSS_D / 2 - 0.5;
_LID_X_END = tub[0] / 2 - _LID_BOSS_IN;   // 88 for twinrover_v1
_LID_Y_SIDE = tub[1] / 2 - _LID_BOSS_IN;  // 73
LID_SCREWS = [
    // Four on each end wall's corners and one in its middle. They stay off the
    // side walls, where the pods' flanges are.
    [_LID_X_END, 60], [_LID_X_END, 0], [_LID_X_END, -60],
    [-_LID_X_END, 60], [-_LID_X_END, 0], [-_LID_X_END, -60],
    // Two on each side wall, between the front and rear pods.
    [30, _LID_Y_SIDE], [-30, _LID_Y_SIDE], [30, -_LID_Y_SIDE], [-30, -_LID_Y_SIDE],
];

// Each side boss must stay clear of the pods' flanges, which run from
// wheelbase / 2 - FLANGE_W / 2 to wheelbase / 2 + FLANGE_W / 2 along x.
for (s = LID_SCREWS) if (abs(s[1]) > tub[1] / 2 - LID_BOSS_D - TUB_WALL - FLANGE_T)
    assert(abs(s[0]) + LID_BOSS_D / 2 + 1 <= wheelbase / 2 - FLANGE_W / 2,
           str("lid boss ", s, " hits a pod's flange"));
// The end-wall bosses must stay clear of the floor notches and flanges too.
for (s = LID_SCREWS) if (abs(s[0]) > tub[0] / 2 - LID_BOSS_D - TUB_WALL)
    assert(abs(s[1]) + LID_BOSS_D / 2 + 1 <= tub[1] / 2 - TUB_WALL - FLANGE_T,
           str("lid boss ", s, " hits a pod's flange"));
