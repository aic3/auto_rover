"""Load, merge and validate TwinRover robot profiles.

A profile may name a parent with ``extends: <relative path>``. Dicts merge key by
key; lists and scalars in the child replace the parent's. The resolved profile
gains ``enabled_sensors``: the sorted names of sensors with ``enabled: true``.

Usage:
    python -m twinrover_description.profile PROFILE.yaml            # print resolved YAML
    python -m twinrover_description.profile PROFILE.yaml --out X    # write resolved YAML
    python -m twinrover_description.profile --check DIR_OR_FILE...  # validate only
    python -m twinrover_description.profile --list DIR              # buildable profiles, one per line
    python -m twinrover_description.profile PROFILE.yaml --get namespace   # one resolved value
    python -m twinrover_description.profile DIR --unity OUT_DIR     # every buildable profile as JSON for Unity
    python -m twinrover_description.profile DIR --cad OUT_DIR       # every buildable profile as OpenSCAD params
"""

import argparse
import copy
import json
import math
import os
import pathlib
import re
import struct
import sys

import yaml

SCHEMA_VERSION = 1
ENVIRONMENTS = ("indoor", "outdoor")
REQUIRED_KEYS = ("schema_version", "name", "namespace", "environment", "geometry", "mass", "sensors")
# Every geometry value the URDF reads, in meters, each above 0. chassis.xacro
# reads ground_clearance and shell.z_bottom too, so they're required.
REQUIRED_GEOMETRY = ("wheel_radius", "wheel_width", "wheelbase", "track", "ground_clearance", "lid_thickness")
REQUIRED_GEOMETRY_BOXES = {"tub": ("length", "width", "height"), "shell": ("length", "width", "height", "z_bottom")}
REQUIRED_SENSOR_KEYS = ("type", "parent", "xyz", "rpy")
DRIVE_POSITIVE_KEYS = (("max_speed", "meters per second"), ("max_yaw_rate", "radians per second"),
                ("max_wheel_speed", "meters per second"), ("cmd_timeout_s", "seconds"))
# In kilograms. The URDF's inertia macros and Unity's MassSpec read both.
REQUIRED_MASSES = ("body", "wheel")

# Sensor types the URDF knows how to draw. Add a type here and a macro in
# urdf/sensors/sensor_frames.xacro together.
KNOWN_SENSOR_TYPES = ("lidar_2d", "tof_imager", "imu", "contact", "gnss", "microphone", "speaker", "camera")
# The LD19 gives about 450 samples per scan. Unity casts one ray per sample
# each scan, and reads the count as a 32-bit int.
MAX_LIDAR_SAMPLES = 10000
# Params Unity reads for these sensor types, each with its unit. Each may be
# left out, and Unity then uses its default. TofSettings, ImuSettings and
# BumperSettings in the Unity package refuse a value that isn't a finite
# number above 0.
OPTIONAL_PARAMS = {
    "tof_imager": (("range_max", "meters"), ("rate_hz", "hertz"),
                   # Outdoors in the sim: the sunlight that halves the range, and the
                   # noise per klux per square meter of distance (TofSun in Unity).
                   ("sun_half_range_klux", "klux"), ("sun_noise_per_klux_m2", "meters per klux per square meter")),
    "contact": (("rate_hz", "hertz"),),
    "imu": (("rate_hz", "hertz"), ("gyro_noise_std", "radians per second"),
            ("accel_noise_std", "meters per second squared"), ("orientation_std", "radians")),
}
# The VL53L5CX reads a 4x4 or an 8x8 grid of zones.
TOF_ZONES = (4, 8)


class ProfileError(ValueError):
    pass


def deep_merge(base, override):
    out = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def _load(path, chain):
    path = os.path.abspath(path)
    if path in chain:
        raise ProfileError(f"'extends' cycle: {' -> '.join(chain + [path])}")
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ProfileError(f"{path}: top level must be a mapping")
    parent = data.pop("extends", None)
    if parent:
        base = _load(os.path.join(os.path.dirname(path), parent), chain + [path])
        data = deep_merge(base, data)
    return data


