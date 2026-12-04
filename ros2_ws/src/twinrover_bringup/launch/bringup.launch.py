"""Bring up one TwinRover: description, local EKF, command arbitration and the collision monitor.

    ros2 launch twinrover_bringup bringup.launch.py
    ros2 launch twinrover_bringup bringup.launch.py profile:=variants/scout.yaml

Config layers: config/base/*.yaml, then config/env/<environment>/*.yaml if present.
navigation:=true adds slam_toolbox and Nav2. Drivers and voice are added per
iteration (see docs/iterations.md).
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from twinrover_description.profile import config_layers, launch_profile

PACKAGE = "twinrover_bringup"


def layered(name, environment):
    """Return the config files for `name`, base first, then the environment overlay if it exists."""
    return config_layers(get_package_share_directory(PACKAGE), name, environment)


def _launch(context):
    profile_path, profile, namespace = launch_profile(
        LaunchConfiguration("profile").perform(context), LaunchConfiguration("namespace").perform(context))
    environment = profile["environment"]

    description = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory("twinrover_description"), "launch", "description.launch.py")),
        launch_arguments={
            "profile": profile_path,
            "namespace": namespace,
            "joint_state_publisher": LaunchConfiguration("joint_state_publisher").perform(context),
        }.items(),
    )

    ekf = Node(
        package="robot_localization",
        executable="ekf_node",
        name="ekf_filter_node",
        namespace=namespace,
        parameters=layered("ekf.yaml", environment),
    )

    mux = Node(
        package="twist_mux",
        executable="twist_mux",
        namespace=namespace,
        parameters=layered("twist_mux.yaml", environment),
        remappings=[("cmd_vel_out", "cmd_vel_mux")],
    )

    # Turns cmd_vel_mux into cmd_vel, so it runs whatever is in control.
    safety = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory("twinrover_navigation"), "launch", "collision_monitor.launch.py")),
        launch_arguments={"profile": profile_path, "namespace": namespace}.items(),
    )

    actions = [description, ekf, mux, safety]
    if LaunchConfiguration("navigation").perform(context).lower() == "true":
        actions.append(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("twinrover_navigation"), "launch", "navigation.launch.py")),
            launch_arguments={"profile": profile_path, "namespace": namespace}.items(),
        ))
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("profile", default_value="", description="Robot profile YAML (default: twinrover_v1)"),
        DeclareLaunchArgument("namespace", default_value="", description="Override the profile's namespace"),
        DeclareLaunchArgument("joint_state_publisher", default_value="false",
                              description="true only when no firmware or sim publishes joint_states"),
        DeclareLaunchArgument("navigation", default_value="false",
                              description="true to start slam_toolbox and Nav2 (needs a lidar in the profile)"),
        OpaqueFunction(function=_launch),
    ])
