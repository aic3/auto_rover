"""Tests for twinrover_navigation.params. They run without ROS."""

import ast
import math
import pathlib

import pytest
import yaml

from twinrover_description.profile import buildable_profiles, config_layers, footprint, load_profile, profiles_dir
from twinrover_navigation import params

SHARE = pathlib.Path(__file__).resolve().parent.parent
PROFILES = buildable_profiles(profiles_dir())


@pytest.fixture
def v1():
    return load_profile(profiles_dir() / "twinrover_v1.yaml")


def corners(points):
    return ast.literal_eval(points)


def test_rectangle_is_centered():
    assert corners(params.rectangle(0.2, 0.1)) == [[0.1, 0.05], [0.1, -0.05], [-0.1, -0.05], [-0.1, 0.05]]


def test_approach_zone_is_the_footprint(v1):
    length, width, _ = footprint(v1)
    approach = corners(params.collision_monitor(v1)["FootprintApproach"]["points"])
    assert approach[0] == pytest.approx([length / 2, width / 2], abs=1e-3)


def test_scan_topic_comes_from_the_lidar(v1):
    v1["sensors"]["lidar"]["topic"] = "lidar/scan"
    assert params.collision_monitor(v1)["scan"] == {"enabled": True, "topic": "lidar/scan"}


def test_no_enabled_lidar_disables_the_scan_source(v1):
    v1["enabled_sensors"].remove("lidar")
    assert params.lidar_topic(v1) is None
    assert params.collision_monitor(v1)["scan"] == {"enabled": False}


def test_layers_merge_in_order_and_the_profile_wins(tmp_path):
    base, overlay = tmp_path / "base.yaml", tmp_path / "overlay.yaml"
    base.write_text("/**/n:\n  ros__parameters: {a: 1, b: 1, c: 1}\n")
    overlay.write_text("/**/n:\n  ros__parameters: {b: 2, c: 2}\n")
    merged = params.build([base, overlay], "/**/n", {"c": 3})
    assert merged == {"/**/n": {"ros__parameters": {"a": 1, "b": 2, "c": 3}}}


@pytest.mark.parametrize("name", PROFILES)
def test_every_profile_gives_complete_collision_monitor_params(name):
    profile = load_profile(profiles_dir() / name)
    files = config_layers(SHARE, "collision_monitor.yaml", profile["environment"])
    merged = params.build(files, params.COLLISION_MONITOR, params.collision_monitor(profile))
    cm = merged[params.COLLISION_MONITOR]["ros__parameters"]
    for polygon in cm["polygons"]:
        assert len(corners(cm[polygon]["points"])) == 4, polygon
    for source in cm["observation_sources"]:
        # A disabled source (a profile with no lidar, ADR 0005) needs no topic.
        assert cm[source].get("topic") or cm[source]["enabled"] is False, source
    assert (cm["cmd_vel_in_topic"], cm["cmd_vel_out_topic"]) == ("cmd_vel_mux", "cmd_vel")
    assert cm["enable_stamped_cmd_vel"] is True


def nav_files(environment):
    return params.nav_files(SHARE, environment)


def value(nav, node, name):
    section, key = params.lookup(nav, node, name)
    return section[key]


def test_lookup_names_a_missing_parameter():
    with pytest.raises(KeyError, match="FollowPath.nope"):
        params.lookup({"n": {"ros__parameters": {"FollowPath": {}}}}, "n", "FollowPath.nope")


def test_navigation_takes_the_lidar_and_footprint(v1):
    nav = params.navigation(v1)
    assert value(nav, "/**/slam_toolbox", "scan_topic") == "scan"
    assert value(nav, "/**/slam_toolbox", "max_laser_range") == 12.0
    length, width, radius = footprint(v1)
    for costmap in params.COSTMAPS:
        assert value(nav, costmap, "obstacle_layer.scan.topic") == "scan"
        assert value(nav, costmap, "footprint") == params.rectangle(length, width)
        assert value(nav, costmap, "inflation_layer.inflation_radius") > radius


