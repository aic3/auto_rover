"""Tests for the robot profile loader: inheritance, merge rules and validation."""

import pathlib
import re

import pytest
import yaml

from twinrover_description import profile as prof

PROFILES = pathlib.Path(__file__).resolve().parent.parent / "profiles"


def write(tmp_path, name, data):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data))
    return path


def minimal(**overrides):
    """A small valid profile we can break one field at a time."""
    data = {
        "schema_version": 1,
        "name": "test",
        "namespace": "test",
        "environment": "indoor",
        "geometry": {
            "wheel_radius": 0.05, "wheel_width": 0.036, "wheelbase": 0.14, "track": 0.2, "ground_clearance": 0.04,
            "tub": {"length": 0.19, "width": 0.16, "height": 0.05},
            "lid_thickness": 0.004, "shell": {"length": 0.2, "width": 0.17, "height": 0.06, "z_bottom": 0.062},
        },
        "mass": {"body": 2.6, "wheel": 0.15},
        "drive": {"max_speed": 0.6, "max_yaw_rate": 2.0, "max_wheel_speed": 0.65, "cmd_timeout_s": 0.5},
        "power": {"battery": {"cells": 3, "capacity_ah": 5.2, "cell_curve": [[3.0, 0], [3.7, 50], [4.2, 100]],
                              "cell_low_v": 3.5, "cell_critical_v": 3.3, "cell_cutoff_v": 3.0}},
        "sensors": {
            "lidar": {"type": "lidar_2d", "parent": "base_link", "xyz": [0, 0, 0.1], "rpy": [0, 0, 0],
                      "params": {"range_min": 0.02, "range_max": 12.0}},
        },
    }
    data.update(overrides)
    return data


# --- the real profiles -------------------------------------------------------

@pytest.mark.parametrize("path", sorted(PROFILES.rglob("*.yaml")), ids=lambda p: p.name)
def test_every_shipped_profile_validates(path):
    loaded = prof.load_profile(path)
    assert loaded["enabled_sensors"], "a rover with no sensors is almost certainly a mistake"


def test_v1_inherits_from_base_and_overrides_namespace():
    v1 = prof.load_profile(PROFILES / "twinrover_v1.yaml")
    assert v1["namespace"] == "rover_1"
    assert v1["geometry"]["wheelbase"] == pytest.approx(0.140)   # from base.yaml


def test_gnss_is_off_on_every_v1_profile():
    # ADR 0004: GNSS is an optional add-on, not part of v1.
    for name in ("twinrover_v1.yaml", "twinrover_v1_outdoor.yaml", "variants/scout.yaml"):
        assert "gnss" not in prof.load_profile(PROFILES / name)["enabled_sensors"], name


def test_variant_changes_only_what_it_overrides():
    v1 = prof.load_profile(PROFILES / "twinrover_v1.yaml")
    scout = prof.load_profile(PROFILES / "variants" / "scout.yaml")
    assert scout["drive"]["max_speed"] > v1["drive"]["max_speed"]
    assert scout["drive"]["max_yaw_rate"] == v1["drive"]["max_yaw_rate"]
    assert scout["sensors"] == v1["sensors"]


def test_v1_footprint_matches_the_design():
    # docs/design.md: about 240 x 238 mm.
    length, width, radius = prof.footprint(prof.load_profile(PROFILES / "twinrover_v1.yaml"))
    assert (length, width) == pytest.approx((0.240, 0.238))
    assert radius == pytest.approx(0.169, abs=0.001)


# --- merge rules -------------------------------------------------------------

def test_dicts_merge_key_by_key():
    merged = prof.deep_merge({"a": {"x": 1, "y": 2}}, {"a": {"y": 3}})
    assert merged == {"a": {"x": 1, "y": 3}}


def test_lists_and_scalars_replace():
    merged = prof.deep_merge({"xyz": [1, 2, 3], "n": 1}, {"xyz": [4, 5, 6], "n": 2})
    assert merged == {"xyz": [4, 5, 6], "n": 2}


def test_merge_does_not_change_its_inputs():
    base = {"a": {"x": [1]}}
    prof.deep_merge(base, {"a": {"y": 2}})
    assert base == {"a": {"x": [1]}}


def test_extends_chain_resolves_relative_to_each_file(tmp_path):
    write(tmp_path, "base.yaml", minimal())
    write(tmp_path, "mid/mid.yaml", {"extends": "../base.yaml", "name": "mid"})
    leaf = write(tmp_path, "mid/leaf/leaf.yaml", {"extends": "../mid.yaml", "namespace": "leaf"})
    loaded = prof.load_profile(leaf)
    assert (loaded["name"], loaded["namespace"]) == ("mid", "leaf")
    assert "extends" not in loaded


def test_extends_cycle_is_reported(tmp_path):
    write(tmp_path, "a.yaml", {"extends": "b.yaml"})
    write(tmp_path, "b.yaml", {"extends": "a.yaml"})
    with pytest.raises(prof.ProfileError, match="cycle"):
        prof.load_profile(tmp_path / "a.yaml")


# --- validation --------------------------------------------------------------

def test_enabled_sensors_skips_disabled_ones(tmp_path):
    data = minimal()
    data["sensors"]["gnss"] = {"type": "gnss", "parent": "base_link", "xyz": [0, 0, 0], "rpy": [0, 0, 0],
                               "enabled": False}
    assert prof.load_profile(write(tmp_path, "p.yaml", data))["enabled_sensors"] == ["lidar"]


