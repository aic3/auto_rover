"""Tests for twinrover_fleet.fleet and the fleet's wiring. They run without ROS."""

import math
import pathlib

import pytest
import yaml

from twinrover_fleet import fleet

SHARE = pathlib.Path(__file__).resolve().parent.parent
SRC = SHARE.parent
REPO = SRC.parent.parent


def test_a_rover_never_marks_itself():
    table = fleet.PeerTable("rover_1", stale_s=2.0)
    table.update("rover_1", 1.0, 2.0, 0.17, now=0.0)
    table.update("", 1.0, 2.0, 0.17, now=0.0)
    assert table.peers(0.0) == []


def test_peers_are_sorted_and_only_the_latest_pose_counts():
    table = fleet.PeerTable("rover_1", stale_s=2.0)
    table.update("rover_3", 5.0, 5.0, 0.2, now=0.0)
    table.update("rover_2", 1.0, 1.0, 0.17, now=0.0)
    table.update("rover_2", 1.5, 1.0, 0.17, now=0.5)
    assert table.peers(1.0) == [("rover_2", 1.5, 1.0, 0.17), ("rover_3", 5.0, 5.0, 0.2)]


def test_a_quiet_peer_drops_out_and_comes_back():
    table = fleet.PeerTable("rover_1", stale_s=2.0)
    table.update("rover_2", 1.0, 1.0, 0.17, now=0.0)
    assert len(table.peers(2.0)) == 1
    assert table.peers(2.01) == []
    table.update("rover_2", 1.0, 1.0, 0.17, now=3.0)
    assert len(table.peers(3.0)) == 1


def test_a_ring_sits_on_the_circle_with_no_gap_wider_than_the_spacing():
    points = fleet.ring(2.0, -1.0, 0.169, spacing=0.05)
    assert len(points) == math.ceil(2 * math.pi * 0.169 / 0.05)
    for x, y in points:
        assert math.hypot(x - 2.0, y + 1.0) == pytest.approx(0.169)
    gaps = [math.dist(points[i], points[(i + 1) % len(points)]) for i in range(len(points))]
    assert max(gaps) <= 0.05


def test_a_small_ring_still_gets_eight_points():
    assert len(fleet.ring(0, 0, 0.01, spacing=0.05)) == 8


@pytest.mark.parametrize("radius, spacing", [(0, 0.05), (0.2, 0), (-1, 0.05), (float("nan"), 0.05)])
def test_a_ring_refuses_sizes_that_cannot_work(radius, spacing):
    with pytest.raises(ValueError):
        fleet.ring(0, 0, radius, spacing)


def test_peer_points_cover_every_fresh_peer():
    table = fleet.PeerTable("rover_1", stale_s=2.0)
    table.update("rover_2", 0.0, 0.0, 0.2, now=0.0)
    table.update("rover_3", 5.0, 0.0, 0.2, now=-5.0)   # stale at 0.0
    points = fleet.peer_points(table, 0.0, spacing=0.05)
    assert points and all(math.hypot(x, y) == pytest.approx(0.2) for x, y in points)


def test_contact_is_lost_once_and_found_again():
    watch = fleet.ContactWatch(timeout_s=3.0)
    assert watch.heard("rover_2", 0.0) is None
    assert watch.check(3.0) == []
    assert watch.check(3.5) == ["rover_2"]
    assert watch.check(10.0) == []                    # reported once
    assert watch.heard("rover_2", 11.0) == fleet.BACK_IN_CONTACT
    assert watch.heard("rover_2", 11.5) is None
    assert watch.check(12.0) == []


def test_each_aborted_goal_is_reported_once():
    watch = fleet.AbortWatch()
    assert watch.aborted([("a", 2)]) == []                       # 2 executing
    assert watch.aborted([("a", 6)]) == ["a"]                    # 6 aborted
    assert watch.aborted([("a", 6), ("b", 6)]) == ["b"]
    assert watch.aborted([("a", 6), ("b", 6), ("c", 4)]) == []   # 4 succeeded


@pytest.mark.parametrize("newer", [1, 2])
def test_a_preempted_goal_is_not_blocked(newer):
    # Nav2 aborts the running goal when a new one preempts it, so the same
    # status array holds the new goal as accepted (1) or executing (2).
    watch = fleet.AbortWatch()
    assert watch.aborted([("a", 2)]) == []
    assert watch.aborted([("a", 6), ("b", newer)]) == []
    assert watch.aborted([("a", 6), ("b", 2)]) == []             # not reported later either
    assert watch.aborted([("a", 6), ("b", 6)]) == ["b"]          # but the new goal's own abort is


@pytest.mark.parametrize("bad", [0, -1])
def test_timeouts_must_be_positive(bad):
    with pytest.raises(ValueError):
        fleet.PeerTable("r", bad)
    with pytest.raises(ValueError):
        fleet.ContactWatch(bad)


def test_event_kinds_match_the_message():
    text = (SRC / "twinrover_interfaces" / "msg" / "FleetEvent.msg").read_text()
    for name in ("FOUND_OBJECT", "NEED_HELP", "BLOCKED", "LOST_CONTACT", "BACK_IN_CONTACT"):
        assert f"uint8 {name} = {getattr(fleet, name)}" in text


def test_both_costmaps_mark_the_peers():
    nav2 = yaml.safe_load((SRC / "twinrover_navigation" / "config" / "base" / "nav2.yaml").read_text())
    for costmap in ("/**/local_costmap/local_costmap", "/**/global_costmap/global_costmap"):
        layer = nav2[costmap]["ros__parameters"]["obstacle_layer"]
        assert "fleet" in layer["observation_sources"].split()
        source = layer["fleet"]
        assert source["topic"] == "fleet/peers" and source["data_type"] == "PointCloud2"
        assert source["marking"] is True and source["clearing"] is False
        # The cloud is in map. Without sensor_frame the layer takes map's
        # origin as the sensor, and the local costmap drops the whole cloud
        # once that origin is outside its rolling window (PR 138 review).
        assert source["sensor_frame"] == "base_footprint"
        # Marks only clear under the lidar's rays, so we mark no farther.
        assert 0 < source["obstacle_max_range"] <= layer["scan"]["raytrace_max_range"]
        assert source["min_obstacle_height"] < 0.1 < source["max_obstacle_height"]


def test_the_contract_lists_the_fleet_messages():
    contract = (REPO / "docs" / "ros2-contract.md").read_text()
    assert "| `/fleet/poses` | twinrover_interfaces/RoverPose |" in contract
    assert "| `/fleet/events` | twinrover_interfaces/FleetEvent |" in contract


def test_config_values_are_positive():
    config = yaml.safe_load((SHARE / "config" / "fleet.yaml").read_text())
    for node in config.values():
        for key, value in node["ros__parameters"].items():
            assert value > 0, key


def test_our_own_pose_goes_quiet_once_it_is_stale():
    # A map -> odom 2 s old still counts. Past that, slam_toolbox has stopped
    # and the rover drops off /fleet/poses (PR 142 review, F3).
    assert fleet.fresh(stamp=98.0, now=100.0, stale_s=2.0)
    assert fleet.fresh(stamp=100.0, now=100.0, stale_s=2.0)
    assert not fleet.fresh(stamp=97.9, now=100.0, stale_s=2.0)
