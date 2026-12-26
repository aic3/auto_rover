"""Tests for twinrover_base: the ESP32 protocol, the drive rules, the battery and the link. They run without ROS."""

import math
import pathlib
import re
import socket
import struct
import time

import pytest
import yaml

from twinrover_base import battery, drive, fake_esp32, health, imu, link, odometry, protocol, shutdown

PACKAGE = pathlib.Path(__file__).resolve().parent.parent
SRC = PACKAGE.parent
REPO = SRC.parent.parent
PROFILES = SRC / "twinrover_description" / "profiles"


def shipped_profile():
    from twinrover_description.profile import load_profile
    return load_profile(PROFILES / "twinrover_v1.yaml")


# --- protocol ------------------------------------------------------------------

def test_the_crc_matches_the_ccitt_false_check_value():
    assert protocol.crc16(b"123456789") == 0x29B1


@pytest.mark.parametrize("data", [b"", b"\x00", b"\x00\x00", b"\x11\x22\x00\x33", bytes(range(1, 255)),
                                  bytes(range(256)) * 2, b"\x01" * 253, b"\x01" * 254, b"\x01" * 255])
def test_cobs_round_trips_and_leaves_no_zero(data):
    encoded = protocol.cobs_encode(data)
    assert 0 not in encoded
    assert protocol.cobs_decode(encoded) == data


def test_a_frame_round_trips_and_ends_in_one_zero():
    frame = protocol.encode(protocol.WHEEL_STATE, 65535, 0.0, 1.0, -2.0, 3.5, 0.25, 0.0, -0.5, 1e-3)
    assert frame.endswith(b"\x00") and frame.count(0) == 1
    kind, seq, values = protocol.decode(frame[:-1])
    assert (kind, seq) == (protocol.WHEEL_STATE, 65535)
    assert values == pytest.approx((0.0, 1.0, -2.0, 3.5, 0.25, 0.0, -0.5, 1e-3))


def test_a_known_frame_has_the_documented_bytes():
    # BATTERY, seq 7, 11.5 V and -1.25 A, written out by hand from docs/base-protocol.md.
    payload = bytes([1, 0x02, 7, 0]) + struct.pack("<2f", 11.5, -1.25)
    crc = struct.pack("<H", protocol.crc16(payload))
    assert protocol.encode(protocol.BATTERY, 7, 11.5, -1.25) == protocol.cobs_encode(payload + crc) + b"\x00"
    assert protocol.encode(protocol.BATTERY, 7, 11.5, -1.25).hex() == "0401020701010338410105a0bf78e900"


def corrupt(frame, index):
    data = bytearray(protocol.cobs_decode(frame[:-1]))
    data[index] ^= 0x01
    return protocol.cobs_encode(bytes(data))


@pytest.mark.parametrize("make, message", [
    (lambda: corrupt(protocol.encode(protocol.BATTERY, 1, 12.0, 0.0), 5), "bad CRC"),
    (lambda: b"\x01\x01", "too short"),
    (lambda: protocol.cobs_encode(b"\x01\x02"), "too short"),
    (lambda: b"\x05\x01\x02", "runs past the end"),
])
def test_a_broken_frame_is_refused(make, message):
    with pytest.raises(protocol.FrameError, match=message):
        protocol.decode(make())


def frame_with(version=protocol.VERSION, kind=protocol.BATTERY, body=struct.pack("<2f", 12.0, 0.0)):
    payload = struct.pack("<BBH", version, kind, 0) + body
    return protocol.cobs_encode(payload + struct.pack("<H", protocol.crc16(payload)))


@pytest.mark.parametrize("frame, message", [
    (frame_with(version=2), "protocol version 2, we speak 1"),
    (frame_with(kind=0x7F), "unknown frame type 0x7f"),
    (frame_with(body=b"\x01\x02\x03"), "body is 3 bytes, expected 8"),
])
def test_a_frame_we_cant_read_is_refused(frame, message):
    with pytest.raises(protocol.FrameError, match=message):
        protocol.decode(frame)


def test_the_splitter_finds_frames_split_and_joined_across_reads():
    a = protocol.encode(protocol.BATTERY, 1, 12.0, -0.5)
    b = protocol.encode(protocol.BATTERY, 2, 11.9, -0.6)
    stream = b"\x07\x07garbage\x00" + a + b
    splitter = protocol.Splitter()
    frames = []
    for i in range(0, len(stream), 3):
        frames += splitter.feed(stream[i:i + 3])
    assert [protocol.decode(f)[1] for f in frames[1:]] == [1, 2]
    assert len(frames) == 3   # the garbage comes out as one frame, which decode() refuses


def test_the_splitter_drops_a_run_with_no_zero_and_recovers():
    splitter = protocol.Splitter()
    assert splitter.feed(b"\x05" * 1000) == []
    assert splitter.overflows >= 1
    frame = protocol.encode(protocol.BATTERY, 3, 12.0, 0.0)
    assert [protocol.decode(f)[1] for f in splitter.feed(b"\x00" + frame)] == [3]


