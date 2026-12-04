"""Publish a TwinRover's URDF from its robot profile.

    ros2 launch twinrover_description description.launch.py
    ros2 launch twinrover_description description.launch.py profile:=variants/scout.yaml
    ros2 launch twinrover_description description.launch.py use_sim_time:=true
"""

import os
import tempfile

import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from twinrover_description import launch_args
from twinrover_description.profile import launch_flag, write_resolved

PACKAGE = "twinrover_description"


def render_urdf(profile_path):
    """Resolve the profile and return (profile dict, URDF XML string)."""
    resolved_path = os.path.join(tempfile.gettempdir(), "twinrover_" + os.path.basename(profile_path))
    profile = write_resolved(profile_path, resolved_path)
    xacro_file = os.path.join(get_package_share_directory(PACKAGE), "urdf", "twinrover.urdf.xacro")
    urdf = xacro.process_file(xacro_file, mappings={"profile": resolved_path}).toxml()
    return profile, urdf


def _launch(context):
    profile_path, _, namespace = launch_args.profile(context)
    _, urdf = render_urdf(profile_path)
    use_jsp = launch_flag(LaunchConfiguration("joint_state_publisher").perform(context), "joint_state_publisher")

    nodes = [*launch_args.clock(context),
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            namespace=namespace,
            parameters=[{"robot_description": urdf}],
        )
    ]
    if use_jsp:
        # Sim-free viewing only; on the rover the firmware publishes joint_states.
        nodes.append(Node(package="joint_state_publisher", executable="joint_state_publisher", namespace=namespace))
    return nodes


def generate_launch_description():
    return LaunchDescription([
        *launch_args.declare(),
        DeclareLaunchArgument("joint_state_publisher", default_value="true", description="Publish zero wheel joints for viewing"),
        OpaqueFunction(function=_launch),
    ])
