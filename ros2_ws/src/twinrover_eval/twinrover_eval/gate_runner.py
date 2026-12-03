"""Drive one course: send each goal to Nav2 in turn and log how the rover did.

    ros2 run twinrover_eval gate_runner --course courses/iteration0/clutter_s1.json \
        --gate gates/iteration0.yaml --out runs/clutter_s1.json

Start the sim on the same course first, with the rover at the course's start
pose, then bringup and Nav2. The runner talks only to contract topics under
the rover's namespace:

  navigate_to_pose   (action)  goals, sent in the `map` frame
  bumper             (in)      each press counts as one collision
  ground_truth/pose  (in)      where the rover really is, in the course frame

slam_toolbox puts the `map` origin at the start pose, so goals are converted
from the course frame first. The time limit per goal is wall-clock seconds.
Score a set of runs with `python3 -m twinrover_eval.gate`.
"""

import argparse
import json
import math
import sys
import time

import yaml

from twinrover_eval import course as crs
from twinrover_eval import gate as gt

STATUS_NAMES = {4: "succeeded", 5: "canceled", 6: "aborted"}   # action_msgs/GoalStatus


def _yaw_quaternion(yaw):
    return 0.0, 0.0, math.sin(yaw / 2), math.cos(yaw / 2)


def run_course(course, limits, namespace, server_timeout_s=60.0):
    """Run every goal of `course` and return the run log. Needs a running ROS graph."""
    import rclpy
    from geometry_msgs.msg import PoseStamped
    from nav2_msgs.action import NavigateToPose
    from rclpy.action import ActionClient
    from std_msgs.msg import Bool

    node = rclpy.create_node("gate_runner", namespace=namespace)
    state = {"collisions": 0, "pressed": False, "pose": None}

    def on_bumper(msg):
        if msg.data and not state["pressed"]:
            state["collisions"] += 1
        state["pressed"] = msg.data

    def on_pose(msg):
        state["pose"] = (msg.pose.position.x, msg.pose.position.y)

    node.create_subscription(Bool, "bumper", on_bumper, 10)
    node.create_subscription(PoseStamped, "ground_truth/pose", on_pose, 10)
    client = ActionClient(node, NavigateToPose, "navigate_to_pose")
    log = {"format": gt.RUN_FORMAT, "course": course["name"], "goals": [], "collisions": 0}

    try:
        if not client.wait_for_server(timeout_sec=server_timeout_s):
            log["goals"] = [{"index": i, "status": "no_server", "time_s": None, "error_m": None}
                            for i in range(len(course["goals"]))]
            return log
        for index, goal in enumerate(course["goals"]):
            target = crs.to_start_frame(goal, course["start"])
            request = NavigateToPose.Goal()
            request.pose.header.frame_id = "map"
            request.pose.header.stamp = node.get_clock().now().to_msg()
            request.pose.pose.position.x, request.pose.pose.position.y = target["x"], target["y"]
            q = _yaw_quaternion(target["yaw"])
            (request.pose.pose.orientation.x, request.pose.pose.orientation.y,
             request.pose.pose.orientation.z, request.pose.pose.orientation.w) = q

            began = time.monotonic()
            sent = client.send_goal_async(request)
            rclpy.spin_until_future_complete(node, sent, timeout_sec=10.0)
            handle = sent.result()
            if handle is None or not handle.accepted:
                log["goals"].append({"index": index, "status": "rejected", "time_s": None, "error_m": None})
                continue
            done = handle.get_result_async()
            rclpy.spin_until_future_complete(node, done, timeout_sec=float(limits["goal_timeout_s"]))
            if done.done():
                status = STATUS_NAMES.get(done.result().status, f"status_{done.result().status}")
            else:
                status = "timeout"
                rclpy.spin_until_future_complete(node, handle.cancel_goal_async(), timeout_sec=5.0)
            elapsed = time.monotonic() - began

            # Let a fresh ground-truth pose arrive before measuring the error.
            state["pose"] = None
            settle = time.monotonic() + 1.0
            while state["pose"] is None and time.monotonic() < settle:
                rclpy.spin_once(node, timeout_sec=0.1)
            error = None if state["pose"] is None else math.hypot(state["pose"][0] - goal["x"],
                                                                  state["pose"][1] - goal["y"])
            log["goals"].append({"index": index, "status": status, "time_s": round(elapsed, 2),
                                 "error_m": None if error is None else round(error, 3)})
            node.get_logger().info(f"goal {index}: {status} in {elapsed:.1f} s"
                                   + ("" if error is None else f", {error:.2f} m from the goal"))
        log["collisions"] = state["collisions"]
        return log
    finally:
        client.destroy()
        node.destroy_node()


def main(argv=None):
    import rclpy
    from rclpy.utilities import remove_ros_args

    argv = sys.argv if argv is None else argv
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--course", required=True, help="course JSON file")
    parser.add_argument("--gate", help="gate file whose pass limits apply (default: built-in limits)")
    parser.add_argument("--out", required=True, help="where to write the run log")
    parser.add_argument("--namespace", default="rover_1", help="rover namespace (default: rover_1)")
    args = parser.parse_args(remove_ros_args(argv)[1:])

    course = crs.load(args.course)
    limits = dict(gt.DEFAULT_PASS)
    if args.gate:
        with open(args.gate, encoding="utf-8") as handle:
            limits.update(yaml.safe_load(handle).get("pass", {}))

    rclpy.init(args=argv)
    try:
        log = run_course(course, limits, args.namespace)
    finally:
        rclpy.try_shutdown()
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(log, handle, indent=2)
    result = gt.score_run(log, limits, expected_goals=len(course["goals"]))
    print(f"{course['name']}: {'PASS' if result['passed'] else 'FAIL'}")
    for reason in result["reasons"]:
        print(f"  - {reason}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