def test_lost_frames_are_counted_across_the_wrap():
    counter = protocol.SeqCounter()
    for seq in (65534, 65535, 1, 2, 5):
        counter.see(seq)
    assert counter.lost == 1 + 2


def test_a_restarted_sender_isnt_counted_as_lost_frames():
    counter = protocol.SeqCounter()
    counter.see(40000)
    counter.see(0)
    assert counter.lost == 0


def test_the_doc_lists_every_type_with_its_code():
    text = (REPO / "docs" / "base-protocol.md").read_text(encoding="utf-8")
    rows = dict(re.findall(r"^\| (0x[0-9A-F]{2}) \| `(\w+)` \|", text.split("## STATUS flags")[0], flags=re.M))
    assert rows == {f"0x{getattr(protocol, name):02X}": name for name in ("WHEEL_STATE", "BATTERY", "IMU", "STATUS", "FIRMWARE", "HEALTH", "RC", "WHEEL_CMD")}
    flags = dict(re.findall(r"^\| (0x[0-9A-F]{2}) \| `(\w+)` \|", text.split("## STATUS flags")[1], flags=re.M))
    assert flags == {f"0x{getattr(protocol, name):02X}": name for name in ("BUMPER_LEFT", "BUMPER_RIGHT", "E_STOP_BUTTON", "E_STOP_RC")}
    assert f"**Version {protocol.VERSION}.**" in text
    assert f"port {link.DEFAULT_PORT}" in text and f"{link.DEFAULT_BAUD} baud" in text


def test_the_wheel_joints_match_the_urdf_and_the_unity_twin():
    xacro = (SRC / "twinrover_description" / "urdf" / "twinrover.urdf.xacro").read_text(encoding="utf-8")
    prefixes = re.findall(r'<xacro:wheel prefix="(\w+)"', xacro)
    assert tuple(f"{p}_wheel_joint" for p in prefixes) == protocol.WHEEL_JOINTS
    cs = (REPO / "unity/Packages/com.twinrover.sim/Runtime/Core/Drive/WheelOdometry.cs").read_text(encoding="utf-8")
    assert tuple(re.search(r"JointNames =\s*\{([^}]*)\}", cs).group(1).replace('"', "").replace(" ", "").split(",")) == protocol.WHEEL_JOINTS


def test_the_doc_lists_healths_reasons_and_sensors():
    text = (REPO / "docs" / "base-protocol.md").read_text(encoding="utf-8").split("## HEALTH")[1].split("## Topics")[0]
    rows = re.findall(r"^\| (\d+) \| ([^|]+) \|", text, flags=re.M)
    assert [(int(n), name.strip()) for n, name in rows] == list(enumerate(protocol.REASONS))
    assert f"0x{protocol.NO_IMU:02X}" in text and f"0x{protocol.NO_BATTERY:02X}" in text


# --- health -----------------------------------------------------------------------

def test_a_standing_rover_with_every_sensor_is_ok():
    for reason in (protocol.DRIVING, protocol.NO_COMMAND, protocol.STALE_COMMAND):
        assert [s[0] for s in health.statuses(reason, 0, 0, 0, 0, 0)] == [health.OK, health.OK]


@pytest.mark.parametrize("frame, level, message", [
    ((protocol.WAIT_FOR_QUIET, 0, 0, 0, 0, 0), health.WARN, "e-stop cleared, waiting for the wheel commands to stop"),
    ((protocol.LOW_BATTERY, 0, 0, 0, 0, 0), health.ERROR, "battery nearly empty"),
    ((protocol.STALLED, 0x5, 0, 0, 2, 0), health.WARN, "front left, rear left stalled"),
    ((protocol.STALLED, 0x2, 0x2, 0, 3, 0), health.ERROR, "front right stalled too often"),
    ((99, 0, 0, 0, 0, 0), health.WARN, "unknown reason 99"),   # newer firmware than this code
])
def test_what_holds_the_wheels_shows_on_the_drive(frame, level, message):
    drive_status = health.statuses(*frame)[0]
    assert drive_status[:2] == (level, "drive") and drive_status[2].startswith(message)


def test_missing_sensors_are_named():
    level, name, message, values = health.statuses(0, 0, 0, protocol.NO_IMU | protocol.NO_BATTERY, 0, 4)[1]
    assert (level, name, message) == (health.ERROR, "sensors", "no readings from the IMU, battery monitor")
    assert values["restarts"] == 4


# --- drive -----------------------------------------------------------------------

NOW = 1_800_000_000 * drive.NS


@pytest.mark.parametrize("age_s, verdict", [
    (0.0, drive.USE), (0.3, drive.USE), (0.300000001, drive.DROP_TOO_OLD),
    (-0.1, drive.USE), (-0.100000001, drive.DROP_FROM_FUTURE), (5.0, drive.DROP_TOO_OLD),
])
def test_the_stale_rule_matches_adr_0007(age_s, verdict):
    assert drive.check_age(NOW - round(age_s * drive.NS), NOW) == verdict


def test_a_zero_stamp_means_now():
    assert drive.check_age(0, NOW) == drive.USE_ZERO_STAMP
    assert drive.usable(drive.USE_ZERO_STAMP) and not drive.usable(drive.DROP_TOO_OLD)


