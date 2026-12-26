"""Bring up one TwinRover: description, local EKF, command arbitration and the collision monitor.

    ros2 launch twinrover_bringup bringup.launch.py
    ros2 launch twinrover_bringup bringup.launch.py profile:=variants/scout.yaml
    ros2 launch twinrover_bringup bringup.launch.py use_sim_time:=true   # with the Unity sim

Config layers: config/base/*.yaml, then config/env/<environment>/*.yaml if present.
navigation:=true adds slam_toolbox, Nav2 and the rover's fleet_member. Add
map:= and map_pose:= to localize in a saved map instead of building one
(navigation.launch.py, ADR 0010).
record:=true records the run to MCAP (record.launch.py), and foxglove:=true
starts foxglove_bridge on port 8765 for Foxglove's live view
(foxglove/README.md). base:=udp or base:=serial starts base_bridge, the
link to the ESP32 (twinrover_base, ADR 0011). Drivers and voice are added
per iteration (see docs/iterations.md).
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from twinrover_description import launch_args
from twinrover_description.profile import config_layers
from twinrover_navigation.nodes import declare_map, map_args, self_managed

PACKAGE = "twinrover_bringup"


def layered(name, environment):
    """Return the config files for `name`, base first, then the environment overlay if it exists."""
    return config_layers(get_package_share_directory(PACKAGE), name, environment)


def _launch(context):
    profile_path, profile, namespace = launch_args.profile(context)
    environment = profile["environment"]
    forward = launch_args.forward(context, profile_path, namespace)
    base = LaunchConfiguration("base").perform(context)
    if base != "none" and launch_args.flag(context, "joint_state_publisher"):
        # Both would publish joint_states, and robot_state_publisher would jump between them.
        raise ValueError(f"base:={base} publishes joint_states from the ESP32, so leave joint_state_publisher:=false")

    description = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory("twinrover_description"), "launch", "description.launch.py")),
        launch_arguments={
            **forward,
            "joint_state_publisher": LaunchConfiguration("joint_state_publisher").perform(context),
            "rviz": LaunchConfiguration("rviz").perform(context),
        }.items(),
    )

    # From robot_localization 3.11 the EKF is a lifecycle node that starts
    # unconfigured, and it has no bond for a lifecycle manager. lifecycle_up.sh
    # steps it to active each time its process starts, as it does for the
    # collision monitor. ekf_node segfaulted in CI runs 47558729672 and
    # 47597077250, so it respawns, and odometry/filtered comes back on its own.
    # CI sets TWINROVER_EKF_PREFIX to run it under gdb, which prints a
    # backtrace when it crashes. gdb writes to stdout, which launch's default
    # output="log" keeps off the screen, so the smoke test couldn't read it.
    # Unset, the EKF runs and logs as it always has.
    prefix = os.environ.get("TWINROVER_EKF_PREFIX") or None
    ekf = Node(
        package="robot_localization",
        executable="ekf_node",
        name="ekf_filter_node",
        namespace=namespace,
        parameters=layered("ekf.yaml", environment),
        remappings=launch_args.remaps(),
        respawn=True,
        respawn_delay=2.0,
        prefix=prefix,
        output="both" if prefix else "log",
    )

    mux = Node(
        package="twist_mux",
        executable="twist_mux",
        namespace=namespace,
        parameters=layered("twist_mux.yaml", environment),
        remappings=launch_args.remaps(("cmd_vel_out", "cmd_vel_mux")),
        # Every command goes through it, so without it the rover can't be driven at all.
        respawn=True,
        respawn_delay=2.0,
    )

    # Turns cmd_vel_mux into cmd_vel, so it runs whatever is in control.
    safety = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory("twinrover_navigation"), "launch", "collision_monitor.launch.py")),
        launch_arguments=forward.items(),
    )

    # clock() comes first, so use_sim_time reaches every node here and in the included files.
    actions = [*launch_args.clock(context), description, ekf,
               self_managed(ekf, namespace, "ekf_filter_node"), mux, safety]
    navigation = launch_args.flag(context, "navigation")
    given = [f"{name}:=" for name, value in map_args(context).items() if value]
    if given and not navigation:
        # Only slam_toolbox reads them (PR 142 review, F5).
        raise ValueError(f"{' and '.join(given)} need navigation:=true, which starts slam_toolbox")
    if navigation:
        actions.append(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("twinrover_navigation"), "launch", "navigation.launch.py")),
            launch_arguments={**forward, **map_args(context)}.items(),
        ))
        # The rover's pose on /fleet/poses and the other rovers for its costmaps
        # (issue 37). It needs the map frame and Nav2's goal status, so it comes
        # with navigation. Alone, it publishes an empty fleet/peers.
        actions.append(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("twinrover_fleet"), "launch", "member.launch.py")),
            launch_arguments=forward.items(),
        ))
    if base != "none":
        actions.append(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(get_package_share_directory("twinrover_base"), "launch", "base.launch.py")),
            launch_arguments={**forward, "transport": base}.items(),
        ))
    if launch_args.flag(context, "record"):
        actions.append(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(get_package_share_directory(PACKAGE), "launch", "record.launch.py")),
            launch_arguments={**forward,
                              "record_dir": LaunchConfiguration("record_dir").perform(context),
                              "record_name": LaunchConfiguration("record_name").perform(context)}.items(),
        ))
    if launch_args.flag(context, "foxglove"):
        # One bridge per machine serves every rover. It offers each rover's
        # topics under its namespace, and the layout in foxglove/ reads rover_1.
        # It runs outside any namespace, so the TF remaps change nothing for
        # it. They're here so every node we start passes them (ADR 0006).
        actions.append(Node(package="foxglove_bridge", executable="foxglove_bridge", name="foxglove_bridge",
                            parameters=[{"port": 8765}], remappings=launch_args.remaps()))
    return actions


def generate_launch_description():
    return LaunchDescription([
        *launch_args.declare(),
        launch_args.declare_flag("joint_state_publisher", "false",
                                 "true only when no firmware or sim publishes joint_states"),
        DeclareLaunchArgument("base", default_value="none", choices=["none", "udp", "serial"],
                              description="udp or serial to start the ESP32 link (twinrover_base), none in the sim"),
        launch_args.declare_flag("navigation", "false", "true to start slam_toolbox and Nav2 (needs a lidar in the profile)"),
        *declare_map(),
        launch_args.declare_flag("rviz", "false", "Open RViz showing the rover's model and TF"),
        launch_args.declare_flag("record", "false", "true to record the run to MCAP (record.launch.py)"),
        *launch_args.declare_record(),
        launch_args.declare_flag("foxglove", "false", "true to start foxglove_bridge on port 8765"),
        OpaqueFunction(function=_launch),
    ])