@pytest.mark.parametrize("change, message", [
    (lambda d: d.pop("namespace"), "missing 'namespace'"),
    (lambda d: d.update(schema_version=2), "schema_version must be 1"),
    (lambda d: d.update(environment="mars"), "environment must be one of"),
    (lambda d: d["geometry"].pop("track"), "geometry missing 'track'"),
    (lambda d: d["sensors"]["lidar"].pop("parent"), "sensor 'lidar' missing 'parent'"),
    (lambda d: d["sensors"]["lidar"].update(type="sonar"), "unknown type 'sonar'"),
    (lambda d: d["sensors"]["lidar"].update(xyz=[0, 0]), r"sensor 'lidar' xyz must be a list of 3 finite numbers, got \[0, 0\]"),
    (lambda d: d["sensors"]["lidar"].update(xyz=[0, 0, None]), r"sensor 'lidar' xyz must be a list of 3 finite numbers, got \[0, 0, None\]"),
    (lambda d: d["sensors"]["lidar"].update(xyz=["0.07", 0, 0.1]), r"xyz must be a list of 3 finite numbers, got \['0.07', 0, 0.1\] \(text, not a number\)"),
    (lambda d: d["sensors"]["lidar"].update(xyz=[0, 0, True]), r"xyz must be a list of 3 finite numbers, got \[0, 0, True\]"),
    (lambda d: d["sensors"]["lidar"].update(xyz=None), "sensor 'lidar' xyz must be a list of 3 finite numbers, got None"),
    (lambda d: d["sensors"]["lidar"].update(rpy=[0, 0, float("nan")]), r"sensor 'lidar' rpy must be a list of 3 finite numbers, got \[0, 0, nan\]"),
    (lambda d: d["sensors"]["lidar"].update(rpy=[0, float("-inf"), 0]), r"rpy must be a list of 3 finite numbers, got \[0, -inf, 0\]"),
    (lambda d: d["sensors"]["lidar"].update(rpy=[10 ** 400, 0, 0]), "rpy must be a list of 3 finite numbers"),
    (lambda d: d["drive"].update(encoder_counts_per_wheel_rev=0), "encoder_counts_per_wheel_rev must be a number above 0"),
    (lambda d: d["drive"].update(encoder_counts_per_wheel_rev=-1440), "got -1440"),
    (lambda d: d["drive"].update(encoder_counts_per_wheel_rev=float("inf")), "got inf"),
    (lambda d: d["drive"].update(encoder_counts_per_wheel_rev=float("nan")), "got nan"),
    (lambda d: d["drive"].update(encoder_counts_per_wheel_rev=True), "got True"),
    (lambda d: d["drive"].update(encoder_counts_per_wheel_rev="1.44e3"), r"got '1\.44e3' \(text, not a number\)"),
    (lambda d: d["drive"].update(encoder_counts_per_wheel_rev=10 ** 400), "encoder_counts_per_wheel_rev must be a number above 0"),
    (lambda d: d.pop("drive"), "drive missing 'max_speed'"),
    (lambda d: d["drive"].pop("max_yaw_rate"), "drive missing 'max_yaw_rate'"),
    (lambda d: d["drive"].update(max_speed=-0.6), "drive.max_speed must be a number of meters per second above 0, got -0.6"),
    (lambda d: d["drive"].update(max_speed=0), "drive.max_speed must be a number of meters per second above 0, got 0"),
    (lambda d: d["drive"].update(max_speed=float("nan")), "drive.max_speed must be a number of meters per second above 0, got nan"),
    (lambda d: d["drive"].update(max_yaw_rate="2.0"),
     r"drive.max_yaw_rate must be a number of radians per second above 0, got '2.0' \(text, not a number\)"),
    (lambda d: d["drive"].update(max_yaw_rate=float("inf")), "drive.max_yaw_rate must be a number of radians per second above 0, got inf"),
    (lambda d: d["drive"].update(max_speed=True), "drive.max_speed must be a number of meters per second above 0, got True"),
    (lambda d: d["drive"].pop("max_wheel_speed"), "drive missing 'max_wheel_speed'"),
    (lambda d: d["drive"].update(max_wheel_speed=0), "drive.max_wheel_speed must be a number of meters per second above 0, got 0"),
    (lambda d: d["drive"].update(max_wheel_speed=float("inf")), "drive.max_wheel_speed must be a number of meters per second above 0, got inf"),
    (lambda d: d["drive"].update(max_wheel_speed=0.5),
     r"drive.max_wheel_speed \(0.5 m/s\) must be at least drive.max_speed \(0.6 m/s\)"),
    (lambda d: d["drive"].pop("cmd_timeout_s"), "drive missing 'cmd_timeout_s'"),
    (lambda d: d["drive"].update(cmd_timeout_s=0), "drive.cmd_timeout_s must be a number of seconds above 0, got 0"),
    (lambda d: d["drive"].update(cmd_timeout_s=float("nan")), "drive.cmd_timeout_s must be a number of seconds above 0, got nan"),
    (lambda d: d.pop("power"), "power missing 'battery'"),
    (lambda d: d.update(power={"battery": 3}), "power.battery must be a mapping, got 3"),
    (lambda d: d["power"]["battery"].pop("cells"), "power.battery missing 'cells'"),
    (lambda d: d["power"]["battery"].update(cells=0), "power.battery.cells must be a whole number of cells in series, 1 or more, got 0"),
    (lambda d: d["power"]["battery"].update(cells=3.0), "power.battery.cells must be a whole number .* got 3.0"),
    (lambda d: d["power"]["battery"].update(cells=True), "power.battery.cells must be a whole number .* got True"),
    (lambda d: d["power"]["battery"].update(capacity_ah=0), "power.battery.capacity_ah must be a number of amp hours above 0, got 0"),
    (lambda d: d["power"]["battery"].pop("cell_curve"), "power.battery missing 'cell_curve'"),
    (lambda d: d["power"]["battery"].update(cell_curve=[[3.0, 0]]), r"cell_curve must be a list of 2 or more \[volts, percent\] pairs"),
    (lambda d: d["power"]["battery"].update(cell_curve=[[3.0, 0], [4.2]]), r"cell_curve must be a list of 2 or more"),
    (lambda d: d["power"]["battery"].update(cell_curve=[[3.0, 0], [3.0, 100]]), "cell_curve volts must be above 0 and rise with each pair"),
    (lambda d: d["power"]["battery"].update(cell_curve=[[3.0, 10], [4.2, 100]]), "cell_curve percents must run from 0 to 100 and never fall"),
    (lambda d: d["power"]["battery"].update(cell_curve=[[3.0, 0], [3.5, 60], [3.7, 50], [4.2, 100]]), "never fall"),
    (lambda d: d["power"]["battery"].pop("cell_low_v"), "power.battery missing 'cell_low_v'"),
    (lambda d: d["power"]["battery"].update(cell_critical_v=-1), "power.battery.cell_critical_v must be a number of volts above 0"),
    (lambda d: d["power"]["battery"].update(cell_critical_v=3.5),
     r"power.battery.cell_critical_v \(3.5 V\) must be below cell_low_v \(3.5 V\)"),
    (lambda d: d["power"]["battery"].pop("cell_cutoff_v"), "power.battery missing 'cell_cutoff_v'"),
    (lambda d: d["power"]["battery"].update(cell_cutoff_v=3.3),
     r"power.battery.cell_cutoff_v \(3.3 V\) must be below cell_critical_v \(3.3 V\)"),
    (lambda d: d["sensors"]["lidar"].pop("params"), "sensor 'lidar' params missing 'range_min'"),
    (lambda d: d["sensors"]["lidar"]["params"].pop("range_max"), "sensor 'lidar' params missing 'range_max'"),
    (lambda d: d["sensors"]["lidar"].update(params=12.0), "sensor 'lidar' params must be a mapping, got 12.0"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_min=-0.02),
     "sensor 'lidar' params.range_min must be a number of meters at or above 0, got -0.02"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_min=None),
     "sensor 'lidar' params.range_min must be a number of meters at or above 0, got None"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_min=float("nan")),
     "sensor 'lidar' params.range_min must be a number of meters at or above 0, got nan"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_min="0.02"),
     r"sensor 'lidar' params.range_min must be a number of meters at or above 0, got '0.02' \(text, not a number\)"),
    (lambda d: d["sensors"]["lidar"]["params"].update(rate_hz=0), "sensor 'lidar' params.rate_hz must be a number of hertz above 0, got 0"),
    (lambda d: d["sensors"]["lidar"]["params"].update(rate_hz="10"),
     r"sensor 'lidar' params.rate_hz must be a number of hertz above 0, got '10' \(text, not a number\)"),
    (lambda d: d["sensors"]["lidar"]["params"].update(rate_hz=None), "sensor 'lidar' params.rate_hz must be a number of hertz above 0, got None"),
    (lambda d: d["sensors"]["lidar"]["params"].update(samples_per_scan=1),
     "sensor 'lidar' params.samples_per_scan must be a whole number from 2 to 10000, got 1"),
    (lambda d: d["sensors"]["lidar"]["params"].update(samples_per_scan=10001),
     "sensor 'lidar' params.samples_per_scan must be a whole number from 2 to 10000, got 10001"),
    (lambda d: d["sensors"]["lidar"]["params"].update(samples_per_scan=2 ** 31),
     "sensor 'lidar' params.samples_per_scan must be a whole number from 2 to 10000, got 2147483648"),
    (lambda d: d["sensors"]["lidar"]["params"].update(samples_per_scan=450.0),
     "sensor 'lidar' params.samples_per_scan must be a whole number from 2 to 10000, got 450.0"),
    (lambda d: d["sensors"]["lidar"]["params"].update(samples_per_scan=True),
     "sensor 'lidar' params.samples_per_scan must be a whole number from 2 to 10000, got True"),
    (lambda d: d["sensors"]["lidar"]["params"].update(samples_per_scan="450"),
     r"sensor 'lidar' params.samples_per_scan must be a whole number from 2 to 10000, got '450' \(text, not a number\)"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_min=True),
     "sensor 'lidar' params.range_min must be a number of meters at or above 0, got True"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_max=float("inf")),
     "sensor 'lidar' params.range_max must be a number of meters above 0, got inf"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_max=0), "sensor 'lidar' params.range_max must be a number of meters above 0, got 0"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_max=float("nan")),
     "sensor 'lidar' params.range_max must be a number of meters above 0, got nan"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_max=True), "sensor 'lidar' params.range_max must be a number of meters above 0, got True"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_min=12.0), "sensor 'lidar' params.range_max must be above range_min, got 12.0 and 12.0"),
    (lambda d: d["sensors"]["lidar"]["params"].update(range_min=1, range_max=0.5),
     "sensor 'lidar' params.range_max must be above range_min, got 0.5 and 1"),
    (lambda d: d.update(drive=1440), "drive must be a mapping, got 1440"),
    (lambda d: d.update(drive=[1440]), r"drive must be a mapping, got \[1440\]"),
    (lambda d: d.update(geometry=0.2), "geometry must be a mapping, got 0.2"),
    (lambda d: d.update(geometry="wheel_radius"), "geometry must be a mapping, got 'wheel_radius'"),
    (lambda d: d.update(sensors=["lidar"]), r"sensors must be a mapping, got \['lidar'\]"),
    (lambda d: d["sensors"].update(lidar="lidar_2d"), "sensor 'lidar' must be a mapping, got 'lidar_2d'"),
    (lambda d: d["geometry"].pop("ground_clearance"), "geometry missing 'ground_clearance'"),
    (lambda d: d["geometry"].pop("tub"), "geometry missing 'tub'"),
    (lambda d: d["geometry"]["shell"].pop("z_bottom"), "geometry.shell missing 'z_bottom'"),
    (lambda d: d["geometry"].update(tub=None), "geometry.tub missing 'length'"),
    (lambda d: d["geometry"].update(shell=0.2), "geometry.shell must be a mapping, got 0.2"),
    (lambda d: d["geometry"].update(wheel_radius=0), "geometry.wheel_radius must be a number of meters above 0, got 0"),
    (lambda d: d["geometry"].update(track=-0.202), "geometry.track must be a number of meters above 0, got -0.202"),
    (lambda d: d["geometry"].update(wheelbase="0.14"), r"geometry.wheelbase must be a number of meters above 0, got '0.14' \(text, not a number\)"),
    (lambda d: d["geometry"].update(lid_thickness=float("inf")), "geometry.lid_thickness must be a number of meters above 0, got inf"),
    (lambda d: d["geometry"]["tub"].update(height=float("nan")), "geometry.tub.height must be a number of meters above 0, got nan"),
    (lambda d: d["geometry"]["shell"].update(z_bottom=True), "geometry.shell.z_bottom must be a number of meters above 0, got True"),
    (lambda d: d["geometry"].update(ground_clearance=0.2),
     r"geometry.shell.z_bottom \+ geometry.shell.height \(0.122\) must be above geometry.ground_clearance \(0.2\)"),
    (lambda d: d["geometry"].update(ground_clearance=0.25, shell={"length": 0.2, "width": 0.17, "height": 0.125, "z_bottom": 0.125}),
     r"geometry.shell.z_bottom \+ geometry.shell.height \(0.25\) must be above geometry.ground_clearance \(0.25\)"),
    (lambda d: d["geometry"].update(track=0.036), r"geometry.track \(0.036\) must be above geometry.wheel_width \(0.036\)"),
    (lambda d: d.update(mass=2.6), "mass must be a mapping, got 2.6"),
    (lambda d: d.update(mass=None), "mass missing 'body'"),
    (lambda d: d["mass"].pop("wheel"), "mass missing 'wheel'"),
    (lambda d: d["mass"].update(body=0), "mass.body must be a number of kilograms above 0, got 0"),
    (lambda d: d["mass"].update(wheel=-0.15), "mass.wheel must be a number of kilograms above 0, got -0.15"),
    (lambda d: d["mass"].update(body="2.6"), r"mass.body must be a number of kilograms above 0, got '2.6' \(text, not a number\)"),
    (lambda d: d["mass"].update(wheel=float("nan")), "mass.wheel must be a number of kilograms above 0, got nan"),
    (lambda d: d["mass"].update(body=float("inf")), "mass.body must be a number of kilograms above 0, got inf"),
    (lambda d: d["mass"].update(body=True), "mass.body must be a number of kilograms above 0, got True"),
])
def test_validation_names_the_problem(tmp_path, change, message):
    data = minimal()
    change(data)
    with pytest.raises(prof.ProfileError, match=message):
        prof.load_profile(write(tmp_path, "p.yaml", data))