@pytest.mark.parametrize("max_age", [0, -1, 3601, math.nan])
def test_a_bad_age_limit_is_refused(max_age):
    with pytest.raises(ValueError):
        drive.check_age(NOW, NOW, max_age)


def v1():
    return drive.SkidSteer(track=0.202, wheel_radius=0.05, max_speed=0.6, max_yaw_rate=2.0, max_wheel_speed=0.65)


@pytest.mark.parametrize("linear, angular, left, right", [
    # The capped turn from review 0088, the same numbers as Unity's DriveTests.
    (0.6, 2.0, 0.323, 0.650), (0.6, -2.0, 0.650, 0.323), (-0.6, 2.0, -0.650, -0.323), (-0.6, -2.0, -0.323, -0.650),
    (0.3, 0.0, 0.3, 0.3), (0.0, 1.0, -0.101, 0.101),
    (2.0, 0.0, 0.6, 0.6),        # clamped to max_speed
    (0.0, 10.0, -0.202, 0.202),  # clamped to max_yaw_rate
])
def test_skid_steer_matches_the_unity_twin(linear, angular, left, right):
    assert v1().to_wheels(linear, angular) == pytest.approx((left, right), abs=5e-4)


def test_a_capped_turn_keeps_its_radius():
    left, right = v1().to_wheels(0.6, 2.0)
    radius = 0.202 / 2 * (right + left) / (right - left)
    assert radius == pytest.approx(0.3)


@pytest.mark.parametrize("linear, angular", [(math.nan, 0.0), (0.0, math.inf), (-math.inf, 1.0)])
def test_a_command_that_isnt_finite_stops_the_rover(linear, angular):
    assert v1().to_wheels(linear, angular) == (0.0, 0.0)


def test_wheel_rates_are_rim_speed_over_radius():
    assert v1().wheel_rates(0.3, 0.0) == pytest.approx((6.0, 6.0))


def test_skid_steer_reads_the_profile():
    steer = drive.SkidSteer.from_profile(shipped_profile())
    assert (steer.track, steer.wheel_radius, steer.max_wheel_speed) == (0.202, 0.05, 0.65)


def test_skid_steer_refuses_a_bad_limit():
    with pytest.raises(ValueError, match="max_wheel_speed"):
        drive.SkidSteer(0.202, 0.05, 0.6, 2.0, 0.0)


def test_the_chassis_keeps_its_wheels_under_what_the_motors_reach():
    # No-load at 9.9 V is about 0.56 m/s by our estimate (PR 175 review, F7).
    from twinrover_description.profile import load_profile as load
    chassis = PROFILES / "variants" / "chassis.yaml"
    left, right = drive.SkidSteer.from_profile(load(chassis)).to_wheels(9.0, 9.0)
    assert (left, right) == pytest.approx((0.299, 0.501))


def test_the_sticks_scale_to_the_profiles_limits_and_a_bad_value_stops():
    steer = drive.SkidSteer.from_profile(shipped_profile())
    assert steer.from_sticks(1.0, -0.5) == pytest.approx((steer.max_speed, -0.5 * steer.max_yaw_rate))
    assert steer.from_sticks(-7.0, 7.0) == pytest.approx((-steer.max_speed, steer.max_yaw_rate))
    assert steer.from_sticks(math.nan, 0.5) == (0.0, 0.0)


# --- battery ---------------------------------------------------------------------

def model():
    return battery.BatteryModel.from_profile(shipped_profile())


@pytest.mark.parametrize("cell_v, percent", [(2.5, 0.0), (3.0, 0.0), (3.65, 35.0), (3.70, 45.0), (4.2, 100.0), (4.4, 100.0)])
def test_charge_is_interpolated_on_the_curve(cell_v, percent):
    assert model().percent(cell_v) == pytest.approx(percent)


def test_charge_of_nan_is_nan():
    assert math.isnan(model().percent(math.nan))


@pytest.mark.parametrize("current, status", [
    (math.nan, battery.STATUS_UNKNOWN), (-1.2, battery.STATUS_DISCHARGING),
    (0.01, battery.STATUS_NOT_CHARGING), (-0.05, battery.STATUS_NOT_CHARGING), (0.8, battery.STATUS_CHARGING),
])
def test_status_follows_the_current_sign(current, status):
    assert model().status(current) == status


def test_health_flags_overvoltage_and_a_dead_pack():
    m = model()
    assert m.health(4.3, 4.2) == battery.HEALTH_OVERVOLTAGE
    assert m.health(2.9, 2.95) == battery.HEALTH_DEAD
    assert m.health(2.9, 3.4) == battery.HEALTH_GOOD   # a sag the smoothing hides isn't a dead pack


def test_the_smoother_follows_a_step_with_its_time_constant():
    s = battery.Smoother(10.0)
    assert s.update(4.0, 0.0) == 4.0
    assert s.update(3.0, 10.0) == pytest.approx(4.0 - (1 - math.exp(-1)))
    assert s.update(math.nan, 11.0) == pytest.approx(4.0 - (1 - math.exp(-1)))
    before = s.value
    assert s.update(0.0, 5.0) == before   # older than the last reading