def validate(profile, source="profile"):
    errors = []
    for key in REQUIRED_KEYS:
        if key not in profile:
            errors.append(f"missing '{key}'")
    if profile.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}, got {profile.get('schema_version')!r}")
    if profile.get("environment") not in ENVIRONMENTS:
        errors.append(f"environment must be one of {ENVIRONMENTS}")
    geometry = _mapping(profile.get("geometry"), "geometry", errors)
    geometry_errors = len(errors)
    for key in REQUIRED_GEOMETRY:
        _check_positive(geometry, key, "geometry", "meters", errors)
    for box, keys in REQUIRED_GEOMETRY_BOXES.items():
        if box not in geometry:
            errors.append(f"geometry missing '{box}'")
            continue
        before = len(errors)
        sizes = _mapping(geometry[box], f"geometry.{box}", errors)
        if len(errors) == before:   # a null box still reports each missing size
            for key in keys:
                _check_positive(sizes, key, f"geometry.{box}", "meters", errors)
    if len(errors) == geometry_errors:   # the fit checks need every value to be good
        _check_geometry_fits(geometry, errors)
    mass = _mapping(profile.get("mass"), "mass", errors)
    for key in REQUIRED_MASSES:
        _check_positive(mass, key, "mass", "kilograms", errors)
    for name, sensor in _mapping(profile.get("sensors"), "sensors", errors).items():
        if not isinstance(sensor, dict):
            errors.append(f"sensor '{name}' must be a mapping, got {sensor!r}")
            continue
        for key in REQUIRED_SENSOR_KEYS:
            if key not in sensor:
                errors.append(f"sensor '{name}' missing '{key}'")
        if sensor.get("type") not in KNOWN_SENSOR_TYPES:
            errors.append(f"sensor '{name}' has unknown type {sensor.get('type')!r}; known: {KNOWN_SENSOR_TYPES}")
        # In meters and radians. sensor_frames.xacro writes them into the URDF as they are.
        for key in ("xyz", "rpy"):
            value = sensor.get(key)
            if key in sensor and not (isinstance(value, list) and len(value) == 3 and all(map(_finite, value))):
                errors.append(f"sensor '{name}' {key} must be a list of 3 finite numbers, got {value!r}{_text_hint(value)}")
        if sensor.get("type") == "lidar_2d":
            _check_lidar_params(name, sensor, errors)
        elif sensor.get("type") in OPTIONAL_PARAMS:
            _check_optional_params(name, sensor, errors)
    drive = _mapping(profile.get("drive"), "drive", errors)
    # twinrover_navigation caps Nav2's speeds at max_speed and max_yaw_rate.
    # Unity's SkidSteer refuses any of the three speeds that isn't above 0 and
    # finite, and DriveCommand refuses such a cmd_timeout_s.
    for key, unit in DRIVE_POSITIVE_KEYS:
        _check_positive(drive, key, "drive", unit, errors)
    # A wheel cap below max_speed would slow every straight run below the
    # limit Nav2 is given, so the rover could never reach it.
    speed, wheel = drive.get("max_speed"), drive.get("max_wheel_speed")
    if _positive_finite(speed) and _positive_finite(wheel) and wheel < speed:
        errors.append(f"drive.max_wheel_speed ({wheel} m/s) must be at least drive.max_speed ({speed} m/s)")
    # Unity's encoder twin rounds each wheel angle down to whole counts. A gear
    # ratio can make the count fractional, so any finite number above 0 is fine.
    # It's null until iteration 1 picks the gearmotor. EncoderSettings.Problem()
    # in the Unity package checks the same rule.
    counts = drive.get("encoder_counts_per_wheel_rev")
    if counts is not None and not _positive_finite(counts):
        errors.append(f"drive.encoder_counts_per_wheel_rev must be a number above 0 or null, got {counts!r}{_text_hint(counts)}")
    _check_tolerances(profile, errors)
    _check_battery(profile, errors)
    if errors:
        raise ProfileError(f"{source}:\n  - " + "\n  - ".join(errors))