def test_the_wheel_cap_may_equal_max_speed(tmp_path):
    data = minimal()
    data["drive"]["max_wheel_speed"] = data["drive"]["max_speed"]
    assert prof.load_profile(write(tmp_path, "p.yaml", data))["drive"]["max_wheel_speed"] == 0.6


@pytest.mark.parametrize("counts", [None, 1440, 1440.5])
def test_encoder_counts_may_be_null_or_fractional(tmp_path, counts):
    data = minimal()
    data["drive"]["encoder_counts_per_wheel_rev"] = counts
    assert prof.load_profile(write(tmp_path, "p.yaml", data))["drive"]["encoder_counts_per_wheel_rev"] == counts


def test_the_fit_checks_wait_for_each_value_to_pass(tmp_path):
    data = minimal()
    data["geometry"]["shell"]["height"] = "0.06"
    with pytest.raises(prof.ProfileError) as error:
        prof.load_profile(write(tmp_path, "p.yaml", data))
    assert "geometry.shell.height must be a number of meters above 0" in str(error.value)
    assert "must be above geometry.ground_clearance" not in str(error.value)


def test_a_box_that_isnt_a_mapping_gets_one_error(tmp_path):
    data = minimal()
    data["geometry"]["shell"] = 0.2
    with pytest.raises(prof.ProfileError) as error:
        prof.load_profile(write(tmp_path, "p.yaml", data))
    assert "geometry.shell must be a mapping, got 0.2" in str(error.value)
    assert "geometry.shell missing" not in str(error.value)