def test_a_zero_time_constant_doesnt_smooth():
    s = battery.Smoother(0.0)
    s.update(4.0, 0.0)
    assert s.update(3.0, 0.1) == 3.0


def test_levels_go_down_at_once_and_come_back_with_hysteresis():
    levels = battery.Levels(low_v=3.5, critical_v=3.3)
    steps = [(3.6, None), (3.49, battery.LOW), (3.52, None), (3.29, battery.CRITICAL), (3.33, None),
             (3.36, battery.LOW), (3.56, battery.OK), (3.2, battery.CRITICAL), (3.6, battery.OK), (math.nan, None)]
    assert [levels.update(v) for v, _ in steps] == [want for _, want in steps]


def test_the_battery_lock_holds_when_the_load_comes_off():
    # Nav2 stops, the pack recovers by 0.1 V a cell, and the lock has to stay (PR 175 review, F2).
    pack = battery.Battery(model(), tau_s=0.0)
    locks = []
    for i, cell in enumerate((3.8, 3.4, 3.29, 3.39, 3.45, 3.54, 3.56, 3.4)):
        pack.update(3 * cell, -2.0, float(i))
        locks.append(pack.lock.on)
    assert locks == [False, False, True, True, True, True, False, False]


@pytest.mark.parametrize("cells, locks", [
    ((3.45, 3.54, 3.56), [True, True, False]),       # LOW at the start: it may have been critical before a restart
    ((math.nan, 3.45, 3.56), [False, True, False]),  # no reading isn't a first reading
    ((3.8, 3.45), [False, False]),
])
def test_the_battery_lock_survives_a_restart(cells, locks):
    pack = battery.Battery(model(), tau_s=0.0)
    seen = []
    for i, cell in enumerate(cells):
        pack.update(3 * cell, -2.0, float(i))
        seen.append(pack.lock.on)
    assert seen == locks


def test_a_reading_becomes_battery_state_fields():
    pack = battery.Battery(model(), tau_s=0.0)
    fields, level = pack.update(11.1, -1.5, 0.0)
    assert fields["percentage"] == pytest.approx(0.45)
    assert fields["power_supply_status"] == battery.STATUS_DISCHARGING
    assert fields["design_capacity"] == 5.2
    assert len(fields["cell_voltage"]) == 3 and all(math.isnan(v) for v in fields["cell_voltage"])
    assert level is None
    _, level = pack.update(10.2, -1.5, 1.0)
    assert level == battery.LOW


def test_the_fields_fill_a_battery_state():
    msgs = pytest.importorskip("sensor_msgs.msg")
    fields, _ = battery.Battery(model()).update(11.4, -2.0, 0.0)
    msg = msgs.BatteryState(**fields)
    assert msg.power_supply_technology == msgs.BatteryState.POWER_SUPPLY_TECHNOLOGY_LION
    assert msgs.BatteryState.POWER_SUPPLY_STATUS_DISCHARGING == battery.STATUS_DISCHARGING
    assert msgs.BatteryState.POWER_SUPPLY_HEALTH_OVERVOLTAGE == battery.HEALTH_OVERVOLTAGE
    assert msgs.BatteryState.POWER_SUPPLY_HEALTH_DEAD == battery.HEALTH_DEAD


# --- the link, with a fake ESP32 over UDP on localhost --------------------------

def test_base_turns_frames_into_events_and_counts_bad_ones():
    base = link.Base()
    event, good = base.feed(protocol.encode(protocol.WHEEL_STATE, 0, *range(8))[:-1])
    assert good and event == ("wheels", [0.0, 1.0, 2.0, 3.0], [4.0, 5.0, 6.0, 7.0], 0)
    event, good = base.feed(protocol.encode(protocol.BATTERY, 3, 12.0, -1.0)[:-1])
    assert good and event == ("battery", 12.0, -1.0)
    assert base.counter.lost == 2
    event, good = base.feed(protocol.encode(protocol.IMU, 4, 0, 0, 0, 1, 0.1, 0.2, 0.3, 0, 0, 9.81)[:-1])
    assert good and event == ("imu", (0.0, 0.0, 0.0, 1.0), pytest.approx((0.1, 0.2, 0.3)), pytest.approx((0, 0, 9.81)))
    event, good = base.feed(protocol.encode(protocol.FIRMWARE, 5, 0, 1, 2, b"1a2b3c4d+", b"twinrover_v1_rA")[:-1])
    assert good and event == ("firmware", "0.1.2 (1a2b3c4d+) on twinrover_v1_rA")
    assert base.feed(b"\x05\x01")[1] is False
    assert base.feed(protocol.encode(protocol.WHEEL_CMD, 4, 1.0, 1.0)[:-1]) == (None, False)
    assert base.bad == 2 and "only goes to the ESP32" in base.last_error


