"""Every printed part renders without a warning and fits the Prusa i3 MK3S.

ADR 0009: every part prints on the MK3S, whose build volume is 250 x 210 x 210 mm.
A part may turn on the bed, so its footprint must fit 250 x 210 either way, and
its height as drawn (the print orientation) must be at most 210 mm.

Needs OpenSCAD and skips without it. CI's `cad` job installs it.
"""

import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTS = ROOT / "cad" / "parts"
BED = (250.0, 210.0)
MAX_HEIGHT = 210.0

# Each part's source and the pieces it draws (its `piece` values). A part with
# one piece has None. Add a new part here: a test fails until you do.
PIECES = {
    "P02_lid_deck/src/P02_lid_deck.scad": [None],
    "P01_tub/src/P01_tub.scad": [None],
    "P04_motor_pod/src/P04_motor_pod.scad": [None],
    "P05_hub/src/P05_hub.scad": ["hub", "ring"],
    "P06_tire/src/P06_tire.scad": [None],
    "P18_battery_tray/src/P18_battery_tray.scad": [None],
    "P19_electronics_plate/src/P19_electronics_plate.scad": [None],
    "P24_service_panel/src/P24_service_panel.scad": ["panel", "gauge", "template"],
    "P25_pi_mount/src/P25_pi_mount.scad": [None],
    "P26_wheel_press/src/P26_wheel_press.scad": ["stand", "pusher"],
    "P27_nut_holder/src/P27_nut_holder.scad": [None],
}
CASES = [(source, piece) for source, pieces in PIECES.items() for piece in pieces]

needs_openscad = pytest.mark.skipif(not shutil.which("openscad"), reason="OpenSCAD isn't installed")


def render(source, piece, out):
    # $fn=32 renders several times faster than the files' own and still gives
    # the bounding box within a fraction of a mm. Read stderr too, since an
    # unknown variable is only a warning.
    extra = ["-D", f'piece="{piece}"'] if piece else []
    return subprocess.run(["openscad", "--hardwarnings", *extra, "-D", "$fn=32", "-o", str(out), str(PARTS / source)],
                          capture_output=True, text=True, timeout=600)