def _check_tolerances(profile, errors):
    """materials.tolerances maps each material to its fits, in mm, each a finite number or null (not measured yet).

    The CAD params write each fit as an OpenSCAD variable named
    tol_<material>_<fit>, so a NaN or text would reach every part that includes
    them, and each name must be one OpenSCAD can read.
    """
    materials = _mapping(profile.get("materials"), "materials", errors)
    for material, fits in _mapping(materials.get("tolerances"), "materials.tolerances", errors).items():
        for key, value in _mapping(fits, f"materials.tolerances.{material}", errors).items():
            name = f"tol_{material}_{key}"
            if not _SCAD_NAME.match(name):
                errors.append(f"materials.tolerances.{material}.{key} gives {name!r}, which can't be an OpenSCAD variable name")
            if value is not None and not _finite(value):
                errors.append(f"materials.tolerances.{material}.{key} must be a finite number of mm or null, "
                              f"got {value!r}{_text_hint(value)}")


def _check_battery(profile, errors):
    """power.battery: what twinrover_base needs to turn the INA219's readings into the battery topic."""
    power = _mapping(profile.get("power"), "power", errors)
    if "battery" not in power:
        errors.append("power missing 'battery'")
        return
    before = len(errors)
    battery = _mapping(power["battery"], "power.battery", errors)
    if len(errors) > before:
        return
    cells = battery.get("cells")
    if "cells" not in battery:
        errors.append("power.battery missing 'cells'")
    elif not isinstance(cells, int) or isinstance(cells, bool) or cells < 1:
        errors.append(f"power.battery.cells must be a whole number of cells in series, 1 or more, got {cells!r}{_text_hint(cells)}")
    _check_positive(battery, "capacity_ah", "power.battery", "amp hours", errors)
    curve = battery.get("cell_curve")
    good_curve = (isinstance(curve, list) and len(curve) >= 2
                  and all(isinstance(p, list) and len(p) == 2 and all(map(_finite, p)) for p in curve))
    if "cell_curve" not in battery:
        errors.append("power.battery missing 'cell_curve'")
    elif not good_curve:
        errors.append(f"power.battery.cell_curve must be a list of 2 or more [volts, percent] pairs, got {curve!r}")
    else:
        volts, percents = [p[0] for p in curve], [p[1] for p in curve]
        if volts[0] <= 0 or any(b <= a for a, b in zip(volts, volts[1:])):
            errors.append(f"power.battery.cell_curve volts must be above 0 and rise with each pair, got {volts}")
        if percents[0] != 0 or percents[-1] != 100 or any(b < a for a, b in zip(percents, percents[1:])):
            errors.append(f"power.battery.cell_curve percents must run from 0 to 100 and never fall, got {percents}")
    for key in ("cell_low_v", "cell_critical_v", "cell_cutoff_v"):
        _check_positive(battery, key, "power.battery", "volts", errors)
    low, critical = battery.get("cell_low_v"), battery.get("cell_critical_v")
    if _positive_finite(low) and _positive_finite(critical) and critical >= low:
        errors.append(f"power.battery.cell_critical_v ({critical} V) must be below cell_low_v ({low} V)")
    cutoff = battery.get("cell_cutoff_v")
    if _positive_finite(critical) and _positive_finite(cutoff) and cutoff >= critical:
        errors.append(f"power.battery.cell_cutoff_v ({cutoff} V) must be below cell_critical_v ({critical} V)")


def _check_positive(section, key, where, unit, errors):
    if key not in section:
        errors.append(f"{where} missing '{key}'")
    elif not _positive_finite(section[key]):
        errors.append(f"{where}.{key} must be a number of {unit} above 0, got {section[key]!r}{_text_hint(section[key])}")


