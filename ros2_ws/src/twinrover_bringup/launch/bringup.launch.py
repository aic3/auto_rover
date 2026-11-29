"""Bring up one TwinRover: description, local EKF and command arbitration.

    ros2 launch twinrover_bringup bringup.launch.py
    ros2 launch twinrover_bringup bringup.launch.py profile:=/path/to/scout.yaml

Config layers: config/base/*.yaml, then config/env/<environment>/*.yaml if present.
Drivers, SLAM, Nav2 and voice are added per iteration (see docs/iterations.md).
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from twinrover_description.profile import load_profile

PACKAGE = "twinrover_bringup"


def layered(name, environment):
    """Return the config files for `name`, base first, then the environment overlay if it exists."""
    share = get_package_share_directory(PACKAGE)
    files = [os.path.join(share, "config", "base", name)]
    overlay = os.path.join(share, "config", "env", environment, name)
    if os.path.exists(overlay):
        files.append(overlay)
    return files


def _launch(context):
    profile_path = LaunchConfiguration("profile").perform(context) or os.path.join(
        get_package_share_directory("twinrover_description"), "profiles", "twinrover_v1.yaml")
    profile = load_profile(profile_path)
    namespace = LaunchConfiguration("namespace").perform(context) or profile["namespace"]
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

    return [description, ekf, mux]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("profile", default_value="", description="Robot profile YAML (default: twinrover_v1)"),
        DeclareLaunchArgument("namespace", default_value="", description="Override the profile's namespace"),
        DeclareLaunchArgument("joint_state_publisher", default_value="false",
                              description="true only when no firmware or sim publishes joint_states"),
        OpaqueFunction(function=_launch),
    ])
