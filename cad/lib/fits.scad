// Fits for the rigid material, from the profile's materials.tolerances (measured
// with cad/coupons). Until a fit is measured it's undef, and we use the
// placeholder below. Placeholders are typical for a 0.4 mm nozzle in PLA, not
// measured on our printer.
//
// Include the profile's params first, then this file.

PLACEHOLDER_HOLE_OFFSET = 0.20;      // mm added to a hole's diameter
PLACEHOLDER_INSERT_BORE = 4.10;      // mm, bore for a 4.0 mm M3 heat-set insert
PLACEHOLDER_LATCH_CLEARANCE = 0.30;  // mm of total gap for a tab in a slot

function _fit(value, placeholder) = is_undef(value) ? placeholder : value;

hole_offset = rigid_material == "ASA" ? _fit(tol_ASA_hole_offset, PLACEHOLDER_HOLE_OFFSET)
                                      : _fit(tol_PLA_hole_offset, PLACEHOLDER_HOLE_OFFSET);
insert_bore = rigid_material == "ASA" ? _fit(tol_ASA_insert_bore, PLACEHOLDER_INSERT_BORE)
                                      : _fit(tol_PLA_insert_bore, PLACEHOLDER_INSERT_BORE);
latch_clearance = rigid_material == "ASA" ? _fit(tol_ASA_latch_clearance, PLACEHOLDER_LATCH_CLEARANCE)
                                          : _fit(tol_PLA_latch_clearance, PLACEHOLDER_LATCH_CLEARANCE);
// True while any fit above is a placeholder, so a part can say so.
fits_are_placeholders = rigid_material == "ASA"
    ? is_undef(tol_ASA_hole_offset) || is_undef(tol_ASA_insert_bore) || is_undef(tol_ASA_latch_clearance)
    : is_undef(tol_PLA_hole_offset) || is_undef(tol_PLA_insert_bore) || is_undef(tol_PLA_latch_clearance);

assert(rigid_material == "PLA" || rigid_material == "ASA", str("no fits for rigid material ", rigid_material));

// M3 heat-set insert, 4.0 mm OD x 5.7 mm (cad/coupons/README.md).
INSERT_DEPTH = 6.0;
M3_CLEAR = 3.0;      // drawn M3 clearance hole, before hole_offset
// M3 hex nut, ISO 4032, and the clearance its pockets and slots get.
M3_NUT_AF = 5.5;     // across the flats
M3_NUT_T = 2.4;
NUT_CLEARANCE = 0.3;
NUT_POCKET_AF = M3_NUT_AF + NUT_CLEARANCE;
NUT_POCKET_CORNERS = (NUT_POCKET_AF + hole_offset) / cos(30);

// Where a nut's pocket opens toward the bed, the screw's hole starts this far
// above the pocket's roof. The roof is then a plain bridge. A hole in its first
// layer would leave a ring printed in mid-air, which gave strands in P04 rA.
// Push the screw or a 3 mm drill through it after printing.
NUT_ROOF_MEMBRANE = 0.3;

// A hex pocket for a captive M3 nut, from z = 0 up, with two flats along x.
module m3_nut_pocket(depth) {
    cylinder(d = NUT_POCKET_CORNERS, h = depth, $fn = 6);
}

// A hole for an M3 countersunk screw (ISO 10642, 90 degrees, head 6 mm across),
// with the face at z = 0 and the hole going up through `depth` of material.
module countersunk_m3(depth) {
    translate([0, 0, -0.01]) cylinder(d1 = 6 + hole_offset, d2 = 0, h = 3 + hole_offset / 2);
    translate([0, 0, -1]) cylinder(d = M3_CLEAR + hole_offset, h = depth + 2);
}