@pytest.mark.parametrize("commit, board, text", [
    (b"1a2b3c4d", b"twinrover_v1_rA", "0.1.0 (1a2b3c4d) on twinrover_v1_rA"),
    (b"", b"", "0.1.0 (unknown commit) on unknown board"),
    (b"\xff\xfe", b"board\0junk", "0.1.0 (\ufffd\ufffd) on board"),
])
def test_the_firmware_frame_becomes_one_line(commit, board, text):
    _, _, values = protocol.decode(protocol.encode(protocol.FIRMWARE, 0, 0, 1, 0, commit, board)[:-1])
    assert protocol.firmware_text(values) == text


@pytest.mark.parametrize("flags, bumper, e_stop", [
    (0, False, False), (protocol.BUMPER_LEFT, True, False), (protocol.BUMPER_RIGHT, True, False),
    (protocol.E_STOP_BUTTON, False, True), (protocol.E_STOP_RC, False, True), (0xFF, True, True), (0xF0, False, False),
])
def test_status_flags_become_bumper_and_e_stop(flags, bumper, e_stop):
    event, good = link.Base().feed(protocol.encode(protocol.STATUS, 0, flags)[:-1])
    assert good and event == ("status", bumper, e_stop)


def test_wheel_commands_count_their_seq_and_wrap():
    base = link.Base()
    base.seq = 65535
    assert protocol.decode(base.wheel_command(1.0, 2.0)[:-1]) == (protocol.WHEEL_CMD, 65535, (1.0, 2.0))
    assert protocol.decode(base.wheel_command(0.0, 0.0)[:-1])[1] == 0


def read_until(udp, count, timeout_s=2.0):
    frames, end = [], time.monotonic() + timeout_s
    while len(frames) < count and time.monotonic() < end:
        frames += udp.read()
        time.sleep(0.005)
    return frames


def test_udp_answers_the_esp32_that_sent_the_last_good_frame():
    pi = link.UdpLink(port=0, host="127.0.0.1")
    esp32 = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    esp32.bind(("127.0.0.1", 0))
    esp32.settimeout(2.0)
    try:
        base = link.Base()
        assert pi.write(base.wheel_command(1.0, 1.0)) is False   # nobody to send to yet
        # Two frames in one datagram, then one more.
        esp32.sendto(protocol.encode(protocol.BATTERY, 0, 12.1, -0.4) + protocol.encode(protocol.WHEEL_STATE, 1, *[0.0] * 8), pi.address)
        esp32.sendto(protocol.encode(protocol.BATTERY, 2, 12.0, -0.4)[:-1], pi.address)   # the 0x00 is optional at a datagram's end
        frames = read_until(pi, 3)
        assert [base.feed(f)[0][0] for f, _ in frames] == ["battery", "wheels", "battery"]
        assert pi.answer(frames[-1][1], 0.0) is True
        assert pi.answer(frames[-1][1], 0.1) is False
        assert pi.write(base.wheel_command(2.0, -2.0)) is True
        data, _ = esp32.recvfrom(64)
        assert protocol.decode(data[:-1]) == (protocol.WHEEL_CMD, 1, (2.0, -2.0))
    finally:
        esp32.close()
        pi.close()


def test_udp_keeps_its_esp32_until_it_goes_quiet():
    pi = link.UdpLink(port=0, host="127.0.0.1", hold_s=1.0)
    try:
        esp32, other = ("127.0.0.1", 5001), ("127.0.0.1", 5002)
        assert pi.accepts(esp32, 0.0)
        pi.answer(esp32, 0.0)
        assert pi.accepts(esp32, 0.5) and not pi.accepts(other, 0.5)
        pi.answer(esp32, 0.9)
        assert not pi.accepts(other, 1.9)   # 1.0 s after the last frame, not yet quiet
        assert pi.accepts(other, 1.91)
        assert pi.answer(other, 1.91) is True and pi.peer == other
    finally:
        pi.close()


def test_the_fake_esp32s_sticks_arrive_the_right_way_round():
    pi = link.UdpLink(port=0, host="127.0.0.1")
    fake = fake_esp32.FakeEsp32(port=pi.address[1], sticks=(0.5, -0.25))
    try:
        fake.step(0.05)
        base = link.Base()
        assert [base.feed(f)[0] for f, _ in read_until(pi, 7)][-1] == ("rc", True, 0.5, -0.25)
    finally:
        fake.close()
        pi.close()


def test_the_fake_esp32_sends_both_frames_and_reads_commands():
    pi = link.UdpLink(port=0, host="127.0.0.1")
    fake = fake_esp32.FakeEsp32(port=pi.address[1])
    try:
        fake.step(0.05)
        base = link.Base()
        frames = read_until(pi, 6)
        events = [base.feed(f)[0] for f, _ in frames]
        assert events[0] == ("firmware", "0.0.0 (fake) on fake_esp32")
        assert events[1] == ("wheels", [pytest.approx(0.05)] * 4, [1.0] * 4, 0)
        assert events[2] == ("battery", pytest.approx(11.4), pytest.approx(-0.8))
        assert events[3] == ("imu", (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0), pytest.approx((0.0, 0.0, 9.81)))
        assert events[4] == ("status", False, False)
        assert events[5] == ("health", protocol.STALLED, 1, 0, 0, 1, 0)
        fake.step(0.05)
        assert [base.feed(f)[0][0] for f, _ in read_until(pi, 5)] == ["wheels", "battery", "imu", "status", "health"]
        pi.answer(frames[0][1], 0.0)
        pi.write(base.wheel_command(3.0, -3.0))
        end = time.monotonic() + 2.0
        commands = []
        while not commands and time.monotonic() < end:
            commands = fake.commands()
            time.sleep(0.005)
        assert commands == [(0, 3.0, -3.0)]
    finally:
        fake.close()
        pi.close()


