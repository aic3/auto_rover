// Plain C# copies of the contract messages the twins exchange, in ROS
// conventions (REP-103: SI units, x forward, y left, z up). They don't depend
// on UnityEngine or on a bridge, so IRosBridge can be backed by any transport
// and this code is tested with dotnet outside Unity. Add a message here when a
// twin first needs it, with its ROS type name.
using System;

namespace TwinRover.Sim.Core
{
    /// <summary>A ROS time: seconds and nanoseconds since the clock's epoch.</summary>
    public readonly struct RosTime : IEquatable<RosTime>
    {
        public readonly int Sec;
        public readonly uint Nanosec;

        public RosTime(int sec, uint nanosec) { Sec = sec; Nanosec = nanosec; }

        /// <summary>Seconds as a ROS time. Negative times keep 0 <= Nanosec < 1e9, so -0.5 s is (-1, 500000000).</summary>
        public static RosTime FromSeconds(double seconds)
        {
            if (double.IsNaN(seconds) || seconds < int.MinValue || seconds >= int.MaxValue)
                throw new ArgumentOutOfRangeException(nameof(seconds), seconds, "not a time a ROS stamp can hold");
            var sec = (int)Math.Floor(seconds);
            var nanosec = (uint)Math.Round((seconds - sec) * 1e9);
            return nanosec >= 1_000_000_000u ? new RosTime(sec + 1, 0) : new RosTime(sec, nanosec);
        }

        public double ToSeconds() => Sec + Nanosec * 1e-9;
        public bool Equals(RosTime other) => Sec == other.Sec && Nanosec == other.Nanosec;
        public override bool Equals(object obj) => obj is RosTime other && Equals(other);
        public override int GetHashCode() => HashCode.Combine(Sec, Nanosec);
        public override string ToString()
        {
            var total = Sec * 1_000_000_000L + Nanosec;
            var sign = total < 0 ? "-" : "";
            total = Math.Abs(total);
            return $"{sign}{total / 1_000_000_000L}.{total % 1_000_000_000L:D9}";
        }
    }

    public struct Vector3d
    {
        public double X, Y, Z;
        public Vector3d(double x, double y, double z) { X = x; Y = y; Z = z; }
    }

    public struct Quaterniond
    {
        public double X, Y, Z, W;
        public Quaterniond(double x, double y, double z, double w) { X = x; Y = y; Z = z; W = w; }
        public static Quaterniond Identity => new Quaterniond(0, 0, 0, 1);
    }

    public struct Header
    {
        public RosTime Stamp;
        public string FrameId;
    }

    /// <summary>A message the bridge can carry. RosType is the ROS interface name.</summary>
    public interface IRosMessage
    {
        string RosType { get; }
    }

    /// <summary>rosgraph_msgs/Clock, which the sim publishes on /clock.</summary>
    public sealed class ClockMsg : IRosMessage
    {
        public string RosType => "rosgraph_msgs/Clock";
        public RosTime Clock;
    }

    /// <summary>geometry_msgs/TwistStamped, the contract 2.0 velocity command (ADR 0007).</summary>
    public sealed class TwistStampedMsg : IRosMessage
    {
        public string RosType => "geometry_msgs/TwistStamped";
        public Header Header;
        public Vector3d Linear;
        public Vector3d Angular;
    }

    /// <summary>sensor_msgs/LaserScan, from the lidar twin on scan.</summary>
    public sealed class LaserScanMsg : IRosMessage
    {
        public string RosType => "sensor_msgs/LaserScan";
        public Header Header;
        public float AngleMin, AngleMax, AngleIncrement, TimeIncrement, ScanTime, RangeMin, RangeMax;
        public float[] Ranges = Array.Empty<float>();
        public float[] Intensities = Array.Empty<float>();
    }

    /// <summary>geometry_msgs/PoseStamped, as the sim publishes on ground_truth/pose.</summary>
    public sealed class PoseStampedMsg : IRosMessage
    {
        public string RosType => "geometry_msgs/PoseStamped";
        public Header Header;
        public Vector3d Position;
        public Quaterniond Orientation = Quaterniond.Identity;
    }

    /// <summary>sensor_msgs/Imu, from the IMU twin on imu/data. Covariances are row-major 3x3.</summary>
    public sealed class ImuMsg : IRosMessage
    {
        public string RosType => "sensor_msgs/Imu";
        public Header Header;
        public Quaterniond Orientation = Quaterniond.Identity;
        public double[] OrientationCovariance = new double[9];
        public Vector3d AngularVelocity;
        public double[] AngularVelocityCovariance = new double[9];
        public Vector3d LinearAcceleration;
        public double[] LinearAccelerationCovariance = new double[9];
    }

    /// <summary>twinrover_interfaces/TofGrid, from the ToF twins on tof/left and tof/right.</summary>
    public sealed class TofGridMsg : IRosMessage
    {
        public string RosType => "twinrover_interfaces/TofGrid";
        public Header Header;
        public byte Rows, Cols;
        public float FovDeg, RangeMax;
        public float[] Ranges = Array.Empty<float>();
        public byte[] Status = Array.Empty<byte>();
    }

    /// <summary>
    /// nav_msgs/Odometry, from the encoder twin on wheel/odom. The pose is in
    /// Header.FrameId and the twist in ChildFrameId. Covariances are row-major
    /// 6x6, over x, y, z, roll, pitch and yaw.
    /// </summary>
    public sealed class OdometryMsg : IRosMessage
    {
        public string RosType => "nav_msgs/Odometry";
        public Header Header;
        public string ChildFrameId;
        public Vector3d Position;
        public Quaterniond Orientation = Quaterniond.Identity;
        public double[] PoseCovariance = new double[36];
        public Vector3d Linear;
        public Vector3d Angular;
        public double[] TwistCovariance = new double[36];
    }

    /// <summary>sensor_msgs/JointState, from the encoder twin on joint_states. Positions in rad, velocities in rad/s.</summary>
    public sealed class JointStateMsg : IRosMessage
    {
        public string RosType => "sensor_msgs/JointState";
        public Header Header;
        public string[] Name = Array.Empty<string>();
        public double[] Position = Array.Empty<double>();
        public double[] Velocity = Array.Empty<double>();
        public double[] Effort = Array.Empty<double>();
    }

    /// <summary>std_msgs/Bool, as the bumper twin publishes on bumper.</summary>
    public sealed class BoolMsg : IRosMessage
    {
        public string RosType => "std_msgs/Bool";
        public bool Data;
    }
}
