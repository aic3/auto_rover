// Converts between TwinRover.Sim.Core messages and ROS-TCP-Connector's
// generated types. Add a case here when Core gains a message. Values are
// already in ROS conventions on both sides, so nothing here flips axes. Core
// and the connector share type names (ClockMsg, LaserScanMsg, TwistStampedMsg,
// PoseStampedMsg, ImuMsg, TofGridMsg, OdometryMsg, JointStateMsg), so the
// connector's types are always written out in full here. TofGrid is our own
// message, so its connector class is written by hand in
// Messages/TofGridMsg.cs. BoolMsg is the exception: RosMessageTypes.Std is
// imported, so Core's is written out.
using System;
using RosMessageTypes.BuiltinInterfaces;
using RosMessageTypes.Std;
using TwinRover.Sim.Core;
using Unity.Robotics.ROSTCPConnector;
using Unity.Robotics.ROSTCPConnector.MessageGeneration;

namespace TwinRover.Sim.Bridge
{
    static class MessageMap
    {
        public static void AdvertiseOn<T>(ROSConnection c, string topic, int depth, bool latch) where T : IRosMessage
        {
            if (typeof(T) == typeof(ClockMsg)) c.RegisterPublisher<RosMessageTypes.Rosgraph.ClockMsg>(topic, depth, latch);
            else if (typeof(T) == typeof(LaserScanMsg)) c.RegisterPublisher<RosMessageTypes.Sensor.LaserScanMsg>(topic, depth, latch);
            else if (typeof(T) == typeof(TwistStampedMsg)) c.RegisterPublisher<RosMessageTypes.Geometry.TwistStampedMsg>(topic, depth, latch);
            else if (typeof(T) == typeof(TwinRover.Sim.Core.BoolMsg)) c.RegisterPublisher<RosMessageTypes.Std.BoolMsg>(topic, depth, latch);
            else if (typeof(T) == typeof(PoseStampedMsg)) c.RegisterPublisher<RosMessageTypes.Geometry.PoseStampedMsg>(topic, depth, latch);
            else if (typeof(T) == typeof(ImuMsg)) c.RegisterPublisher<RosMessageTypes.Sensor.ImuMsg>(topic, depth, latch);
            else if (typeof(T) == typeof(TofGridMsg)) c.RegisterPublisher<RosMessageTypes.TwinroverInterfaces.TofGridMsg>(topic, depth, latch);
            else if (typeof(T) == typeof(OdometryMsg)) c.RegisterPublisher<RosMessageTypes.Nav.OdometryMsg>(topic, depth, latch);
            else if (typeof(T) == typeof(JointStateMsg)) c.RegisterPublisher<RosMessageTypes.Sensor.JointStateMsg>(topic, depth, latch);
            else throw Unsupported(typeof(T));
        }

