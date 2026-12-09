"""Start one rover's fleet_member, which publishes its pose on /fleet/poses and its peers for the costmaps.

    ros2 launch twinrover_fleet member.launch.py
    ros2 launch twinrover_fleet member.launch.py profile:=variants/scout.yaml use_sim_time:=true

Bringup includes this with navigation:=true, since the member needs the map
frame and Nav2's goal status. The rover's name is its profile's namespace,
and its radius is the profile's circumscribed footprint radius.
"""

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import OpaqueFunction
from launch_ros.actions import Node

from twinrover_description import launch_args
from twinrover_description.profile import footprint

PACKAGE = "twinrover_fleet"


def _launch(context):
    _, profile, namespace = launch_args.profile(context)
    config = f"{get_package_share_directory(PACKAGE)}/config/fleet.yaml"
    # clock() first, so use_sim_time reaches the node when this runs on its own too.
    return [*launch_args.clock(context), Node(package=PACKAGE, executable="fleet_member", name="fleet_member", namespace=namespace,
                 parameters=[config, {"rover": namespace, "radius": footprint(profile)[2]}],
                 remappings=launch_args.remaps(), respawn=True, respawn_delay=2.0)]


def generate_launch_description():
    return LaunchDescription([
        *launch_args.declare(),
        OpaqueFunction(function=_launch),
    ])
