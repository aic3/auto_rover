// P18 battery tray, rA. Screws to the tub's floor (docs/parts.md,
// cad/joints/tub_floor.scad).
//
//   openscad --hardwarnings -o P18_battery_tray_rA_PLA.stl P18_battery_tray.scad
//
// A flat plate with a low wall around the 3S pack in docs/bom.md, the Tenergy
// 31084-07 with its board on top. Tenergy lists it as 111 x 73 x 20 mm or
// 116 x 67 x 20 mm, and the pocket takes either. The pack lies flat in the
// middle of the tub with its long side across the rover, since the center is
// the only part of the floor that's clear of the pods for 116 mm. The pods'
// floor notches and motors take |x| >= 49 mm.
//
// The plate rests on all twelve floor bosses and screws into the four at
// x = 0 with countersunk M3 x 8 screws, flush with the plate's top, so the
// pack lies on them. Two straps go down through slots outside the wall, under
// the plate between the bosses, and back over the pack. Both end walls have a
// gap for the leads, and both ends have a ledge with cable-tie slots for the
// fuse holder.
//
// Coordinates: the tub's, x forward and y left from its center, with z up
// from the plate's underside. The plate's underside sits on the bosses' tops.
//
// Drawn as printed: plate on the bed, wall up. No supports.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_C.scad>
include <../../../joints/joint_A.scad>
include <../../../joints/tub_floor.scad>

$fn = 64;

// Tenergy lists the 31084-07 in two sizes, and the pocket takes either. We
// ordered the 111 x 73 mm one on 2026-12-17. [x, y, z], lying flat with the
// long side across.
PACKS = [[73, 111, 20], [67, 116, 20]];
POCKET = [max([for (p = PACKS) p[0]]), max([for (p = PACKS) p[1]]), max([for (p = PACKS) p[2]])];  // 73 x 116 x 20
PACK_GAP = 1;                // on each side, since the listing gives the size to the mm
TRAY_FLOOR = 3;              // under the pack. A countersunk M3 head is 1.9 mm tall
TRAY_WALL = 2;
WALL_H = 10;                 // above the plate's top, half the pack's height

INNER = [POCKET[0] + 2 * PACK_GAP, POCKET[1] + 2 * PACK_GAP];   // 75 x 118
OUTER = [INNER[0] + 2 * TRAY_WALL, INNER[1] + 2 * TRAY_WALL];   // 79 x 122

// The plate reaches out along x to cover the outer bosses, at x = +-40, so it
// rests on all twelve, and along y to the ledges past the end walls.
GRID_X = max([for (s = FLOOR_SCREWS) abs(s[0])]);            // 40
PLATE = [2 * (GRID_X + FLOOR_BOSS_D / 2), 132];              // 88 x 132
PLATE_R = 3;
LEDGE_TIE_Y = (OUTER[1] / 2 + PLATE[1] / 2) / 2;             // the cable-tie slots' center line, 63.5
TIE_SLOT = [5, 2];           // fits a cable tie up to 4.8 mm wide and 1.5 mm thick
TIE_X = 12;                  // the slots stand at x = +-TIE_X

LEAD_GAP = 30;               // in each end wall, centered

// Two straps run along x, under the plate between the bosses at y = 15 and
// y = 45, and up through a slot just outside each long wall, then over the pack.
STRAP_W = 20;                // a 20 mm hook-and-loop strap, or two cable ties, at each slot pair
STRAP_SLOT = [3, 22];        // [x, y]
STRAP_Y = [-30, 30];
STRAP_SLOT_X = OUTER[0] / 2 + STRAP_SLOT[0] / 2;             // against the wall's outer face, 41

SCREWS = [for (s = FLOOR_SCREWS) if (s[0] == 0) s];          // the four under the pack

