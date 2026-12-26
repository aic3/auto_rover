"""Publish a TwinRover's URDF from its robot profile.

    ros2 launch twinrover_description description.launch.py
    ros2 launch twinrover_description description.launch.py profile:=variants/scout.yaml
    ros2 launch twinrover_description description.launch.py use_sim_time:=true
    ros2 launch twinrover_description description.launch.py rviz:=true
"""

import os
import tempfile

import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import OpaqueFunction
from launch_ros.actions import Node

from twinrover_description import launch_args
from twinrover_description.profile import write_resolved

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
    use_jsp = launch_args.flag(context, "joint_state_publisher")

    nodes = [*launch_args.clock(context),
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            namespace=namespace,
            parameters=[{"robot_description": urdf}],
            remappings=launch_args.remaps(),
            # Its TF is latched, and every node that uses the scan needs it.
            respawn=True,
            respawn_delay=2.0,
        )
    ]
    if use_jsp:
        # Sim-free viewing only; on the rover the firmware publishes joint_states.
        nodes.append(Node(package="joint_state_publisher", executable="joint_state_publisher", namespace=namespace,
                          remappings=launch_args.remaps()))
    if launch_args.flag(context, "rviz"):
        # In the rover's namespace with the TF remaps, so the config's relative
        # robot_description topic and TF are this rover's (ADR 0006).
        config = os.path.join(get_package_share_directory(PACKAGE), "rviz", "description.rviz")
        # RViz's Wayland backend crashes under WSL 2, so default to X11. A
        # QT_QPA_PLATFORM you set yourself still wins.
        env = {"QT_QPA_PLATFORM": os.environ.get("QT_QPA_PLATFORM", "xcb")}
        nodes.append(Node(package="rviz2", executable="rviz2", namespace=namespace, arguments=["-d", config],
                          additional_env=env, remappings=launch_args.remaps()))
    return nodes


def generate_launch_description():
    return LaunchDescription([
        *launch_args.declare(),
        launch_args.declare_flag("joint_state_publisher", "true", "Publish zero wheel joints for viewing"),
        launch_args.declare_flag("rviz", "false", "Open RViz showing the rover's model and TF"),
        OpaqueFunction(function=_launch),
    ])
