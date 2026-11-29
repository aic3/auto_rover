"""Publish a TwinRover's URDF from its robot profile.

    ros2 launch twinrover_description description.launch.py
    ros2 launch twinrover_description description.launch.py profile:=/path/to/variant.yaml
"""

import os
import tempfile

import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from twinrover_description.profile import write_resolved

PACKAGE = "twinrover_description"


def default_profile():
    return os.path.join(get_package_share_directory(PACKAGE), "profiles", "twinrover_v1.yaml")


def render_urdf(profile_path):
    """Resolve the profile and return (profile dict, URDF XML string)."""
    resolved_path = os.path.join(tempfile.gettempdir(), "twinrover_" + os.path.basename(profile_path))
    profile = write_resolved(profile_path, resolved_path)
    xacro_file = os.path.join(get_package_share_directory(PACKAGE), "urdf", "twinrover.urdf.xacro")
    urdf = xacro.process_file(xacro_file, mappings={"profile": resolved_path}).toxml()
    return profile, urdf


def _launch(context):
    profile_path = LaunchConfiguration("profile").perform(context) or default_profile()
    profile, urdf = render_urdf(profile_path)
    namespace = LaunchConfiguration("namespace").perform(context) or profile["namespace"]
    use_jsp = LaunchConfiguration("joint_state_publisher").perform(context).lower() == "true"

    nodes = [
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
        DeclareLaunchArgument("profile", default_value="", description="Robot profile YAML (default: twinrover_v1)"),
        DeclareLaunchArgument("namespace", default_value="", description="Override the profile's namespace"),
        DeclareLaunchArgument("joint_state_publisher", default_value="true", description="Publish zero wheel joints for viewing"),
        OpaqueFunction(function=_launch),
    ])
