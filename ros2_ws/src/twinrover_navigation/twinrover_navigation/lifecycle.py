"""How scripts/lifecycle_up brings one lifecycle node to active, with no ROS.

The EKF has no bond for a lifecycle manager, and slam_toolbox can't bond to
one yet (slam_toolbox#921). The Nav2 servers could, but a Nav2 lifecycle
manager sends each transition once and waits for the reply, so one lost reply
leaves that node and every node after it short of active. We read the state
before each transition and try again instead: right after a respawn, the dead
process's services can stay in the ROS graph until their lease runs out, and a
reply can get lost while discovery catches up.
"""

import os
import sys
import time


def poll_from(text):
    """LIFECYCLE_UP_POLL_S as seconds, and a note if it isn't a plain number."""
    try:
        value = float(text)
        if 0 < value < 3600:
            return value, ""
    except ValueError:
        pass
    return 1.0, f"LIFECYCLE_UP_POLL_S={text} isn't a number of seconds, so passes are 1 s apart"


def watch(pid):
    """A function that's true while process pid runs."""
    def alive():
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            pass
        return True
    alive.pid = pid
    return alive


def say(line):
    print(line, flush=True)


def bring_up(calls, node, after=(), alive=None, limit_s=120.0, poll_s=1.0, clock=time.monotonic, sleep=time.sleep):
    """Step node to active. True once it is, or once its process is gone.

    calls.get(name) returns (state, error) and calls.set(name, transition) an
    error, both with "" for none. A call has to give up by itself.

    The node is only activated once each node in after is active. bt_navigator
    needs that: loading its tree needs the planner's is_path_valid service,
    which the planner offers only once it's active, and that waits on TF. And a
    goal sent as soon as bt_navigator is active needs the controller and
    behavior servers active too, or its follow_path goal is rejected (issue
    131). Time spent waiting for them doesn't count toward limit_s, so TF can
    come as late as it likes, for example when the sim starts minutes after
    bringup.
    """
    last_error = None

    def report(call, error):
        # Say why a call failed, once each time the call or its reason changes.
        nonlocal last_error
        if error and (call, error) != last_error:
            say(f"{node}: {call} failed: {error}")
            last_error = (call, error)

    def get(name):
        state, error = calls.get(name)
        report(f"get_state of {name}", error)
        return state

    deadline = clock() + limit_s
    waiting = seen = ""
    while clock() < deadline:
        if alive and not alive():
            say(f"{node}: process {alive.pid} exited, so this run stops")
            return True
        state = get(node)
        if state == "active":
            say(f"{node} is active")
            return True
        # Say each new state once, so a log that stops shows how far the node got.
        if state and state != seen:
            say(f"{node} is {state}")
            seen = state
        if state == "unconfigured":
            report("configure", calls.set(node, "configure"))
        elif state == "inactive":
            pending = next((other for other in after if get(other) != "active"), "")
            if pending:
                if pending != waiting:
                    say(f"{node}: waiting for {pending} to be active")
                waiting = pending
                sleep(poll_s)
                deadline = clock() + limit_s
                continue
            if waiting:   # the limit counts from when the last one turned active
                waiting = ""
                deadline = clock() + limit_s
            report("activate", calls.set(node, "activate"))
            if get(node) == "active":
                say(f"{node} is active")
                return True
        sleep(poll_s)
    # A transition sent on the last pass can finish after the deadline.
    state = get(node)
    if state == "active":
        say(f"{node} is active")
        return True
    print(f"{node} did not reach active in {limit_s:g} s (last state: {state or 'no answer'})", file=sys.stderr, flush=True)
    return False
