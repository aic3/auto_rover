"""The base_footprint to base_link joint that Unity's ground truth assumes.

The URDF Importer leaves base_footprint as a static GameObject, so
GroundTruthTwin reads base_link and steps down to base_footprint with
GroundTruth.FootprintPosition (Unity Core). That step is the wheel radius
along base_link's z axis with no rotation. If this joint changes, change that
function too (PR 85 review, F1).
"""

import pathlib
import xml.etree.ElementTree as ET

PACKAGE = pathlib.Path(__file__).resolve().parent.parent
XACRO_NS = "{http://www.ros.org/wiki/xacro}"


def chassis_macro():
    root = ET.parse(PACKAGE / "urdf" / "chassis.xacro").getroot()
    macro = root.find(f"{XACRO_NS}macro[@name='chassis']")
    assert macro is not None, "no chassis macro in urdf/chassis.xacro"
    return macro


def test_r_is_the_wheel_radius():
    macro = chassis_macro()
    r = macro.find(f"{XACRO_NS}property[@name='r']")
    assert r is not None and r.get("value") == "${g['wheel_radius']}"


def test_base_link_is_one_wheel_radius_above_base_footprint():
    joint = chassis_macro().find("joint[@name='base_footprint_joint']")
    assert joint is not None, "no base_footprint_joint in urdf/chassis.xacro"
    assert joint.get("type") == "fixed"
    assert joint.find("parent").get("link") == "base_footprint"
    assert joint.find("child").get("link") == "base_link"
    origin = joint.find("origin")
    assert origin.get("xyz").split() == ["0", "0", "${r}"]
    assert origin.get("rpy") in (None, "0 0 0")