def test_open_link_refuses_an_unknown_transport():
    with pytest.raises(ValueError, match="transport must be one of"):
        link.open_link("can")


# --- wheel odometry ------------------------------------------------------------

def v1_odometry():
    return odometry.WheelOdometry(track=0.202, wheel_radius=0.05)


def test_the_first_frame_only_sets_the_baseline():
    odom = v1_odometry()
    assert odom.step([5.0] * 4, [0.0] * 4) is None
    assert odom.step([5.0] * 4, [0.0] * 4) == (0.0, 0.0, 0.0, 0.0, 0.0)


def test_driving_straight_moves_along_x():
    odom = v1_odometry()
    odom.step([0.0] * 4, [0.0] * 4)
    x, y, yaw, speed, yaw_rate = odom.step([2.0] * 4, [4.0] * 4)
    assert (x, y, yaw) == pytest.approx((0.1, 0.0, 0.0))
    assert (speed, yaw_rate) == pytest.approx((0.2, 0.0))


def test_turning_in_place_turns_by_the_track():
    odom = v1_odometry()
    odom.step([0.0] * 4, [0.0] * 4)
    # Left wheels back 0.5 rad, right wheels forward 0.5 rad: each side moves 0.025 m.
    x, y, yaw, speed, yaw_rate = odom.step([-0.5, 0.5, -0.5, 0.5], [-1.0, 1.0, -1.0, 1.0])
    assert (x, y) == pytest.approx((0.0, 0.0), abs=1e-12)
    assert yaw == pytest.approx(0.05 / 0.202)
    assert yaw_rate == pytest.approx(0.1 / 0.202) and speed == pytest.approx(0.0)


def test_an_arc_integrates_at_the_mid_heading():
    odom = v1_odometry()
    odom.step([0.0] * 4, [0.0] * 4)
    x, y, yaw, _, _ = odom.step([1.0, 2.0, 1.0, 2.0], [0.0] * 4)
    turn = (0.1 - 0.05) / 0.202
    assert yaw == pytest.approx(turn)
    assert (x, y) == pytest.approx((0.075 * math.cos(turn / 2), 0.075 * math.sin(turn / 2)))


def test_angles_that_wrap_count_the_short_way():
    odom = v1_odometry()
    odom.step([math.pi - 0.1] * 4, [0.0] * 4)
    x, _, _, _, _ = odom.step([-math.pi + 0.1] * 4, [0.0] * 4)
    assert x == pytest.approx(0.05 * 0.2)


def test_lost_frames_unwrap_around_the_measured_wheel_speed():
    # 0.30 s between frames at 13 rad/s (0.65 m/s) turns each wheel 3.9 rad, more than half a turn.
    turn = 3.9
    angles = [turn] * 4
    blind = v1_odometry()
    blind.step([0.0] * 4, [13.0] * 4)
    assert blind.step(angles, [13.0] * 4)[0] < 0   # nearest 0, the change aliases backward
    odom = v1_odometry()
    odom.step([0.0] * 4, [13.0] * 4, now_s=10.0)
    x, _, _, speed, _ = odom.step(angles, [13.0] * 4, now_s=10.30, lost=14)
    assert x == pytest.approx(0.05 * turn) and speed == pytest.approx(0.65)


def test_a_wheel_event_counts_the_frames_lost_since_the_last_one():
    base = link.Base()
    wheels = lambda seq: base.feed(protocol.encode(protocol.WHEEL_STATE, seq, *[0.0] * 8)[:-1])[0][3]
    assert wheels(0) == 0
    base.feed(protocol.encode(protocol.BATTERY, 1, 12.0, -1.0)[:-1])
    assert wheels(2) == 0   # other frame types in between aren't lost
    assert wheels(5) == 2
    assert wheels(6) == 0
    base.restart()
    assert wheels(0) == 0


def test_frames_delayed_by_a_stall_dont_jump_the_pose():
    # Frames every 0.02 s at 13 rad/s, then a 0.30 s stall, then 15 frames read at once.
    # Nothing was lost, so the first of them mustn't get the stall as its time step.
    odom = v1_odometry()
    angle, now = 0.0, 0.0
    for _ in range(10):
        odom.step([angle] * 4, [13.0] * 4, now_s=now)
        angle, now = angle + 13.0 * 0.02, now + 0.02
    now += 0.30 - 0.02
    for _ in range(15):
        x, _, _, _, _ = odom.step([angle] * 4, [13.0] * 4, now_s=now)
        angle += 13.0 * 0.02
    assert x == pytest.approx(0.05 * 13.0 * 0.02 * 24)


