"""Every node our launch code starts must pass the TF remaps (ADR 0006).

Each rover's TF lives on /<namespace>/tf, so a Node or LifecycleNode without
remappings=launch_args.remaps(...) would publish or listen on the global /tf.
The smoke test catches that at run time. This catches it without ROS.
"""

import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "ros2_ws" / "src"
# Only our packages. The owner runbook clones ROS-TCP-Endpoint into src/,
# and its launch file isn't ours to remap.
FILES = sorted(SRC.glob("twinrover_*/**/*.py"))
NODE_TYPES = {"Node", "LifecycleNode", "ComposableNodeContainer"}


def node_calls(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [call for call in ast.walk(tree)
            if isinstance(call, ast.Call) and _name(call.func) in NODE_TYPES]


def _name(func):
    """`Node` for both `Node(...)` and `launch_ros.actions.Node(...)`."""
    return getattr(func, "id", None) or getattr(func, "attr", None)


def uses_tf_remaps(call):
    for keyword in call.keywords:
        if keyword.arg == "remappings":
            value = keyword.value
            return (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute)
                    and value.func.attr == "remaps" and getattr(value.func.value, "id", None) == "launch_args")
    return False


def test_there_are_nodes_to_check():
    # The node calls in our launch code today. Update this when you add or
    # remove one. A lower count means the file list stopped matching.
    assert sum(len(node_calls(path)) for path in FILES) == 12


@pytest.mark.parametrize("path", [p for p in FILES if node_calls(p)], ids=lambda p: str(p.relative_to(ROOT)))
def test_every_node_remaps_tf(path):
    missing = [call.lineno for call in node_calls(path) if not uses_tf_remaps(call)]
    assert not missing, f"pass remappings=launch_args.remaps(...) on the nodes at lines {missing}"
