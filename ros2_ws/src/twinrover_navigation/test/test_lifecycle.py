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
        self.at = []            # (time, node, state): states that change by themselves

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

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
            return "the node refused it"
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


def test_restarts_a_node_that_cant_find_the_active_nodes_it_needs(capsys):
    # bt_navigator never discovers the controller's follow_path server, as in CI run 51904292086.
    fake = Fake(lose=["refused"] * 100, bt_navigator="inactive", controller_server="active")
    stops = []
    assert not fake.run(after=(CONTROLLER,), stop=lambda: stops.append(len(fake.sets)), limit_s=5)
    assert stops[:2] == [2, 4]
    assert f"{NODE}: failed to activate 2 times" in capsys.readouterr().out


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