def test_a_skipped_frame_counts_as_a_lost_one():
    turn = 3.9
    odom = v1_odometry()
    odom.step([0.0] * 4, [13.0] * 4, now_s=10.0)
    assert odom.step([math.inf] * 4, [13.0] * 4, now_s=10.15) is None
    x, _, _, _, _ = odom.step([turn] * 4, [13.0] * 4, now_s=10.30)
    assert x == pytest.approx(0.05 * turn)


def test_the_predicted_change_only_picks_the_turn_count():
    # Speeds that predict 0.5 rad still give the measured 0.6 rad change.
    odom = v1_odometry()
    odom.step([0.0] * 4, [5.0] * 4, now_s=0.0)
    x, _, _, _, _ = odom.step([0.6] * 4, [5.0] * 4, now_s=0.1, lost=4)
    assert x == pytest.approx(0.03)


@pytest.mark.parametrize("new_peer, last, now, want", [
    (True, 1.0, 1.01, True), (False, None, 5.0, False), (False, 1.0, 1.5, False), (False, 1.0, 2.01, True),
])
def test_counts_start_over_for_a_new_peer_or_after_silence(new_peer, last, now, want):
    assert link.restarted(new_peer, last, now, timeout_s=1.0) is want


def test_a_frame_that_isnt_finite_is_skipped_and_reset_starts_over():
    odom = v1_odometry()
    odom.step([0.0] * 4, [0.0] * 4)
    assert odom.step([math.nan, 0, 0, 0], [0.0] * 4) is None
    odom.step([1.0] * 4, [0.0] * 4)
    odom.reset()
    assert odom.step([100.0] * 4, [0.0] * 4) is None   # a restarted ESP32's angles aren't a jump
    assert odom.x == pytest.approx(0.05)


def test_odometry_covariances_match_the_unity_twin():
    assert odometry.TWIST_COVARIANCE[0] == pytest.approx(0.03 ** 2)
    assert odometry.TWIST_COVARIANCE[7] == odometry.UNKNOWN   # vy: the wheels slip sideways
    assert odometry.TWIST_COVARIANCE[35] == pytest.approx(0.1 ** 2)
    assert odometry.POSE_COVARIANCE[35] == pytest.approx(0.2 ** 2)
    cs = (REPO / "unity/Packages/com.twinrover.sim/Runtime/Core/Drive/WheelOdometry.cs").read_text(encoding="utf-8")
    assert "SpeedStd = 0.03, YawRateStd = 0.1, PositionStd = 0.1, YawStd = 0.2" in cs
    assert "const double Unknown = 1e3;" in cs


def test_odometry_reads_the_profile():
    odom = odometry.WheelOdometry.from_profile(shipped_profile())
    assert (odom.track, odom.wheel_radius) == (0.202, 0.05)


# --- IMU ---------------------------------------------------------------------------

def test_the_imu_takes_its_frame_and_covariances_from_the_profile():
    spec = imu.ImuSpec.from_profile(shipped_profile())
    assert spec.frame_id == "imu_link"
    assert spec.orientation_covariance == pytest.approx([0.02 ** 2, 0, 0, 0, 0.02 ** 2, 0, 0, 0, 0.02 ** 2])
    assert spec.angular_velocity_covariance[4] == pytest.approx(0.005 ** 2)
    assert spec.linear_acceleration_covariance[8] == pytest.approx(0.05 ** 2)


def test_the_imu_defaults_match_the_unity_twin():
    profile = {"name": "p", "sensors": {"imu": {"type": "imu", "params": {}}}}
    spec = imu.ImuSpec.from_profile(profile)
    assert spec.orientation_covariance[0] == pytest.approx(0.02 ** 2)
    cs = (REPO / "unity/Packages/com.twinrover.sim/Runtime/Core/Sensors/ImuModel.cs").read_text(encoding="utf-8")
    assert "GyroNoiseStd = 0.005, AccelNoiseStd = 0.05, OrientationStd = 0.02" in cs


def test_a_profile_with_no_imu_is_refused():
    with pytest.raises(ValueError, match="no sensor of type imu"):
        imu.ImuSpec.from_profile({"name": "p", "sensors": {"bumper": {"type": "contact"}}})


@pytest.mark.parametrize("q, want", [
    ((0, 0, 0, 2), (0, 0, 0, 1)), ((0, 0, 0, 0), None), ((math.nan, 0, 0, 1), None), ((1, 1, 1, 1), (0.5, 0.5, 0.5, 0.5)),
])
def test_quaternions_are_normalized_or_refused(q, want):
    got = imu.normalized(q)
    assert got == (None if want is None else pytest.approx(want))


# --- config and launch -------------------------------------------------------------

def test_the_config_names_the_node_for_any_namespace_and_a_known_transport():
    config = yaml.safe_load((PACKAGE / "config" / "base.yaml").read_text(encoding="utf-8"))
    params = config["/**/base_bridge"]["ros__parameters"]
    assert params["transport"] in link.TRANSPORTS
    assert (params["device"], params["baud"], params["port"]) == ("", link.DEFAULT_BAUD, link.DEFAULT_PORT)
    assert params["cmd_max_age_s"] == drive.DEFAULT_MAX_AGE_S


