// Joint J: the add-ons (P14 to P17) and the P19 electronics plate <-> the P02
// lid's M3 grid (docs/parts.md). P02 and P19 include this file, and the add-ons
// will include it too, so their bases land on the grid. P19 hangs under the lid
// on four grid points, screwed from the top into nuts in its own bosses. It has
// a hole for an add-on's screw at each grid point it covers, apart from its
// mounts and the four over the IMU's posts, (+-10, +-10). It also covers the
// lid's nut pockets, so an add-on's nuts go in before P19.
//
// The lid has an M3 clearance hole every GRID_PITCH mm, with a hex pocket on
// its underside for a captive M3 nut. An add-on's base screws down into the
// nuts from above. A grid point is left out where it would hit a lid screw,
// the service window or the lid's edge.
//
// Coordinates: x forward and y left, from the lid's center. Include the
// profile's params, cad/lib/fits.scad, cad/joints/joint_C.scad and
// cad/joints/joint_A.scad first.

GRID_PITCH = 10;
// An add-on's screw may stand at most this far below the lid's underside.
// The pods' flanges stop 4 mm under the lid, below the 16 grid points at
// |x| = 50 to 80 mm and y = +-70 mm.
GRID_SCREW_BELOW_MAX = 3;
assert(GRID_SCREW_BELOW_MAX <= TUB_TOP_V - FLANGE_TOP_V - 1, "an add-on's screw could reach a pod's flange");
GRID_EDGE = 8;               // no grid point closer than this to the lid's edge
GRID_SCREW_CLEAR = 8;        // or to a lid screw's center
NUT_POCKET_DEPTH = 2.6;

// The service window, over the free bay between the rear motors' ends and
// behind the pack. The P24 service panel covers it, and the e-stop's and the
// kill switch's bodies hang through it. Lid rA has a 30 x 10 mm cable slot at
// (-60, 0) instead, inside the window, so you can cut the window in a printed
// rA with P24's template.
WINDOW_X = [-81, -47];
WINDOW_Y = [-48, 38];

function _clear_of_window(p) =
    p[0] < WINDOW_X[0] - NUT_POCKET_AF / 2 - 1 || p[0] > WINDOW_X[1] + NUT_POCKET_AF / 2 + 1
    || p[1] < WINDOW_Y[0] - NUT_POCKET_AF / 2 - 1 || p[1] > WINDOW_Y[1] + NUT_POCKET_AF / 2 + 1;
for (s = LID_SCREWS)
    assert(s[0] < WINDOW_X[0] - M3_CLEAR / 2 - 4 || s[0] > WINDOW_X[1] + M3_CLEAR / 2 + 4
           || s[1] < WINDOW_Y[0] - M3_CLEAR / 2 - 4 || s[1] > WINDOW_Y[1] + M3_CLEAR / 2 + 4,
           str("the service window is too close to lid screw ", s));
function _clear_of_screws(p) = min([for (s = LID_SCREWS) norm(p - s)]) >= GRID_SCREW_CLEAR;

GRID_POINTS = [
    for (x = [-floor((tub[0] / 2 - GRID_EDGE) / GRID_PITCH) : floor((tub[0] / 2 - GRID_EDGE) / GRID_PITCH)])
        for (y = [-floor((tub[1] / 2 - GRID_EDGE) / GRID_PITCH) : floor((tub[1] / 2 - GRID_EDGE) / GRID_PITCH)])
            let (p = [x * GRID_PITCH, y * GRID_PITCH])
                if (_clear_of_window(p) && _clear_of_screws(p)) p
];

assert(NUT_POCKET_DEPTH <= lid_thickness - 1, "the nut pockets leave less than 1 mm of lid");
assert(GRID_PITCH - (NUT_POCKET_AF + hole_offset) / cos(30) >= 3, "the nut pockets are too close together");