def _check_lidar_params(name, sensor, errors):
    """twinrover_navigation copies range_min and range_max into slam_toolbox
    as they are, in meters. Unity's LidarSettings needs 0 <= range_min <
    range_max with range_max finite, a finite rate_hz above 0, and at least 2
    samples_per_scan. It reads the rate and ranges as 32-bit floats, so we
    refuse a range_max or rate_hz that a float turns into infinity or 0.

    We're stricter than Unity in other ways too. We need range_min and
    range_max, where Unity falls back to 0.02 m and 12 m, and we cap
    samples_per_scan at MAX_LIDAR_SAMPLES. For noise_std and
    masked_angles_deg, which Unity also reads, we need what Unity needs: a
    finite noise_std at or above 0 that fits a float, and [from, to] pairs of
    finite degrees. Unity reads a null as the default,
    450.0 as 450, text such as "10" as the number, and true as 1.0 for a float
    param. And it never reads a disabled sensor's params, which we check
    anyway. We refuse all of those."""
    where = f"sensor '{name}' params"
    before = len(errors)
    params = _mapping(sensor.get("params"), where, errors)
    if len(errors) > before:
        return
    low = params.get("range_min")
    if "range_min" not in params:
        errors.append(f"{where} missing 'range_min'")
    elif not (_finite(low) and low >= 0):
        errors.append(f"{where}.range_min must be a number of meters at or above 0, got {low!r}{_text_hint(low)}")
    _check_positive(params, "range_max", where, "meters", errors)
    if len(errors) == before and params["range_max"] <= low:
        errors.append(f"{where}.range_max must be above range_min, got {params['range_max']!r} and {low!r}")
    # Unity's LidarSettings reads these two with defaults of 10 Hz and 450 when
    # they're missing, and refuses a scan rate that isn't a finite number above
    # 0, or fewer than 2 samples.
    if "rate_hz" in params:
        _check_positive(params, "rate_hz", where, "hertz", errors)
    for key, unit in (("range_max", "meters"), ("rate_hz", "hertz")):
        value = params.get(key)
        if _positive_finite(value) and not _float32_positive_finite(value):
            errors.append(f"{where}.{key} must fit a 32-bit float, from about 1.4e-45 to 3.4e38 {unit}, "
                          f"since Unity reads it as one, got {value!r}")
    samples = params.get("samples_per_scan")
    # true counts as 1, so the ">= 2" refuses it too.
    if "samples_per_scan" in params and not (isinstance(samples, int) and 2 <= samples <= MAX_LIDAR_SAMPLES):
        errors.append(f"{where}.samples_per_scan must be a whole number from 2 to {MAX_LIDAR_SAMPLES}, "
                      f"got {samples!r}{_text_hint(samples)}")
    # The range noise in meters. NaN would make every in-range hit NaN, which reads as masked.
    noise = params.get("noise_std")
    if "noise_std" in params and not (_finite(noise) and noise >= 0 and math.isfinite(_as_float32(noise))):
        errors.append(f"{where}.noise_std must be a number of meters at or above 0 that fits a 32-bit float, "
                      f"got {noise!r}{_text_hint(noise)}")
    # Unity wraps a NaN or infinite angle to NaN, and the arc then masks from its other
    # end to straight ahead, or nothing if both ends are NaN.
    arcs = params.get("masked_angles_deg")
    if "masked_angles_deg" in params and not (
            isinstance(arcs, list) and all(isinstance(arc, list) and len(arc) == 2 and all(map(_finite, arc))
                                           for arc in arcs)):
        errors.append(f"{where}.masked_angles_deg must be a list of [from, to] pairs of finite degrees, "
                      f"got {arcs!r}{_text_hint(arcs)}")


