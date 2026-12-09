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
"""

import json
import re

DEFAULT_PORT = 7447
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
    for item in (part.strip() for part in text.split(",")):
        if not item:
            continue
        if "/" not in item:
            item = f"tcp/{item}"
        if not re.search(r":\d+$", item) or item.endswith("]"):
            item = f"{item}:{DEFAULT_PORT}"
        match = ENDPOINT.match(item)
        if not match or not 0 < int(match.group(3)) < 65536:
            raise ValueError(f"not a Zenoh endpoint: {item!r}. Use tcp/HOST:PORT, such as tcp/base.local:7447")
        found.append(item)
    return found


def override(listen, connect):
    """ZENOH_CONFIG_OVERRIDE for a router that listens on `listen` and connects to `connect`.

    Both are lists of endpoints from `endpoints`. A router with nothing to
    connect to is the base station's, or a single host's.
    """
    if not listen:
        raise ValueError("a router needs at least one endpoint to listen on")
    pairs = [f"listen/endpoints={json.dumps(listen)}", f"connect/endpoints={json.dumps(connect)}"]
    return ";".join(pairs)
