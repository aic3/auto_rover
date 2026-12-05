"""The tolerance coupon renders for every material, and its results have a place in the profile.

The render test needs OpenSCAD and skips without it.
"""

import pathlib
import shutil
import subprocess

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
COUPON = ROOT / "cad" / "coupons" / "tolerance_coupon.scad"
BASE = ROOT / "ros2_ws" / "src" / "twinrover_description" / "profiles" / "base.yaml"


@pytest.mark.parametrize("material", ["PLA", "ASA", "TPU"])
def test_coupon_renders(material, tmp_path):
    if not shutil.which("openscad"):
        pytest.skip("OpenSCAD isn't installed")
    out = tmp_path / f"coupon_{material}.stl"
    result = subprocess.run(["openscad", "-q", "-D", f'material="{material}"', "-o", str(out), str(COUPON)],
                            capture_output=True, text=True, timeout=300)
    assert result.returncode == 0 and "WARNING" not in result.stderr and "ERROR" not in result.stderr, result.stderr
    assert out.stat().st_size > 10_000


def test_unknown_material_is_refused(tmp_path):
    if not shutil.which("openscad"):
        pytest.skip("OpenSCAD isn't installed")
    result = subprocess.run(["openscad", "-q", "-D", 'material="PETG"', "-o", str(tmp_path / "x.stl"), str(COUPON)],
                            capture_output=True, text=True, timeout=300)
    assert "material must be PLA, ASA or TPU" in result.stderr


def test_profile_has_a_slot_for_every_coupon_measurement():
    tolerances = yaml.safe_load(BASE.read_text())["materials"]["tolerances"]
    for rigid in ("PLA", "ASA"):
        assert set(tolerances[rigid]) == {"hole_offset", "insert_bore", "latch_clearance"}
    assert set(tolerances["TPU95A"]) == {"key_clearance"}
