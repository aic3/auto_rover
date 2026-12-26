// Joint D: P05 hub <-> gearmotor shaft, and P06 tire <-> P05 hub (docs/parts.md).
// Both parts include this file, so the two sides of the joint can't drift apart.
//
// The tire is a ring on the hub's rim. Six hub lugs fill six key slots in the
// tire and carry the drive torque. The hub's face flange and a screwed-on side
// ring sit in counterbores on the tire's two sides and hold it on. The screws
// only clamp: the lugs carry the load.
//
// Include the profile's params and cad/lib/fits.scad first.

// Gearmotor shaft. PLACEHOLDER: a 4 mm D-shaft with the flat 0.5 mm deep is
// common on JGA25-370 gearmotors. Measure ours and replace these.
SHAFT_D = 4.0;
SHAFT_FLAT = 3.5;            // across the flat
SHAFT_ENGAGE = 12;           // shaft length inside the hub boss
BOSS_D = 18;                 // the hub's shaft boss, wide enough for the set screw's nut slot beside the shaft

// Tire ring, in mm. The tread's outer radius is the profile's wheel_radius.
TREAD_H = 3;                                // lug height above the tire's base
TIRE_BASE_R = wheel_radius - TREAD_H;       // 47 for twinrover_v1
TIRE_IN_R = TIRE_BASE_R - 5;                // the ring's bore, 42
SIDE_R = TIRE_IN_R + 3;                     // outboard counterbore radius, for the hub's flange, 45
// The inboard counterbore and the side ring are 1 mm larger, so a tire put on
// flipped won't take the ring.
RING_SIDE_R = SIDE_R + 1;                   // 46
SIDE_DEPTH = 3;                             // counterbore depth, and flange and ring thickness
TIRE_W = wheel_width;                       // 36
CENTER_W = TIRE_W - 2 * SIDE_DEPTH;         // the bore's length between counterbores, 30

// Drive keys: lugs on the hub's rim, slots in the tire's bore.
KEYS = 6;
KEY_W = 4.0;                 // lug width, as on the coupon's loose hub lug
KEY_H = 2.0;                 // lug height above the rim
INDEX_KEY_W = 6.0;           // the lug at 0 degrees is wider, so the tire goes on one way only
function key_w(i) = i == 0 ? INDEX_KEY_W : KEY_W;

// The set screw is reached with a hex key through a hole in the tire and the
// rim, between two keys and two tread lugs.
SET_SCREW_ANGLE = 30;
SET_SCREW_Z = SIDE_DEPTH + SHAFT_ENGAGE / 2; // above the hub's face, 9
ACCESS_D = 6;
SET_SCREW_L = 8;             // M3 x 8 cup point

// Captured M3 nuts, from cad/lib/fits.scad. Since rC the hub has nut slots
// instead of heat-set inserts, so it needs no heat. A nut slides into its slot
// with its flats against the slot's sides, so it can't turn, and it stops on a
// corner, centered on its screw.
NUT_SLOT_W = M3_NUT_AF + NUT_CLEARANCE;
NUT_SLOT_T = M3_NUT_T + NUT_CLEARANCE;
NUT_CORNERS = NUT_SLOT_W / cos(30);
SET_NUT_X = 3.4;             // the set screw's nut slot, its inner face from the shaft's axis
FLAT_X = SHAFT_FLAT - SHAFT_D / 2;          // the shaft's flat from its axis, 1.5

// The hub's rim and its side ring.
RIM_R = TIRE_IN_R - latch_clearance / 2;    // the tire slides on with latch_clearance on the diameter
RIM_WALL = 3;
FLANGE_R = SIDE_R - latch_clearance / 2;    // face flange, inside the outboard counterbore
RING_R = RING_SIDE_R - latch_clearance / 2; // side ring, inside the inboard counterbore
RING_IN_R = 33;                             // the pod passes through the side ring
RING_SCREWS = 3;
RING_SCREW_R = 37;                          // bosses inside the rim take the ring's screws
RING_SCREW_ANGLES = [90, 210, 330];         // clear of the set screw at SET_SCREW_ANGLE
RING_BOSS_D = 9;
RING_SCREW_HEAD = 1.65;                     // M3 button head. A 3 mm socket head would rub the tub wall (joint C)
RING_SCREW_L = 8;
RING_NUT_ROOF = 1.2;                        // plastic between a ring screw's nut and the rim's open end

// Each ring screw boss must join the rim's inner wall without breaking
// through its outer face, and its screw must land on the ring.
assert(RING_SCREW_R + RING_BOSS_D / 2 > RIM_R - RIM_WALL && RING_SCREW_R + RING_BOSS_D / 2 < RIM_R,
       "the ring screw bosses don't join the rim");
assert(RING_SCREW_R - (M3_CLEAR + hole_offset) / 2 > RING_IN_R && RING_SCREW_R + (M3_CLEAR + hole_offset) / 2 < RING_R,
       "the ring screws miss the side ring");

// The set screw's nut: plastic on each side of it, and the screw long enough to
// pass all the way through it while its tip bears on the shaft's flat. The
// screw pushes the nut outward, so the wall outside the slot takes that load.
assert(SET_NUT_X - FLAT_X >= 1.5, "less than 1.5 mm of plastic between the shaft's flat and the nut slot");
assert(FLAT_X + SET_SCREW_L >= SET_NUT_X + NUT_SLOT_T, "the set screw doesn't reach through its nut");
// The boss is round, so the wall is thinnest at the slot's edges: 2.4 mm there
// and 2.9 mm on the screw's axis.
assert(sqrt(pow(BOSS_D / 2, 2) - pow(NUT_SLOT_W / 2, 2)) - (SET_NUT_X + NUT_SLOT_T) >= 2.3,
       "less than 2.3 mm of plastic outside the set screw's nut");
assert(sqrt(pow(BOSS_D / 2, 2) - pow(SET_NUT_X + NUT_SLOT_T, 2)) - NUT_SLOT_W / 2 >= 1.5,
       "less than 1.5 mm of plastic beside the set screw's nut");
// The ring screws' nuts: each screw passes through its nut, and the pocket
// stays inside its boss and the rim.
assert(RING_SCREW_L - SIDE_DEPTH >= RING_NUT_ROOF + NUT_SLOT_T, "the ring screws don't reach through their nuts");
assert(RING_SCREW_R + NUT_CORNERS / 2 <= RIM_R - 1.2, "the ring nut pockets break through the rim");
assert(RING_BOSS_D / 2 - NUT_SLOT_W / 2 >= 1.5, "less than 1.5 mm of plastic beside the ring nuts");
