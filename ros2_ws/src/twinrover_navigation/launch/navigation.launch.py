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

from twinrover_description.profile import launch_profile
from twinrover_navigation import params
from twinrover_navigation.nodes import lifecycle_manager, self_managed

PACKAGE = "twinrover_navigation"

# Managed by lifecycle_manager_navigation, in this order.
NODES = [
    ("nav2_controller", "controller_server", "controller_server", [("cmd_vel", "cmd_vel/nav")]),
    ("nav2_planner", "planner_server", "planner_server", []),
    ("nav2_behaviors", "behavior_server", "behavior_server", [("cmd_vel", "cmd_vel/nav")]),
    ("nav2_bt_navigator", "bt_navigator", "bt_navigator", []),
]


def _launch(context):
    _, profile, namespace = launch_profile(
        LaunchConfiguration("profile").perform(context), LaunchConfiguration("namespace").perform(context))
    files = params.nav_files(get_package_share_directory(PACKAGE), profile["environment"])
    # One generated file for every node, because the costmaps are nodes of
    # their own inside the controller and planner servers.
    param_file = params.write(params.merged(files, profile))
    nodes = [
        Node(package=package, executable=executable, name=name, namespace=namespace,
             parameters=[param_file], remappings=remappings, respawn=True, respawn_delay=2.0)
        for package, executable, name, remappings in NODES
    ]
    return _slam_toolbox(namespace, param_file) + nodes + [
        lifecycle_manager("lifecycle_manager_navigation", namespace, [n for _, _, n, _ in NODES])]


def _slam_toolbox(namespace, param_file):
    """slam_toolbox, brought to active by lifecycle_up.sh each time its process starts.

    The Lyrical release throws bad_weak_ptr when it creates its bond to a
    lifecycle manager (fixed upstream in slam_toolbox#921). Until a release
    has that fix, it runs with use_lifecycle_manager: false, outside
    lifecycle_manager_navigation. The costmaps wait for map -> odom.
    """
    slam = Node(package="slam_toolbox", executable="async_slam_toolbox_node", name="slam_toolbox",
                namespace=namespace, parameters=[param_file], respawn=True, respawn_delay=2.0)
    return [slam, self_managed(slam, "/" + "/".join(filter(None, [namespace.strip("/"), "slam_toolbox"])))]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("profile", default_value="", description="Robot profile (default: twinrover_v1)"),
        DeclareLaunchArgument("namespace", default_value="", description="Override the profile's namespace"),
        OpaqueFunction(function=_launch),
    ])
