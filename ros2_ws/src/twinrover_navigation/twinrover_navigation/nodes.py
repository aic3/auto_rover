"""launch_ros nodes that more than one launch file starts.

Kept apart from params.py so the parameter code and its tests don't need ROS.
"""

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
