"""Runs scripts/goal_guard against a stand-in navigate_to_pose server.

It needs ROS, so it runs in colcon test and skips in the python-tests CI job.
"""

import pathlib
import subprocess
import sys
import threading
import time

import pytest

rclpy = pytest.importorskip("rclpy")

from action_msgs.msg import GoalStatus  # noqa: E402
from nav2_msgs.action import NavigateToPose  # noqa: E402
from rclpy.action import ActionClient, ActionServer, CancelResponse  # noqa: E402
from rclpy.callback_groups import ReentrantCallbackGroup  # noqa: E402
from rclpy.executors import MultiThreadedExecutor  # noqa: E402
from std_msgs.msg import Bool  # noqa: E402

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "goal_guard"
NAMESPACE = "/goal_guard_test"


class Nav:
    """A navigate_to_pose server whose goals run until they're canceled, a client for it, and e_stop."""

    def __init__(self):
        self.node = rclpy.create_node("stand_in", namespace=NAMESPACE)
        group = ReentrantCallbackGroup()
        self.done = threading.Event()
        self.server = ActionServer(self.node, NavigateToPose, "navigate_to_pose", self.execute, callback_group=group,
                                   cancel_callback=lambda goal: CancelResponse.ACCEPT)
        self.client = ActionClient(self.node, NavigateToPose, "navigate_to_pose", callback_group=group)
        self.e_stop = self.node.create_publisher(Bool, "e_stop", 10)
        self.executor = MultiThreadedExecutor(num_threads=6)
        self.executor.add_node(self.node)
        self.thread = threading.Thread(target=self.executor.spin, daemon=True)
        self.thread.start()

    def execute(self, goal):
        while not self.done.is_set():
            if goal.is_cancel_requested:
                goal.canceled()
                return NavigateToPose.Result()
            time.sleep(0.02)
        goal.abort()
        return NavigateToPose.Result()

    def send(self):
        """Send a goal and return its handle once it's accepted."""
        assert self.client.wait_for_server(timeout_sec=10)
        handle = wait_for(self.client.send_goal_async(NavigateToPose.Goal()).result, "the goal's reply")
        assert handle.accepted
        return handle

    def close(self):
        self.done.set()
        self.executor.shutdown()
        self.thread.join(timeout=5)
        self.node.destroy_node()


def wait_for(value, what, timeout_s=15.0):
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        result = value()
        if result:
            return result
        time.sleep(0.02)
    raise AssertionError(f"no {what} in {timeout_s} s")


@pytest.fixture
def nav():
    rclpy.init()
    guard = subprocess.Popen([sys.executable, str(SCRIPT), "--ros-args", "-r", f"__ns:={NAMESPACE}"])
    nav = Nav()
    try:
        wait_for(lambda: nav.e_stop.get_subscription_count() == 1, "goal_guard on e_stop")
        # The guard also has to find the action server before it can cancel anything.
        wait_for(lambda: any(name == "goal_guard" for name in nav.node.get_node_names()), "goal_guard")
        yield nav
    finally:
        guard.terminate()
        guard.wait(timeout=10)
        nav.close()
        rclpy.try_shutdown()


def canceled(handle):
    result = handle.get_result_async()
    wait_for(result.done, "end of the goal")
    return result.result().status == GoalStatus.STATUS_CANCELED


def test_an_e_stop_cancels_the_goal_and_any_goal_sent_during_it(nav):
    running = nav.send()
    nav.e_stop.publish(Bool(data=False))
    time.sleep(1.5)
    assert running.status == GoalStatus.STATUS_EXECUTING   # no e-stop, so it's left alone
    nav.e_stop.publish(Bool(data=True))
    assert canceled(running)
    assert canceled(nav.send())
    # One sent right after the release would keep the ESP32's wheels locked, so it's canceled as well.
    nav.e_stop.publish(Bool(data=False))
    assert canceled(nav.send())
    time.sleep(3.5)   # hold_s from the last goal it canceled, plus a pass of its timer
    after = nav.send()
    time.sleep(1.5)
    assert after.status == GoalStatus.STATUS_EXECUTING