def inflation_cost(distance, radius, inscribed, scaling):
    """Nav2's inflation cost at `distance` from an obstacle (InflationLayer::computeCost)."""
    if distance <= inscribed:
        return 253
    if distance > radius:
        return 0
    return 252 * math.exp(-scaling * (distance - inscribed))


@pytest.mark.parametrize("environment", ["indoor", "outdoor"])
def test_the_planner_keeps_to_the_middle_of_a_doorway(v1, environment):
    # Issue 128: at the middle of a 0.9 m doorway, 0.45 m from each jamb, the
    # planner's cost should still be well above zero, so Smac 2D keeps to the
    # middle and swings wide round a jamb. The local costmap, which RPP's
    # collision check reads, stays as it was.
    nav = params.merged(nav_files(environment), v1)
    length, width, _ = footprint(v1)
    inscribed = min(length, width) / 2

    def cost(costmap):
        radius = value(nav, costmap, "inflation_layer.inflation_radius")
        scaling = value(nav, costmap, "inflation_layer.cost_scaling_factor")
        return inflation_cost(0.45, radius, inscribed, scaling)

    assert cost(params.GLOBAL_COSTMAP) > 80        # about 93 with 0.549 m and 3.0, 48 with 5.0
    assert cost(params.LOCAL_COSTMAP) == 0         # 0.349 m stops short of the middle


def test_bt_navigator_uses_our_behavior_tree():
    values = params.behavior_tree(str(SHARE))
    path = pathlib.Path(values["/**/bt_navigator"]["ros__parameters"]["default_nav_to_pose_bt_xml"])
    assert path == SHARE / "behavior_trees" / "navigate_to_pose.xml"
    assert path.is_file()


def test_launch_params_point_bt_navigator_at_our_tree(v1):
    # What navigation.launch.py writes: without the tree, bt_navigator would
    # quietly fall back to Nav2's default and its checked backup.
    nav = params.for_launch(str(SHARE), v1)
    assert value(nav, "/**/bt_navigator", "default_nav_to_pose_bt_xml") == str(SHARE / "behavior_trees" / "navigate_to_pose.xml")
    assert value(nav, "/**/bt_navigator", "global_frame") == "map"      # nav2.yaml's values are still there
    planner = value(nav, params.GLOBAL_COSTMAP, "inflation_layer.inflation_radius")
    assert planner == value(params.navigation(v1), params.GLOBAL_COSTMAP, "inflation_layer.inflation_radius")


def test_the_backup_recovery_can_leave_a_door_jamb():
    # Issue 128: a rover against a jamb fails every collision-checked move, so
    # the backup runs unchecked (the collision monitor still guards it), and
    # comes before Spin, which can't turn there.
    import xml.etree.ElementTree as ET
    tree = ET.parse(SHARE / "behavior_trees" / "navigate_to_pose.xml")
    # Our own ID, so bt_navigator doesn't skip it or Nav2's tree as a duplicate.
    assert tree.getroot().get("main_tree_to_execute") == "TwinRoverNavigateToPose"
    assert tree.find("BehaviorTree").get("ID") == "TwinRoverNavigateToPose"
    backups = tree.findall(".//BackUp")
    assert len(backups) == 1
    assert backups[0].get("disable_collision_checks") == "true"
    recoveries = [child.tag for child in tree.find(".//RoundRobin[@name='RecoveryActions']")]
    assert recoveries == ["Sequence", "BackUp", "Spin", "Wait"]


def codes_checked(node):
    return {int(code) for code in node.get("error_codes_to_check").split(";")}


