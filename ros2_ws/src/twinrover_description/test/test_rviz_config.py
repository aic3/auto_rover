"""The RViz config that description.launch.py rviz:=true opens.

The launch starts RViz in the rover's namespace, so the config has to name
the description topic relatively and read it with the durability that
robot_state_publisher publishes. RViz's "Save Config" can rewrite this file,
so these checks catch a save that would break it.
"""

import pathlib
import re

import yaml

PACKAGE = pathlib.Path(__file__).resolve().parent.parent
CONFIG = yaml.safe_load((PACKAGE / "rviz" / "description.rviz").read_text(encoding="utf-8"))
MANAGER = CONFIG["Visualization Manager"]


def display(cls):
    found = [d for d in MANAGER["Displays"] if d["Class"] == cls]
    assert found, f"no {cls} display in rviz/description.rviz"
    return found[0]


def urdf_links():
    names = set()
    for path in (PACKAGE / "urdf").glob("*.xacro"):
        names.update(re.findall(r'<link name="([A-Za-z0-9_]+)"', path.read_text(encoding="utf-8")))
    return names


def test_robot_model_reads_this_rovers_description():
    topic = display("rviz_default_plugins/RobotModel")["Description Topic"]
    # Relative, so it resolves under the rover's namespace.
    assert topic["Value"] == "robot_description"
    # robot_state_publisher publishes it transient-local, once.
    assert topic["Durability Policy"] == "Transient Local"


def test_tf_display_is_on():
    assert display("rviz_default_plugins/TF")["Enabled"] is True


def test_fixed_frame_is_a_urdf_link():
    frame = MANAGER["Global Options"]["Fixed Frame"]
    assert frame in urdf_links(), f"fixed frame {frame!r} is not a link in urdf/*.xacro"
