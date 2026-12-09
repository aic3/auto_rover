"""Start the collision monitor for one rover (cmd_vel_mux in, cmd_vel out), and the tilt guard.

    ros2 launch twinrover_navigation collision_monitor.launch.py
    ros2 launch twinrover_navigation collision_monitor.launch.py profile:=variants/scout.yaml
    ros2 launch twinrover_navigation collision_monitor.launch.py use_sim_time:=true   # with the sim

Bringup includes this, so you only run it by hand to test it alone. The tilt
guard publishes tilt_lock for twist_mux from imu/data (config/base/tilt_guard.yaml).
A profile with no enabled IMU gets no tilt guard, so tilt_lock stays unset and
twist_mux doesn't lock.
"""

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import LogInfo, OpaqueFunction
from launch_ros.actions import Node

from twinrover_description import launch_args
from twinrover_description.profile import config_layers
from twinrover_navigation import params
from twinrover_navigation.nodes import self_managed

PACKAGE = "twinrover_navigation"


def _launch(context):
    _, profile, namespace = launch_args.profile(context)
    files = config_layers(get_package_share_directory(PACKAGE), "collision_monitor.yaml", profile["environment"])
    warnings = launch_args.clock(context)
    if params.lidar_topic(profile) is None:
        warnings.append(LogInfo(msg=f"WARNING: {profile['name']} has no enabled lidar_2d, so the collision "
                                    "monitor passes commands through (ADR 0005)"))
    monitor = Node(
        package="nav2_collision_monitor",
        executable="collision_monitor",
        name="collision_monitor",
        namespace=namespace,
        # Later entries win, so the profile's values go last.
        parameters=[*files, params.collision_monitor(profile)],
        remappings=launch_args.remaps(),
        respawn=True,
        respawn_delay=2.0,
    )
    # lifecycle_up.sh, not a Nav2 lifecycle manager, steps it to active each
    # time its process starts, respawns included. The manager sends each
    # transition once and waits for the reply, and a reply lost while DDS
    # discovery catches up left the monitor inactive with every command
    # dropped. lifecycle_up.sh retries with a 5 s timeout until it's active.
    actions = warnings + [monitor, self_managed(monitor, namespace, "collision_monitor")]
    if "imu" in profile["enabled_sensors"]:
        tilt_files = config_layers(get_package_share_directory(PACKAGE), "tilt_guard.yaml", profile["environment"])
        actions.append(Node(package=PACKAGE, executable="tilt_guard", name="tilt_guard", namespace=namespace,
                            parameters=tilt_files, remappings=launch_args.remaps(), respawn=True, respawn_delay=2.0))
    return actions


def generate_launch_description():
    return LaunchDescription([
        *launch_args.declare(),
        OpaqueFunction(function=_launch),
    ])