def test_lidar_params_that_arent_a_mapping_get_one_error(tmp_path):
    data = minimal()
    data["sensors"]["lidar"]["params"] = [0.02, 12.0]
    with pytest.raises(prof.ProfileError) as error:
        prof.load_profile(write(tmp_path, "p.yaml", data))
    assert str(error.value).count("sensor 'lidar'") == 1


def test_the_lidar_range_order_waits_for_both_values_to_pass(tmp_path):
    data = minimal()
    data["sensors"]["lidar"]["params"]["range_min"] = "0.02"
    with pytest.raises(prof.ProfileError) as error:
        prof.load_profile(write(tmp_path, "p.yaml", data))
    assert "params.range_min must be a number" in str(error.value)
    assert "must be above range_min" not in str(error.value)


def test_a_disabled_lidar_still_needs_a_valid_range(tmp_path):
    # A profile can turn the lidar on later, and the range is checked the same.
    data = minimal()
    data["sensors"]["lidar"].update(enabled=False)
    data["sensors"]["lidar"]["params"]["range_min"] = -0.02
    with pytest.raises(prof.ProfileError, match="params.range_min must be a number of meters at or above 0, got -0.02"):
        prof.load_profile(write(tmp_path, "p.yaml", data))


def test_a_lidar_may_read_from_0_m(tmp_path):
    data = minimal()
    data["sensors"]["lidar"]["params"]["range_min"] = 0
    assert prof.load_profile(write(tmp_path, "p.yaml", data))["sensors"]["lidar"]["params"]["range_min"] == 0


