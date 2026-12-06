"""Check the .meta rule in unity/README.md against the files git tracks.

Unity writes a .meta file with a GUID beside every asset and folder, and
scenes and asmdef references find assets by that GUID. Most of Runtime/ is
written without Unity, so nothing else catches a new file without its .meta.
Folders whose names end in ~ are skipped, as Unity skips them.
"""
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
ROOTS = ["unity/Packages/com.twinrover.sim", "unity/TwinRoverSim/Assets"]
GUID = re.compile(r"^guid: ([0-9a-f]{32})$", re.MULTILINE)


def tracked(root):
    out = subprocess.run(["git", "ls-files", "-z", "--", root], cwd=REPO,
                         capture_output=True, text=True, check=True).stdout
    return [p for p in out.split("\0") if p]


def imported(path):
    """True if Unity imports this path, so it needs a .meta."""
    parts = Path(path).parts
    return not any(p.endswith("~") or p.startswith(".") for p in parts)


def assets_and_metas(root):
    every = tracked(root)
    files = [p for p in every if imported(p)]
    metas = {p for p in files if p.endswith(".meta")}
    assets = {p for p in files if not p.endswith(".meta")}
    # Every folder Unity imports below the root is an asset too, even one that
    # only holds a skipped folder, such as Tests/ around Tests/Core~/.
    for p in every:
        parent = Path(p).parent
        while parent != Path(root) and Path(root) in parent.parents:
            if imported(parent.as_posix()):
                assets.add(parent.as_posix())
            parent = parent.parent
    return assets, metas


def find_problems(assets, metas):
    """Return (missing, orphaned): assets without a .meta, and .meta files without an asset."""
    missing = sorted(a for a in assets if a + ".meta" not in metas)
    orphaned = sorted(m for m in metas if m[:-len(".meta")] not in assets)
    return missing, orphaned


def duplicate_guids(texts):
    """texts maps a .meta path to its contents. Return {guid: [paths]} for GUIDs used more than once."""
    seen = {}
    for path, text in texts.items():
        m = GUID.search(text)
        if m:
            seen.setdefault(m.group(1), []).append(path)
    return {g: sorted(ps) for g, ps in seen.items() if len(ps) > 1}


@pytest.mark.parametrize("root", ROOTS)
def test_every_asset_has_a_meta_and_no_meta_is_orphaned(root):
    assets, metas = assets_and_metas(root)
    assert assets, f"git tracks nothing Unity imports under {root}"
    missing, orphaned = find_problems(assets, metas)
    assert not missing, "No .meta (open the project in Unity and commit the .meta it writes): " + ", ".join(missing)
    assert not orphaned, ".meta with no asset (delete it): " + ", ".join(orphaned)


def test_every_meta_has_a_guid_and_no_guid_is_used_twice():
    texts = {}
    for root in ROOTS:
        for p in tracked(root):
            if p.endswith(".meta") and imported(p):
                texts[p] = (REPO / p).read_text(encoding="utf-8")
    assert texts
    no_guid = sorted(p for p, t in texts.items() if not GUID.search(t))
    assert not no_guid, "No guid line: " + ", ".join(no_guid)
    dupes = duplicate_guids(texts)
    assert not dupes, "GUIDs used more than once: " + "; ".join(f"{g}: {', '.join(ps)}" for g, ps in dupes.items())


def test_find_problems_reports_a_missing_and_an_orphaned_meta():
    assets = {"R/Core", "R/Core/A.cs", "R/Core/B.cs"}
    metas = {"R/Core.meta", "R/Core/A.cs.meta", "R/Core/Old.cs.meta"}
    assert find_problems(assets, metas) == (["R/Core/B.cs"], ["R/Core/Old.cs.meta"])


def test_duplicate_guids_finds_a_copied_meta():
    g = "0123456789abcdef0123456789abcdef"
    texts = {"a.cs.meta": f"fileFormatVersion: 2\nguid: {g}\n", "b.cs.meta": f"fileFormatVersion: 2\nguid: {g}\n",
             "c.cs.meta": "fileFormatVersion: 2\nguid: ffffffffffffffffffffffffffffffff\n"}
    assert duplicate_guids(texts) == {g: ["a.cs.meta", "b.cs.meta"]}


def test_folders_ending_in_tilde_are_skipped():
    assert not imported("unity/Packages/com.twinrover.sim/Tests/Core~/X.cs")
    assert imported("unity/Packages/com.twinrover.sim/Runtime/Core/X.cs")
