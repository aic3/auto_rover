"""launch_ros nodes that more than one launch file starts.

Kept apart from params.py so the parameter code and its tests don't need ROS.
"""

import os

from ament_index_python.packages import get_package_prefix
from launch.actions import ExecuteProcess, RegisterEventHandler
from launch.event_handlers import OnProcessStart
from launch_ros.actions import Node


def lifecycle_manager(name, namespace, node_names):
    """A Nav2 lifecycle manager that configures, then activates, `node_names` in order."""
    return Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name=name,
        namespace=namespace,
        parameters=[{"autostart": True, "node_names": list(node_names)}],
    )


def self_managed(node, fully_qualified_name):
    """Bring a lifecycle node to active each time its process starts, respawns included.

    For a node that can't be under a lifecycle manager. scripts/lifecycle_up.sh
    retries each transition with a timeout, which a one-shot launch event can't do.
    """
    script = os.path.join(get_package_prefix("twinrover_navigation"), "lib", "twinrover_navigation", "lifecycle_up.sh")
    # A new action per start: launch refuses to execute the same ExecuteProcess twice.
    return RegisterEventHandler(OnProcessStart(
        target_action=node,
        on_start=lambda event, context: [ExecuteProcess(cmd=[script, fully_qualified_name], output="screen")],
    ))
