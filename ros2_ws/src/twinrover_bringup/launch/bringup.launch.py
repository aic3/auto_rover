"""Bring up one TwinRover: description, local EKF, command arbitration and the collision monitor.

    ros2 launch twinrover_bringup bringup.launch.py
    ros2 launch twinrover_bringup bringup.launch.py profile:=variants/scout.yaml
    ros2 launch twinrover_bringup bringup.launch.py use_sim_time:=true   # with the Unity sim

Config layers: config/base/*.yaml, then config/env/<environment>/*.yaml if present.
navigation:=true adds slam_toolbox and Nav2. Drivers and voice are added per
iteration (see docs/iterations.md).
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import LifecycleNode, Node

from twinrover_description import launch_args
from twinrover_description.profile import config_layers

PACKAGE = "twinrover_bringup"


def layered(name, environment):
    """Return the config files for `name`, base first, then the environment overlay if it exists."""
    return config_layers(get_package_share_directory(PACKAGE), name, environment)


def _launch(context):
    profile_path, profile, namespace = launch_args.profile(context)
    environment = profile["environment"]
    forward = launch_args.forward(context, profile_path, namespace)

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
    # unconfigured, so launch steps it to active. It has no bond for a
    # lifecycle manager.
    ekf = LifecycleNode(
        package="robot_localization",
        executable="ekf_node",
        name="ekf_filter_node",
        namespace=namespace,
        parameters=layered("ekf.yaml", environment),
        remappings=launch_args.remaps(),
        autostart=True,
    )

    mux = Node(
        package="twist_mux",
        executable="twist_mux",
        namespace=namespace,
        parameters=layered("twist_mux.yaml", environment),
        remappings=launch_args.remaps(("cmd_vel_out", "cmd_vel_mux")),
    )

    # Turns cmd_vel_mux into cmd_vel, so it runs whatever is in control.
    safety = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory("twinrover_navigation"), "launch", "collision_monitor.launch.py")),
        launch_arguments=forward.items(),
    )

    # clock() comes first, so use_sim_time reaches every node here and in the included files.
    actions = [*launch_args.clock(context), description, ekf, mux, safety]
    if launch_args.flag(context, "navigation"):
        actions.append(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("twinrover_navigation"), "launch", "navigation.launch.py")),
            launch_arguments=forward.items(),
        ))
    return actions


def generate_launch_description():
    return LaunchDescription([
        *launch_args.declare(),
        launch_args.declare_flag("joint_state_publisher", "false",
                                 "true only when no firmware or sim publishes joint_states"),
        launch_args.declare_flag("navigation", "false", "true to start slam_toolbox and Nav2 (needs a lidar in the profile)"),
        launch_args.declare_flag("rviz", "false", "Open RViz showing the rover's model and TF"),
        OpaqueFunction(function=_launch),
    ])