def test_only_a_lidar_needs_a_range(tmp_path):
    data = minimal()
    data["sensors"]["imu"] = {"type": "imu", "parent": "base_link", "xyz": [0, 0, 0], "rpy": [0, 0, 0]}
    assert "imu" in prof.load_profile(write(tmp_path, "p.yaml", data))["enabled_sensors"]


def test_a_yaml_exponent_without_a_dot_is_named_as_text(tmp_path):
    path = tmp_path / "p.yaml"
    path.write_text(yaml.safe_dump(minimal()).replace("- 0.1\n", "- 95e-3\n"))
    with pytest.raises(prof.ProfileError, match=r"got \[0, 0, '95e-3'\] \(text, not a number\)"):
        prof.load_profile(path)


def test_sensor_poses_may_be_negative_or_zero(tmp_path):
    data = minimal()
    data["sensors"]["lidar"].update(xyz=[-0.07, 0, 0.1], rpy=[0, -0.5, 3.14159])
    assert prof.load_profile(write(tmp_path, "p.yaml", data))["sensors"]["lidar"]["xyz"] == [-0.07, 0, 0.1]


def test_a_null_sensors_section_loads_as_empty(tmp_path):
    loaded = prof.load_profile(write(tmp_path, "p.yaml", minimal(sensors=None)))
    assert loaded["sensors"] == {}
    assert loaded["enabled_sensors"] == []


def test_top_level_must_be_a_mapping(tmp_path):
    path = tmp_path / "list.yaml"
    path.write_text("- 1\n- 2\n")
    with pytest.raises(prof.ProfileError, match="mapping"):
        prof.load_profile(path)


# --- command line ------------------------------------------------------------

def test_check_passes_on_shipped_profiles(capsys):
    assert prof.main(["--check", str(PROFILES)]) == 0
    assert "ok" in capsys.readouterr().out


def test_check_fails_on_a_bad_profile(tmp_path, capsys):
    write(tmp_path, "bad.yaml", minimal(environment="mars"))
    assert prof.main(["--check", str(tmp_path)]) == 1
    assert "FAIL" in capsys.readouterr().err


def test_out_writes_the_resolved_profile(tmp_path):
    out = tmp_path / "resolved.yaml"
    assert prof.main([str(PROFILES / "twinrover_v1.yaml"), "--out", str(out)]) == 0
    resolved = yaml.safe_load(out.read_text())
    assert resolved["name"] == "twinrover_v1" and "enabled_sensors" in resolved


def test_buildable_profiles_skip_base():
    assert prof.buildable_profiles(PROFILES) == [
        "twinrover_v1.yaml", "twinrover_v1_outdoor.yaml", "variants/chassis.yaml", "variants/scout.yaml"]


def test_find_profile_uses_the_profiles_dir(monkeypatch):
    monkeypatch.setenv("TWINROVER_PROFILES", str(PROFILES))
    assert prof.profiles_dir() == PROFILES
    assert prof.find_profile("variants/scout.yaml") == PROFILES / "variants" / "scout.yaml"


def test_list_and_get(capsys):
    assert prof.main(["--list", str(PROFILES)]) == 0
    assert capsys.readouterr().out.split() == prof.buildable_profiles(PROFILES)
    assert prof.main([str(PROFILES / "variants" / "scout.yaml"), "--get", "namespace"]) == 0
    assert capsys.readouterr().out.strip() == "scout"


