// The tub floor's mounting pattern, for P18 (battery tray) (docs/parts.md).
// P01 and P18 include this file. P18 rA covers the whole grid, so P19 hangs
// under the lid instead (issue 164).
//
// Twelve heat-set inserts stand in bosses on the floor, on a 40 x 30 mm grid
// clear of the pods' floor notches. A tray or plate screws down onto any of
// them with M3 x 8 screws.
//
// Coordinates: x forward and y left, from the tub's center. Include the
// profile's params, cad/lib/fits.scad and cad/joints/joint_C.scad first.

FLOOR_BOSS_D = 8;
FLOOR_BOSS_H = 5;            // above the floor's top. The insert goes 6 mm into floor and boss
FLOOR_SCREWS = [for (x = [-40, 0, 40]) for (y = [-45, -15, 15, 45]) [x, y]];

// The bosses stay clear of the floor notches, which start at
// wheelbase / 2 - (FLANGE_W + latch_clearance) / 2 along x.
for (s = FLOOR_SCREWS)
    assert(abs(s[0]) + FLOOR_BOSS_D / 2 + 1 <= wheelbase / 2 - (FLANGE_W + latch_clearance) / 2,
           str("floor boss ", s, " hits a floor notch"));