def _check_optional_params(name, sensor, errors):
    """Check the ToF, IMU and bumper params Unity reads, when they're given.
    Unity's TofSettings, ImuSettings and BumperSettings make the same checks,
    reading each number param but zones as a 64-bit double. We're stricter
    than Unity in five ways. Unity reads a null as the default, 8.0 as 8
    zones, text such as "0.02" as the number, and true as 1.0 for a float
    param. And it never reads a disabled sensor's params, which we check
    anyway. We refuse all of those."""
    where = f"sensor '{name}' params"
    params = _mapping(sensor.get("params"), where, errors)
    for key, unit in OPTIONAL_PARAMS[sensor["type"]]:
        if key in params:
            _check_positive(params, key, where, unit, errors)
    if sensor["type"] != "tof_imager":
        return
    zones = params.get("zones")
    # true is 1 in Python, so it isn't in TOF_ZONES either.
    if "zones" in params and not (isinstance(zones, int) and zones in TOF_ZONES):
        errors.append(f"{where}.zones must be 4 (4x4) or 8 (8x8), got {zones!r}{_text_hint(zones)}")
    fov = params.get("fov_deg")
    if "fov_deg" in params and not (_finite(fov) and 0 < fov < 180):
        errors.append(f"{where}.fov_deg must be a number of degrees above 0 and below 180, got {fov!r}{_text_hint(fov)}")


def _check_geometry_fits(g, errors):
    """Checks between values that are each fine alone, so the URDF gets no negative sizes."""
    # chassis.xacro sizes the body's collision box and inertia by shell top minus ground clearance.
    top = g["shell"]["z_bottom"] + g["shell"]["height"]
    if not top > g["ground_clearance"]:
        errors.append(f"geometry.shell.z_bottom + geometry.shell.height ({top!r}) must be above "
                      f"geometry.ground_clearance ({g['ground_clearance']!r})")
    # Wheels narrower than the track, or the left and right wheels overlap.
    if not g["track"] > g["wheel_width"]:
        errors.append(f"geometry.track ({g['track']!r}) must be above geometry.wheel_width ({g['wheel_width']!r})")


def _text_hint(value):
    """Point out text where a number belongs. YAML 1.1 reads 1.44e3 and 95e-3 as
    text, since an exponent needs a dot in the mantissa and a sign to be a float."""
    items = value if isinstance(value, list) else [value]
    return " (text, not a number)" if any(isinstance(item, str) for item in items) else ""


