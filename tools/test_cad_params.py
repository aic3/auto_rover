"""Every generated params file in cad/params loads in OpenSCAD without a warning.

The part CAD includes these files, so a value OpenSCAD can't read would break
every part. Needs OpenSCAD and skips without it. CI's `cad` job installs it.
"""

import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARAMS = ROOT / "cad" / "params"

needs_openscad = pytest.mark.skipif(not shutil.which("openscad"), reason="OpenSCAD isn't installed")


def evaluate(source, tmp_path):
    # A CSG export evaluates the script without meshing. Read stderr too, since
    # a CSG export exits 0 on a warning.
    return subprocess.run(["openscad", "--hardwarnings", "-o", str(tmp_path / "out.csg"), str(source)],
                          capture_output=True, text=True, timeout=120)


def test_there_are_params():
    assert sorted(p.name for p in PARAMS.glob("*.scad")), "cad/params is empty"


@needs_openscad
@pytest.mark.parametrize("params", sorted(PARAMS.glob("*.scad")), ids=lambda p: p.name)
def test_params_load(params, tmp_path):
    probe = tmp_path / "probe.scad"
    probe.write_text(f'include <{params}>\n'
                     'echo(wheel_radius = wheel_radius, track = track, tub = tub);\n'
                     'assert(wheel_radius > 0 && tub[0] > 0, "geometry did not load");\n')
    result = evaluate(probe, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "WARNING" not in result.stderr and "ERROR" not in result.stderr, result.stderr
    assert "ECHO: wheel_radius = " in result.stderr, result.stderr
