"""The diagnostics topic from the ESP32's HEALTH frames (docs/base-protocol.md), with no ROS.

Each status is (level, name, message, values). The levels are
diagnostic_msgs/DiagnosticStatus's.
"""

from twinrover_base import protocol

OK, WARN, ERROR, STALE = 0, 1, 2, 3

WHEELS = ("front left", "front right", "rear left", "rear right")
SENSORS = {protocol.NO_IMU: "IMU", protocol.NO_BATTERY: "battery monitor"}
# A rover that stands still because nobody is driving it is fine. Anything
# else that holds the wheels is something to look at.
LEVELS = {protocol.DRIVING: OK, protocol.NO_COMMAND: OK, protocol.STALE_COMMAND: OK, protocol.LOW_BATTERY: ERROR}


def reason_text(reason):
    return protocol.REASONS[reason] if reason < len(protocol.REASONS) else f"unknown reason {reason}"


def names(bits, table):
    """The names whose bit is set, joined. table is a sequence or a {bit: name} dict."""
    items = table.items() if isinstance(table, dict) else ((1 << i, name) for i, name in enumerate(table))
    return ", ".join(name for bit, name in items if bits & bit)


def statuses(reason, stalled, gave_up, missing, stalls, sensor_restarts):
    """The drive's and the sensors' status from one HEALTH frame."""
    message, level = reason_text(reason), LEVELS.get(reason, WARN)
    if gave_up:
        level = ERROR
        message = f"{names(gave_up, WHEELS)} stalled too often and gave up. Free it, then let go of the controls to try again"
    elif stalled:
        message = f"{names(stalled, WHEELS)} stalled"
    drive = (level, "drive", message, {"stalls": stalls, "stalled": names(stalled, WHEELS), "gave up": names(gave_up, WHEELS)})
    sensors = (ERROR if missing else OK, "sensors", f"no readings from the {names(missing, SENSORS)}" if missing else "all reading",
               {"missing": names(missing, SENSORS), "restarts": sensor_restarts})
    return [drive, sensors]


def silent(timeout_s):
    """The same two while no frames come."""
    message = f"no frame from the ESP32 for {timeout_s:g} s"
    return [(STALE, "drive", message, {}), (STALE, "sensors", message, {})]