def test_the_bridge_reads_every_parameter_in_the_config():
    config = yaml.safe_load((PACKAGE / "config" / "base.yaml").read_text(encoding="utf-8"))
    script = (PACKAGE / "scripts" / "base_bridge").read_text(encoding="utf-8")
    declared = set(re.findall(r'value\("(\w+)"', script))
    assert set(config["/**/base_bridge"]["ros__parameters"]) <= declared


def test_the_fixed_device_name_wins_when_its_there(tmp_path, monkeypatch):
    monkeypatch.setattr(link, "FIXED_DEVICE", str(tmp_path / "twinrover-esp32"))
    assert link.find_device() == link.DEFAULT_DEVICE
    (tmp_path / "twinrover-esp32").touch()
    assert link.find_device() == str(tmp_path / "twinrover-esp32")
    rules = (REPO / "deploy" / "pi" / "99-twinrover.rules").read_text(encoding="utf-8")
    assert 'SYMLINK+="twinrover-esp32"' in rules


# --- shutdown ---------------------------------------------------------------------

def shutdown_after(pack, volts, start=0, timer=None, until=2000):
    """The seconds until the timer asks for a shutdown, at 2 readings a second like the ESP32, or None."""
    timer = timer or shutdown.ShutdownTimer(critical_s=300, empty_s=30)
    for half in range(2 * start, 2 * until):
        now = half / 2
        pack.update(volts(now), -1.0, now)
        if pack.known and timer.update(now, pack.levels.level == battery.CRITICAL, pack.empty):
            return now
    return None


def test_a_critical_pack_shuts_down_after_5_minutes():
    assert shutdown_after(battery.Battery(model(), tau_s=0.0), lambda t: 9.6) == 300


def test_the_shutdown_starts_over_when_the_pack_recovers():
    assert shutdown_after(battery.Battery(model(), tau_s=0.0), lambda t: 10.8 if t == 200 else 9.6) == 500.5


def test_a_pack_too_empty_to_drive_shuts_down_sooner_also_with_the_e_stop_on():
    # No HEALTH here: while the e-stop is on it names that, not the low voltage (PR 176 review, F4).
    # The load comes off at 10 s and the pack recovers a little, as it does once the wheels stop.
    assert shutdown_after(battery.Battery(model(), tau_s=0.0), lambda t: 8.9 if t < 10 else 9.4) == 30


def test_a_pack_the_esp32_drives_on_again_gets_the_full_5_minutes():
    # 10.0 V is above the firmware's 9.9 V, but still critical by our hysteresis (PR 176 review, F10).
    assert shutdown_after(battery.Battery(model(), tau_s=0.0), lambda t: 8.9 if t < 10 else 10.0) == 300


def test_the_esp32s_low_voltage_stop_counts_too():
    pack = battery.Battery(model(), tau_s=0.0)
    pack.update(9.6, -1.0, 0.0)
    pack.wheels_stopped()
    assert shutdown_after(pack, lambda t: 9.6) == 30


@pytest.mark.parametrize("volts", [0.0, 0.8, 5.9, math.nan])
def test_a_pi_on_bench_power_with_the_pack_off_stays_on(volts):
    # The ESP32 and the INA219 run from USB then and read about 0 V (PR 176 review, F1).
    pack = battery.Battery(model())
    assert shutdown_after(pack, lambda t: volts) is None
    pack.update(11.1, 0.0, 9998.0)   # a charge from before the pack was switched off doesn't stay
    assert math.isnan(pack.update(volts, 0.0, 9998.5)[0]["percentage"])
    assert not pack.lock.on and not pack.update(volts, 0.0, 9999.0)[0]["present"]


def test_the_lowest_believable_voltage_matches_the_firmwares():
    header = (REPO / "firmware" / "boards" / "twinrover_v1_rA.h").read_text(encoding="utf-8")
    assert float(re.search(r"#define BOARD_PACK_MIN_V +([0-9.]+)f", header).group(1)) == battery.MIN_CELL_V * model().cells


def test_an_old_critical_reading_does_not_shut_down():
    # The readings stop for 10 min, for example because the cable is out, and then come back (F3).
    pack, timer = battery.Battery(model(), tau_s=0.0), shutdown.ShutdownTimer(critical_s=300, empty_s=30)
    assert shutdown_after(pack, lambda t: 9.6, timer=timer, until=100) is None
    assert shutdown_after(pack, lambda t: 9.6, timer=timer, start=700) == 1000


def test_a_shutdown_is_only_asked_for_on_a_machine_set_up_for_it(tmp_path):
    assert not shutdown.request(tmp_path / "missing" / "poweroff")
    assert shutdown.request(tmp_path / "poweroff")
    assert (tmp_path / "poweroff").exists()
    assert not shutdown.request(tmp_path / "poweroff" / "not-a-folder")
    path = yaml.safe_load((PACKAGE / "config" / "base.yaml").read_text())["/**/base_bridge"]["ros__parameters"]["shutdown_file"]
    assert f"PathExists={path}\n" in (REPO / "deploy" / "pi" / "twinrover-poweroff.path").read_text(encoding="utf-8")
