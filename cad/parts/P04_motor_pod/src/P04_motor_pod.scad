// P04 motor pod, rC. Joint C (docs/parts.md, cad/joints/joint_C.scad).
//
//   openscad --hardwarnings -o P04_motor_pod_rC_PLA.stl P04_motor_pod.scad
//
// A sleeve that holds one JGA25-370 gearmotor on the wheel's axle. Its nose
// nests inside the P05 hub, and two countersunk M3 x 6 screws through its front
// plate go into the gearbox face. The neck passes through the tub's side wall,
// and the flange inside the tub holds four M3 nuts for joint C, in hex
// pockets in its inner face, so nothing needs a soldering iron. The
// motor can and encoder stick out of the flange into the tub. Four per rover,
// all the same.
//
// Drawn as printed: the flange's inner face on the bed and the nose up. No
// supports. The front plate bridges the 25 mm bore. Its first 0.3 mm is a
// solid membrane with no holes, so the bridge has nothing to break it up, and
// the holes start on top of it. You push the membrane out of the three holes
// after printing. In rA the holes went all the way through, and the first
// layers sagged into the bore as loose strands.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../lib/jga25.scad>
include <../../../joints/joint_D.scad>
include <../../../joints/joint_C.scad>

$fn = 96;

// Along the axle, in joint C's z, from the hub's outboard face.
HUB_GAP = 1;                                        // between the pod's front and the hub's shaft boss
FRONT_Z = SIDE_DEPTH + SHAFT_ENGAGE + HUB_GAP;      // 16
PLATE = LOCATOR_H;                                  // the locating boss fills the plate's center hole
GEARBOX_FACE_Z = FRONT_Z + PLATE;                   // 18.5
END_Z = WALL_OUT_Z + TUB_WALL + FLANGE_T;           // 50
SHAFT_TIP_Z = GEARBOX_FACE_Z - SHAFT_PROJ;          // 6.4
BORE_D = GEARBOX_D + hole_offset + latch_clearance;

// The shaft has to reach past the set screw, which bears on its flat.
assert(SHAFT_TIP_Z < SET_SCREW_Z - (M3_CLEAR + hole_offset) / 2 - 0.5,
       "the shaft is too short to reach the hub's set screw");
// The pod has to clear what turns inside the hub: the side ring's bore and the
// bosses for its screws.
assert(norm([POD_R, POD_BOTTOM_V]) < RING_IN_R - 2 && norm([POD_R, POD_BOTTOM_V]) < RING_SCREW_R - RING_BOSS_D / 2 - 2,
       "the pod rubs on the hub");
// The side ring's screw heads turn in the gap between the tire and the tub wall.
assert(TIRE_W + RING_SCREW_HEAD + 1 <= WALL_OUT_Z, "the side ring's screw heads rub the tub wall");
// At least 2 mm of wall around the gearbox, below and at the sides.
MIN_WALL = 2;
assert(-POD_BOTTOM_V - BORE_D / 2 >= MIN_WALL && POD_R - BORE_D / 2 >= MIN_WALL, "the pod's wall around the gearbox is too thin");
// The motor and its encoder hang through the tub's floor notch.
assert(GEARBOX_FACE_Z + GEARBOX_L + MOTOR_L + ENCODER_L + 1 <= FLOOR_NOTCH_END_Z, "the motor is longer than the floor notch");
assert(MOTOR_D + 1 <= FLANGE_W, "the motor can is wider than the floor notch");

// The front plate's screws go at most FACE_SCREW_DEPTH into the gearbox.
FACE_SCREW_L = 6;

// The sacrificial membrane at the gearbox face. 0.3 mm gives one or two 0.2 mm
// layers, wherever the slicer's layers fall, and leaves 2.2 mm of plate.
MEMBRANE = 0.3;
assert(PLATE - MEMBRANE >= 2, "the front plate is too thin above the membrane");
// For tools/test_parts.py, which checks that the membrane is there.
function pod_gearbox_face_z() = GEARBOX_FACE_Z;
assert(FACE_SCREW_L - PLATE <= FACE_SCREW_DEPTH, "the face screws bottom out in the gearbox");

module pod() {
    difference() {
        union() {
            // Nose and neck, from the front plate to the flange.
            translate([0, 0, FRONT_Z]) linear_extrude(WALL_OUT_Z + TUB_WALL - FRONT_Z) pod_profile();
            // Flange, against the wall's inner face.
            translate([0, 0, WALL_OUT_Z + TUB_WALL]) linear_extrude(FLANGE_T) flange_profile();
        }
        // Gearbox bore, open at the inboard end for the motor can.
        translate([0, 0, GEARBOX_FACE_Z]) cylinder(d = BORE_D, h = END_Z - GEARBOX_FACE_Z + 1);
        // The front plate's holes stop at the membrane.
        intersection() {
            union() {
                // Hole for the gearbox's locating boss, and the shaft through it.
                translate([0, 0, FRONT_Z - 1]) cylinder(d = LOCATOR_D + 1, h = PLATE + 2);
                // Countersunk screws into the gearbox face, heads on the hub's side.
                for (sx = [-1, 1]) translate([sx * FACE_SCREW_SPACING / 2, 0, FRONT_Z]) countersunk_m3(PLATE);
            }
            translate([-50, -50, FRONT_Z - 2]) cube([100, 100, PLATE - MEMBRANE + 2]);
        }
        // Joint C's screws, and their nuts' pockets in the flange's inner face, with a membrane between.
        for (s = FLANGE_SCREWS) translate([s[0], s[1], WALL_OUT_Z + TUB_WALL]) {
            translate([0, 0, -0.01]) cylinder(d = M3_CLEAR + hole_offset, h = FLANGE_NUT_ROOF - NUT_ROOF_MEMBRANE + 0.01);
            translate([0, 0, FLANGE_NUT_ROOF]) m3_nut_pocket(FLANGE_T);
        }
    }
}

if (fits_are_placeholders) echo("P04: fits are placeholders until the coupon is measured");
// Turn it over, so the flange's inner face sits on the bed at z = 0.
translate([0, 0, END_Z]) mirror([0, 0, 1]) pod();
