"""Tests for twinrover_fleet.zenoh, the router settings (issue 36). They run without ROS."""

import pytest

from twinrover_fleet import zenoh


def test_a_bare_host_gets_tcp_and_the_default_port():
    assert zenoh.endpoints("base.local") == ["tcp/base.local:7447"]
    assert zenoh.endpoints("192.168.1.10") == ["tcp/192.168.1.10:7447"]
    assert zenoh.endpoints("tcp/[::]") == ["tcp/[::]:7447"]


def test_full_endpoints_pass_through():
    assert zenoh.endpoints("tcp/base.local:7448, udp/10.0.0.2:7447") == ["tcp/base.local:7448", "udp/10.0.0.2:7447"]
    assert zenoh.endpoints("tcp/[::]:7447") == ["tcp/[::]:7447"]
    assert zenoh.endpoints("tcp/[fe80::1]:7447") == ["tcp/[fe80::1]:7447"]


def test_empty_means_none():
    assert zenoh.endpoints("") == []
    assert zenoh.endpoints(" , ") == []


@pytest.mark.parametrize("bad", ["quic/base:7447", "tcp/base:0", "tcp/base:70000", "tcp/ba se:7447", "tcp/:7447"])
def test_bad_endpoints_are_refused(bad):
    with pytest.raises(ValueError):
        zenoh.endpoints(bad)


def test_the_override_sets_listen_and_connect():
    text = zenoh.override(["tcp/[::]:7447"], ["tcp/base.local:7447"])
    assert text == 'listen/endpoints=["tcp/[::]:7447"];connect/endpoints=["tcp/base.local:7447"]'


def test_the_base_station_connects_to_nothing():
    assert zenoh.override(["tcp/[::]:7447"], []).endswith("connect/endpoints=[]")


def test_a_router_must_listen():
    with pytest.raises(ValueError):
        zenoh.override([], ["tcp/base.local:7447"])