def test_near_goal_and_empty_planner_aborts_get_a_recovery():
    # Issue 129: the controller's 103 ("0 poses") ended goals at the goal.
    # Issue 131: the planner aborted once with error 0 and no message.
    # Nav2's WouldA...RecoveryHelp ignore error_codes_to_check, so neither may
    # stand where we need our own list.
    import xml.etree.ElementTree as ET
    tree = ET.parse(SHARE / "behavior_trees" / "navigate_to_pose.xml")
    planner_retry = tree.find(".//RecoveryNode[@name='ComputePathToPose']/Sequence")
    planner_check = planner_retry[0]
    assert planner_check.tag == "AreErrorCodesPresent"
    assert planner_check.get("error_code") == "{compute_path_error_code}"
    assert codes_checked(planner_check) == {0, 200, 207, 208}

    outer_check = tree.find(".//RecoveryNode[@name='NavigateRecovery']/Sequence/Fallback")
    controller_check, planner_outer = list(outer_check)
    assert controller_check.tag == "AreErrorCodesPresent"
    assert controller_check.get("error_code") == "{follow_path_error_code}"
    assert codes_checked(controller_check) == {100, 103, 104, 105, 106}
    assert planner_outer.tag == "WouldAPlannerRecoveryHelp"
    # A WouldA...RecoveryHelp with its own list would silently use Nav2's.
    for node in tree.iter():
        assert not (node.tag.startswith("WouldA") and node.get("error_codes_to_check"))


def test_navigation_needs_a_lidar(v1):
    v1["enabled_sensors"].remove("lidar")
    with pytest.raises(ValueError, match="lidar_2d"):
        params.navigation(v1)


def test_the_profile_caps_speeds(v1):
    v1["drive"].update(max_speed=0.2, max_yaw_rate=0.5)
    nav = params.merged(nav_files("indoor"), v1)
    assert value(nav, "/**/controller_server", "FollowPath.max_linear_vel") == 0.2
    assert value(nav, "/**/controller_server", "FollowPath.min_linear_vel") == 0.0
    assert value(nav, "/**/controller_server", "FollowPath.min_angular_vel") == -0.5
    assert value(nav, "/**/behavior_server", "max_rotational_vel") == 0.5


def test_a_faster_profile_keeps_the_config_speeds(v1):
    v1["drive"].update(max_speed=5.0, max_yaw_rate=10.0)
    nav = params.merged(nav_files("indoor"), v1)
    assert value(nav, "/**/controller_server", "FollowPath.max_linear_vel") == 0.5


def test_outdoor_overlay_lowers_speeds(v1):
    assert value(params.merged(nav_files("outdoor"), v1), "/**/controller_server", "FollowPath.max_linear_vel") == 0.3


@pytest.mark.parametrize("name", PROFILES)
def test_every_profile_with_a_lidar_gives_capped_twist_params(name):
    profile = load_profile(profiles_dir() / name)
    if params.lidar(profile) is None:
        pytest.skip("no lidar, so no navigation (ADR 0005)")
    nav = params.merged(nav_files(profile["environment"]), profile)
    for node, key, limit, sign in params.SPEED_LIMITS:
        assert abs(value(nav, node, key)) <= profile["drive"][limit], key
    for node in ("/**/controller_server", "/**/behavior_server"):
        assert value(nav, node, "enable_stamped_cmd_vel") is True


def test_rpp_applies_its_speed_limits(v1):
    # Without the dynamic window, RPP ignores everything in SPEED_LIMITS but max_linear_vel.
    nav = params.merged(nav_files("indoor"), v1)
    assert value(nav, "/**/controller_server", "FollowPath.use_dynamic_window") is True
    assert value(nav, "/**/controller_server", "FollowPath.allow_reversing") is False
    assert value(nav, "/**/controller_server", "FollowPath.min_linear_vel") == 0.0


def test_the_map_and_frames_follow_the_contract(v1):
    nav = params.merged(nav_files("indoor"), v1)
    assert value(nav, "/**/slam_toolbox", "map_name") == "map"   # relative, so per rover
    assert value(nav, "/**/slam_toolbox", "base_frame") == "base_footprint"
    for node in ("/**/bt_navigator", "/**/behavior_server", *params.COSTMAPS):
        assert value(nav, node, "robot_base_frame") == "base_footprint", node


@pytest.mark.parametrize("name", PROFILES)
def test_costmaps_keep_lidar_points(name):
    # The scan source drops points above max_obstacle_height, which defaults to 0.0.
    # base_link sits on the axle plane, one wheel radius above base_footprint.
    profile = load_profile(profiles_dir() / name)
    sensor = params.lidar(profile)
    if sensor is None:
        pytest.skip("no lidar, so no navigation (ADR 0005)")
    height = profile["geometry"]["wheel_radius"] + sensor["xyz"][2]
    nav = params.merged(nav_files(profile["environment"]), profile)
    for costmap in params.COSTMAPS:
        scan = value(nav, costmap, "obstacle_layer.scan")
        assert scan.get("min_obstacle_height", 0.0) < height < scan["max_obstacle_height"], costmap


