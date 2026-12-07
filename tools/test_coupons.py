"""The tolerance coupon renders for every material, and its results have a place in the profile.

The OpenSCAD tests need OpenSCAD and skip without it. CI's `cad` job installs it.
"""

import pathlib
import shutil
import subprocess

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
COUPON = ROOT / "cad" / "coupons" / "tolerance_coupon.scad"
BASE = ROOT / "ros2_ws" / "src" / "twinrover_description" / "profiles" / "base.yaml"

needs_openscad = pytest.mark.skipif(not shutil.which("openscad"), reason="OpenSCAD isn't installed")


def openscad(material, out, *extra, source=COUPON):
    # An unknown variable is only a warning, and OpenSCAD then uses a default and
    # still writes a valid file (PR 70 review, F1). --hardwarnings makes an STL
    # export exit 1 on it, but a CSG export still exits 0, so every test also
    # reads stderr. Without -q, warnings and errors are printed there.
    return subprocess.run(["openscad", "--hardwarnings", *extra, "-D", f'material="{material}"',
                           "-o", str(out), str(source)], capture_output=True, text=True, timeout=300)


def assert_clean(result):
    assert result.returncode == 0, result.stderr
    assert "WARNING" not in result.stderr and "ERROR" not in result.stderr, result.stderr


@needs_openscad
@pytest.mark.parametrize("material", ["PLA", "TPU"])
def test_coupon_renders(material, tmp_path):
    # $fn=24 renders the mesh about 3 times faster than the file's 64 and still checks it.
    out = tmp_path / f"coupon_{material}.stl"
    assert_clean(openscad(material, out, "-D", "$fn=24"))
    assert out.stat().st_size > 10_000


@needs_openscad
def test_asa_evaluates(tmp_path):
    # ASA is the PLA geometry with another word engraved, so evaluating the
    # script (CSG export, no mesh) is enough.
    assert_clean(openscad("ASA", tmp_path / "coupon_ASA.csg"))


@needs_openscad
def test_unknown_material_is_refused(tmp_path):
    result = openscad("PETG", tmp_path / "x.csg")
    assert "ERROR" in result.stderr and "material must be PLA, ASA or TPU" in result.stderr, result.stderr


@needs_openscad
def test_a_typo_in_the_coupon_fails_the_render(tmp_path):
    # The check F1 asked for: an unknown variable must fail, not quietly give 2 mm holes.
    broken = tmp_path / "tolerance_coupon.scad"
    text = COUPON.read_text()
    assert "screw_d + hole_offsets[i]" in text
    broken.write_text(text.replace("screw_d + hole_offsets[i]", "screw_d + hole_offset[i]"))
    result = openscad("PLA", tmp_path / "x.csg", source=broken)
    with pytest.raises(AssertionError):
        assert_clean(result)
    assert "unknown variable 'hole_offset'" in result.stderr


def test_profile_has_a_slot_for_every_coupon_measurement():
    tolerances = yaml.safe_load(BASE.read_text())["materials"]["tolerances"]
    for rigid in ("PLA", "ASA"):
        assert set(tolerances[rigid]) == {"hole_offset", "insert_bore", "latch_clearance"}
    assert set(tolerances["TPU95A"]) == {"key_clearance"}


MEDIA = ROOT / "cad" / "coupons" / "media"


@needs_openscad
@pytest.mark.parametrize("step", ["holes", "slots", "inserts"])
def test_animation_scene_evaluates(step, tmp_path):
    # The README's animations draw the coupon from its own functions, so a
    # renamed or removed one fails here, not in a GIF nobody re-rendered
    # (PR 117 review, F4). Evaluating the script is enough. A PNG needs a display.
    result = subprocess.run(["openscad", "--hardwarnings", "-D", f'step="{step}"', "-D", "bulge=true",
                             "-o", str(tmp_path / f"{step}.csg"), str(MEDIA / "coupon_steps.scad")],
                            capture_output=True, text=True, timeout=300)
    assert_clean(result)


def test_animation_captions_follow_the_coupon():
    # render.py reads the step lists from tolerance_coupon.scad. Each animation
    # must find the README's example fit in its row and name it in the last caption.
    import importlib.util
    spec = importlib.util.spec_from_file_location("coupon_render", MEDIA / "render.py")
    render = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(render)
    expected = {"holes": "hole_offset: 0.20", "slots": "latch_clearance: 0.30", "inserts": "insert_bore: 4.10"}
    for name, build in render.ANIMATIONS.items():
        shots, camera = build()
        assert expected[name] in shots[-1]["caption"]
        assert all(len(camera(s["start"])) == 6 for s in shots)
