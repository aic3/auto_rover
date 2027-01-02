// P27 pod nut holder, rA. A workshop tool, not part of the rover. Joint C.
//
//   openscad --hardwarnings -o P27_nut_holder_rA_PLA.stl P27_nut_holder.scad
//
// Holds the four M3 nuts in a P04 rC pod's flange while you fit the pod and
// drive joint C's screws through the tub wall. A plate covers the flange's
// inner face above the motor, and four round pins go into the nut pockets and
// stop 0.1 mm short of the nuts. The pins are a snug fit in the hex pockets, so the holder
// stays on by itself. Pull it off by its tab once the screws are in.
//
// Prints plate down, pins up. No supports.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_C.scad>
include <../../../lib/jga25.scad>

$fn = 64;

PLATE_T = 2.4;               // six layers, stiff enough to press four nuts
POCKET_DEPTH = FLANGE_T - FLANGE_NUT_ROOF;                   // 5.4
PIN_L = POCKET_DEPTH - M3_NUT_T - 0.1;                       // reaches the nut, 0.1 mm short
PIN_D = NUT_POCKET_AF + hole_offset - latch_clearance;       // round, snug on the pocket's flats
PIN_HOLE = M3_CLEAR + hole_offset + 0.4;                     // the screw's tip can pass
PLATE_W = FLANGE_W - 2;      // stays inside the flange, which sits 1 mm from the tub's end wall
PLATE_BOTTOM_V = 14;         // above the motor can and gearbox, radius GEARBOX_D / 2 around the axle
PLATE_TOP_V = FLANGE_TOP_V - 0.5;
TAB_W = 16;                  // a grip, in the plate's plane, above the flange's top
TAB_H = 12;

assert(PLATE_BOTTOM_V > GEARBOX_D / 2 + 1, "the plate reaches the motor can");
assert(PIN_L > 2, "the pins are too short to hold the nuts");
for (s = FLANGE_SCREWS)
    assert(s[1] - PIN_D / 2 >= PLATE_BOTTOM_V + 1 && s[1] + PIN_D / 2 <= PLATE_TOP_V - 1
           && abs(s[0]) + PIN_D / 2 <= PLATE_W / 2 - 1, "a pin is off the plate");

function plate_t() = PLATE_T;

// As printed: the plate on the bed from z = 0 to PLATE_T, the pins up.
module holder() {
    difference() {
        union() {
            translate([-PLATE_W / 2, PLATE_BOTTOM_V, 0]) cube([PLATE_W, PLATE_TOP_V - PLATE_BOTTOM_V, PLATE_T]);
            for (s = FLANGE_SCREWS) translate([s[0], s[1], PLATE_T - 0.01]) cylinder(d = PIN_D, h = PIN_L + 0.01);
        }
        for (s = FLANGE_SCREWS) translate([s[0], s[1], -1]) cylinder(d = PIN_HOLE, h = PLATE_T + PIN_L + 2);
    }
    // The tab sticks up past the flange's top, so you can pull the holder off.
    // The tub's top is 4 mm above the flange, and the lid is off while you fit pods.
    translate([-TAB_W / 2, PLATE_TOP_V - 0.01, 0]) cube([TAB_W, TAB_H, PLATE_T]);
}

holder();