def test_write_round_trips(v1, tmp_path):
    nav = params.merged(nav_files("outdoor"), v1)
    path = params.write(nav, tmp_path)
    text = pathlib.Path(path).read_text()
    assert "&" not in text and "*id" not in text    # no YAML anchors between the costmaps
    assert yaml.safe_load(text) == nav


def test_slam_toolbox_skips_the_lifecycle_bond(v1):
    # No lifecycle manager runs, so lifecycle_up.sh drives its transitions.
    # The Lyrical release also crashes creating the bond (slam_toolbox#921).
    nav = params.merged(nav_files("indoor"), v1)
    assert value(nav, "/**/slam_toolbox", "use_lifecycle_manager") is False


@pytest.mark.parametrize("node", ["controller_server", "planner_server", "behavior_server", "bt_navigator"])
def test_nav2_servers_skip_the_lifecycle_bond(v1, node):
    # No lifecycle manager reads a bond, so none is made (bond_heartbeat_period 0).
    nav = params.merged(nav_files("indoor"), v1)
    assert value(nav, f"/**/{node}", "bond_heartbeat_period") == 0.0


def test_the_collision_monitor_skips_the_lifecycle_bond():
    path = SHARE / "config" / "base" / "collision_monitor.yaml"
    config = yaml.safe_load(path.read_text())
    assert config["/**/collision_monitor"]["ros__parameters"]["bond_heartbeat_period"] == 0.0


def test_the_collision_monitor_never_goes_quiet_while_it_blocks_a_command():
    # The ESP32 takes 1 s without commands after an e-stop as the controls being let go (PR 171 review, F1).
    path = SHARE / "config" / "base" / "collision_monitor.yaml"
    config = yaml.safe_load(path.read_text())["/**/collision_monitor"]["ros__parameters"]
    assert config["stop_pub_timeout"] >= 1e6


def test_a_taller_lidar_raises_the_obstacle_height(v1):
    v1["sensors"]["lidar"]["xyz"][2] = 0.6
    scan = value(params.navigation(v1), params.COSTMAPS[0], "obstacle_layer.scan")
    assert scan["max_obstacle_height"] > v1["geometry"]["wheel_radius"] + 0.6


def test_the_lidar_must_sit_on_base_link(v1):
    v1["sensors"]["lidar"]["parent"] = "mast_link"
    with pytest.raises(ValueError, match="base_link"):
        params.navigation(v1)


# Slowest command that starts the sim rover turning in place (phase E, issue #9).
BREAKAWAY_YAW_RATE = 0.4    # rad/s


@pytest.mark.parametrize("environment", ["indoor", "outdoor"])
def test_the_first_turn_command_breaks_the_rover_loose(v1, environment):
    # From a standstill, RPP's turn in place (rotateToHeading) allows max_angular_accel / frequency
    # in the first step. Below the breakaway rate the rover never turns, the
    # measured rate stays 0, and every goal aborts for lack of progress.
    nav = params.merged(nav_files(environment), v1)
    step = value(nav, "/**/controller_server", "FollowPath.max_angular_accel") / \
        value(nav, "/**/controller_server", "controller_frequency")
    assert step >= BREAKAWAY_YAW_RATE
    assert value(nav, "/**/controller_server", "FollowPath.rotate_to_heading_angular_vel") >= BREAKAWAY_YAW_RATE


# The iteration-0 courses keep a path to every goal at least this far past the
# rover's circumscribed radius (twinrover_eval.course.MARGIN).
COURSE_MARGIN = 0.05    # m


