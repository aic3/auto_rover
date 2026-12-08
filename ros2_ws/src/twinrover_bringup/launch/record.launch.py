"""Record one rover's run to MCAP, with the git commit and profile in its metadata.

    ros2 launch twinrover_bringup record.launch.py
    ros2 launch twinrover_bringup record.launch.py profile:=variants/scout.yaml record_dir:=/data/bags
    ros2 launch twinrover_bringup bringup.launch.py record:=true      # the usual way

Topics come from record/record.yaml (twinrover_description/recording.py).
Each run gets its own folder under record_dir, named after the profile and the
start time. Ctrl-C stops the recorder with the rest of the launch, and
rosbag2 closes the file cleanly on SIGINT.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction
from launch.substitutions import LaunchConfiguration

from twinrover_description import launch_args, recording

PACKAGE = "twinrover_bringup"
DEFAULT_DIR = os.path.join("~", "twinrover_bags")


def _launch(context):
    _, profile, namespace = launch_args.profile(context)
    share = get_package_share_directory(PACKAGE)
    files = [os.path.join(share, "record", "record.yaml")]
    config = recording.load_config(files)
    sim = launch_args.flag(context, "use_sim_time")

    # The checkout this runs from: through the config's symlink with
    # --symlink-install, otherwise the folder the launch started in.
    repo = recording.repo_root(os.path.realpath(files[0])) or recording.repo_root(os.getcwd()) or os.getcwd()
    custom = recording.metadata(profile, namespace, repo, sim)

    folder = LaunchConfiguration("record_name").perform(context) or recording.bag_name(profile["name"])
    out_dir = os.path.join(os.path.expanduser(LaunchConfiguration("record_dir").perform(context)), folder)
    os.makedirs(os.path.dirname(out_dir), exist_ok=True)
    cmd = recording.command(config, namespace, out_dir, custom, sim_time=sim)
    return [ExecuteProcess(cmd=cmd, name="recorder", output="screen", sigterm_timeout="10")]


def declare():
    """record_dir:= and record_name:=, shared with bringup."""
    return [
        DeclareLaunchArgument("record_dir", default_value=DEFAULT_DIR,
                              description="Folder that holds one subfolder per recording"),
        DeclareLaunchArgument("record_name", default_value="",
                              description="The recording's folder name (default: profile and start time)"),
    ]


def generate_launch_description():
    return LaunchDescription([*launch_args.declare(), *declare(), OpaqueFunction(function=_launch)])
