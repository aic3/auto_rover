"""Start base_bridge, the Pi's end of the ESP32 link (ADR 0011).

    ros2 launch twinrover_base base.launch.py                    # serial
    ros2 launch twinrover_base base.launch.py transport:=udp

Bringup includes this with base:=udp or base:=serial. The bridge reads the
profile for the wheel geometry, the speed limits and the battery.
"""

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from twinrover_base.link import TRANSPORTS
from twinrover_description import launch_args

PACKAGE = "twinrover_base"


def _launch(context):
    path, _, namespace = launch_args.profile(context)
    config = f"{get_package_share_directory(PACKAGE)}/config/base.yaml"
    overrides = {"profile": path, "transport": LaunchConfiguration("transport").perform(context)}
    for name in ("device", "port"):
        text = LaunchConfiguration(name).perform(context)
        if text:
            overrides[name] = int(text) if name == "port" else text
    # clock() first, so use_sim_time reaches the node when this runs on its own too.
    return [*launch_args.clock(context), Node(package=PACKAGE, executable="base_bridge", name="base_bridge", namespace=namespace,
                 parameters=[config, overrides], remappings=launch_args.remaps(), respawn=True, respawn_delay=2.0)]


def generate_launch_description():
    return LaunchDescription([
        *launch_args.declare(),
        DeclareLaunchArgument("transport", default_value="serial", choices=list(TRANSPORTS),
                              description="serial (USB, for a rover that drives) or udp (Wi-Fi)"),
        DeclareLaunchArgument("device", default_value="", description="Serial device (default in config/base.yaml)"),
        DeclareLaunchArgument("port", default_value="", description="UDP port to listen on (default in config/base.yaml)"),
        OpaqueFunction(function=_launch),
    ])
