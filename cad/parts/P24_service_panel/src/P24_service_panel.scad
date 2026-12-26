// P24 service panel, rB. Joint J (docs/parts.md).
//
//   openscad --hardwarnings -o P24_service_panel_rB_PLA.stl P24_service_panel.scad
//   openscad --hardwarnings -D 'piece="gauge"' -o P24_gauge_rB_PLA.stl P24_service_panel.scad
//   openscad --hardwarnings -D 'piece="template"' -o P24_template_rB_PLA.stl P24_service_panel.scad
//
// Everything a person touches from outside, in one place at the back of the
// lid: the e-stop, the kill switch, the charging socket, and a slot for the
// ESP32's USB cable. So nobody has to open the rover to stop it, switch it off,
// charge it or flash it.
//
// The panel lies on the lid over its service window. The e-stop's and the kill
// switch's bodies hang into the free bay behind the pack, 47 mm deep, so the
// button stands only about 30 mm above the lid, below the lidar's scan. You
// press it straight down. A button on the back would push a braked rover away
// instead of latching. The socket, a 5.5 x 2.1 mm screw-terminal plug, lies in
// a cradle and faces backward.
//
// gauge has the panel's two switch holes, to try the switches in before you
// print the panel. template lies on a printed lid rA to mark the window.
//
// Coordinates: the lid's, x forward and y left from its center, z = 0 on the
// lid's top. Drawn as printed, underside on the bed. No supports.

include <../../../params/twinrover_v1.scad>
include <../../../lib/fits.scad>
include <../../../joints/joint_C.scad>
include <../../../joints/joint_A.scad>
include <../../../joints/joint_J.scad>

$fn = 64;

piece = "panel";             // panel, gauge or template

PANEL_T = 3;
PANEL_X = [-84, -42];        // clear of the end wall's lid screws, whose heads reach x = -85
PANEL_Y = [-75, 56];
PANEL_R = 3;
// M3 x 8 screws into nuts in the lid's grid pockets.
MOUNTS = [[-80, -70], [-50, -70], [-80, 50], [-50, 50]];
MOUNT_HEAD_R = 3;            // an M3 socket head is 5.5 mm across
MOUNT_SCREW_L = 8;
assert(MOUNT_SCREW_L >= PANEL_T + lid_thickness, "the mount screws don't reach through the lid's nuts");
assert(MOUNT_SCREW_L - PANEL_T - lid_thickness <= GRID_SCREW_BELOW_MAX, "the mount screws reach a pod's flange");

// The e-stop: an XB2-BS542 with one ZB2-BE102 contact block. Its panel hole is
// 22.3 mm +0.4/-0 for 1 to 6 mm panels, from a seller's page, and the button
// fits the printed gauge. Its base stands with the long side along y. The
// body's size and depth are generous guesses. Measure yours before you print
// the panel.
ESTOP_AT = [-64, 15];
ESTOP_HOLE = 22.5;
ESTOP_BODY = [32, 44, 46];   // [x, y, depth below the panel]
ESTOP_HEAD_D = 40;
ESTOP_COLLAR_D = 32;         // the fixed collar on the panel, about 30 mm across in photos

// The kill switch: a KCD4 rocker, 4 pins, with a clear cover. It clips into the
// printed gauge's cutout. The bezel is about 36 x 31 mm with the cover's frame,
// scaled from photos, plus 1 mm. The body is a typical KCD4's. Neither is
// measured yet. Its clips want a thin panel, so the
// cutout's lower edge is chamfered and leaves ROCKER_PANEL.
ROCKER_AT = [-64, -21];         // 36 mm from the e-stop, as tried in the gauge
ROCKER_CUT = [28.5, 22.2];
ROCKER_BEZEL = [37, 32];
ROCKER_BODY = [28.5, 22.2, 38];
ROCKER_PANEL = 2;

// The cable slot, for the ESP32's USB cable, the socket's wires and later the
// Pi's supply. A USB-C plug's grip is at most 12.4 x 6.5 mm by the standard. A
// USB-A plug's grip is too thick, so put a cable's other end through.
SLOT_AT = [-63, -42.35];     // between the kill switch's bezel and the socket's tie
SLOT = [30, 8.5];

// The charging socket: a 5.5 x 2.1 mm screw-terminal socket, 38 x 14 x 12 mm,
// the usual size of these, not measured. One cable tie holds it.
JACK = [38, 14.4, 12.5];     // with clearance
JACK_Y = -58;
CRADLE_WALL = 1.6;
CRADLE_H = 8;
JACK_TIE_X = -66;
TIE = [5, 2];
TIE_INSET = 0.4;             // how far the tie's slots cut into the cradle's walls

