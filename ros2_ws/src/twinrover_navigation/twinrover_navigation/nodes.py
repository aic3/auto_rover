"""launch_ros nodes that more than one launch file starts.

Kept apart from params.py so the parameter code and its tests don't need ROS.
"""

import os

from ament_index_python.packages import get_package_prefix
from launch.actions import ExecuteProcess, RegisterEventHandler
from launch.event_handlers import OnProcessStart


def self_managed(node, namespace, name, after=()):
    """Bring the lifecycle node `name` to active each time its process starts, respawns included.

    We use it for every lifecycle node we start, in place of a Nav2 lifecycle
    manager, so each reaches active even if a lifecycle reply is lost.
    scripts/lifecycle_up.sh retries each transition with a timeout, which a
    one-shot launch event or a Nav2 lifecycle manager doesn't do. It gets
    the process id and stops once that process exits, so a crash loop leaves
    one script running, not one per crash. With `after`, the nodes in the same
    namespace that must be active first, it waits for those before it activates.
    """
    script = os.path.join(get_package_prefix("twinrover_navigation"), "lib", "twinrover_navigation", "lifecycle_up.sh")

    def full(n):
        return "/" + "/".join(part for part in (namespace.strip("/"), n) if part)
    cmd = [script, full(name)]
    if isinstance(after, str):    # one name, as before PR 133 (review F3)
        after = (after,)
    tail = [full(n) for n in after]

    # A new action per start: launch refuses to execute the same ExecuteProcess twice.
    return RegisterEventHandler(OnProcessStart(
        target_action=node,
        on_start=lambda event, context: [
            ExecuteProcess(cmd=cmd + [str(event.pid)] + tail, output="screen")],
    ))