        public static Message ToRos(IRosMessage message)
        {
            switch (message)
            {
                case ClockMsg m:
                    return new RosMessageTypes.Rosgraph.ClockMsg(ToRosTime(m.Clock));
                case LaserScanMsg m:
                    return new RosMessageTypes.Sensor.LaserScanMsg(ToRosHeader(m.Header), m.AngleMin, m.AngleMax, m.AngleIncrement,
                        m.TimeIncrement, m.ScanTime, m.RangeMin, m.RangeMax, m.Ranges, m.Intensities);
                case TwistStampedMsg m:
                    return new RosMessageTypes.Geometry.TwistStampedMsg(ToRosHeader(m.Header),
                        new RosMessageTypes.Geometry.TwistMsg(ToRosVector(m.Linear), ToRosVector(m.Angular)));
                case PoseStampedMsg m:
                    return new RosMessageTypes.Geometry.PoseStampedMsg(ToRosHeader(m.Header), new RosMessageTypes.Geometry.PoseMsg(
                        new RosMessageTypes.Geometry.PointMsg(m.Position.X, m.Position.Y, m.Position.Z),
                        ToRosQuaternion(m.Orientation)));
                case ImuMsg m:
                    return new RosMessageTypes.Sensor.ImuMsg(ToRosHeader(m.Header), ToRosQuaternion(m.Orientation), m.OrientationCovariance,
                        ToRosVector(m.AngularVelocity), m.AngularVelocityCovariance,
                        ToRosVector(m.LinearAcceleration), m.LinearAccelerationCovariance);
                case TofGridMsg m:
                    return new RosMessageTypes.TwinroverInterfaces.TofGridMsg(ToRosHeader(m.Header), m.Rows, m.Cols, m.FovDeg, m.RangeMax,
                        m.Ranges, m.Status);
                case OdometryMsg m:
                    return new RosMessageTypes.Nav.OdometryMsg(ToRosHeader(m.Header), m.ChildFrameId ?? "",
                        new RosMessageTypes.Geometry.PoseWithCovarianceMsg(new RosMessageTypes.Geometry.PoseMsg(
                            new RosMessageTypes.Geometry.PointMsg(m.Position.X, m.Position.Y, m.Position.Z),
                            ToRosQuaternion(m.Orientation)), m.PoseCovariance),
                        new RosMessageTypes.Geometry.TwistWithCovarianceMsg(new RosMessageTypes.Geometry.TwistMsg(
                            ToRosVector(m.Linear), ToRosVector(m.Angular)), m.TwistCovariance));
                case JointStateMsg m:
                    return new RosMessageTypes.Sensor.JointStateMsg(ToRosHeader(m.Header), m.Name, m.Position, m.Velocity, m.Effort);
                case TwinRover.Sim.Core.BoolMsg m:
                    return new RosMessageTypes.Std.BoolMsg(m.Data);
                default:
                    throw Unsupported(message.GetType());
            }
        }

        public static void SubscribeOn<T>(ROSConnection c, string topic, Action<T> handler) where T : IRosMessage
        {
            if (typeof(T) == typeof(TwistStampedMsg))
                c.Subscribe<RosMessageTypes.Geometry.TwistStampedMsg>(topic, m => handler((T)(IRosMessage)FromRos(m)));
            else if (typeof(T) == typeof(ClockMsg))
                c.Subscribe<RosMessageTypes.Rosgraph.ClockMsg>(topic, m => handler((T)(IRosMessage)new ClockMsg { Clock = FromRosTime(m.clock) }));
            else throw Unsupported(typeof(T));
        }

        internal static TwistStampedMsg FromRos(RosMessageTypes.Geometry.TwistStampedMsg m) => new TwistStampedMsg
        {
            Header = new Header { Stamp = FromRosTime(m.header.stamp), FrameId = m.header.frame_id },
            Linear = new Vector3d(m.twist.linear.x, m.twist.linear.y, m.twist.linear.z),
            Angular = new Vector3d(m.twist.angular.x, m.twist.angular.y, m.twist.angular.z),
        };

        static TimeMsg ToRosTime(RosTime t) => new TimeMsg(t.Sec, t.Nanosec);
        static RosTime FromRosTime(TimeMsg t) => new RosTime(t.sec, t.nanosec);
        static HeaderMsg ToRosHeader(Header h) => new HeaderMsg(ToRosTime(h.Stamp), h.FrameId ?? "");
        static RosMessageTypes.Geometry.Vector3Msg ToRosVector(Vector3d v) => new RosMessageTypes.Geometry.Vector3Msg(v.X, v.Y, v.Z);
        static RosMessageTypes.Geometry.QuaternionMsg ToRosQuaternion(Quaterniond q) => new RosMessageTypes.Geometry.QuaternionMsg(q.X, q.Y, q.Z, q.W);

        static NotSupportedException Unsupported(Type t) =>
            new NotSupportedException($"{t.Name} has no ROS-TCP-Connector mapping yet; add one in MessageMap.cs");
    }
}
