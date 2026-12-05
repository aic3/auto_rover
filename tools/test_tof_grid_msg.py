"""The hand-written connector class for TofGrid must match TofGrid.msg.

ROS-TCP-Connector reads and writes a message's fields in the order its C#
class does, and that has to be the .msg order with the same types, or the
bytes the sim sends decode wrong on the ROS side. We write the class by hand
(unity/Packages/com.twinrover.sim/Runtime/Bridge/Messages/TofGridMsg.cs), so
this test compares its fields, its public constructor, SerializeTo (each
array's length right before its data) and its deserializer with the .msg.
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


def fields():
    return msg_fields(MSG.read_text(encoding="utf-8"))


def source():
    return CS.read_text(encoding="utf-8")


def test_serialize_writes_every_field_in_order():
    # Each array is its int32 length, then its data, in the .msg's order.
    expected = []
    for kind, name in fields():
        if kind.endswith("[]"):
            expected.append(f"WriteLength({name})")
        expected.append(f"Write({name})")
    written = re.findall(r"serializer\.(Write(?:Length)?\(\w+\))", body(source(), "SerializeTo("))
    assert written == expected


def test_deserialize_reads_every_field_in_order():
    expected = []
    for kind, name in fields():
        if kind == "std_msgs/Header":
            expected.append(f"{name} = Std.HeaderMsg.Deserialize(deserializer)")
        elif kind.endswith("[]"):
            element = CS_TYPES[kind][:-2]
            expected.append(f"deserializer.Read(out {name}, sizeof({element}), deserializer.ReadLength())")
        else:
            expected.append(f"deserializer.Read(out {name})")
    ctor = body(source(), "private TofGridMsg(MessageDeserializer deserializer)")
    assert [s.strip() for s in ctor.strip("{} \n").split(";") if s.strip()] == expected


def test_the_public_constructor_sets_every_field_from_its_own_argument():
    # MessageMap builds each frame with this constructor, so a crossed
    # assignment would publish wrong values.
    names = [name for _, name in fields()]
    ctor = body(source(), "public TofGridMsg(Std.HeaderMsg header")
    assert re.findall(r"this\.(\w+) = (\w+);", ctor) == [(n, n) for n in names]
    params = re.search(r"public TofGridMsg\(([^)]*)\)", source().split("public TofGridMsg()", 1)[1]).group(1)
    assert [tuple(p.split()) for p in params.split(",")] == [(CS_TYPES[k], n) for k, n in fields()]


def test_the_ros_type_name_matches():
    assert '"twinrover_interfaces/TofGrid"' in CS.read_text(encoding="utf-8")
