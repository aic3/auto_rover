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

        public static RosTime FromSeconds(double seconds)
        {
            var sec = (int)Math.Floor(seconds);
            var nanosec = (uint)Math.Round((seconds - sec) * 1e9);
            return nanosec >= 1_000_000_000u ? new RosTime(sec + 1, 0) : new RosTime(sec, nanosec);
        }

        public double ToSeconds() => Sec + Nanosec * 1e-9;
        public bool Equals(RosTime other) => Sec == other.Sec && Nanosec == other.Nanosec;
        public override bool Equals(object obj) => obj is RosTime other && Equals(other);
        public override int GetHashCode() => HashCode.Combine(Sec, Nanosec);
        public override string ToString() => $"{Sec}.{Nanosec:D9}";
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
}
