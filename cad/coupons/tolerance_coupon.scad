// Tolerance coupon. Print one per printer and material, then record what fits
// in the robot profile under materials.tolerances (procedure: README.md here).
//
//   openscad --hardwarnings -D 'material="PLA"' -o coupon_PLA.stl tolerance_coupon.scad
//
// PLA and ASA print the rigid coupon: a plate with holes, insert bores and
// slots, plus a loose tab that tests the slots and a loose hub lug that tests
// the TPU strip. TPU prints the key strip.
// Every feature is labeled with its drawn size offset in hundredths of a mm,
// so "+10" is 0.10 mm over nominal.

material = "PLA";           // PLA, ASA or TPU

/* [Nominal sizes, mm] */
screw_d = 3.0;              // M3 shank; a 3.0 mm drill bit is the gauge
insert_d = 4.0;             // bore for M3 heat-set inserts, 4.0 mm OD x 5.7 mm
insert_depth = 6.0;
tab_w = 5.0;                // a generic latch tab in a slot, for printed tab-and-slot fits
key_w = 4.0;                // a hub lug between two tire keys, as in joint D

/* [Steps] */
hole_offsets = [-0.10, 0.00, 0.10, 0.20, 0.30, 0.40];
insert_offsets = [-0.20, -0.10, 0.00, 0.10, 0.20, 0.30];
// Starts at 0.00 so a tab that fits snugly in the first slot has a tighter one to try
// (PR 117 review, F3). The 2026-12-06 coupon started at 0.10.
slot_clearances = [0.00, 0.10, 0.20, 0.30, 0.40, 0.50];
key_clearances = [-0.20, -0.10, 0.00, 0.10, 0.20, 0.30];

pitch = 12;                 // feature spacing along a row
plate = [6 * pitch + 6, 52, 3];
label_depth = 0.6;
// Bold at 3 mm gives strokes over 0.44 mm, wide enough for a 0.4 mm nozzle to print the groove.
label_font = "Liberation Sans:style=Bold";
label_size = 3;
$fn = 64;

function x_at(i) = 9 + i * pitch;
// Row centers along Y, and the top of the insert bosses. media/coupon_steps.scad
// uses these too, so the animations follow the coupon.
function hole_y() = 9;
function bore_y() = 25;
function slot_y() = 37;
function boss_top() = insert_depth + 1.5;
function loose_tab() = [tab_w, 20, 3];   // the loose tab for the slots, flat on the bed
function label(v) = str(v > 0 ? "+" : "", round(v * 100));

module engrave(txt, pos) {
    translate([pos[0], pos[1], plate[2] - label_depth])
        linear_extrude(label_depth + 0.01)
            text(txt, size = label_size, font = label_font, halign = "center", valign = "center");
}

module rigid_coupon() {
    difference() {
        union() {
            cube(plate);
            // Bosses for the insert bores, tall enough for a 5.7 mm insert.
            for (i = [0:5]) translate([x_at(i), bore_y(), 0]) cylinder(d = 9, h = boss_top());
        }
        // Row 1: through holes, M3 + offset.
        for (i = [0:5]) {
            translate([x_at(i), hole_y(), -1]) cylinder(d = screw_d + hole_offsets[i], h = plate[2] + 2);
            engrave(label(hole_offsets[i]), [x_at(i), 2.8]);
        }
        // Row 2: blind insert bores, insert_depth deep from the top of each boss.
        for (i = [0:5]) {
            translate([x_at(i), bore_y(), boss_top() - insert_depth]) cylinder(d = insert_d + insert_offsets[i], h = insert_depth + 1);
            engrave(label(insert_offsets[i]), [x_at(i), 18.5]);
        }
        // Row 3: slots, tab width + clearance. Only the width is tested, so the
        // slot is 1 mm longer than the tab is thick.
        for (i = [0:5]) {
            translate([x_at(i) - (tab_w + slot_clearances[i]) / 2, slot_y() - 2, -1])
                cube([tab_w + slot_clearances[i], 4, plate[2] + 2]);
            engrave(label(slot_clearances[i]), [x_at(i), 43]);
        }
        engrave(material, [plate[0] / 2, 48.5]);
    }
    // Loose pieces. The tab goes end first into each slot, and the lug
    // presses down into each slot of the TPU strip.
    translate([4, -24, 0]) cube(loose_tab());
    translate([16, -16, 0]) cube([key_w, 12, 4]);
}

module tpu_key_strip() {
    // A TPU strip with six slots, each the gap between two tire keys that a hub lug fills.
    difference() {
        cube([6 * pitch + 6, 14, 4]);
        for (i = [0:5]) {
            // Open on the top and the front, 2.5 mm deep.
            translate([x_at(i) - (key_w + key_clearances[i]) / 2, -1, 1.5])
                cube([key_w + key_clearances[i], 9, 3]);
            translate([x_at(i), 11, 4 - label_depth]) linear_extrude(label_depth + 0.01)
                text(label(key_clearances[i]), size = label_size, font = label_font, halign = "center", valign = "center");
        }
    }
}

if (material == "TPU") tpu_key_strip();
else if (material == "PLA" || material == "ASA") rigid_coupon();
else assert(false, str("material must be PLA, ASA or TPU, not ", material));
