// One frame of the coupon measurement animations. render.py sets the
// variables below for each frame. The coupon itself comes from
// ../tolerance_coupon.scad, so the animations always match the printed part.

use <../tolerance_coupon.scad>

step = "holes";         // holes, slots or inserts
idx = 0;                // which feature in the row, 0 to 5
tool_z = 20;            // height of the tool's lowest point, mm
fit = "none";           // none, tight, good or loose: colors the tool
tilt = 0;               // insert tilt, degrees (a loose bore)
bulge = false;          // plastic pushed up around an insert (a tight bore)
iron_z = 60;            // height of the soldering iron tip, mm
screw_z = 60;           // height of the screw tip in the insert step, mm
spin = 0;               // screw rotation, degrees

/* Coupon layout, copied from tolerance_coupon.scad (use<> doesn't share variables). */
pitch = 12;
function x_at(i) = 9 + i * pitch;
hole_y = 9;
bore_y = 25;
slot_y = 37;
boss_top = 7.5;
tab_w = 5.0;
$fn = 48;

steel = [0.62, 0.64, 0.68];
brass = [0.82, 0.66, 0.28];
red = [0.86, 0.22, 0.20];
green = [0.20, 0.66, 0.30];
function tool_color() = fit == "tight" ? red : fit == "good" ? green : steel;

module m3_screw() {
    // An M3 x 8 cap screw, tip at z = 0.
    cylinder(d = 2.9, h = 8);
    translate([0, 0, 8]) difference() {
        cylinder(d = 5.5, h = 3);
        translate([0, 0, 1.5]) cylinder(d = 2.9, h = 2, $fn = 6);
    }
}

// The PLA coupon, without the loose tab and lug that print beside it.
color([0.93, 0.93, 0.90])
    intersection() {
        rigid_coupon();
        translate([-1, 0, -1]) cube([100, 60, 20]);
    }

if (step == "holes") {
    color(tool_color()) translate([x_at(idx), hole_y, tool_z]) m3_screw();
}

if (step == "slots") {
    // The loose tab, end first: 5 mm wide, 3 mm thick, 20 mm long.
    color(tool_color()) translate([x_at(idx) - tab_w / 2, slot_y - 1.5, tool_z]) cube([tab_w, 3, 20]);
}

if (step == "inserts") {
    translate([x_at(idx), bore_y, 0]) {
        color(brass) translate([0, 0, tool_z]) rotate([0, tilt, 0])
            difference() {
                cylinder(d = 4.0, h = 5.7);
                translate([0, 0, -1]) cylinder(d = 2.6, h = 8);
            }
        if (bulge)
            color([0.95, 0.55, 0.50]) translate([0, 0, boss_top])
                difference() {
                    cylinder(d1 = 7.0, d2 = 4.6, h = 1.2);
                    translate([0, 0, -1]) cylinder(d = 4.0, h = 3);
                }
        // Soldering iron: a conical tip on a round shaft.
        color([0.30, 0.30, 0.32]) translate([0, 0, iron_z]) {
            cylinder(d1 = 2.4, d2 = 6, h = 10);
            translate([0, 0, 10]) cylinder(d = 6, h = 40);
        }
        color(fit == "good" ? green : steel) translate([0, 0, screw_z]) rotate([0, 0, spin]) m3_screw();
    }
}