def test_launch_profile_defaults_and_overrides(monkeypatch):
    monkeypatch.setenv("TWINROVER_PROFILES", str(PROFILES))
    path, profile, namespace = prof.launch_profile()
    assert path.endswith("twinrover_v1.yaml") and namespace == profile["namespace"] == "rover_1"
    _, scout, namespace = prof.launch_profile("variants/scout.yaml", "test")
    assert scout["name"] == "scout" and namespace == "test"


def test_config_layers_add_the_overlay_only_if_it_exists(tmp_path):
    (tmp_path / "config" / "env" / "outdoor").mkdir(parents=True)
    (tmp_path / "config" / "env" / "outdoor" / "a.yaml").write_text("{}")
    base = str(tmp_path / "config" / "base" / "a.yaml")
    assert prof.config_layers(tmp_path, "a.yaml", "indoor") == [base]
    assert prof.config_layers(tmp_path, "a.yaml", "outdoor") == [base, str(tmp_path / "config" / "env" / "outdoor" / "a.yaml")]


def test_committed_unity_profiles_are_current():
    repo = PROFILES.parents[3]
    committed = repo / prof.UNITY_PROFILES
    expected = prof.unity_profiles(PROFILES)
    found = {p.name for p in committed.glob("*.json")}
    regenerate = (f"regenerate with: cd ros2_ws/src/twinrover_description && "
                  f"PYTHONPATH=. python3 -m twinrover_description.profile profiles --unity ../../../{prof.UNITY_PROFILES}")
    assert found == set(expected), regenerate
    for name, text in expected.items():
        assert (committed / name).read_text(encoding="utf-8") == text, f"{name} is stale; {regenerate}"


def test_unity_profiles_refuse_two_profiles_with_one_name(tmp_path):
    write(tmp_path, "a.yaml", minimal(name="same"))
    write(tmp_path, "variants/b.yaml", minimal(name="same"))
    with pytest.raises(prof.ProfileError, match="both named 'same'"):
        prof.unity_profiles(tmp_path)


def test_writing_unity_profiles_removes_stale_ones(tmp_path):
    write(tmp_path / "profiles", "a.yaml", minimal(name="a"))
    out = tmp_path / "out"
    out.mkdir()
    (out / "renamed_away.json").write_text('{"name": "renamed_away", "profile_path": "renamed_away.yaml"}')
    (out / "renamed_away.json.meta").write_text("guid: 0")
    (out / "package.json").write_text('{"name": "com.twinrover.sim"}')   # not ours: must survive
    (out / "notes.txt").write_text("not a profile")
    prof.write_unity_profiles(tmp_path / "profiles", out)
    assert sorted(p.name for p in out.iterdir()) == ["a.json", "notes.txt", "package.json"]


def test_unity_takes_one_profiles_directory(tmp_path, capsys):
    write(tmp_path / "profiles", "a.yaml", minimal(name="a"))
    with pytest.raises(SystemExit):
        prof.main([str(tmp_path / "profiles"), str(tmp_path / "profiles"), "--unity", str(tmp_path / "out")])
    assert "--unity takes one profiles directory" in capsys.readouterr().err


def test_a_lidar_may_leave_out_its_rate_and_samples(tmp_path):
    # Unity's LidarScan uses 10 Hz and 450 samples when they're missing.
    data = minimal()
    data["sensors"]["lidar"]["params"].update(rate_hz=10, samples_per_scan=2)
    assert prof.load_profile(write(tmp_path, "a.yaml", data))["sensors"]["lidar"]["params"]["samples_per_scan"] == 2
    data["sensors"]["lidar"]["params"].update(samples_per_scan=10000)
    assert prof.load_profile(write(tmp_path, "c.yaml", data))["sensors"]["lidar"]["params"]["samples_per_scan"] == 10000
    data["sensors"]["lidar"]["params"] = {"range_min": 0.02, "range_max": 12.0}
    assert prof.load_profile(write(tmp_path, "b.yaml", data))["sensors"]["lidar"]["params"] == {"range_min": 0.02, "range_max": 12.0}


@pytest.mark.parametrize("key, value", [("range_max", 1e39), ("range_max", 10**39), ("rate_hz", 1e39), ("rate_hz", 1e-50)])
def test_a_lidar_value_must_fit_a_32_bit_float(tmp_path, key, value):
    # Unity's LidarSettings reads these as floats: 1e39 becomes infinity and 1e-50 becomes 0.
    data = minimal()
    data["sensors"]["lidar"]["params"][key] = value
    with pytest.raises(prof.ProfileError, match=rf"params.{key} must fit a 32-bit float, .* got {re.escape(repr(value))}"):
        prof.load_profile(write(tmp_path, "p.yaml", data))


def test_a_lidar_value_at_the_32_bit_float_limits_passes(tmp_path):
    data = minimal()
    data["sensors"]["lidar"]["params"].update(range_max=3.4e38, rate_hz=1e-45)
    assert prof.load_profile(write(tmp_path, "p.yaml", data))["sensors"]["lidar"]["params"]["range_max"] == 3.4e38


@pytest.mark.parametrize("noise", [-0.01, float("nan"), float("inf"), 1e39, "0.01", True, None])
def test_a_lidar_noise_std_must_be_finite_and_at_or_above_0(tmp_path, noise):
    data = minimal()
    data["sensors"]["lidar"]["params"]["noise_std"] = noise
    with pytest.raises(prof.ProfileError, match=r"params.noise_std must be a number of meters at or above 0"):
        prof.load_profile(write(tmp_path, "p.yaml", data))


