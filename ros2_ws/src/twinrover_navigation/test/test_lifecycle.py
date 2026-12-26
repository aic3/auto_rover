"""Tests for twinrover_navigation/lifecycle.py, with stand-in nodes and a clock that only moves when asked. No ROS."""

import os
import signal
import subprocess
import sys

import pytest

from twinrover_navigation import lifecycle

NODE = "/rover_1/bt_navigator"
PLANNER, CONTROLLER = "/rover_1/planner_server", "/rover_1/controller_server"
NEXT = {"configure": "inactive", "activate": "active"}


class Fake:
    """Lifecycle nodes and a clock. Each entry in `lose` is one set call that
    goes wrong: "request" never reaches the node, "reply" does but isn't
    answered, "refused" is turned down, and "late" takes effect 1.5 s later."""

    def __init__(self, lose=(), **states):
        self.now = 0.0
        self.states = {NODE: "unconfigured", **{f"/rover_1/{name}": state for name, state in states.items()}}
        self.lose = list(lose)
        self.sets = []
        self.renewed = 0
        self.at = []            # (time, node, state): states that change by themselves

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

    def renew(self):
        self.renewed += 1

    def get(self, name):
        for change in [c for c in self.at if c[0] <= self.now]:
            self.at.remove(change)
            self.states[change[1]] = change[2]
        state = self.states.get(name)
        if state is None:
            self.now += 5
            return "", "no answer in 5 s"
        return state, ""

    def set(self, name, transition):
        self.sets.append((self.now, name, transition))
        fault = self.lose.pop(0) if self.lose else ""
        if fault == "refused":
            return lifecycle.REFUSED
        if fault == "late":
            self.at.append((self.now + 1.5, name, NEXT[transition]))
            return ""
        if fault != "request":
            self.states[name] = NEXT[transition]
        if fault:
            self.now += 5
            return "no answer in 5 s"
        return ""

    def run(self, after=(), **kwargs):
        return lifecycle.bring_up(self, NODE, after, clock=self.clock, sleep=self.sleep, **kwargs)


def test_says_each_state_on_the_way_to_active(capsys):
    fake = Fake()
    assert fake.run()
    assert [t for _, _, t in fake.sets] == ["configure", "activate"]
    assert capsys.readouterr().out.splitlines() == [f"{NODE} is unconfigured", f"{NODE} is inactive", f"{NODE} is active"]


def test_leaves_an_active_node_alone():
    fake = Fake(bt_navigator="active")
    assert fake.run() and fake.sets == []


# "reply": the node configures, but the reply never comes, as in CI run
# 47547347257. "request": the call goes to a dead process's service after a
# respawn, so it has to be sent again.
@pytest.mark.parametrize("lost, configures", [("reply", 1), ("request", 2)])
def test_recovers_from_a_lost_call(lost, configures, capsys):
    fake = Fake(lose=[lost])
    assert fake.run()
    assert [t for _, _, t in fake.sets].count("configure") == configures
    assert "configure failed: no answer in 5 s" in capsys.readouterr().out


def test_waits_for_every_node_it_comes_after(capsys):
    # The planner turns active after 200 s, longer than the limit, and the controller 100 s later.
    fake = Fake(planner_server="inactive", controller_server="inactive")
    fake.at = [(200, PLANNER, "active"), (300, CONTROLLER, "active")]
    assert fake.run(after=(PLANNER, CONTROLLER), limit_s=120)
    assert [when for when, _, t in fake.sets if t == "activate"] == [pytest.approx(300, abs=2)]
    out = capsys.readouterr().out
    assert out.count(f"{NODE}: waiting for {PLANNER} to be active") == 1
    assert out.count(f"{NODE}: waiting for {CONTROLLER} to be active") == 1


def test_gives_up_when_the_node_never_answers(capsys):
    fake = Fake()
    del fake.states[NODE]
    assert not fake.run(limit_s=30)
    streams = capsys.readouterr()
    assert streams.out.count(f"get_state of {NODE} failed: no answer in 5 s") == 1
    assert f"{NODE} did not reach active in 30 s (last state: no answer)" in streams.err


def test_says_which_transition_the_node_refused(capsys):
    fake = Fake(lose=["refused"] + [""] + ["refused"] * 100)
    assert not fake.run(limit_s=30)
    streams = capsys.readouterr()
    assert streams.out.count("configure failed: the node refused it") == 1
    assert streams.out.count("activate failed: the node refused it") == 1
    assert "last state: inactive" in streams.err


