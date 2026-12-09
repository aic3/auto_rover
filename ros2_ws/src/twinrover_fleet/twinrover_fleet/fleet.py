"""The fleet's rules, kept apart from the nodes so they're tested without ROS (issue 37).

Each rover's fleet_member publishes its own pose on /fleet/poses and reads
everyone's. It keeps a PeerTable of the others, and turns the fresh ones into
points around each peer's footprint for its costmaps. The coordinator on the
base station keeps a ContactWatch, which says when a rover goes quiet and
when it comes back. Times are seconds on any clock that only moves forward.
"""

import math

# twinrover_interfaces/FleetEvent's kinds, so the rules don't need ROS.
FOUND_OBJECT, NEED_HELP, BLOCKED, LOST_CONTACT, BACK_IN_CONTACT = 1, 2, 3, 4, 5
# action_msgs/GoalStatus's STATUS_ACCEPTED, STATUS_EXECUTING and STATUS_ABORTED.
STATUS_ACCEPTED, STATUS_EXECUTING, STATUS_ABORTED = 1, 2, 6


class PeerTable:
    """The latest pose of every other rover, by name.

    A pose older than stale_s is left out of `peers`, so fleet_member stops
    adding points for a rover that stopped reporting. That doesn't unmark it:
    the costmaps keep a mark until this rover's lidar rays cross it or a
    clear-costmap recovery runs.
    """

    def __init__(self, me, stale_s):
        if not stale_s > 0:
            raise ValueError(f"stale_s must be above 0, got {stale_s}")
        self.me, self.stale_s = me, stale_s
        self.latest = {}

    def update(self, rover, x, y, radius, now):
        """Take one pose. Our own is ignored, since a rover mustn't mark itself."""
        if rover == self.me or not rover:
            return
        self.latest[rover] = (x, y, radius, now)

    def peers(self, now):
        """(name, x, y, radius) for each rover heard from in the last stale_s, sorted by name."""
        return [(name, x, y, r) for name, (x, y, r, at) in sorted(self.latest.items())
                if now - at <= self.stale_s]


def fresh(stamp, now, stale_s):
    """Whether our own pose, from a transform stamped `stamp`, is recent enough to publish.

    tf2 keeps a rover's last map -> odom after slam_toolbox stops publishing
    it, and a lookup at the latest time returns that old pose forever. A
    rover that stopped localizing must go quiet on /fleet/poses instead, so
    the others stop marking it and the coordinator reports it lost
    (PR 142 review, F3).
    """
    return now - stamp <= stale_s


def ring(x, y, radius, spacing):
    """Points every `spacing` meters or closer around a circle, for a costmap to mark.

    The obstacle layer marks the cells the points fall in, and the inflation
    layer spreads cost from there, so the circle's edge is enough.
    """
    if not radius > 0 or not spacing > 0:
        raise ValueError(f"need radius and spacing above 0, got {radius}, {spacing}")
    count = max(8, math.ceil(2 * math.pi * radius / spacing))
    return [(x + radius * math.cos(2 * math.pi * i / count), y + radius * math.sin(2 * math.pi * i / count))
            for i in range(count)]


def peer_points(table, now, spacing):
    """Every point of every fresh peer's ring."""
    return [p for _, x, y, r in table.peers(now) for p in ring(x, y, r, spacing)]


class ContactWatch:
    """Which rovers the coordinator has heard from lately.

    `heard` returns BACK_IN_CONTACT for a rover that had been lost, and `check`
    returns the rovers that just went quiet for longer than timeout_s, once
    each until they're heard again.
    """

    def __init__(self, timeout_s):
        if not timeout_s > 0:
            raise ValueError(f"timeout_s must be above 0, got {timeout_s}")
        self.timeout_s = timeout_s
        self.last = {}
        self.lost = set()

    def heard(self, rover, now):
        self.last[rover] = now
        if rover in self.lost:
            self.lost.discard(rover)
            return BACK_IN_CONTACT
        return None

    def check(self, now):
        newly = sorted(r for r, at in self.last.items() if now - at > self.timeout_s and r not in self.lost)
        self.lost.update(newly)
        return newly


class AbortWatch:
    """Which goals Nav2 just aborted, from navigate_to_pose's status topic.

    The status topic repeats every goal it still remembers, so each aborted
    goal is reported once, by its id. Nav2 also aborts the running goal when a
    new goal preempts it. In that case the same status array holds the new
    goal as accepted or executing, and the abort isn't reported, since the
    rover isn't blocked.
    """

    def __init__(self):
        self.seen = set()

    def aborted(self, statuses):
        """`statuses` is (goal id, status) pairs. Returns the ids that turned aborted since the last call."""
        aborted = [gid for gid, status in statuses if status == STATUS_ABORTED and gid not in self.seen]
        self.seen.update(aborted)
        if any(status in (STATUS_ACCEPTED, STATUS_EXECUTING) for _, status in statuses):
            return []
        return aborted