module window2d(grow = 0) {
    translate([WINDOW_X[0] + 3, WINDOW_Y[0] + 3])
        offset(3 + grow) square([WINDOW_X[1] - WINDOW_X[0] - 6, WINDOW_Y[1] - WINDOW_Y[0] - 6]);
}

function rect(at, size) = [at[0] - size[0] / 2, at[0] + size[0] / 2, at[1] - size[1] / 2, at[1] + size[1] / 2];
function in_window(r) = r[0] >= WINDOW_X[0] && r[1] <= WINDOW_X[1] && r[2] >= WINDOW_Y[0] && r[3] <= WINDOW_Y[1];
function in_panel(r) = r[0] >= PANEL_X[0] && r[1] <= PANEL_X[1] && r[2] >= PANEL_Y[0] && r[3] <= PANEL_Y[1];
assert(in_window(rect(ESTOP_AT, ESTOP_BODY)), "the e-stop's body doesn't fit the lid's window");
assert(in_window(rect(ROCKER_AT, ROCKER_BODY)), "the kill switch's body doesn't fit the lid's window");
assert(in_window(rect(SLOT_AT, SLOT)), "the cable slot opens onto the lid");
assert(rect(ESTOP_AT, ESTOP_BODY)[2] >= rect(ROCKER_AT, ROCKER_BODY)[3], "the two switches' bodies overlap");
// The mushroom head may overhang the bezel's edge: pressed all the way down in
// the gauge, it clears the kill switch's cover. It mustn't reach the rocker.
assert(ESTOP_AT[1] - ESTOP_COLLAR_D / 2 >= rect(ROCKER_AT, ROCKER_BEZEL)[3] + 2, "the e-stop's collar doesn't clear the kill switch's bezel");
assert(ESTOP_AT[1] - ESTOP_HEAD_D / 2 >= rect(ROCKER_AT, ROCKER_CUT)[3] + 2, "the e-stop's head covers the kill switch's rocker");
assert(in_panel(rect(ROCKER_AT, ROCKER_BEZEL)), "the kill switch's bezel hangs over the panel's edge");
assert(rect(ROCKER_AT, ROCKER_BEZEL)[2] >= rect(SLOT_AT, SLOT)[3] + 1, "the kill switch's bezel covers the cable slot");
assert(JACK_Y + JACK[1] / 2 + CRADLE_WALL <= rect(SLOT_AT, SLOT)[2], "the socket's cradle covers the cable slot");
assert(rect(SLOT_AT, SLOT)[2] - (JACK_Y + JACK[1] / 2 + CRADLE_WALL + TIE[1] - TIE_INSET) >= 0.99,   // 1 mm, less rounding
       "less than 1 mm of panel between the cable slot and the socket's tie");
assert(max(ESTOP_BODY[2], ROCKER_BODY[2]) <= tub[2] - TUB_FLOOR + lid_thickness, "a switch's body reaches the tub's floor");
// The rear motors end where the floor notches do.
_MOTOR_END_Y = WALL_OUT_Z + tub[1] / 2 - FLOOR_NOTCH_END_Z;     // 37
for (r = [rect(ESTOP_AT, ESTOP_BODY), rect(ROCKER_AT, ROCKER_BODY)])
    assert(max(-r[2], r[3]) <= _MOTOR_END_Y, "a switch's body runs into a rear motor");
for (m = MOUNTS) {
    assert(len([for (p = GRID_POINTS) if (p == m) p]) == 1, str("mount ", m, " isn't a lid grid point"));
    assert(m[1] > 0 || m[1] + MOUNT_HEAD_R <= JACK_Y - JACK[1] / 2 - CRADLE_WALL, str("the socket's cradle covers mount ", m));
}
for (s = LID_SCREWS) assert(norm([max(PANEL_X[0] - s[0], 0, s[0] - PANEL_X[1]), max(PANEL_Y[0] - s[1], 0, s[1] - PANEL_Y[1])]) >= 3,
                            str("the panel reaches lid screw ", s));

module outline() {
    translate([PANEL_X[0] + PANEL_R, PANEL_Y[0] + PANEL_R])
        offset(PANEL_R) square([PANEL_X[1] - PANEL_X[0] - 2 * PANEL_R, PANEL_Y[1] - PANEL_Y[0] - 2 * PANEL_R]);
}

