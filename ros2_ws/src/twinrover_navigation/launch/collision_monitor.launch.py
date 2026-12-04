"""Start the collision monitor for one rover: cmd_vel_mux in, cmd_vel out.

    ros2 launch twinrover_navigation collision_monitor.launch.py
    ros2 launch twinrover_navigation collision_monitor.launch.py profile:=variants/scout.yaml

Bringup includes this, so you only run it by hand to test it alone.
"""

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from twinrover_description.profile import config_layers, launch_profile
from twinrover_navigation import params

PACKAGE = "twinrover_navigation"


def _launch(context):
    _, profile, namespace = launch_profile(
        LaunchConfiguration("profile").perform(context), LaunchConfiguration("namespace").perform(context))
    files = config_layers(get_package_share_directory(PACKAGE), "collision_monitor.yaml", profile["environment"])
    warnings = []
    if params.lidar_topic(profile) is None:
        warnings.append(LogInfo(msg=f"WARNING: {profile['name']} has no enabled lidar_2d, so the collision "
                                    "monitor passes commands through (ADR 0005)"))
    return warnings + [
        Node(
            package="nav2_collision_monitor",
            executable="collision_monitor",
            name="collision_monitor",
            namespace=namespace,
            # Later entries win, so the profile's values go last.
            parameters=[*files, params.collision_monitor(profile)],
            # After a crash the lifecycle manager waits up to 10 s for the
            # node to come back, then configures and activates it again.
            respawn=True,
            respawn_delay=2.0,
        ),
        Node(
            package="nav2_lifecycle_manager",
            executable="lifecycle_manager",
            name="lifecycle_manager_safety",
            namespace=namespace,
            parameters=[{"autostart": True, "node_names": ["collision_monitor"]}],
        ),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("profile", default_value="", description="Robot profile (default: twinrover_v1)"),
        DeclareLaunchArgument("namespace", default_value="", description="Override the profile's namespace"),
        OpaqueFunction(function=_launch),
    ])
