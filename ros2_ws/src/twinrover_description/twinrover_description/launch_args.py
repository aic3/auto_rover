"""Launch arguments every TwinRover launch file shares: profile, namespace and use_sim_time.

    def generate_launch_description():
        return LaunchDescription([*launch_args.declare(), OpaqueFunction(function=_launch)])

    def _launch(context):
        path, profile, namespace = launch_args.profile(context)
        return [*launch_args.clock(context), ...nodes...]

Kept apart from profile.py so the profile code and its tests don't need ROS.
"""

from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import SetParameter

from twinrover_description.profile import launch_profile


def declare_flag(name, default, description):
    """A true/false launch argument. launch rejects any other value before anything starts."""
    return DeclareLaunchArgument(name, default_value=default, choices=["true", "false"], description=description)


def declare():
    """Declare profile:=, namespace:= and use_sim_time:=."""
    return [
        DeclareLaunchArgument("profile", default_value="", description="Robot profile (default: twinrover_v1)"),
        DeclareLaunchArgument("namespace", default_value="", description="Override the profile's namespace"),
        declare_flag("use_sim_time", "false", "true to run on the sim's /clock instead of the wall clock"),
    ]


# Where bringup's record:=true puts its recordings, one subfolder each.
DEFAULT_RECORD_DIR = "~/twinrover_bags"


def declare_record():
    """record_dir:= and record_name:=, for bringup and record.launch.py."""
    return [
        DeclareLaunchArgument("record_dir", default_value=DEFAULT_RECORD_DIR,
                              description="Folder that holds one subfolder per recording"),
        DeclareLaunchArgument("record_name", default_value="",
                              description="The recording's folder name (default: profile and start time)"),
    ]


def flag(context, name):
    """The value of a flag declared with declare_flag(), as a bool."""
    return LaunchConfiguration(name).perform(context) == "true"


def profile(context):
    """(path, profile, namespace) from profile:= and namespace:=."""
    return launch_profile(LaunchConfiguration("profile").perform(context),
                          LaunchConfiguration("namespace").perform(context))


def clock(context):
    """Set use_sim_time on every node started after this, in this file and the files it includes.

    Nav2's planner and controller pass their own use_sim_time on to the
    costmap nodes they create, so those follow too.
    """
    return [SetParameter(name="use_sim_time", value=flag(context, "use_sim_time"))]


# Each rover's TF lives on /<namespace>/tf and /<namespace>/tf_static, with the
# same frame names on every rover (ADR 0006). Pass these as remappings= on every
# Node and LifecycleNode. launch_ros turns them into -r arguments for the whole
# process, so they also reach the TF nodes that Nav2's costmaps create. In a
# component container, pass them on the container's Node, not on each
# ComposableNode, so every component in the process gets them.
TF_REMAPS = [("/tf", "tf"), ("/tf_static", "tf_static")]


def remaps(*extra):
    """TF_REMAPS plus a node's own remappings."""
    return [*TF_REMAPS, *extra]


def forward(context, path, namespace):
    """launch_arguments for an included TwinRover launch file, as a dict."""
    return {"profile": path, "namespace": namespace,
            "use_sim_time": LaunchConfiguration("use_sim_time").perform(context)}
