"""Runs scripts/lifecycle_up against real lifecycle nodes.

It needs ROS, so it runs in colcon test and skips in the python-tests CI job.
"""

import os
import pathlib
import signal
import subprocess
import sys
import threading
import time

import pytest

rclpy = pytest.importorskip("rclpy")

from rclpy.executors import MultiThreadedExecutor  # noqa: E402
from rclpy.lifecycle import LifecycleNode, TransitionCallbackReturn  # noqa: E402

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "lifecycle_up"
NAMESPACE = "/lifecycle_up_test"


class Server(LifecycleNode):
    """A lifecycle node that refuses its first `refuse` configures."""

    def __init__(self, name, refuse=0):
        super().__init__(name, namespace=NAMESPACE)
        self.refuse = refuse
        self.activated = None

    def on_configure(self, state):
        if self.refuse:
            self.refuse -= 1
            return TransitionCallbackReturn.FAILURE
        return TransitionCallbackReturn.SUCCESS

    def on_activate(self, state):
        self.activated = time.monotonic()
        return super().on_activate(state)


@pytest.fixture
def executor():
    rclpy.init()
    executor = MultiThreadedExecutor(num_threads=4)
    thread = threading.Thread(target=executor.spin, daemon=True)
    thread.start()
    yield executor
    executor.shutdown()
    thread.join(timeout=5)
    rclpy.try_shutdown()


def start(*args, **env):
    return subprocess.Popen([sys.executable, str(SCRIPT), *args], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env={**os.environ, "LIFECYCLE_UP_POLL_S": "0.2", **env})


def test_brings_a_node_up_that_starts_late_and_refuses_once(executor):
    process = start(f"{NAMESPACE}/late", str(os.getpid()))
    time.sleep(2)
    executor.add_node(Server("late", refuse=1))
    out, _ = process.communicate(timeout=60)
    assert process.returncode == 0, out
    assert "configure failed: the node refused it" in out
    assert f"{NAMESPACE}/late is active" in out


def test_still_works_after_it_starts_over_with_a_new_node(executor):
    # Three calls without an answer take about 18 s. Then it connects again and says so.
    process = start(f"{NAMESPACE}/later", str(os.getpid()))
    assert any("connects again" in line for line in process.stdout)
    executor.add_node(Server("later"))
    out, _ = process.communicate(timeout=60)
    assert process.returncode == 0 and f"{NAMESPACE}/later is active" in out, out


def test_activates_after_the_nodes_that_come_first(executor):
    first, second = Server("first"), Server("second")
    executor.add_node(second)
    waiting = start(f"{NAMESPACE}/second", str(os.getpid()), f"{NAMESPACE}/first")
    time.sleep(3)
    assert second.activated is None
    executor.add_node(first)
    up = start(f"{NAMESPACE}/first")
    for process in (up, waiting):
        out, _ = process.communicate(timeout=60)
        assert process.returncode == 0, out
    assert first.activated < second.activated


def test_stops_quietly_when_the_launch_does(executor):
    process = start(f"{NAMESPACE}/nobody")
    # Its first line comes once it's connected. Ctrl-C while Python still loads rclpy prints a traceback.
    assert "get_state of" in process.stdout.readline()
    process.send_signal(signal.SIGINT)
    out, _ = process.communicate(timeout=20)
    assert process.returncode == 0 and "Traceback" not in out, out