@pytest.mark.parametrize("ends_after, stops", [(1, 1), (None, 2)])
def test_restarts_a_node_that_cant_find_the_active_nodes_it_needs(ends_after, stops, capsys):
    # bt_navigator never discovers the controller's follow_path server, as in
    # CI run 51904292086. The second process hangs on SIGTERM, so it needs a
    # SIGKILL 10 s later (PR 174 review, F1).
    fake = Fake(lose=["refused"] * 100, bt_navigator="inactive", controller_server="active")
    stopped = []

    def alive():
        return not stopped or len(stopped) < 2 and (ends_after is None or fake.now < stopped[0] + ends_after)
    alive.pid = 7
    assert not fake.run(after=(CONTROLLER,), alive=alive, stop=lambda: stopped.append(fake.now))
    assert len(fake.sets) == lifecycle.ACTIVATE_TRIES and len(stopped) == stops
    if stops == 2:
        assert stopped[1] - stopped[0] == pytest.approx(lifecycle.STOP_S, abs=1)
    assert f"{NODE} refused to activate 2 times" in capsys.readouterr().err


def test_starts_over_with_a_new_ros_node_when_nothing_answers():
    # Our own node never discovered the controller, which is active all along (PR 174 review, F2).
    fake = Fake(bt_navigator="inactive")
    renew = fake.renew

    def finds_it():
        renew()
        fake.states[CONTROLLER] = "active"
    fake.renew = finds_it
    assert fake.run(after=(CONTROLLER,)) and fake.renewed == 1


def test_starts_over_when_only_the_transitions_get_no_answer():
    # Our node found get_state but not change_state. That's no reason to end bt_navigator.
    fake = Fake(lose=["request"] * lifecycle.MISSES, bt_navigator="inactive", controller_server="active")
    assert fake.run(after=(CONTROLLER,), alive=lambda: True, stop=lambda: pytest.fail("restarted"))
    assert fake.renewed == 1


def test_starts_over_less_often_the_longer_a_node_is_silent():
    # The planner answers nothing for an hour while it waits for TF.
    fake = Fake(bt_navigator="inactive")
    fake.at = [(3600, PLANNER, "active")]
    assert fake.run(after=(PLANNER,)) and fake.renewed < 40


@pytest.mark.parametrize("silent", ["get_state", "change_state"])
def test_a_long_wait_for_one_node_doesnt_slow_the_others_down(silent):
    # The planner stays silent for 10 minutes. The new ROS node we end up with
    # then misses bt_navigator, which has only limit_s left (PR 174 review, F8).
    fake = Fake(bt_navigator="inactive")
    fake.at = [(600, PLANNER, "active")]
    get, renew, late = fake.get, fake.renew, []

    def misses_it(name):
        if silent == "get_state" and name == NODE and fake.now >= 600 and not late:
            fake.now += 5
            return "", "no answer in 5 s"
        return get(name)

    def finds_it():
        renew()
        if fake.now >= 600:
            late.append(fake.now)
            fake.lose = []
    fake.get, fake.renew = misses_it, finds_it
    if silent == "change_state":
        fake.lose = ["request"] * 100
    assert fake.run(after=(PLANNER,)) and len(late) == 1


def test_never_restarts_a_node_that_waits_for_no_other():
    # The planner refuses while TF is late. A new process wouldn't change that.
    fake = Fake(lose=["refused"] * 100, bt_navigator="inactive")
    assert not fake.run(stop=lambda: pytest.fail("restarted"), limit_s=30)


def test_ends_a_process_that_ignores_sigterm_the_second_time():
    script = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); print('up', flush=True); time.sleep(60)"
    process = subprocess.Popen([sys.executable, "-c", script], stdout=subprocess.PIPE, text=True)
    process.stdout.readline()
    stop = lifecycle.stopper(process.pid)
    stop()
    with pytest.raises(subprocess.TimeoutExpired):
        process.wait(timeout=0.5)
    stop()
    assert process.wait(timeout=5) == -signal.SIGKILL
    stop()    # it's gone, which is fine


def test_counts_an_activate_that_finishes_after_the_deadline():
    # The deadline lapses during the last pass's sleep, as in CI run 47602183963.
    fake = Fake(lose=["late"], bt_navigator="inactive")
    assert fake.run(limit_s=1, poll_s=2)
    assert len(fake.sets) == 1


def test_stops_when_its_process_exits(capsys):
    process = subprocess.Popen(["sleep", "60"])
    alive = lifecycle.watch(process.pid)
    assert alive()
    process.kill()
    process.wait()
    assert not alive()
    fake = Fake()
    assert fake.run(alive=alive) and fake.sets == []
    assert f"process {process.pid} exited" in capsys.readouterr().out
    assert lifecycle.watch(os.getpid())()


@pytest.mark.parametrize("text", ["", "fast", "0", "-1", "nan", "inf", "1s"])
def test_a_poll_time_that_isnt_one_falls_back_to_1_s(text):
    poll_s, note = lifecycle.poll_from(text)
    assert poll_s == 1.0 and note
    assert lifecycle.poll_from("0.5") == (0.5, "")
