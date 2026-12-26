"""The firmware's control tick, driven by twinrover_base's own code.

rover_sim runs rover.c at 100 Hz against the simulated drivetrain in
plant.h. Here the Pi's link.Base writes the wheel commands, and reads the
frames the sim sends back with link.Base and WheelOdometry, as base_bridge
does. So this checks the two ends together, with no hardware and no ROS.
"""

import math
import subprocess

import pytest

from twinrover_base import link, odometry, protocol

TRACK, RADIUS = 0.202, 0.05   # twinrover_v1's, from docs/design.md


def run(host_build, seconds, inputs):
    """[(time, event)] for every frame rover_sim sends back, decoded by link.Base."""
    text = "".join(f"{t:.4f} {what}\n" for t, what in sorted(inputs, key=lambda item: item[0]))
    out = subprocess.run([str(host_build / "rover_sim"), str(seconds)], input=text, check=True,
                         capture_output=True, text=True).stdout
    base, events = link.Base(), []
    for line in out.splitlines():
        t, hex_frame = line.split()
        event, good = base.feed(bytes.fromhex(hex_frame)[:-1])
        assert good, base.last_error
        events.append((float(t), event))
    assert base.counter.lost == 0
    return events


def commands(left, right, start, stop, rate_hz=20.0):
    """WHEEL_CMD frames from the Pi's own encoder, rate_hz from start to before stop."""
    base, out, t = link.Base(), [], start
    while t < stop - 1e-9:
        out.append((t, base.wheel_command(left, right)[:-1].hex()))
        t += 1.0 / rate_hz
    return out


def wheels(events, after=0.0, before=math.inf):
    return [(t, e) for t, e in events if e[0] == "wheels" and after <= t < before]


def test_the_wheels_follow_the_pis_commands_and_stop_when_they_stop(host_build):
    events = run(host_build, 3.0, commands(8.0, 4.0, 0.0, 2.0))
    # Settled: each side's wheels near the command.
    for t, (_, angles, speeds, _) in wheels(events, 1.0, 1.95):
        assert speeds == pytest.approx([8.0, 4.0, 8.0, 4.0], abs=0.5)
        assert all(-math.pi <= a < math.pi + 1e-6 for a in angles)
    # The last command was at 1.95 s, so the watchdog stops the wheels by 2.45 s plus the brake.
    for t, (_, _, speeds, _) in wheels(events, 2.6):
        assert speeds == pytest.approx([0.0] * 4, abs=0.05)
    # The Pi's odometry from these frames: a forward arc to the right, about
    # 2 s at 0.3 m/s and -1 rad/s. The ramps at each end make it a little
    # straighter than a circle, so the position gets a loose check.
    odom = odometry.WheelOdometry(TRACK, RADIUS)
    pose = None
    for t, (_, angles, speeds, lost) in wheels(events):
        pose = odom.step(angles, speeds, t, lost) or pose
    x, y, yaw, _, _ = pose
    radius = (8.0 + 4.0) / 2 * RADIUS / ((8.0 - 4.0) * RADIUS / TRACK)
    assert yaw == pytest.approx(-2.0, abs=0.3)
    assert (x, y) == pytest.approx((radius * math.sin(-yaw), -radius * (1 - math.cos(yaw))), abs=0.06)


def test_the_frame_rates_match_the_protocol_doc(host_build):
    events = run(host_build, 10.0, [])
    count = lambda kind: sum(1 for _, e in events if e[0] == kind)  # noqa: E731
    assert count("wheels") == pytest.approx(500, abs=1)     # 50 Hz
    assert count("status") == pytest.approx(200, abs=1)     # 20 Hz with no flag changes
    assert count("firmware") == 3                           # at 0, 5 and 10 s, the last tick
    assert events[0][1] == ("firmware", "0.1.0 (sim) on twinrover_v1_rA")


def test_the_wheels_stay_stopped_after_an_e_stop_until_the_commands_have_paused(host_build):
    # Something keeps asking for 8 rad/s right through the stop, until 4 s, and asks again from 5.5 s.
    inputs = commands(8.0, 8.0, 0.0, 4.0) + commands(8.0, 8.0, 5.5, 7.0) + [(1.0, "e_stop 1"), (1.5, "e_stop 0")]
    events = run(host_build, 7.0, inputs)
    status = [(t, e) for t, e in events if e[0] == "status"]
    # STATUS reports it in the tick it's pressed, and the wheels brake to a stop.
    assert [e for t, e in status if 1.0 <= t < 1.01] == [("status", False, True)]
    # The button reads released from 1.55 s, but the wheels don't move while the old commands go on,
    # nor in the 1 s without commands after them.
    assert all(not e[2] for t, e in status if t >= 1.56)
    for t, (_, _, speeds, _) in wheels(events, 1.2, 5.5):
        assert speeds == pytest.approx([0.0] * 4, abs=0.05)
    for t, (_, _, speeds, _) in wheels(events, 6.3, 7.0):
        assert speeds == pytest.approx([8.0] * 4, abs=0.5)


def test_stops_from_the_collision_monitor_dont_count_as_letting_go(host_build):
    # Someone releases the button and stands in front of the rover until 6 s. A stick is still held
    # forward, so the collision monitor sends 0, then passes the 8 rad/s on once they step away.
    inputs = (commands(8.0, 8.0, 0.0, 1.0) + commands(0.0, 0.0, 1.5, 6.0) + commands(8.0, 8.0, 6.0, 8.0)
              + [(1.0, "e_stop 1"), (1.5, "e_stop 0")])
    for t, (_, _, speeds, _) in wheels(run(host_build, 8.0, inputs), 1.2):
        assert speeds == pytest.approx([0.0] * 4, abs=0.05)


def test_a_lost_rc_link_stops_the_wheels_and_shows_in_status(host_build):
    events = run(host_build, 2.0, commands(6.0, 6.0, 0.0, 2.0) + [(1.0, "rc_stop 1")])
    assert ("status", False, True) in [e for t, e in events if t >= 1.0]
    for t, (_, _, speeds, _) in wheels(events, 1.3):
        assert speeds == pytest.approx([0.0] * 4, abs=0.05)


def test_a_bumper_shows_in_status_but_doesnt_stop_the_wheels(host_build):
    # The Pi's twist_mux locks on the bumper, so the firmware only reports it.
    events = run(host_build, 2.0, commands(6.0, 6.0, 0.0, 2.0) + [(1.0, "bumper_left 1")])
    assert [e for t, e in events if e[0] == "status" and 1.0 <= t < 1.05][-1] == ("status", True, False)
    for t, (_, _, speeds, _) in wheels(events, 1.2, 1.9):
        assert speeds == pytest.approx([6.0] * 4, abs=0.5)
