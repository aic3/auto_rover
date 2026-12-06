"""Every URDF link Unity simulates needs an <inertial>.

Without one, Unity's URDF Importer makes the link 1 kg with 1 kg·m² of
inertia. Phase C found that on the sensor frames, which added 7 kg to
twinrover_v1 (PR 107). base_footprint is the exception: the importer gives it
no ArticulationBody, so it has no mass to set.
"""

import pathlib
import xml.etree.ElementTree as ET

PACKAGE = pathlib.Path(__file__).resolve().parent.parent
XACRO_NS = "{http://www.ros.org/wiki/xacro}"
MASSLESS = {"base_footprint"}


def links():
    for path in sorted((PACKAGE / "urdf").rglob("*.xacro")):
        for link in ET.parse(path).getroot().iter("link"):
            yield path.relative_to(PACKAGE), link


def test_there_are_links_to_check():
    assert len(list(links())) >= 4


def test_every_link_has_an_inertial():
    missing = []
    for path, link in links():
        name = link.get("name")
        if name in MASSLESS:
            continue
        # The inertial is either written out or comes from an *_inertia macro.
        if link.find("inertial") is None and not any(
                child.tag.startswith(XACRO_NS) and child.tag.endswith("_inertia") for child in link):
            missing.append(f"{path}: {name}")
    assert not missing, f"links with no inertial: {missing}"