@pytest.mark.parametrize("environment", ["indoor", "outdoor"])
def test_tight_spots_settings_that_passed_the_gate(v1, environment):
    # Phase E (issue #9): NavFn failed to trace a path through unmapped space,
    # with A* on the owner's PC and with Dijkstra in CI (issue 126), so we plan
    # with Smac 2D. With a 0.8 m lookahead RPP cut corners and stopped 2 to 6 cm from
    # posts, where a 5 cm local costmap cell couldn't tell the corner from the
    # post. Together these took the gate from 19 to 24 of 24 goals.
    nav = params.merged(nav_files(environment), v1)
    assert value(nav, "/**/planner_server", "GridBased.plugin") == "nav2_smac_planner::SmacPlanner2D"
    assert value(nav, "/**/planner_server", "GridBased.allow_unknown") is True
    assert value(nav, "/**/controller_server", "FollowPath.max_lookahead_dist") <= 0.45
    assert value(nav, "/**/local_costmap/local_costmap", "resolution") <= COURSE_MARGIN / 2


@pytest.mark.parametrize("environment", ["indoor", "outdoor"])
def test_a_turn_at_the_goal_counts_as_progress(v1, environment):
    # Issue 129: with only travel counting, a rover turning to the goal's
    # heading in place failed the progress check after 10 s.
    nav = params.merged(nav_files(environment), v1)
    assert value(nav, "/**/controller_server", "progress_checker.plugin") == "nav2_controller::PoseProgressChecker"
    assert 0 < value(nav, "/**/controller_server", "progress_checker.required_movement_angle") <= 1.0


@pytest.mark.parametrize("environment", ["indoor", "outdoor"])
def test_bt_navigator_settings_from_ci_failures(v1, environment):
    # Issue 131: Nav2's 20 ms server timeout aborted a goal with error 107, and
    # the unused navigate_through_poses navigator once kept bt_navigator from
    # activating for 2 min. PR 143: with Nav2's 1 s wait for a server when
    # the tree loads, scout's tree failed 15 times on is_path_valid.
    nav = params.merged(nav_files(environment), v1)
    assert value(nav, "/**/bt_navigator", "default_server_timeout") >= 100
    assert value(nav, "/**/bt_navigator", "wait_for_service_timeout") >= 10000
    assert value(nav, "/**/bt_navigator", "navigators") == ["navigate_to_pose"]
    assert value(nav, "/**/bt_navigator", "navigate_to_pose.plugin") == "nav2_bt_navigator::NavigateToPoseNavigator"


# Localizing in a saved map (ADR 0010).

def saved_map(tmp_path, name="house"):
    for suffix in params.MAP_SUFFIXES:
        (tmp_path / (name + suffix)).write_text("x")
    return tmp_path / name


def test_no_map_builds_a_new_one():
    assert params.localization("", "") == {}


def test_a_map_switches_slam_toolbox_to_localization(tmp_path):
    stem = saved_map(tmp_path)
    assert params.localization(str(stem), "1.5, -0.4,3.14") == {
        "mode": "localization", "map_file_name": str(stem), "map_start_pose": [1.5, -0.4, 3.14]}


def test_the_map_may_be_named_by_its_posegraph(tmp_path):
    stem = saved_map(tmp_path)
    assert params.map_stem(str(stem) + ".posegraph") == str(stem)


def test_a_relative_map_becomes_absolute(tmp_path, monkeypatch):
    saved_map(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert params.map_stem("house") == str(tmp_path / "house")


@pytest.mark.parametrize("suffix", params.MAP_SUFFIXES)
def test_a_missing_map_file_is_named(tmp_path, suffix):
    stem = saved_map(tmp_path)
    (tmp_path / ("house" + suffix)).unlink()
    with pytest.raises(ValueError, match=f"no {stem}{suffix}"):
        params.localization(str(stem), "0,0,0")


def test_a_map_needs_a_start_pose(tmp_path):
    with pytest.raises(ValueError, match="set map_pose"):
        params.localization(str(saved_map(tmp_path)), "")


def test_a_start_pose_needs_a_map():
    with pytest.raises(ValueError, match="without map:="):
        params.localization("", "0,0,0")


@pytest.mark.parametrize("text", ["1,2", "1,2,3,4", "a,b,c", "1,nan,0", "1,2,inf", ""])
def test_a_bad_start_pose_is_refused(text):
    with pytest.raises(ValueError, match="x,y,yaw"):
        params.map_pose(text)
