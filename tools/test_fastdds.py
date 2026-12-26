"""Checks that sourcing the workspace turns off Fast DDS's type exchange (issue 116). No ROS."""

import pathlib
import subprocess
import xml.etree.ElementTree as ET

BRINGUP = pathlib.Path(__file__).resolve().parent.parent / "ros2_ws" / "src" / "twinrover_bringup"
NS = {"d": "http://www.eprosima.com"}


def test_the_default_participant_has_no_type_exchange():
    participant = ET.parse(BRINGUP / "config" / "fastdds.xml").find(".//d:participant", NS)
    assert participant.get("is_default_profile") == "true"
    properties = {p.find("d:name", NS).text: p.find("d:value", NS).text for p in participant.iterfind(".//d:property", NS)}
    assert properties == {"fastdds.type_propagation": "disabled"}


def test_both_environment_hooks_point_at_it(tmp_path):
    kind, name, path = (BRINGUP / "env-hooks" / "fastdds.dsv.in").read_text().strip().split(";")
    assert (kind, name) == ("set-if-unset", "FASTDDS_DEFAULT_PROFILES_FILE")
    assert (BRINGUP / path.removeprefix("share/@PROJECT_NAME@/")).is_file()

    hook = tmp_path / "fastdds.sh"
    hook.write_text((BRINGUP / "env-hooks" / "fastdds.sh.in").read_text().replace("@PROJECT_NAME@", "twinrover_bringup"))

    def sourced(**env):
        return subprocess.run(["sh", "-uc", f'. {hook}; echo "$FASTDDS_DEFAULT_PROFILES_FILE"'], text=True, check=True,
                              capture_output=True, env={"AMENT_CURRENT_PREFIX": "/ws", **env}).stdout.strip()
    assert sourced() == "/ws/" + path.replace("@PROJECT_NAME@", "twinrover_bringup")
    assert sourced(FASTDDS_DEFAULT_PROFILES_FILE="/mine.xml") == "/mine.xml"
