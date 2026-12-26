"""The board header's numbers against the robot profiles (ADR 0003).

The firmware can't read a profile at run time, so boards/*.h and
board_config.h repeat the few numbers it needs. These checks fail when a
profile changes and the board header doesn't follow, or the other way round.
"""

import pathlib
import re

import pytest

from twinrover_description.profile import load_profile, profiles_dir

FIRMWARE = pathlib.Path(__file__).resolve().parent.parent
PROFILES = ["twinrover_v1.yaml", "variants/chassis.yaml"]   # the profiles a v1 rA board drives


def defines(*names):
    """Every numeric #define in the headers, evaluated."""
    values = {}
    for name in names:
        for key, text in re.findall(r"^#define (\w+) +([^/\n]+)", (FIRMWARE / "boards" / name).read_text(), flags=re.M):
            text = re.sub(r"(\d)f\b", r"\1", text.strip())
            try:
                values[key] = eval(text, {"__builtins__": {}}, dict(values))   # noqa: S307, our own header
            except (NameError, SyntaxError):
                pass   # strings, brace lists and macros
    return values


BOARD = defines("twinrover_v1_rA.h", "board_config.h")


@pytest.fixture(params=PROFILES)
def profile(request):
    return load_profile(str(profiles_dir() / request.param))


def test_the_imu_and_status_rates_match_the_profile(profile):
    sensors = profile["sensors"]
    assert BOARD["IMU_REPORT_PERIOD_US"] == pytest.approx(1e6 / sensors["imu"]["params"]["rate_hz"])
    assert BOARD["STATUS_PERIOD_US"] == pytest.approx(1e6 / sensors["bumper"]["params"]["rate_hz"])


def test_the_encoder_counts_match_the_profile_once_measured(profile):
    counts = profile["drive"].get("encoder_counts_per_wheel_rev")
    if counts is not None:
        assert BOARD["BOARD_ENCODER_COUNTS_PER_REV"] == pytest.approx(counts)


def test_the_firmware_wheel_cap_sits_just_above_the_pis(profile):
    # The Pi caps wheel speeds at max_wheel_speed. The firmware's cap only
    # catches a bad command, so it must never clip one the Pi sends.
    pi_cap = profile["drive"]["max_wheel_speed"] / profile["geometry"]["wheel_radius"]
    assert pi_cap <= BOARD["BOARD_WHEEL_MAX_SPEED"] <= 1.1 * pi_cap


def test_the_command_timeout_matches_the_profile(profile):
    # The Unity drive twin stops its wheels at the same age (DriveCommand.FromProfile).
    assert BOARD["CMD_TIMEOUT_US"] == pytest.approx(profile["drive"]["cmd_timeout_s"] * 1e6)


def test_the_low_voltage_stop_matches_the_profile(profile):
    pack = profile["power"]["battery"]
    assert BOARD["BOARD_PACK_CUTOFF_V"] == pytest.approx(pack["cells"] * pack["cell_cutoff_v"])
    assert BOARD["BOARD_PACK_RESUME_V"] == pytest.approx(pack["cells"] * pack["cell_critical_v"])


def test_the_command_timeout_matches_the_protocol_doc():
    text = (FIRMWARE.parent / "docs" / "base-protocol.md").read_text(encoding="utf-8")
    seconds = float(re.search(r"`drive.cmd_timeout_s` \(proposed ([0-9.]+) s\)", text).group(1))
    assert BOARD["CMD_TIMEOUT_US"] == pytest.approx(seconds * 1e6)
