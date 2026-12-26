"""Drive one course: send each goal to Nav2 in turn and log how the rover did.

    ros2 run twinrover_eval gate_runner --course courses/iteration0/clutter_s1.json \
        --gate gates/iteration0.yaml --out runs/clutter_s1.json

Start the sim on the same course first, with the rover at the course's start
pose, then bringup and Nav2. The runner talks only to contract topics under
the rover's namespace, which it reads from the gate's robot profile (or
--profile, or --namespace):

  navigate_to_pose   (action)  goals, sent in the `map` frame
  bumper             (in)      each press counts as one collision
  ground_truth/pose  (in)      where the rover really is, in the course frame
  cmd_vel/nav        (in)      Nav2's commands, for a failed goal's log line
  odometry/filtered  (in)      the measured speeds, for the same line

slam_toolbox puts the `map` origin at the start pose, so goals are converted
from the course frame first. Each goal's time and limit are on the ROS clock,
so with the sim, run it with use_sim_time and a slow sim isn't failed for
being slow:

    ros2 run twinrover_eval gate_runner ... --ros-args -p use_sim_time:=true

Before the first goal, the runner waits up to CLOCK_STALL_S of wall time for
the clock to start (the first /clock message). If the clock stops (the sim
paused or crashed) for CLOCK_STALL_S of wall time, the goal ends as
clock_stalled rather than waiting forever. If it goes backward (the sim was
reset), the goal and every goal after it end as clock_reset. If something else
cancels a goal, as goal_guard does after an e-stop, the rest end as canceled.
Score a set of runs with `python3 -m twinrover_eval.gate`.

A goal that doesn't succeed gets more on its log line (issue 129): Nav2's
error code and message, where Nav2 thought the rover was (its estimate, from
the action's feedback) against the goal and the ground truth, and the mean and
largest commanded and measured speeds over the last WINDOW_S. That's the
window the controller's progress checker judges, so a "Failed to make
progress" shows whether Nav2 asked for no motion or the rover didn't follow.

Everything that doesn't need ROS is a plain function here, so the tests cover
it without a ROS graph. run_course() is the thin ROS layer on top.
"""

import argparse
import collections
import json
import math
import sys
import time

from twinrover_eval import course as crs
from twinrover_eval import gate as gt

# After one of these, the rest of the course isn't driven. After a clock reset
# the course no longer matches the sim. We never cancel a goal that then ends
# as canceled here, so someone else did, such as goal_guard after an e-stop,
# and the next goal would drive the rover off with nobody asking.
ENDS_COURSE = ("clock_reset", "canceled")
STATUS_NAMES = {4: "succeeded", 5: "canceled", 6: "aborted"}   # action_msgs/GoalStatus
DEFAULT_PROFILE = "twinrover_v1.yaml"
SEND_TIMEOUT_S = 10.0       # for Nav2 to accept or reject a goal
CANCEL_TIMEOUT_S = 5.0
SETTLE_S = 1.0              # wait for a fresh ground-truth pose after each goal
CLOCK_STALL_S = 30.0        # wall seconds with no ROS clock progress before giving up
SPIN_S = 0.1                # longest wait between clock checks; any callback wakes the loop sooner
WINDOW_S = 10.0             # s of speeds a failed goal reports: the progress checker's movement_time_allowance


class GoalTimer:
    """Time one goal on the ROS clock, with a wall-clock guard for a stopped clock.

    Call update() with both clocks in seconds. It returns None while the goal
    may go on, "timeout" once `limit_s` of ROS time has passed,
    "clock_stalled" once the ROS clock hasn't moved for `stall_s` of wall time,
    and "clock_reset" if the ROS clock goes backward (the sim was reset).
    Start it only once the clock runs: under sim time, ROS time is 0 until the
    first /clock message (see wait_for_clock).
    """

    def __init__(self, limit_s, ros_now_s, wall_now_s, stall_s=CLOCK_STALL_S):
        if ros_now_s <= 0:
            raise ValueError("the ROS clock hasn't started; call wait_for_clock first")
        self.limit_s, self.stall_s = limit_s, stall_s
        self.began = self.last_ros = ros_now_s
        self.last_move = wall_now_s

    def elapsed(self, ros_now_s):
        # After a reset, count only the time before it.
        return max(ros_now_s, self.last_ros) - self.began

    def update(self, ros_now_s, wall_now_s):
        if ros_now_s < self.last_ros:
            return "clock_reset"
        if ros_now_s > self.last_ros:
            self.last_ros, self.last_move = ros_now_s, wall_now_s
        if self.elapsed(ros_now_s) >= self.limit_s:
            return "timeout"
        if wall_now_s - self.last_move >= self.stall_s:
            return "clock_stalled"
        return None


