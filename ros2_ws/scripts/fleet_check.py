#!/usr/bin/env python3
"""Where the rovers of CI's fleet drive are, in the shared map and in truth.

    fleet_check.py starts COURSE_FILE NAMESPACE...
    fleet_check.py agree COURSE_FILE NAMESPACE... [--seconds 5] [--tolerance 0.2]

CI's fleet drive (scripts/fleet_drive.sh) first maps a course with one rover,
starting on the course start, and saves that map (ADR 0010). So the map's
origin is the course start, facing the start's yaw. Then Unity plays the
course with a second rover beside the first, and both localize in the saved
map.

`starts` reads each rover's ground_truth/pose once and prints its pose in the
map, as "NAMESPACE x,y,yaw", for bringup's map_pose:=. `agree` reads
/fleet/poses and every rover's ground_truth/pose for --seconds, then compares
each rover's last pose on /fleet/poses with its last true pose, moved into
the map. It prints one line per rover and exits 1 when a rover is missing or
more than --tolerance meters off. Run it while the rovers stand still, since
it doesn't match the two poses' stamps.

Ground truth is in frame `world`, the course frame (contract 2.1), and comes
with sensor-data QoS.
"""

import argparse
import json
import math
import sys
import time


def yaw_of(q):
    """The yaw of a quaternion given as (x, y, z, w), in radians."""
    x, y, z, w = q
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def in_start_frame(start, x, y, yaw):
    """A course-frame pose moved into the frame of `start`, (x, y, yaw), which is the saved map's frame."""
    sx, sy, syaw = start
    dx, dy = x - sx, y - sy
    c, s = math.cos(syaw), math.sin(syaw)
    return (c * dx + s * dy, -s * dx + c * dy, math.remainder(yaw - syaw, 2 * math.pi))


def course_start(path):
    """The course file's start pose, (x, y, yaw)."""
    with open(path, encoding="utf-8") as f:
        start = json.load(f)["start"]
    return (float(start["x"]), float(start["y"]), float(start["yaw"]))


def compare(start, fleet, truth, namespaces, tolerance):
    """(lines, ok) for each rover: its pose on /fleet/poses against its true pose in the map.

    `fleet` maps a rover's name to (x, y) in the map, and `truth` maps it to
    (x, y, yaw) in the course frame.
    """
    lines, ok = [], True
    for ns in namespaces:
        if ns not in truth:
            lines.append(f"FAIL  {ns}: no ground_truth/pose")
            ok = False
            continue
        tx, ty, _ = in_start_frame(start, *truth[ns])
        if ns not in fleet:
            lines.append(f"FAIL  {ns}: nothing on /fleet/poses, truly at ({tx:.2f}, {ty:.2f}) in the map")
            ok = False
            continue
        fx, fy = fleet[ns]
        error = math.hypot(fx - tx, fy - ty)
        good = error <= tolerance
        ok &= good
        lines.append(f"{'ok  ' if good else 'FAIL'}  {ns}: /fleet/poses has ({fx:.2f}, {fy:.2f}), "
                     f"truly at ({tx:.2f}, {ty:.2f}), {error:.3f} m off (limit {tolerance} m)")
    return lines, ok


def _listen(namespaces, seconds, want_fleet):
    """The last true pose of each rover, and with want_fleet the last /fleet/poses position, over `seconds`.

    With want_fleet false it returns as soon as every rover's truth is in.
    """
    import rclpy
    from geometry_msgs.msg import PoseStamped
    from rclpy.qos import qos_profile_sensor_data
    from twinrover_interfaces.msg import RoverPose

    rclpy.init()
    node = rclpy.create_node("fleet_check")
    truth, fleet = {}, {}

    def on_truth(ns):
        def handle(msg):
            p, q = msg.pose.position, msg.pose.orientation
            truth[ns] = (p.x, p.y, yaw_of((q.x, q.y, q.z, q.w)))
        return handle

    def on_fleet(msg):
        fleet[msg.rover] = (msg.pose.position.x, msg.pose.position.y)

    for ns in namespaces:
        node.create_subscription(PoseStamped, f"/{ns}/ground_truth/pose", on_truth(ns), qos_profile_sensor_data)
    if want_fleet:
        node.create_subscription(RoverPose, "/fleet/poses", on_fleet, 10)
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.1)
        if not want_fleet and all(ns in truth for ns in namespaces):
            break
    node.destroy_node()
    rclpy.shutdown()
    return truth, fleet


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=["starts", "agree"])
    parser.add_argument("course")
    parser.add_argument("namespaces", nargs="+")
    parser.add_argument("--seconds", type=float, default=None,
                        help="how long to listen: 30 s at most for starts, 5 s for agree")
    parser.add_argument("--tolerance", type=float, default=0.2, help="meters, for agree")
    args = parser.parse_args(argv)
    start = course_start(args.course)
    if args.mode == "starts":
        truth, _ = _listen(args.namespaces, args.seconds or 30.0, want_fleet=False)
        missing = [ns for ns in args.namespaces if ns not in truth]
        if missing:
            print(f"FAIL  no ground_truth/pose from {', '.join(missing)}", file=sys.stderr)
            return 1
        for ns in args.namespaces:
            x, y, yaw = in_start_frame(start, *truth[ns])
            print(f"{ns} {x:.3f},{y:.3f},{yaw:.3f}")
        return 0
    truth, fleet = _listen(args.namespaces, args.seconds or 5.0, want_fleet=True)
    lines, ok = compare(start, fleet, truth, args.namespaces, args.tolerance)
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