@pytest.mark.parametrize("arcs", [[[10]], [[10, 20, 30]], [[10, float("nan")]], [[float("inf"), 20]],
                                  [["10", 20]], [[True, 20]], [10, 20], [[10, None]], {"a": [1, 2]}, None])
def test_masked_angles_must_be_pairs_of_finite_degrees(tmp_path, arcs):
    data = minimal()
    data["sensors"]["lidar"]["params"]["masked_angles_deg"] = arcs
    with pytest.raises(prof.ProfileError, match=r"params.masked_angles_deg must be a list of \[from, to\] pairs"):
        prof.load_profile(write(tmp_path, "p.yaml", data))


def test_lidar_noise_and_masks_may_be_zero_empty_or_wrap_past_180(tmp_path):
    data = minimal()
    data["sensors"]["lidar"]["params"].update(noise_std=0, masked_angles_deg=[])
    assert prof.load_profile(write(tmp_path, "a.yaml", data))
    # Unity wraps each angle into [0, 360), so any finite degrees work.
    data["sensors"]["lidar"]["params"].update(noise_std=0.01, masked_angles_deg=[[175, -175], [-10, 370.5]])
    assert prof.load_profile(write(tmp_path, "b.yaml", data))["sensors"]["lidar"]["params"]["noise_std"] == 0.01


# --- ToF and IMU params --------------------------------------------------------

def with_tof_and_imu():
    data = minimal()
    data["sensors"]["tof"] = {"type": "tof_imager", "parent": "base_link", "xyz": [0.1, 0, 0.02], "rpy": [0, 0, 0],
                              "params": {"zones": 8, "fov_deg": 45, "range_max": 4.0, "rate_hz": 15}}
    data["sensors"]["imu"] = {"type": "imu", "parent": "base_link", "xyz": [0, 0, 0.01], "rpy": [0, 0, 0],
                              "params": {"rate_hz": 100, "gyro_noise_std": 0.005, "accel_noise_std": 0.05,
                                         "orientation_std": 0.02}}
    data["sensors"]["bumper"] = {"type": "contact", "parent": "base_link", "xyz": [0.1, 0, 0], "rpy": [0, 0, 0],
                                 "params": {"rate_hz": 20}}
    return data


@pytest.mark.parametrize("sensor, key, value, message", [
    ("tof", "zones", 6, r"params.zones must be 4 \(4x4\) or 8 \(8x8\), got 6"),
    ("tof", "zones", 8.0, r"params.zones must be 4 \(4x4\) or 8 \(8x8\), got 8.0"),
    ("tof", "zones", True, r"params.zones must be 4 \(4x4\) or 8 \(8x8\), got True"),
    ("tof", "zones", None, r"params.zones must be 4 \(4x4\) or 8 \(8x8\), got None"),
    ("tof", "zones", "8", r"params.zones must be 4 \(4x4\) or 8 \(8x8\), got '8' \(text, not a number\)"),
    ("tof", "fov_deg", 0, "params.fov_deg must be a number of degrees above 0 and below 180, got 0"),
    ("tof", "fov_deg", 180, "params.fov_deg must be a number of degrees above 0 and below 180, got 180"),
    ("tof", "fov_deg", float("nan"), "params.fov_deg must be a number of degrees above 0 and below 180, got nan"),
    ("tof", "fov_deg", True, "params.fov_deg must be a number of degrees above 0 and below 180, got True"),
    ("tof", "range_max", 0, "params.range_max must be a number of meters above 0, got 0"),
    ("tof", "range_max", float("inf"), "params.range_max must be a number of meters above 0, got inf"),
    ("tof", "rate_hz", -15, "params.rate_hz must be a number of hertz above 0, got -15"),
    ("tof", "rate_hz", None, "params.rate_hz must be a number of hertz above 0, got None"),
    ("imu", "rate_hz", 0, "params.rate_hz must be a number of hertz above 0, got 0"),
    ("bumper", "rate_hz", 0, "params.rate_hz must be a number of hertz above 0, got 0"),
    ("bumper", "rate_hz", float("inf"), "params.rate_hz must be a number of hertz above 0, got inf"),
    ("imu", "gyro_noise_std", 0, "params.gyro_noise_std must be a number of radians per second above 0, got 0"),
    ("imu", "accel_noise_std", float("nan"),
     "params.accel_noise_std must be a number of meters per second squared above 0, got nan"),
    ("imu", "orientation_std", "0.02",
     r"params.orientation_std must be a number of radians above 0, got '0.02' \(text, not a number\)"),
])
def test_tof_and_imu_params_are_checked(tmp_path, sensor, key, value, message):
    data = with_tof_and_imu()
    data["sensors"][sensor]["params"][key] = value
    with pytest.raises(prof.ProfileError, match=f"sensor '{sensor}' {message}"):
        prof.load_profile(write(tmp_path, "a.yaml", data))