def _mapping(value, key, errors):
    """Return ``value`` if it's a mapping, or {} after noting the error. A
    child profile's scalar replaces the parent's whole mapping, so a value
    written one level too high, like ``drive: 1440``, lands here."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        errors.append(f"{key} must be a mapping, got {value!r}")
        return {}
    return value


def _as_float32(value):
    """``value`` rounded to a 32-bit float, as Unity reads it, or infinity."""
    # Too big for a float, Python 3.13 raises OverflowError, and 3.12 and
    # older round to infinity. Unity rounds to infinity too. We pack float(value)
    # because 3.13 raises struct.error for a whole number that big, and
    # _finite() has already checked that float() can hold it.
    try:
        return struct.unpack("f", struct.pack("f", float(value)))[0]
    except OverflowError:
        return math.inf


def _float32_positive_finite(value):
    """True if a 32-bit float keeps ``value`` finite and above 0."""
    rounded = _as_float32(value)
    return math.isfinite(rounded) and rounded > 0


def _finite(value):
    # bool is an int in Python, but true is a typo here, not 1.
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        # An int too big for a float, which is above about 1.8e308. Unity
        # refuses it too: it reads up to 380 digits as infinity, which
        # EncoderSettings.Problem() rejects, and refuses a longer one as too
        # large to parse.
        return False


def _positive_finite(value):
    return _finite(value) and value > 0


def load_profile(path):
    """Return the resolved, validated profile at ``path``."""
    profile = _load(path, [])
    validate(profile, source=path)
    # validate() reads a null section as empty, so store it that way.
    sensors = profile["sensors"] = profile.get("sensors") or {}
    profile["enabled_sensors"] = sorted(name for name, s in sensors.items() if s.get("enabled", True))
    profile["profile_path"] = os.path.abspath(path)
    return profile


def footprint(profile):
    """Return the rover's (length, width, radius) in meters, seen from above.

    Length covers the tub or the tires, whichever reaches further. Width runs
    across the outer faces of the tires. Radius is the circle around base_link
    that contains the whole footprint, which planners use for clearance.
    """
    g = profile["geometry"]
    length = max(g["tub"]["length"], g["wheelbase"] + 2 * g["wheel_radius"])
    width = max(g["tub"]["width"], g["track"] + g["wheel_width"])
    return length, width, math.hypot(length / 2, width / 2)


def profiles_dir():
    """Where the robot profiles live.

    The TWINROVER_PROFILES environment variable wins. Then the installed share
    directory, when the workspace is built and sourced. Then the source tree,
    so tests and tools work from a plain checkout.
    """
    if os.environ.get("TWINROVER_PROFILES"):
        return pathlib.Path(os.environ["TWINROVER_PROFILES"])
    try:
        from ament_index_python.packages import get_package_share_directory
        return pathlib.Path(get_package_share_directory("twinrover_description")) / "profiles"
    except (ImportError, LookupError, ValueError):
        return pathlib.Path(__file__).resolve().parent.parent / "profiles"


def find_profile(name):
    """Resolve a profile name such as ``variants/scout.yaml``. Absolute and existing paths pass through."""
    path = pathlib.Path(name)
    return path if path.is_absolute() or path.exists() else profiles_dir() / path


def launch_profile(profile_arg="", namespace_arg=""):
    """Resolve a launch file's profile:= and namespace:= arguments.

    Returns (path, profile, namespace). An empty profile means twinrover_v1,
    and an empty namespace means the profile's own.
    """
    path = find_profile(profile_arg or "twinrover_v1.yaml")
    profile = load_profile(path)
    return str(path), profile, namespace_arg or profile["namespace"]


def config_layers(share_dir, name, environment):
    """Config files for ``name``: config/base/ first, then config/env/<environment>/ if it has one."""
    share = pathlib.Path(share_dir)
    overlay = share / "config" / "env" / environment / name
    return [str(share / "config" / "base" / name)] + ([str(overlay)] if overlay.exists() else [])


def buildable_profiles(directory):
    """Every profile under ``directory`` that describes a rover, i.e. all but base.yaml, relative and sorted."""
    root = pathlib.Path(directory)
    return sorted(str(p.relative_to(root)) for p in root.rglob("*.y*ml") if p.name not in ("base.yaml", "base.yml"))


# Where the Unity package reads profiles: Resources.Load("TwinRover/Profiles/<name>").
UNITY_PROFILES = "unity/Packages/com.twinrover.sim/Runtime/Resources/TwinRover/Profiles"


def unity_profiles(directory):
    """{file name: JSON text} for every buildable profile, resolved, as the Unity package reads them."""
    out, sources = {}, {}
    for relative in buildable_profiles(directory):
        profile = load_profile(pathlib.Path(directory) / relative)
        profile["profile_path"] = relative   # not the absolute path, which differs per checkout
        name = f"{profile['name']}.json"
        if name in out:
            # Unity loads a profile by name, so two with one name can't both reach it.
            raise ProfileError(f"{relative} and {sources[name]} are both named {profile['name']!r}")
        out[name], sources[name] = json.dumps(profile, indent=2) + "\n", relative
    return out


def write_unity_profiles(directory, out_dir):
    """Write every profile as JSON into out_dir, and delete the JSON we wrote there for profiles that no longer exist.

    Only files that look generated (a JSON object with profile_path) are deleted, so
    a wrong out_dir can't take package.json with it. Unity's .meta beside each goes too.
    """
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    profiles = unity_profiles(directory)
    for stale in out.glob("*.json"):
        if stale.name not in profiles and _is_generated(stale):
            stale.unlink()
            stale.with_name(stale.name + ".meta").unlink(missing_ok=True)
    for name, text in profiles.items():
        (out / name).write_text(text, encoding="utf-8")


def _is_generated(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and "profile_path" in data


# Where the part CAD reads its shared numbers. A part in cad/parts/<ID>/src/ reads
# them with include <../../../params/<name>.scad>.
CAD_PARAMS = "cad/params"
CAD_HEADER = "// Generated from the robot profile by twinrover_description.profile --cad. Don't edit.\n"
_SCAD_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")


def _scad_number(value):
    """A number as OpenSCAD text, rounded to 4 decimals so 0.05 m reads 50, not 50.00000000000001."""
    text = f"{round(value, 4):.4f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def _scad_value(value):
    if value is None:
        return "undef"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return _scad_number(value)
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_scad_value(v) for v in value) + "]"
    return json.dumps(str(value))


def _scad_name(*parts):
    name = "_".join(str(p) for p in parts)
    if not _SCAD_NAME.match(name):
        raise ProfileError(f"{name!r} can't be an OpenSCAD variable name")
    return name


def cad_params(profile, relative):
    """OpenSCAD source with the numbers the part CAD shares with the URDF and Unity.

    Lengths are in millimeters and angles in degrees, as OpenSCAD draws them. A
    tolerance that hasn't been measured yet is undef, so a part must say what it
    falls back to.
    """
    m = lambda v: 1000 * v   # meters to millimeters
    g = profile["geometry"]
    lines = [CAD_HEADER.rstrip("\n"), f"// Source: {relative}. Lengths in mm, angles in degrees.", ""]

    def put(name, value, note=""):
        lines.append(f"{name} = {_scad_value(value)};" + (f"  // {note}" if note else ""))

    put("profile_name", profile["name"])
    put("environment", profile["environment"])
    lines.append("")
    lines.append("// Geometry. base_link sits on the axle plane, centered between the wheels.")
    put("wheel_radius", m(g["wheel_radius"]))
    put("wheel_width", m(g["wheel_width"]))
    put("wheelbase", m(g["wheelbase"]), "front-to-rear axle distance")
    put("track", m(g["track"]), "left-to-right wheel center distance")
    put("ground_clearance", m(g["ground_clearance"]))
    put("lid_thickness", m(g["lid_thickness"]))
    put("tub", [m(g["tub"][k]) for k in ("length", "width", "height")], "[length, width, height]")
    put("shell", [m(g["shell"][k]) for k in ("length", "width", "height")], "[length, width, height]")
    put("shell_z_bottom", m(g["shell"]["z_bottom"]), "from the ground")
    lines.append("")
    materials = profile.get("materials") or {}
    lines.append("// Materials, and the fits measured with cad/coupons (undef until measured).")
    put("rigid_material", materials.get("rigid"))
    put("flexible_material", materials.get("flexible"))
    for material, fits in sorted((materials.get("tolerances") or {}).items()):
        for key, value in sorted((fits or {}).items()):   # validate() checked each value
            put(_scad_name("tol", material, key), value)
    lines.append("")
    lines.append("// Sensor poses in base_link: xyz in mm, rpy in degrees.")
    for name, sensor in sorted(profile["sensors"].items()):
        put(_scad_name("sensor", name, "enabled"), name in profile["enabled_sensors"])
        put(_scad_name("sensor", name, "xyz"), [m(v) for v in sensor["xyz"]])
        put(_scad_name("sensor", name, "rpy"), [math.degrees(v) for v in sensor["rpy"]])
    return "\n".join(lines) + "\n"


def cad_profiles(directory):
    """{file name: OpenSCAD text} for every buildable profile."""
    out, sources = {}, {}
    for relative in buildable_profiles(directory):
        profile = load_profile(pathlib.Path(directory) / relative)
        name = f"{profile['name']}.scad"
        if name in out:
            raise ProfileError(f"{relative} and {sources[name]} are both named {profile['name']!r}")
        out[name], sources[name] = cad_params(profile, relative), relative
    return out


def write_cad_params(directory, out_dir):
    """Write every profile's params into out_dir, and delete params we wrote for profiles that no longer exist.

    Only files that start with our header are deleted, so a part's own .scad is safe.
    """
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    params = cad_profiles(directory)
    for stale in out.glob("*.scad"):
        if stale.name not in params and _is_generated_scad(stale):
            stale.unlink()
    for name, text in params.items():
        (out / name).write_text(text, encoding="utf-8")


def _is_generated_scad(path):
    try:
        return path.read_bytes().startswith(CAD_HEADER.encode("utf-8"))
    except OSError:
        return False


def write_resolved(path, out_path):
    profile = load_profile(path)
    with open(out_path, "w", encoding="utf-8") as handle:
        yaml.safe_dump(profile, handle, sort_keys=False)
    return profile


def _profile_files(targets):
    for target in targets:
        if os.path.isdir(target):
            for root, _dirs, files in os.walk(target):
                for name in sorted(files):
                    # base.yaml is a parent, not a buildable rover, but it must still validate.
                    if name.endswith((".yaml", ".yml")):
                        yield os.path.join(root, name)
        else:
            yield target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("profiles", nargs="+")
    parser.add_argument("--out", help="write the resolved profile here")
    parser.add_argument("--check", action="store_true", help="validate every profile given (files or directories)")
    parser.add_argument("--list", action="store_true", help="print the buildable profiles in the directory given")
    parser.add_argument("--get", metavar="KEY", help="print one top-level value of the resolved profile")
    parser.add_argument("--unity", metavar="DIR", help=f"write every buildable profile in the directory given as "
                                                       f"JSON into DIR (the repo's is {UNITY_PROFILES})")
    parser.add_argument("--cad", metavar="DIR", help=f"write every buildable profile in the directory given as "
                                                     f"OpenSCAD params into DIR (the repo's is {CAD_PARAMS})")
    args = parser.parse_args(argv)

    if args.list:
        for directory in args.profiles:
            print("\n".join(buildable_profiles(directory)))
        return 0

    if args.unity:
        # One folder: it covers its subfolders, and a second call would delete the first one's JSON.
        if len(args.profiles) != 1 or not os.path.isdir(args.profiles[0]):
            parser.error("--unity takes one profiles directory, e.g. profiles")
        write_unity_profiles(args.profiles[0], args.unity)
        return 0

    if args.cad:
        if len(args.profiles) != 1 or not os.path.isdir(args.profiles[0]):
            parser.error("--cad takes one profiles directory, e.g. profiles")
        write_cad_params(args.profiles[0], args.cad)
        return 0

    if args.check:
        failed = 0
        for path in _profile_files(args.profiles):
            try:
                profile = load_profile(path)
                print(f"ok    {path}  ({profile['name']}, sensors: {', '.join(profile['enabled_sensors'])})")
            except (ProfileError, OSError, yaml.YAMLError) as exc:
                failed += 1
                print(f"FAIL  {path}\n{exc}", file=sys.stderr)
        return 1 if failed else 0

    if len(args.profiles) != 1:
        parser.error("give exactly one profile unless --check or --list")
    if args.get:
        profile = load_profile(args.profiles[0])
        if args.get not in profile:
            parser.error(f"no top-level key {args.get!r}")
        value = profile[args.get]
        print(value if isinstance(value, str) else yaml.safe_dump(value).strip())
        return 0
    if args.out:
        write_resolved(args.profiles[0], args.out)
    else:
        yaml.safe_dump(load_profile(args.profiles[0]), sys.stdout, sort_keys=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