def wait_for_clock(spin, ros_now_s, wall_now_s, limit_s=CLOCK_STALL_S):
    """Spin until the ROS clock reads more than 0, for at most `limit_s` of wall time.

    Under sim time a fresh node reads 0 until its first /clock message, and
    each course runs in a new process. Returns True once the clock runs.
    The arguments are callables, so this runs without ROS in the tests.
    """
    give_up = wall_now_s() + limit_s
    while ros_now_s() <= 0:
        if wall_now_s() >= give_up:
            return False
        spin()
    return True


def _yaw_quaternion(yaw):
    return 0.0, 0.0, math.sin(yaw / 2), math.cos(yaw / 2)


def yaw_of(q):
    """The yaw of a quaternion (x, y, z, w), in radians."""
    x, y, z, w = q
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


class BumperCounter:
    """Count bumper presses. A press is a rising edge, so holding the bumper counts once."""

    def __init__(self):
        self.count = 0
        self.pressed = False

    def update(self, pressed):
        if pressed and not self.pressed:
            self.count += 1
        self.pressed = bool(pressed)


def stop_note(status, pose):
    """Where a goal that didn't succeed left the rover, for the log line.

    `pose` is (x, y, yaw) in the course frame, or None. A succeeded goal gets
    no note, so passing runs keep their short lines.
    """
    if status == "succeeded" or pose is None:
        return ""
    x, y, yaw = pose
    return f", stopped at ({x:.2f}, {y:.2f}) facing {math.degrees(yaw):.0f} deg"


class MotionWindow:
    """The commanded and measured speeds of the last `window_s` of ROS time.

    add() takes a sample's ROS time and its linear (m/s) and angular (rad/s)
    speeds, under "command" or "measured". note() sums them up for a failed
    goal's log line.
    """

    KINDS = ("command", "measured")

    def __init__(self, window_s=WINDOW_S):
        self.window_s = window_s
        self.samples = {kind: collections.deque() for kind in self.KINDS}

    def add(self, kind, t_s, linear, angular):
        samples = self.samples[kind]
        samples.append((t_s, abs(linear), abs(angular)))
        while samples and samples[0][0] < t_s - self.window_s:
            samples.popleft()

    def clear(self):
        for samples in self.samples.values():
            samples.clear()

    def note(self, now_s):
        parts = []
        for kind in self.KINDS:
            recent = [s for s in self.samples[kind] if s[0] >= now_s - self.window_s]
            if not recent:
                parts.append(f"no {kind} speeds")
                continue
            v = [s[1] for s in recent]
            w = [s[2] for s in recent]
            parts.append(f"{kind} |v| {sum(v) / len(v):.2f} m/s (max {max(v):.2f}),"
                         f" |w| {sum(w) / len(w):.2f} rad/s (max {max(w):.2f})")
        return f"; last {self.window_s:.0f} s: " + "; ".join(parts)


def estimate_note(estimate, goal_map, truth_map):
    """Where Nav2 thought a failed goal left the rover, for its log line.

    `estimate` is Nav2's (x, y, yaw) in `map` from the last feedback, or None.
    `goal_map` is the goal's (x, y, yaw) in `map`, and `truth_map` is the
    ground truth's (x, y, yaw) in `map`, or None.
    """
    if estimate is None:
        return "; no feedback from Nav2"
    x, y, yaw = estimate
    gx, gy, gyaw = goal_map
    turn = math.degrees(math.atan2(math.sin(gyaw - yaw), math.cos(gyaw - yaw)))
    note = f"; Nav2's estimate {math.hypot(gx - x, gy - y):.2f} m from the goal, {abs(turn):.0f} deg off its heading"
    if truth_map is not None:
        note += f", {math.hypot(truth_map[0] - x, truth_map[1] - y):.2f} m from the ground truth"
    return note