def test_tof_and_imu_params_may_be_left_out(tmp_path):
    # Unity's TofSettings and ImuSettings use their defaults for a missing param.
    data = with_tof_and_imu()
    assert prof.load_profile(write(tmp_path, "a.yaml", data))["sensors"]["tof"]["params"]["zones"] == 8
    data["sensors"]["tof"]["params"] = {"zones": 4, "fov_deg": 179.9}
    data["sensors"]["imu"].pop("params")
    loaded = prof.load_profile(write(tmp_path, "b.yaml", data))
    assert loaded["sensors"]["tof"]["params"] == {"zones": 4, "fov_deg": 179.9}


def test_tof_and_imu_params_must_be_a_mapping(tmp_path):
    data = with_tof_and_imu()
    data["sensors"]["tof"]["params"] = 8
    data["sensors"]["tof"]["enabled"] = False
    with pytest.raises(prof.ProfileError, match="sensor 'tof' params must be a mapping, got 8"):
        prof.load_profile(write(tmp_path, "a.yaml", data))


# --- OpenSCAD params for the part CAD ------------------------------------------


def test_committed_cad_params_are_current():
    repo = PROFILES.parents[3]
    committed = repo / prof.CAD_PARAMS
    expected = prof.cad_profiles(PROFILES)
    found = {p.name for p in committed.glob("*.scad")}
    regenerate = (f"regenerate with: cd ros2_ws/src/twinrover_description && "
                  f"PYTHONPATH=. python3 -m twinrover_description.profile profiles --cad ../../../{prof.CAD_PARAMS}")
    assert found == set(expected), regenerate
    for name, text in expected.items():
        assert (committed / name).read_text(encoding="utf-8") == text, f"{name} is stale; {regenerate}"


def test_cad_params_are_in_millimeters_and_degrees(tmp_path):
    data = minimal()
    data["sensors"]["lidar"]["rpy"] = [0, 0, 0.5 * 3.141592653589793]
    text = prof.cad_profiles(write(tmp_path, "p.yaml", data).parent)["test.scad"]
    assert "wheel_radius = 50;" in text   # 0.05 m, not 50.00000000000001
    assert "track = 200;" in text
    assert "tub = [190, 160, 50];" in text
    assert "sensor_lidar_xyz = [0, 0, 100];" in text
    assert "sensor_lidar_rpy = [0, 0, 90];" in text
    assert "sensor_lidar_enabled = true;" in text


def test_unmeasured_tolerances_are_undef_and_measured_ones_are_numbers(tmp_path):
    data = minimal(materials={"rigid": "PLA", "tolerances": {"PLA": {"hole_offset": 0.2, "insert_bore": None}}})
    text = prof.cad_profiles(write(tmp_path, "p.yaml", data).parent)["test.scad"]
    assert "tol_PLA_hole_offset = 0.2;" in text
    assert "tol_PLA_insert_bore = undef;" in text


@pytest.mark.parametrize("value", [float("nan"), float("inf"), "0.2", True])
def test_a_tolerance_must_be_a_finite_number_or_null(tmp_path, value):
    # load_profile() is what --check runs, so a bad fit fails there, not only in --cad (PR 108 review, F1).
    data = minimal(materials={"tolerances": {"PLA": {"hole_offset": value}}})
    with pytest.raises(prof.ProfileError, match="materials.tolerances.PLA.hole_offset must be a finite number"):
        prof.load_profile(write(tmp_path, "p.yaml", data))


@pytest.mark.parametrize("tolerances, message", [
    ({"PLA": [0.2, 0.1]}, "materials.tolerances.PLA must be a mapping"),
    ([0.2], "materials.tolerances must be a mapping"),
])
def test_tolerances_must_be_mappings(tmp_path, tolerances, message):
    data = minimal(materials={"tolerances": tolerances})
    with pytest.raises(prof.ProfileError, match=re.escape(message)):
        prof.load_profile(write(tmp_path, "p.yaml", data))


def test_materials_must_be_a_mapping(tmp_path):
    with pytest.raises(prof.ProfileError, match="materials must be a mapping"):
        prof.load_profile(write(tmp_path, "p.yaml", minimal(materials="PLA")))


def test_a_name_openscad_cant_read_is_refused(tmp_path):
    data = minimal(materials={"tolerances": {"PETG-CF": {"hole_offset": 0.2}}})
    with pytest.raises(prof.ProfileError, match="'tol_PETG-CF_hole_offset', which can't be an OpenSCAD variable name"):
        prof.load_profile(write(tmp_path, "p.yaml", data))


def test_writing_cad_params_removes_only_stale_generated_ones(tmp_path):
    write(tmp_path / "profiles", "a.yaml", minimal(name="a"))
    out = tmp_path / "out"
    out.mkdir()
    (out / "renamed_away.scad").write_text(prof.CAD_HEADER + "x = 1;\n")
    (out / "mine.scad").write_text("// a hand-written file: must survive\n")
    (out / "latin1.scad").write_bytes("// caf\xe9\n".encode("latin-1"))   # not UTF-8: must survive, not crash
    prof.write_cad_params(tmp_path / "profiles", out)
    assert sorted(p.name for p in out.iterdir()) == ["a.scad", "latin1.scad", "mine.scad"]


def test_cad_takes_one_profiles_directory(tmp_path, capsys):
    write(tmp_path / "profiles", "a.yaml", minimal(name="a"))
    with pytest.raises(SystemExit):
        prof.main([str(tmp_path / "profiles"), str(tmp_path / "profiles"), "--cad", str(tmp_path / "out")])
    assert "--cad takes one profiles directory" in capsys.readouterr().err
