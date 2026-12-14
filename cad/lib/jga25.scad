// The JGA25-370 gearmotor we drive each wheel with (docs/bom.md), in mm.
// From the seller's drawing for the 12 V, 128 RPM version (46.8:1), checked on
// 2026-12-14: https://rcdrone.top/products/jga25-370-dc-gear-motor-with-encoder
// Not measured on our motors yet. Measure one when they arrive and update these.

GEARBOX_D = 25;              // the 128 and 169 RPM gearboxes are 21 mm long
GEARBOX_L = 21;
MOTOR_D = 24.4;              // the motor can, behind the gearbox
MOTOR_L = 31;
ENCODER_L = 8.7;             // Hall encoder board and connector, behind the can
SHAFT_PROJ = 12.1;           // shaft length from the gearbox face, locating boss included
LOCATOR_D = 7;               // locating boss around the shaft, on the gearbox face
LOCATOR_H = 2.5;
FACE_SCREW_SPACING = 17;     // two M3 threaded holes in the gearbox face
FACE_SCREW_DEPTH = 4.5;
