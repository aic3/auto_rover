// ROS-TCP-Connector's C# class for twinrover_interfaces/TofGrid, written by
// hand in the form its MessageGeneration tool writes, so the package needs no
// generation step in Unity. Keep the fields in the order of
// ros2_ws/src/twinrover_interfaces/msg/TofGrid.msg, which is the wire order.
// tools/test_tof_grid_msg.py checks that they match.
using System;
using System.Linq;
using Unity.Robotics.ROSTCPConnector.MessageGeneration;

namespace RosMessageTypes.TwinroverInterfaces
{
    [Serializable]
    public class TofGridMsg : Message
    {
        public const string k_RosMessageName = "twinrover_interfaces/TofGrid";
        public override string RosMessageName => k_RosMessageName;

        public Std.HeaderMsg header;
        public byte rows;
        public byte cols;
        public float fov_deg;
        public float range_max;
        public float[] ranges;
        public byte[] status;

        public TofGridMsg()
        {
            header = new Std.HeaderMsg();
            ranges = new float[0];
            status = new byte[0];
        }

        public TofGridMsg(Std.HeaderMsg header, byte rows, byte cols, float fov_deg, float range_max, float[] ranges, byte[] status)
        {
            this.header = header;
            this.rows = rows;
            this.cols = cols;
            this.fov_deg = fov_deg;
            this.range_max = range_max;
            this.ranges = ranges;
            this.status = status;
        }

        public static TofGridMsg Deserialize(MessageDeserializer deserializer) => new TofGridMsg(deserializer);

        private TofGridMsg(MessageDeserializer deserializer)
        {
            header = Std.HeaderMsg.Deserialize(deserializer);
            deserializer.Read(out rows);
            deserializer.Read(out cols);
            deserializer.Read(out fov_deg);
            deserializer.Read(out range_max);
            deserializer.Read(out ranges, sizeof(float), deserializer.ReadLength());
            deserializer.Read(out status, sizeof(byte), deserializer.ReadLength());
        }

        public override void SerializeTo(MessageSerializer serializer)
        {
            serializer.Write(header);
            serializer.Write(rows);
            serializer.Write(cols);
            serializer.Write(fov_deg);
            serializer.Write(range_max);
            serializer.WriteLength(ranges);
            serializer.Write(ranges);
            serializer.WriteLength(status);
            serializer.Write(status);
        }

        public override string ToString() =>
            "TofGridMsg: \nheader: " + header + "\nrows: " + rows + "\ncols: " + cols + "\nfov_deg: " + fov_deg +
            "\nrange_max: " + range_max + "\nranges: " + string.Join(", ", ranges.ToList()) +
            "\nstatus: " + string.Join(", ", status.ToList());

#if UNITY_EDITOR
        [UnityEditor.InitializeOnLoadMethod]
#else
        [UnityEngine.RuntimeInitializeOnLoadMethod]
#endif
        public static void Register()
        {
            MessageRegistry.Register(k_RosMessageName, Deserialize);
        }
    }
}
