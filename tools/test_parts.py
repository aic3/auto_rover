"""Every printed part renders without a warning and fits the Prusa i3 MK3.

ADR 0009: every part prints on the MK3, whose build volume is 250 x 210 x 210 mm.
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
    "P05_hub/src/P05_hub.scad": ["hub", "ring"],
    "P06_tire/src/P06_tire.scad": [None],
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


def test_every_part_source_is_listed():
    found = {str(p.relative_to(PARTS)) for p in PARTS.glob("*/src/*.scad")}
    assert found == set(PIECES), "list each cad/parts/*/src/*.scad in PIECES with its pieces"


@needs_openscad
@pytest.mark.parametrize("source, piece", CASES, ids=[f"{s.split('/')[0]}-{p or 'part'}" for s, p in CASES])
def test_part_renders_and_fits_the_mk3(source, piece, tmp_path):
    out = tmp_path / "part.stl"
    result = render(source, piece, out)
    assert result.returncode == 0, result.stderr
    assert "WARNING" not in result.stderr and "ERROR" not in result.stderr, result.stderr
    x, y, z = bounds(out)
    footprint = sorted((x, y), reverse=True)
    assert footprint[0] <= BED[0] and footprint[1] <= BED[1], f"{x:.1f} x {y:.1f} mm doesn't fit the MK3's {BED} bed"
    assert z <= MAX_HEIGHT, f"{z:.1f} mm tall, over the MK3's {MAX_HEIGHT} mm"


@needs_openscad
def test_a_piece_that_doesnt_exist_is_refused(tmp_path):
    result = render("P05_hub/src/P05_hub.scad", "spoke", tmp_path / "x.stl")
    assert "piece must be hub or ring" in result.stderr, result.stderr
