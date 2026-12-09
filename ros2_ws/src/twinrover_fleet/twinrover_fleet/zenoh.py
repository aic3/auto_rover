"""Settings for the Zenoh routers the fleet runs on (issue 36).

Each rover and the base station run one router, `rmw_zenohd`. A host's ROS
nodes connect to their own router on tcp/localhost:7447, which is
rmw_zenoh_cpp's default, and each rover's router connects to the base
station's. So every rover reaches the base station, and through it the other
rovers, with no DDS multicast over Wi-Fi.

rmw_zenoh_cpp reads changes to its default router config from the
ZENOH_CONFIG_OVERRIDE environment variable, as `key/path=value` pairs
joined by semicolons. `override` builds that string, so the launch file and
the tests share it. The values are JSON5, like the config files.

The nodes get one guard. rmw_zenoh's sessions run in peer mode with gossip,
and their default autoconnect list includes routers. A router keeps its own
nodes apart from other routers, so as far as we can tell from zenoh's
routing code, a node shouldn't hear about another host's router (PR 140
re-review). NODE_OVERRIDE makes sure of it: a node never dials another
host's router, whatever gossip says, while the nodes on one host still
connect to each other. Every ROS process on a fleet host sets it in
ZENOH_CONFIG_OVERRIDE.
"""

import json
import re

DEFAULT_PORT = 7447
# For every node on a fleet host: connect to peers that gossip names, but
# only to our own router, which rmw_zenoh's default connect/endpoints names.
NODE_OVERRIDE = 'scouting/gossip/autoconnect={"router":[],"peer":["peer"]}'
# A Zenoh endpoint: a protocol, a host and a port, as in tcp/base.local:7447
# or tcp/[::]:7447. We only use TCP and UDP. The host may be a name, IPv4 or
# IPv6 in brackets.
ENDPOINT = re.compile(r"^(tcp|udp)/(\[[0-9A-Fa-f:.]+\]|[A-Za-z0-9.-]+):(\d{1,5})$")


def endpoints(text):
    """Split a comma-separated list of endpoints and check each one.

    An empty string gives no endpoints. A bare host gets tcp/ and port 7447,
    so `connect:=base.local` works.
    """
    found = []
    for given in (part.strip() for part in text.split(",")):
        if not given:
            continue
        item = given
        if "/" not in item:
            item = f"tcp/{item}"
        if not re.search(r":\d+$", item) or item.endswith("]"):
            item = f"{item}:{DEFAULT_PORT}"
        match = ENDPOINT.match(item)
        if not match or not 0 < int(match.group(3)) < 65536:
            raise ValueError(f"not a Zenoh endpoint: {given!r}. Use tcp/HOST:PORT, such as tcp/base.local:7447")
        found.append(item)
    return found


def override(listen, connect, existing=""):
    """ZENOH_CONFIG_OVERRIDE for a router that listens on `listen` and connects to `connect`.

    Both are lists of endpoints from `endpoints`. A router with nothing to
    connect to is the base station's, or a single host's. `existing` is an
    override already in the environment. Its pairs come first, so ours win
    where both set a key.
    """
    if not listen:
        raise ValueError("a router needs at least one endpoint to listen on")
    pairs = [existing.strip().strip(";")] if existing.strip().strip(";") else []
    pairs += [f"listen/endpoints={json.dumps(listen)}", f"connect/endpoints={json.dumps(connect)}"]
    return ";".join(pairs)