// It sits in the tub's middle, clear of the floor notches and the side walls'
// lid bosses.
assert(PLATE[0] / 2 + 1 <= wheelbase / 2 - (FLANGE_W + latch_clearance) / 2, "the plate reaches a floor notch");
for (s = LID_SCREWS)
    assert(abs(s[0]) - LID_BOSS_D / 2 >= PLATE[0] / 2 + 1 || abs(s[1]) - LID_BOSS_D / 2 >= PLATE[1] / 2 + 1,
           str("the plate reaches lid boss ", s));
// The pack's top stays under the lid with room for P19's wiring.
assert(TUB_FLOOR + FLOOR_BOSS_H + TRAY_FLOOR + POCKET[2] <= tub[2] - 15, "the pack stands too close to the lid");
// Each strap passes between the bosses at y = 15 and y = 45 with 1 mm to spare
// on each side.
for (y = STRAP_Y) for (s = FLOOR_SCREWS)
    assert(abs(y - s[1]) >= STRAP_W / 2 + FLOOR_BOSS_D / 2 + 1, str("the strap at y = ", y, " runs into floor boss ", s));
assert(STRAP_SLOT[1] >= STRAP_W + 2, "the strap slots are too narrow for the strap");
// The slots stand outside the wall, so the strap doesn't have to squeeze past
// the pack, and inside the plate's edge.
assert(STRAP_SLOT_X - STRAP_SLOT[0] / 2 >= OUTER[0] / 2, "the strap slots run under the wall or the pack");
assert(STRAP_SLOT_X + STRAP_SLOT[0] / 2 + 1 <= PLATE[0] / 2, "the strap slots reach the plate's edge");
// The ledges past the end walls leave room for the cable-tie slots.
assert(LEDGE_TIE_Y - TIE_SLOT[1] / 2 >= OUTER[1] / 2 + 1.2 && LEDGE_TIE_Y + TIE_SLOT[1] / 2 + 1.2 <= PLATE[1] / 2,
       "the cable-tie slots don't fit on the ledge");
// The screws are under the pack and clear of the strap slots.
for (s = SCREWS) for (p = PACKS) assert(abs(s[1]) + 3 <= p[1] / 2, str("screw ", s, " is outside the pack"));
assert(len(SCREWS) == 4, "the tray expects four floor screws at x = 0");

module rounded_rect(size, r) {
    offset(r) square([size[0] - 2 * r, size[1] - 2 * r], center = true);
}

module tray() {
    difference() {
        union() {
            linear_extrude(TRAY_FLOOR) rounded_rect(PLATE, PLATE_R);
            linear_extrude(TRAY_FLOOR + WALL_H) difference() {
                rounded_rect(OUTER, TRAY_WALL + 1);
                rounded_rect(INNER, 1);
            }
        }
        // The leads' gaps, through both end walls down to the plate.
        for (sy = [-1, 1]) translate([-LEAD_GAP / 2, sy * OUTER[1] / 2 - TRAY_WALL - 1, TRAY_FLOOR])
            cube([LEAD_GAP, 2 * TRAY_WALL + 2, WALL_H + 1]);
        // Countersunk screws into the floor's nuts, or tub rA's inserts, heads flush with the top.
        for (s = SCREWS) translate([s[0], s[1], TRAY_FLOOR]) mirror([0, 0, 1]) countersunk_m3(TRAY_FLOOR);
        for (x = [-STRAP_SLOT_X, STRAP_SLOT_X]) for (y = STRAP_Y)
            translate([x, y, TRAY_FLOOR / 2]) cube([STRAP_SLOT[0], STRAP_SLOT[1], TRAY_FLOOR + 2], center = true);
        for (sy = [-1, 1]) for (x = [-TIE_X, TIE_X])
            translate([x, sy * LEDGE_TIE_Y, TRAY_FLOOR / 2]) cube([TIE_SLOT[0], TIE_SLOT[1], TRAY_FLOOR + 2], center = true);
    }
}

// Both packs as they lie in the tray, for cad/assemblies/clash_check.scad.
module pack() {
    for (p = PACKS) translate([-p[0] / 2, -p[1] / 2, TRAY_FLOOR]) cube(p);
}

tray();
