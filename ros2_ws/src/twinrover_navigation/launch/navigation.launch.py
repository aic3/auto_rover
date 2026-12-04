"""Start slam_toolbox and Nav2 for one rover. Goals arrive on navigate_to_pose.

    ros2 launch twinrover_navigation navigation.launch.py
    ros2 launch twinrover_navigation navigation.launch.py profile:=variants/scout.yaml

Bringup includes this with navigation:=true. It needs the description, the EKF
and a scan, so run it alongside bringup, not on its own. Nav2 publishes to
cmd_vel/nav, which twist_mux and the collision monitor pass on to cmd_vel.
"""

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from twinrover_description.profile import config_layers, launch_profile
from twinrover_navigation import params

PACKAGE = "twinrover_navigation"

# slam_toolbox first, so map -> odom exists by the time the costmaps activate.
NODES = [
    ("slam_toolbox", "async_slam_toolbox_node", "slam_toolbox", []),
    ("nav2_controller", "controller_server", "controller_server", [("cmd_vel", "cmd_vel/nav")]),
    ("nav2_planner", "planner_server", "planner_server", []),
    ("nav2_behaviors", "behavior_server", "behavior_server", [("cmd_vel", "cmd_vel/nav")]),
    ("nav2_bt_navigator", "bt_navigator", "bt_navigator", []),
]


def _launch(context):
    _, profile, namespace = launch_profile(
        LaunchConfiguration("profile").perform(context), LaunchConfiguration("namespace").perform(context))
    share = get_package_share_directory(PACKAGE)
    files = [f for name in ("slam_toolbox.yaml", "nav2.yaml")
             for f in config_layers(share, name, profile["environment"])]
    # One generated file for every node, because the costmaps are nodes of
    # their own inside the controller and planner servers.
    param_file = params.write(params.merged(files, profile))
    nodes = [
        Node(package=package, executable=executable, name=name, namespace=namespace,
             parameters=[param_file], remappings=remappings, respawn=True, respawn_delay=2.0)
        for package, executable, name, remappings in NODES
    ]
    manager = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_navigation",
        namespace=namespace,
        parameters=[{"autostart": True, "node_names": [name for _, _, name, _ in NODES]}],
    )
    return nodes + [manager]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("profile", default_value="", description="Robot profile (default: twinrover_v1)"),
        DeclareLaunchArgument("namespace", default_value="", description="Override the profile's namespace"),
        OpaqueFunction(function=_launch),
    ])
