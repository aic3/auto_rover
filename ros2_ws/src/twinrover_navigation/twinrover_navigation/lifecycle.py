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
import signal
import sys
import time

# How often a node may refuse to activate, with every node it needs active, before
# its process is restarted.
ACTIVATE_TRIES = 2
# A process gets this long to end after SIGTERM before SIGKILL.
STOP_S = 10.0
# After this many calls in a row to one node without an answer, we start over
# with a new ROS node, in case ours never discovered that one. The number doubles
# each time for that service, up to MISSES_MAX, since a node that's waiting for TF doesn't answer
# either and that can take long.
MISSES = 3
MISSES_MAX = 24
REFUSED = "the node refused it"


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


def stopper(pid):
    """A function that ends process pid: SIGTERM the first time, SIGKILL after that."""
    signals = [signal.SIGTERM]

    def stop():
        try:
            os.kill(pid, signals.pop() if signals else signal.SIGKILL)
        except ProcessLookupError:
            pass
    return stop


def say(line):
    print(line, flush=True)


def bring_up(calls, node, after=(), alive=None, stop=None, limit_s=120.0, poll_s=1.0, clock=time.monotonic, sleep=time.sleep):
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

    With stop, a node that refuses to activate ACTIVATE_TRIES times although every
    node in after is active gets its process ended, and the launch starts a new
    one. The two processes haven't connected over DDS then, and trying again in
    the same process doesn't help. The cause we know of is turned off in
    twinrover_bringup/config/fastdds.xml, so this is for any other. In CI run 51904292086
    bt_navigator looked for the active controller's follow_path server 27 times
    in 300 s and never found it. A new process is discovered from scratch.
    Each new process gets its own run, and we don't limit how often that
    happens: a rover whose bt_navigator is down can't drive itself anyway, and
    each restart is logged as an error.

    calls.renew() replaces our own ROS node, for the same reason: a busy node
    and one we never discovered both look like calls without an answer.
    """
    last_error = None
    failed = 0
    needed = {}    # and how many of those it takes to start over
    misses = {}    # calls in a row without an answer, for each service

    def report(call, error):
        # Say why a call failed, once each time the call or its reason changes.
        nonlocal last_error
        if error and (call, error) != last_error:
            say(f"{node}: {call} failed: {error}")
            last_error = (call, error)

    def get(name):
        state, error = calls.get(name)
        report(f"get_state of {name}", error)
        count(("get_state", name), error)
        return state

    def change(transition):
        error = calls.set(node, transition)
        report(transition, error)
        count(("change_state", node), error)
        return error

    def count(service, error):
        misses[service] = misses.get(service, 0) + 1 if error and error != REFUSED else 0
        limit = needed.get(service, MISSES)
        if misses[service] >= limit:
            say(f"{node}: no answer from {service[1]} {limit} times in a row, so lifecycle_up connects again")
            calls.renew()
            misses.clear()
            needed[service] = min(2 * limit, MISSES_MAX)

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
            change("configure")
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
            error = change("activate")
            state = get(node)
            if state == "active":
                say(f"{node} is active")
                return True
            failed += error == REFUSED
            if stop and after and failed >= ACTIVATE_TRIES:
                print(f"{node} refused to activate {failed} times with every node it needs active, so its process is restarted",
                      file=sys.stderr, flush=True)
                stop()
                end = clock() + STOP_S
                while alive() and clock() < end:
                    sleep(0.5)
                if alive():
                    stop()
                return False
        sleep(poll_s)
    # A transition sent on the last pass can finish after the deadline.
    state = get(node)
    if state == "active":
        say(f"{node} is active")
        return True
    print(f"{node} did not reach active in {limit_s:g} s (last state: {state or 'no answer'})", file=sys.stderr, flush=True)
    return False