def error_note(code, message):
    """Nav2's error for a failed goal. Error 0 with no message is issue 131's empty abort."""
    if not code and not message.strip():
        return "; Nav2 gave no error code"
    return f"; Nav2 error {code}" + (f": {message.strip()}" if message.strip() else "")


def status_name(code):
    return STATUS_NAMES.get(code, f"status_{code}")


def goal_in_map(goal, start):
    """The goal as (x, y, quaternion) in the `map` frame, whose origin is the course start."""
    target = crs.to_start_frame(goal, start)
    return target["x"], target["y"], _yaw_quaternion(target["yaw"])


def goal_entry(index, status, elapsed_s=None, pose=None, goal=None):
    """One goal's line in the run log. The error is measured in the course frame."""
    error = None
    if pose is not None and goal is not None:
        error = round(math.hypot(pose[0] - goal["x"], pose[1] - goal["y"]), 3)
    return {"index": index, "status": status,
            "time_s": None if elapsed_s is None else round(elapsed_s, 2), "error_m": error}


def new_log(course):
    return {"format": gt.RUN_FORMAT, "course": course["name"], "goals": [], "collisions": 0}


def undriven(course, index, status):
    """The entries for the goals after `index`, when `status` ended the course there."""
    return [goal_entry(i, status) for i in range(index + 1, len(course["goals"]))]


def unreachable_log(course, status="no_server"):
    log = new_log(course)
    log["goals"] = [goal_entry(i, status) for i in range(len(course["goals"]))]
    return log


def resolve_settings(gate_path=None, profile=None, namespace=None):
    """Return (pass limits, namespace). --namespace wins, then --profile, then the gate's profile."""
    gate = gt.load_gate(gate_path) if gate_path else None
    if namespace is None:
        from twinrover_description.profile import find_profile, load_profile
        name = profile or (gate["profile"] if gate else DEFAULT_PROFILE)
        namespace = load_profile(find_profile(name))["namespace"]
    return gt.pass_limits(gate), namespace