module estop_hole() { translate([ESTOP_AT[0], ESTOP_AT[1], -1]) cylinder(d = ESTOP_HOLE + hole_offset, h = PANEL_T + 2); }

module rocker_hole() {
    cut = [ROCKER_CUT[0] + hole_offset, ROCKER_CUT[1] + hole_offset];
    c = PANEL_T - ROCKER_PANEL;
    translate([ROCKER_AT[0], ROCKER_AT[1], 0]) {
        translate([-cut[0] / 2, -cut[1] / 2, -1]) cube([cut[0], cut[1], PANEL_T + 2]);
        // 45 degrees, so it prints with no supports.
        hull() {
            translate([-cut[0] / 2 - c, -cut[1] / 2 - c, -0.01]) cube([cut[0] + 2 * c, cut[1] + 2 * c, 0.01]);
            translate([-cut[0] / 2, -cut[1] / 2, c]) cube([cut[0], cut[1], 0.01]);
        }
    }
}

module panel() {
    x0 = PANEL_X[0];
    difference() {
        union() {
            linear_extrude(PANEL_T) outline();
            // The cradle: two walls, and a stop at the front that takes the push of the charger's plug.
            for (s = [-1, 1]) translate([x0 + 2, JACK_Y + s * (JACK[1] + CRADLE_WALL) / 2 - CRADLE_WALL / 2, 0])
                cube([JACK[0], CRADLE_WALL, PANEL_T + CRADLE_H]);
            // Beside the terminals, so the wires still come out.
            for (s = [-1, 1]) translate([x0 + JACK[0], JACK_Y + s * (JACK[1] / 2 - 1.5) - 1.5, 0])
                cube([2.5, 3, PANEL_T + 5]);
        }
        estop_hole();
        rocker_hole();
        translate([SLOT_AT[0], SLOT_AT[1], -1]) linear_extrude(PANEL_T + 2) hull()
            for (s = [-1, 1]) translate([s * (SLOT[0] - SLOT[1]) / 2, 0]) circle(d = SLOT[1]);
        for (m = MOUNTS) translate([m[0], m[1], -1]) cylinder(d = M3_CLEAR + hole_offset, h = PANEL_T + 2);
        // The socket's tie: up through a slot outside each wall, in a groove under the panel.
        for (s = [-1, 1]) translate([JACK_TIE_X - TIE[0] / 2, JACK_Y + s * (JACK[1] / 2 + CRADLE_WALL + TIE[1] / 2 - TIE_INSET) - TIE[1] / 2, -1])
            cube([TIE[0], TIE[1], PANEL_T + 2]);
        translate([JACK_TIE_X - TIE[0] / 2, JACK_Y - JACK[1] / 2 - CRADLE_WALL - TIE[1] + TIE_INSET, -1])
            cube([TIE[0], JACK[1] + 2 * CRADLE_WALL + 2 * TIE[1] - 2 * TIE_INSET, 1 + 1.4]);
    }
}

// Boxes around the switches' bodies, for cad/assemblies/switch_clash.scad.
module switch_bodies() {
    for (b = [[ESTOP_AT, ESTOP_BODY], [ROCKER_AT, ROCKER_BODY]])
        translate([b[0][0] - b[1][0] / 2, b[0][1] - b[1][1] / 2, -b[1][2]]) cube(b[1]);
}

GAUGE_Y0 = ROCKER_AT[1] - 13.5;   // so the gauge stays the piece we printed as rA

module gauge() {
    intersection() {
        difference() { linear_extrude(PANEL_T) outline(); estop_hole(); rocker_hole(); }
        translate([PANEL_X[0], GAUGE_Y0, 0]) cube([PANEL_X[1] - PANEL_X[0], 65, PANEL_T]);
    }
}

// An F, 18 mm tall, with its top toward the rover's front. It reads the right
// way round only when the template does, because the window isn't centered
// between the four holes (PR 177 review, F2).
module letter_f() {
    translate([-72, -60]) square([18, 3]);
    translate([-57, -69]) square([3, 10]);
    translate([-65, -66]) square([3, 7]);
}

// A frame the panel's size with the lid's window and the four screw holes.
module template() {
    linear_extrude(1.2) difference() {
        outline();
        window2d();
        letter_f();
        for (m = MOUNTS) translate(m) circle(d = M3_CLEAR + hole_offset);
    }
}

if (piece == "panel") panel();
else if (piece == "gauge") gauge();
else if (piece == "template") template();
else assert(false, str("piece must be panel, gauge or template, not ", piece));
