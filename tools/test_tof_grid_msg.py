"""The hand-written connector class for TofGrid must match TofGrid.msg.

ROS-TCP-Connector reads and writes a message's fields in the order its C#
class does, and that has to be the .msg order with the same types, or the
bytes the sim sends decode wrong on the ROS side. We write the class by hand
(unity/Packages/com.twinrover.sim/Runtime/Bridge/Messages/TofGridMsg.cs), so
this test compares its fields, SerializeTo and deserializer with the .msg.
"""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
MSG = ROOT / "ros2_ws" / "src" / "twinrover_interfaces" / "msg" / "TofGrid.msg"
CS = ROOT / "unity" / "Packages" / "com.twinrover.sim" / "Runtime" / "Bridge" / "Messages" / "TofGridMsg.cs"

# .msg type -> C# field type, for the types TofGrid uses.
CS_TYPES = {
    "std_msgs/Header": "Std.HeaderMsg",
    "uint8": "byte",
    "float32": "float",
    "uint8[]": "byte[]",
    "float32[]": "float[]",
}


def msg_fields(text):
    """(type, name) for each field line of a .msg, in order."""
    fields = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            kind, name = line.split()[:2]
            fields.append((kind, name))
    return fields


def cs_fields(text):
    """(type, name) for each public instance field of the class, in order."""
    return re.findall(r"^\s*public (?!const|static|override)([\w.\[\]]+) (\w+);", text, re.M)


def body(text, signature):
    """The text of the method or constructor whose line contains signature."""
    start = text.index(signature)
    open_at = text.index("{", start)
    depth = 0
    for i in range(open_at, len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if depth == 0:
            return text[open_at:i]
    raise AssertionError(f"no end for {signature}")


def test_fields_match_the_msg_in_order():
    expected = [(CS_TYPES[kind], name) for kind, name in msg_fields(MSG.read_text(encoding="utf-8"))]
    assert cs_fields(CS.read_text(encoding="utf-8")) == expected


def test_serialize_writes_every_field_in_order():
    names = [name for _, name in msg_fields(MSG.read_text(encoding="utf-8"))]
    written = re.findall(r"serializer\.Write\((\w+)\)", body(CS.read_text(encoding="utf-8"), "SerializeTo("))
    assert written == names
    arrays = [name for kind, name in msg_fields(MSG.read_text(encoding="utf-8")) if kind.endswith("[]")]
    lengths = re.findall(r"serializer\.WriteLength\((\w+)\)", body(CS.read_text(encoding="utf-8"), "SerializeTo("))
    assert lengths == arrays


def test_deserialize_reads_every_field_in_order():
    names = [name for _, name in msg_fields(MSG.read_text(encoding="utf-8"))]
    ctor = body(CS.read_text(encoding="utf-8"), "private TofGridMsg(MessageDeserializer deserializer)")
    read = re.findall(r"(\w+) = Std\.HeaderMsg\.Deserialize|deserializer\.Read\(out (\w+)", ctor)
    assert [a or b for a, b in read] == names


def test_the_ros_type_name_matches():
    assert '"twinrover_interfaces/TofGrid"' in CS.read_text(encoding="utf-8")