def run_course(course, limits, namespace, server_timeout_s=60.0):
    """Run every goal of `course` and return the run log. Needs a running ROS graph."""
    import rclpy
    from geometry_msgs.msg import PoseStamped, TwistStamped
    from nav2_msgs.action import NavigateToPose
    from nav_msgs.msg import Odometry
    from rclpy.action import ActionClient
    from rclpy.qos import qos_profile_sensor_data
    from std_msgs.msg import Bool

    node = rclpy.create_node("gate_runner", namespace=namespace)
    bumper = BumperCounter()
    truth = {"pose": None, "frame": None}
    motion = MotionWindow()
    feedback = {"pose": None}

    def on_pose(msg):
        o = msg.pose.orientation
        truth["pose"] = (msg.pose.position.x, msg.pose.position.y, yaw_of((o.x, o.y, o.z, o.w)))
        if truth["frame"] is None:
            truth["frame"] = msg.header.frame_id
            node.get_logger().info(f"ground truth arrives in frame {msg.header.frame_id!r}")

    node.create_subscription(Bool, "bumper", lambda msg: bumper.update(msg.data), 10)
    # Best effort receives from both reliable and best-effort publishers.
    node.create_subscription(PoseStamped, "ground_truth/pose", on_pose, qos_profile_sensor_data)

    def ros_now():
        return node.get_clock().now().nanoseconds / 1e9

    def on_speeds(kind, twist):
        motion.add(kind, ros_now(), twist.linear.x, twist.angular.z)

    node.create_subscription(TwistStamped, "cmd_vel/nav", lambda msg: on_speeds("command", msg.twist), 10)
    node.create_subscription(Odometry, "odometry/filtered", lambda msg: on_speeds("measured", msg.twist.twist), 10)

    def on_feedback(msg):
        p = msg.feedback.current_pose.pose
        o = p.orientation
        feedback["pose"] = (p.position.x, p.position.y, yaw_of((o.x, o.y, o.z, o.w)))
    client = ActionClient(node, NavigateToPose, "navigate_to_pose")

    try:
        if not client.wait_for_server(timeout_sec=server_timeout_s):
            node.get_logger().error(f"no navigate_to_pose server under /{namespace} after {server_timeout_s:.0f} s")
            return unreachable_log(course)

        if not wait_for_clock(lambda: rclpy.spin_once(node, timeout_sec=SPIN_S), ros_now, time.monotonic):
            node.get_logger().error(f"the ROS clock didn't start in {CLOCK_STALL_S:.0f} s; is /clock published?")
            return unreachable_log(course, "clock_stalled")
        log = new_log(course)
        for index, goal in enumerate(course["goals"]):
            x, y, q = goal_in_map(goal, course["start"])
            request = NavigateToPose.Goal()
            request.pose.header.frame_id = "map"
            request.pose.header.stamp = node.get_clock().now().to_msg()
            request.pose.pose.position.x, request.pose.pose.position.y = x, y
            o = request.pose.pose.orientation
            o.x, o.y, o.z, o.w = q

            timer = GoalTimer(float(limits["goal_timeout_s"]), ros_now(), time.monotonic())
            feedback["pose"] = None
            motion.clear()
            sent = client.send_goal_async(request, feedback_callback=on_feedback)
            rclpy.spin_until_future_complete(node, sent, timeout_sec=SEND_TIMEOUT_S)
            handle = sent.result()
            if handle is None or not handle.accepted:
                log["goals"].append(goal_entry(index, "rejected"))
                continue
            done = handle.get_result_async()
            ended = None
            while not done.done() and ended is None:
                rclpy.spin_once(node, timeout_sec=SPIN_S)
                ended = timer.update(ros_now(), time.monotonic())
            error = ""
            if done.done():
                status = status_name(done.result().status)
                error = error_note(done.result().result.error_code, done.result().result.error_msg)
            else:
                status = ended
                rclpy.spin_until_future_complete(node, handle.cancel_goal_async(), timeout_sec=CANCEL_TIMEOUT_S)
            elapsed = timer.elapsed(ros_now())
            # Taken now, before the settle wait adds a second of standing still.
            motion_note = motion.note(ros_now())

            # Let a fresh ground-truth pose arrive before measuring the error.
            truth["pose"] = None
            settle = time.monotonic() + SETTLE_S
            while truth["pose"] is None and time.monotonic() < settle:
                rclpy.spin_once(node, timeout_sec=0.1)
            entry = goal_entry(index, status, elapsed, truth["pose"], goal)
            log["goals"].append(entry)
            line = (f"goal {index}: {status} in {elapsed:.1f} s"
                    + ("" if entry["error_m"] is None else f", {entry['error_m']:.2f} m from the goal")
                    + stop_note(status, truth["pose"]))
            if status != "succeeded":
                truth_map = None
                if truth["pose"] is not None:
                    t = crs.to_start_frame(dict(zip(("x", "y", "yaw"), truth["pose"])), course["start"])
                    truth_map = (t["x"], t["y"], t["yaw"])
                line += error + estimate_note(feedback["pose"], (x, y, yaw_of(q)), truth_map) + motion_note
            node.get_logger().info(line)
            if status in ENDS_COURSE:
                log["goals"] += undriven(course, index, status)
                break
        log["collisions"] = bumper.count
        log["ground_truth_frame"] = truth["frame"]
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
    parser.add_argument("--gate", help="gate file whose pass limits and robot profile apply")
    parser.add_argument("--out", required=True, help="where to write the run log")
    parser.add_argument("--profile", help=f"robot profile to take the namespace from "
                                          f"(default: the gate's, else {DEFAULT_PROFILE})")
    parser.add_argument("--namespace", help="rover namespace; overrides the profile")
    args = parser.parse_args(remove_ros_args(argv)[1:])

    course = crs.load(args.course)
    limits, namespace = resolve_settings(args.gate, args.profile, args.namespace)

    rclpy.init(args=argv)
    try:
        log = run_course(course, limits, namespace)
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
