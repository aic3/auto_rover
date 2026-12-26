"""Start slam_toolbox and Nav2 for one rover. Goals arrive on navigate_to_pose.

    ros2 launch twinrover_navigation navigation.launch.py
    ros2 launch twinrover_navigation navigation.launch.py profile:=variants/scout.yaml
    ros2 launch twinrover_navigation navigation.launch.py use_sim_time:=true   # with the sim
    ros2 launch twinrover_navigation navigation.launch.py map:=~/maps/house map_pose:=1.5,-0.4,3.14

With no map:=, slam_toolbox builds a new map from where the rover starts.
With map:=, it localizes in a map that scripts/save_map.sh saved, starting
at map_pose:= (x,y,yaw in the map), so every rover that loads the same map
shares one map frame (ADR 0010).

Bringup includes this with navigation:=true. It needs the description, the EKF
and a scan, so run it alongside bringup, not on its own. Nav2 publishes to
cmd_vel/nav, which twist_mux and the collision monitor pass on to cmd_vel.
goal_guard cancels every goal when the e-stop trips.
"""

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from twinrover_description import launch_args
from twinrover_navigation import params
from twinrover_navigation.nodes import declare_map, self_managed

PACKAGE = "twinrover_navigation"

# Each is brought to active by lifecycle_up.sh, not by a Nav2 lifecycle
# manager. The manager sends each transition once and waits for the reply, and
# in CI run 47577188645 planner_server's configure reply was lost, so
# behavior_server and bt_navigator were never configured. lifecycle_up.sh
# retries, and brings a respawned server back too. With no manager, nothing
# holds a server back until the one before it is active, except bt_navigator,
# which waits for the other three (AFTER). It needs the planner to load its
# tree. A goal sent as soon as it's active needs the controller and behavior
# servers too: in CI run 48142905586 bt_navigator turned active first, and
# goals 0 and 1 of rooms_s2 were rejected within 0.5 s (issue 131).
AFTER = {"bt_navigator": ("planner_server", "controller_server", "behavior_server")}
NODES = [
    ("nav2_controller", "controller_server", "controller_server", [("cmd_vel", "cmd_vel/nav")]),
    ("nav2_planner", "planner_server", "planner_server", []),
    ("nav2_behaviors", "behavior_server", "behavior_server", [("cmd_vel", "cmd_vel/nav")]),
    ("nav2_bt_navigator", "bt_navigator", "bt_navigator", []),
]


def _launch(context):
    _, profile, namespace = launch_args.profile(context)
    # One generated file for every node, because the costmaps are nodes of
    # their own inside the controller and planner servers.
    param_file = params.write(params.for_launch(get_package_share_directory(PACKAGE), profile))
    nodes = []
    for package, executable, name, remappings in NODES:
        node = Node(package=package, executable=executable, name=name, namespace=namespace,
                    parameters=[param_file], remappings=launch_args.remaps(*remappings), respawn=True, respawn_delay=2.0)
        nodes += [node, self_managed(node, namespace, name, AFTER.get(name, ()))]
    # Cancels every goal while e_stop is true, so an old goal can't move the rover once the e-stop clears.
    nodes.append(Node(package=PACKAGE, executable="goal_guard", name="goal_guard", namespace=namespace,
                      remappings=launch_args.remaps(), respawn=True, respawn_delay=2.0))
    # Checked before anything starts, so a missing map stops the launch with its name.
    saved = params.localization(LaunchConfiguration("map").perform(context),
                                LaunchConfiguration("map_pose").perform(context))
    return launch_args.clock(context) + _slam_toolbox(namespace, param_file, saved) + nodes


def _slam_toolbox(namespace, param_file, saved):
    """slam_toolbox, brought to active by lifecycle_up.sh each time its process starts.

    With a saved map, it's the localization node, which loads the map when
    it's configured and then only tracks the rover in it. That one doesn't
    respawn: a new process would load the map again at the launch's
    map_pose, wherever the rover is by then, lock onto the wrong spot, and
    send a wrong pose to the fleet. With no slam_toolbox, map -> odom stops,
    so Nav2 stops and the fleet coordinator reports the rover lost
    (PR 142 review, F3).

    The Lyrical release throws bad_weak_ptr when it creates its bond to a
    lifecycle manager (fixed upstream in slam_toolbox#921), so it runs with
    use_lifecycle_manager: false. The costmaps wait for map -> odom.
    """
    executable = "localization_slam_toolbox_node" if saved else "async_slam_toolbox_node"
    slam = Node(package="slam_toolbox", executable=executable, name="slam_toolbox",
                namespace=namespace, parameters=[param_file, saved] if saved else [param_file],
                remappings=launch_args.remaps(),
                respawn=not saved, respawn_delay=2.0)
    return [slam, self_managed(slam, namespace, "slam_toolbox")]


def generate_launch_description():
    return LaunchDescription([
        *launch_args.declare(),
        *declare_map(),
        OpaqueFunction(function=_launch),
    ])
