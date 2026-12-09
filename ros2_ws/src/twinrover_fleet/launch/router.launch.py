"""Start this host's Zenoh router, for running the fleet on rmw_zenoh_cpp (issue 36).

    ros2 launch twinrover_fleet router.launch.py                              # the base station
    ros2 launch twinrover_fleet router.launch.py connect:=tcp/base.local:7447   # a rover

Every host runs one router before its ROS nodes start, and sets
RMW_IMPLEMENTATION=rmw_zenoh_cpp and ZENOH_CONFIG_OVERRIDE to
twinrover_fleet.zenoh.NODE_OVERRIDE for every ROS process. An override
already in the environment is kept, and the router's listen and connect win. The nodes connect to
their own router on tcp/localhost:7447. A rover's router connects to the base
station's, so the rovers reach each other through it. `listen` and `connect`
take comma-separated endpoints. A bare host means tcp/HOST:7447.

The router isn't a ROS node, so it takes no TF remaps and no namespace.
"""

import os

from ament_index_python.packages import get_package_prefix
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction
from launch.substitutions import LaunchConfiguration

from twinrover_fleet import zenoh


def _launch(context):
    listen = zenoh.endpoints(LaunchConfiguration("listen").perform(context))
    connect = zenoh.endpoints(LaunchConfiguration("connect").perform(context))
    router = os.path.join(get_package_prefix("rmw_zenoh_cpp"), "lib", "rmw_zenoh_cpp", "rmw_zenohd")
    return [ExecuteProcess(cmd=[router], name="zenoh_router", output="screen",
                           additional_env={"ZENOH_CONFIG_OVERRIDE": zenoh.override(
                               listen, connect, os.environ.get("ZENOH_CONFIG_OVERRIDE", ""))},
                           respawn=True, respawn_delay=2.0)]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("listen", default_value=f"tcp/[::]:{zenoh.DEFAULT_PORT}",
                              description="endpoints this router listens on, comma-separated"),
        DeclareLaunchArgument("connect", default_value="",
                              description="other routers to connect to, such as tcp/base.local:7447. Empty on the base station"),
        OpaqueFunction(function=_launch),
    ])
