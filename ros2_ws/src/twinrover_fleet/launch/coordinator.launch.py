"""Start the fleet coordinator on the base station.

    ros2 launch twinrover_fleet coordinator.launch.py
    ros2 launch twinrover_fleet coordinator.launch.py use_sim_time:=true   # with the sim

It has no namespace, since it serves every rover. It reads /fleet/poses and
/fleet/events, and reports a rover that goes quiet (config/fleet.yaml).
"""

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import OpaqueFunction
from launch_ros.actions import Node

from twinrover_description import launch_args

PACKAGE = "twinrover_fleet"


def _launch(context):
    config = f"{get_package_share_directory(PACKAGE)}/config/fleet.yaml"
    # It reads no TF, but every node we start takes the remaps (ADR 0006).
    return [*launch_args.clock(context),
            Node(package=PACKAGE, executable="fleet_coordinator", name="fleet_coordinator",
                 parameters=[config], remappings=launch_args.remaps(), respawn=True, respawn_delay=2.0)]


def generate_launch_description():
    return LaunchDescription([
        launch_args.declare_flag("use_sim_time", "false", "true to run on the sim's /clock instead of the wall clock"),
        OpaqueFunction(function=_launch),
    ])