def bounds(stl):
    text = stl.read_text(errors="replace")
    points = [tuple(map(float, m.groups())) for m in re.finditer(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", text)]
    assert points, f"{stl} has no vertices (is it ASCII STL?)"
    return [max(p[i] for p in points) - min(p[i] for p in points) for i in range(3)]


def volume(stl):
    """The volume an ASCII STL encloses, in mm^3, from its triangles' signed tetrahedra."""
    text = stl.read_text(errors="replace")
    points = [tuple(map(float, m.groups())) for m in re.finditer(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", text)]
    total = 0.0
    for a, b, c in zip(points[0::3], points[1::3], points[2::3]):
        total += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                  + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
    return abs(total)


def test_every_part_source_is_listed():
    found = {str(p.relative_to(PARTS)) for p in PARTS.glob("*/src/*.scad")}
    assert found == set(PIECES), "list each cad/parts/*/src/*.scad in PIECES with its pieces"


@needs_openscad
@pytest.mark.parametrize("source, piece", CASES, ids=[f"{s.split('/')[0]}-{p or 'part'}" for s, p in CASES])
def test_part_renders_and_fits_the_mk3s(source, piece, tmp_path):
    out = tmp_path / "part.stl"
    result = render(source, piece, out)
    assert result.returncode == 0, result.stderr
    assert "WARNING" not in result.stderr and "ERROR" not in result.stderr, result.stderr
    x, y, z = bounds(out)
    footprint = sorted((x, y), reverse=True)
    assert footprint[0] <= BED[0] and footprint[1] <= BED[1], f"{x:.1f} x {y:.1f} mm doesn't fit the MK3S's {BED} bed"
    assert z <= MAX_HEIGHT, f"{z:.1f} mm tall, over the MK3S's {MAX_HEIGHT} mm"


@needs_openscad
def test_a_piece_that_doesnt_exist_is_refused(tmp_path):
    result = render("P05_hub/src/P05_hub.scad", "spoke", tmp_path / "x.stl")
    assert "piece must be hub or ring" in result.stderr, result.stderr


# Joint D: the hub, side ring and tire as assembled. Each probe renders an
# intersection, and `empty` says whether we want nothing in it. An empty one
# either fails to export ("Current top level object is empty") or, where two
# faces only touch, exports a flat sheet with no volume. Under 1 mm^3 counts
# as empty.
JOINT_D = """
include <{root}/cad/params/twinrover_v1.scad>
include <{root}/cad/lib/fits.scad>
include <{root}/cad/joints/joint_D.scad>
use <{root}/cad/parts/P05_hub/src/P05_hub.scad>
use <{root}/cad/parts/P06_tire/src/P06_tire.scad>
$fn = 32;
module ring_in_place() {{ translate([0, 0, TIRE_W - SIDE_DEPTH]) side_ring(); }}
module flipped_tire() {{ translate([0, 0, TIRE_W]) rotate([180, 0, 0]) tire(); }}
// M3 nuts, 5.5 mm across the flats and 2.4 mm thick, where the hub holds them.
module nut() {{ cylinder(d = M3_NUT_AF / cos(30), h = M3_NUT_T, $fn = 6); }}
module set_screw_nut() {{
    rotate(SET_SCREW_ANGLE) translate([SET_NUT_X + 0.15, 0, SET_SCREW_Z]) rotate([0, 90, 0]) nut();
}}
module ring_nuts() {{
    for (a = RING_SCREW_ANGLES) rotate(a)
        translate([RING_SCREW_R, 0, TIRE_W - SIDE_DEPTH - RING_NUT_ROOF - 0.15 - M3_NUT_T]) nut();
}}
// The plastic outside the set screw's nut, which takes the screw's push: a
// plate 2 mm thick, as wide and tall as the nut, less the screw's hole.
module set_nut_backing() {{
    rotate(SET_SCREW_ANGLE) translate([SET_NUT_X + NUT_SLOT_T + 0.2, 0, SET_SCREW_Z])
        difference() {{
            translate([0, -NUT_SLOT_W / 2, -NUT_SLOT_W / 2]) cube([2, NUT_SLOT_W, NUT_SLOT_W]);
            rotate([0, 90, 0]) translate([0, 0, -1]) cylinder(d = 3.4, h = 4);
        }}
}}
// A set screw on the flat, and a ring screw down from the ring's top.
module set_screw() {{
    rotate(SET_SCREW_ANGLE) translate([FLAT_X + 0.05, 0, SET_SCREW_Z]) rotate([0, 90, 0]) cylinder(d = 2.9, h = SET_SCREW_L);
}}
// A rod along the hex key's path, from outside the tire to the set screw.
module key_path() {{
    rotate(SET_SCREW_ANGLE) translate([BOSS_D / 2 + 0.5, 0, SET_SCREW_Z]) rotate([0, 90, 0]) cylinder(d = ACCESS_D - 1, h = wheel_radius + 5);
}}
{body}
"""

JOINT_D_PROBES = {
    "hub and tire don't overlap": ("intersection() { hub(); tire(); }", True),
    "side ring and tire don't overlap": ("intersection() { ring_in_place(); tire(); }", True),
    "side ring and hub don't overlap": ("intersection() { ring_in_place(); hub(); }", True),
    "the set screw's nut fits its slot": ("intersection() { hub(); set_screw_nut(); }", True),
    "the set screw's nut has plastic behind it": ("intersection() { hub(); set_nut_backing(); }", False),
    "the set screw reaches the flat through its nut": ("intersection() { hub(); set_screw(); }", True),
    "the ring screws' nuts fit their pockets": ("intersection() { hub(); ring_nuts(); }", True),
    "the hex key reaches the set screw": ("intersection() { union() { hub(); tire(); ring_in_place(); } key_path(); }", True),
    "a flipped tire won't take the side ring": ("intersection() { ring_in_place(); flipped_tire(); }", False),
}


@needs_openscad
@pytest.mark.parametrize("name", list(JOINT_D_PROBES))
def test_joint_d(name, tmp_path):
    body, empty = JOINT_D_PROBES[name]
    probe = tmp_path / "probe.scad"
    probe.write_text(JOINT_D.format(root=ROOT, body=body))
    result = subprocess.run(["openscad", "-o", str(tmp_path / "probe.stl"), str(probe)],
                            capture_output=True, text=True, timeout=600)
    assert "ERROR" not in result.stderr.replace("Current top level object is empty", ""), result.stderr
    out = tmp_path / "probe.stl"
    is_empty = "Current top level object is empty" in result.stderr or volume(out) < 1.0
    assert is_empty == empty, f"{name}: expected {'nothing' if empty else 'something'} in the intersection"


# P26, the wheel press, against joint D. The tire's outboard face is at z = 0,
# where the hub's flange sits. The stand is under it. Pushed out, the hub has
# dropped 33 mm into the stand, and the pusher's open end is level with the
# tire's outboard face.
WHEEL_PRESS = """
include <{root}/cad/params/twinrover_v1.scad>
include <{root}/cad/lib/fits.scad>
include <{root}/cad/joints/joint_D.scad>
use <{root}/cad/parts/P05_hub/src/P05_hub.scad>
use <{root}/cad/parts/P06_tire/src/P06_tire.scad>
use <{root}/cad/parts/P26_wheel_press/src/P26_wheel_press.scad>
$fn = 48;
module stand_under(overlap) {{ translate([0, 0, -stand_face_h() + overlap]) stand(); }}
module hub_out() {{ translate([0, 0, -(SIDE_DEPTH + CENTER_W)]) hub(); }}
module pusher_down() {{ translate([0, 0, pusher_h()]) mirror([0, 0, 1]) pusher(); }}
{body}
"""

WHEEL_PRESS_PROBES = {
    "the stand holds the tire's face": ("intersection() { stand_under(0.5); tire(); }", False),
    "the hub drops through the stand": ("intersection() { stand_under(0); hub_out(); }", True),
    "a centered tire sits inside the stand's collar": ("intersection() { stand_under(0); tire(); }", True),
    "the collar keeps the tire from sitting 1.5 mm off center": ("intersection() { stand_under(0); translate([1.5, 0, 0]) tire(); }", False),
    "the pusher passes through the tire": ("intersection() { pusher_down(); tire(); }", True),
    "the pusher presses on the hub's rim": ("intersection() { translate([0, 0, SIDE_DEPTH + CENTER_W - 0.5]) pusher_down(); hub(); }", False),
}


@needs_openscad
@pytest.mark.parametrize("name", list(WHEEL_PRESS_PROBES))
def test_wheel_press(name, tmp_path):
    body, empty = WHEEL_PRESS_PROBES[name]
    probe = tmp_path / "probe.scad"
    probe.write_text(WHEEL_PRESS.format(root=ROOT, body=body))
    result = subprocess.run(["openscad", "-o", str(tmp_path / "probe.stl"), str(probe)],
                            capture_output=True, text=True, timeout=600)
    assert "ERROR" not in result.stderr.replace("Current top level object is empty", ""), result.stderr
    out = tmp_path / "probe.stl"
    is_empty = "Current top level object is empty" in result.stderr or volume(out) < 1.0
    assert is_empty == empty, f"{name}: expected {'nothing' if empty else 'something'} in the intersection"

# P27, the nut holder, on a P04 pod's flange. The pod is turned as printed,
# so the flange's inner face is at z = 0, and its nut pockets open there. Seated, the holder's plate lies on
# that face, 0.05 mm off it, and its pins point into the pockets. Each nut sits
# against its pocket's roof.
NUT_HOLDER = """
include <{root}/cad/params/twinrover_v1.scad>
include <{root}/cad/lib/fits.scad>
include <{root}/cad/joints/joint_C.scad>
use <{root}/cad/parts/P04_motor_pod/src/P04_motor_pod.scad>
use <{root}/cad/parts/P27_nut_holder/src/P27_nut_holder.scad>
$fn = 32;
PLATE_T = 2.4;
module pod_up() {{ translate([0, 0, WALL_OUT_Z + TUB_WALL + FLANGE_T]) mirror([0, 0, 1]) pod(); }}
module seated(dx = 0, dz = 0) {{ translate([dx, 0, -PLATE_T - 0.05 + dz]) holder(); }}
module nuts() {{
    for (s = FLANGE_SCREWS)
        translate([s[0], s[1], FLANGE_T - FLANGE_NUT_ROOF - M3_NUT_T]) cylinder(d = M3_NUT_AF, h = M3_NUT_T);
}}
// The motor can, 25 mm across, behind the flange.
module can() {{ translate([0, 0, -40]) cylinder(d = 25, h = 40); }}
{body}
"""

NUT_HOLDER_PROBES = {
    "the pins go into the nut pockets": ("intersection() { pod_up(); seated(); }", True),
    "a holder 0.3 mm off center won't go on": ("intersection() { pod_up(); seated(dx = 0.3); }", False),
    "the pins stop short of the nuts": ("intersection() { nuts(); seated(); }", True),
    "the pins reach within 0.2 mm of the nuts": ("intersection() { nuts(); seated(dz = 0.2); }", False),
    "the plate clears the motor can": ("intersection() { can(); seated(); }", True),
}


@needs_openscad
@pytest.mark.parametrize("name", list(NUT_HOLDER_PROBES))
def test_nut_holder(name, tmp_path):
    body, empty = NUT_HOLDER_PROBES[name]
    probe = tmp_path / "probe.scad"
    probe.write_text(NUT_HOLDER.format(root=ROOT, body=body))
    result = subprocess.run(["openscad", "-o", str(tmp_path / "probe.stl"), str(probe)],
                            capture_output=True, text=True, timeout=600)
    assert "ERROR" not in result.stderr.replace("Current top level object is empty", ""), result.stderr
    # An unknown variable is only a warning, and it would leave a part unmoved.
    assert "WARNING" not in result.stderr, result.stderr
    out = tmp_path / "probe.stl"
    is_empty = "Current top level object is empty" in result.stderr or volume(out) < 1.0
    assert is_empty == empty, f"{name}: expected {'nothing' if empty else 'something'} in the intersection"


P04_MEMBRANE = """
include <{root}/cad/params/twinrover_v1.scad>
include <{root}/cad/lib/jga25.scad>
use <{root}/cad/parts/P04_motor_pod/src/P04_motor_pod.scad>
$fn = 32;
// Three 3 mm disks in the last 0.2 mm of the front plate, at the gearbox face,
// under the locating boss's hole and the two face screws' holes.
intersection() {{
    pod();
    for (x = [-FACE_SCREW_SPACING / 2, 0, FACE_SCREW_SPACING / 2])
        translate([x, 0, pod_gearbox_face_z() - 0.2]) cylinder(d = 3, h = 0.2);
}}
"""


@needs_openscad
def test_the_pods_front_plate_has_a_membrane(tmp_path):
    # rA's holes went through the bridge over the bore, and the first print
    # sagged into strands there. The membrane keeps that layer solid.
    probe = tmp_path / "probe.scad"
    probe.write_text(P04_MEMBRANE.format(root=ROOT))
    out = tmp_path / "probe.stl"
    result = subprocess.run(["openscad", "-o", str(out), str(probe)], capture_output=True, text=True, timeout=600)
    assert "ERROR" not in result.stderr.replace("Current top level object is empty", ""), result.stderr
    assert "Current top level object is empty" not in result.stderr and out.exists(), "no membrane under the plate's holes"
    # Three disks 3 mm across and 0.2 mm thick make 4.24 mm^3.
    assert volume(out) > 4.0, "no membrane under the plate's holes"


def clash(tmp_path, pod_shift=0, tray_drop=0, plate_drop=0):
    """Render cad/assemblies/clash_check.scad and return the volume it leaves, in mm^3."""
    out = tmp_path / "clash.stl"
    result = subprocess.run(["openscad", "-D", "$fn=32", "-D", f"pod_shift={pod_shift}",
                             "-D", f"tray_drop={tray_drop}",
                             "-D", f"plate_drop={plate_drop}", "-o", str(out),
                             str(ROOT / "cad" / "assemblies" / "clash_check.scad")],
                            capture_output=True, text=True, timeout=900)
    assert result.returncode == 0, result.stderr
    assert "ERROR" not in result.stderr and "Assertion" not in result.stderr, result.stderr
    # An empty render may write no file at all, or one with no triangles,
    # depending on the OpenSCAD version and how many top-level objects it has.
    if "Current top level object is empty" in result.stderr or not out.exists():
        return 0.0
    return volume(out) if "vertex" in out.read_text(errors="replace") else 0.0


@needs_openscad
def test_the_parts_dont_clash(tmp_path):
    # Faces that only touch, such as a pod's flange on the tub wall, can leave
    # a sliver, so allow 1 mm^3.
    assert clash(tmp_path) < 1.0


@needs_openscad
def test_the_clash_check_can_fail(tmp_path):
    # Pods moved 0.5 mm outboard push their flanges into the tub's walls.
    assert clash(tmp_path, pod_shift=0.5) > 100.0


@needs_openscad
def test_the_clash_check_sees_the_battery_tray(tmp_path):
    # A tray sunk 0.5 mm into the twelve floor bosses overlaps them by about 220 mm^3.
    assert clash(tmp_path, tray_drop=0.5) > 100.0


@needs_openscad
def test_the_clash_check_sees_the_electronics_plate(tmp_path):
    # Lowered 9 mm, only the IMU board reaches the pack, so this also fails if
    # the clash check stops drawing the IMU.
    assert clash(tmp_path, plate_drop=9) > 100.0


@needs_openscad
@pytest.mark.parametrize("shift, clear", [(0, True), (5, False)])
def test_the_service_panels_switches_fit_the_bay(shift, clear, tmp_path):
    # 5 mm forward puts them into the lid and the battery tray.
    out = tmp_path / "clash.stl"
    result = subprocess.run(["openscad", "-D", "$fn=32", "-D", f"switch_shift={shift}", "-o", str(out),
                             str(ROOT / "cad" / "assemblies" / "switch_clash.scad")],
                            capture_output=True, text=True, timeout=600)
    assert "Assertion" not in result.stderr, result.stderr
    assert "ERROR" not in result.stderr.replace("Current top level object is empty", ""), result.stderr
    overlap = 0.0 if "Current top level object is empty" in result.stderr else volume(out)
    assert overlap < 1.0 if clear else overlap > 100.0


# The M3 nuts that replace the heat-set inserts: each nut where its screw holds
# it, tight against the roof of its pocket. The pocket must clear the nut, and a
# nut turned by 30 degrees must hit the pocket's sides, so the flats hold it.
NUTS = """
include <{root}/cad/params/twinrover_v1.scad>
include <{root}/cad/lib/fits.scad>
include <{root}/cad/joints/joint_C.scad>
include <{root}/cad/joints/joint_A.scad>
include <{root}/cad/joints/tub_floor.scad>
use <{root}/cad/parts/P01_tub/src/P01_tub.scad>
use <{root}/cad/parts/P04_motor_pod/src/P04_motor_pod.scad>
$fn = 32;
module nut(turn) {{ rotate(turn) cylinder(d = M3_NUT_AF / cos(30), h = M3_NUT_T, $fn = 6); }}
module lid_nuts(turn) {{
    for (s = LID_SCREWS) translate([s[0], s[1], tub[2] - LID_NUT_ROOF - M3_NUT_T - 0.01])
        rotate(abs(s[0]) > abs(s[1]) ? 0 : 90) nut(turn);
}}
module floor_nuts(turn) {{ for (s = FLOOR_SCREWS) translate([s[0], s[1], FLOOR_NUT_DEPTH - M3_NUT_T - 0.01]) nut(turn); }}
module pod_nuts(turn) {{
    for (s = FLANGE_SCREWS) translate([s[0], s[1], WALL_OUT_Z + TUB_WALL + FLANGE_NUT_ROOF + 0.01]) nut(turn);
}}
intersection() {{ {part}(); {nuts}({turn}); }}
"""


@needs_openscad
@pytest.mark.parametrize("turn", [0, 30])
@pytest.mark.parametrize("part, nuts", [("tub_body", "lid_nuts"), ("tub_body", "floor_nuts"), ("pod", "pod_nuts")])
def test_the_captive_nuts_fit_and_cant_turn(part, nuts, turn, tmp_path):
    probe, out = tmp_path / "probe.scad", tmp_path / "probe.stl"
    probe.write_text(NUTS.format(root=ROOT, part=part, nuts=nuts, turn=turn))
    result = subprocess.run(["openscad", "-o", str(out), str(probe)], capture_output=True, text=True, timeout=600)
    assert "ERROR" not in result.stderr.replace("Current top level object is empty", ""), result.stderr
    overlap = 0.0 if "Current top level object is empty" in result.stderr else volume(out)
    assert overlap > 1.0 if turn else overlap < 1.0


# A thin disk in the membrane over each nut pocket that opens toward the bed.
# Without the membrane the roof's first layer is a ring around the screw's hole,
# printed in mid-air (PR 177 review, F3).
NUT_MEMBRANES = """
include <{root}/cad/params/twinrover_v1.scad>
include <{root}/cad/lib/fits.scad>
include <{root}/cad/joints/joint_C.scad>
include <{root}/cad/joints/joint_A.scad>
include <{root}/cad/joints/tub_floor.scad>
use <{root}/cad/parts/P01_tub/src/P01_tub.scad>
use <{root}/cad/parts/P04_motor_pod/src/P04_motor_pod.scad>
use <{root}/cad/parts/P25_pi_mount/src/P25_pi_mount.scad>
$fn = 32;
module tub_body_disks() {{ for (s = FLOOR_SCREWS) translate([s[0], s[1], FLOOR_NUT_DEPTH + 0.05]) cylinder(d = 3, h = 0.2); }}
module pod_disks() {{
    for (s = FLANGE_SCREWS) translate([s[0], s[1], WALL_OUT_Z + TUB_WALL + FLANGE_NUT_ROOF - 0.25]) cylinder(d = 3, h = 0.2);
}}
module pi_mount_disks() {{ for (h = pi_holes()) translate([h[0], h[1], pi_nut_roof_z() + 0.05]) cylinder(d = 3, h = 0.2); }}
intersection() {{ {part}(); {part}_disks(); }}
"""


@needs_openscad
@pytest.mark.parametrize("part, pockets", [("tub_body", 12), ("pod", 4), ("pi_mount", 4)])
def test_the_nut_pockets_facing_the_bed_have_a_membrane(part, pockets, tmp_path):
    probe, out = tmp_path / "probe.scad", tmp_path / "probe.stl"
    probe.write_text(NUT_MEMBRANES.format(root=ROOT, part=part))
    result = subprocess.run(["openscad", "-o", str(out), str(probe)], capture_output=True, text=True, timeout=600)
    assert "ERROR" not in result.stderr and "WARNING" not in result.stderr, result.stderr
    # Each disk is 1.38 mm^3 with 32 sides.
    assert volume(out) == pytest.approx(1.38 * pockets, rel=0.05)


P19_FIRST_LAYERS = """use <{root}/cad/parts/P19_electronics_plate/src/P19_electronics_plate.scad>
projection(cut = true) translate([0, 0, -0.6]) difference() {{
    plate();
    // The negative control cuts a 3 mm strip across the whole plate.
    if ({split}) translate([-100, -1.5, -1]) cube([300, 3, 2]);
}}
"""


def outer_loops(svg):
    """How many separate pieces a 2D OpenSCAD SVG holds: its loops that wind the
    same way as the largest one. Holes wind the other way."""
    text = svg.read_text()
    path = " ".join(re.findall(r'd="([^"]+)"', text))
    loops = []
    for sub in re.split(r"M", path):
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", sub)]
        if len(nums) >= 6:
            loops.append(list(zip(nums[0::2], nums[1::2])))
    areas = [sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1])) / 2 for loop in loops]
    largest = max(areas, key=abs)
    return sum(1 for a in areas if a * largest > 0)


def p19_first_layer_pieces(tmp_path, split):
    probe = tmp_path / f"probe_{split}.scad"
    probe.write_text(P19_FIRST_LAYERS.format(root=ROOT, split="true" if split else "false"))
    out = tmp_path / f"cut_{split}.svg"
    result = subprocess.run(["openscad", "-D", "$fn=16", "-o", str(out), str(probe)],
                            capture_output=True, text=True, timeout=600)
    assert result.returncode == 0 and out.exists(), result.stderr
    return outer_loops(out)


@needs_openscad
def test_the_electronics_plates_first_layers_are_one_piece(tmp_path):
    # P19 rA's grooves ran the plate's full length on its bed face, so its first
    # 1.2 mm printed as 14 separate strips, which peeled off the bed. Cut the
    # plate 0.6 mm above the bed and check it's one piece there.
    pieces = p19_first_layer_pieces(tmp_path, split=False)
    assert pieces == 1, f"the plate's first layers print in {pieces} pieces"


@needs_openscad
def test_the_first_layer_check_can_fail(tmp_path):
    # A strip cut across the plate leaves two pieces, so the count isn't stuck at 1.
    assert p19_first_layer_pieces(tmp_path, split=True) == 2
