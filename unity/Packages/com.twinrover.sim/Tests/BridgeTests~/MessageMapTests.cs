using System;
using System.Linq;
using TwinRover.Sim.Bridge;
using TwinRover.Sim.Core;
using Unity.Robotics.ROSTCPConnector.MessageGeneration;
using Xunit;
using Ros = RosMessageTypes;

// Each test fills a Core message with values that all differ, converts it, and
// checks every field of the connector's message. A swapped constructor
// argument in MessageMap.ToRos then fails.
public class MessageMapTests
{
    static readonly Header Head = new Header { Stamp = new RosTime(12, 345), FrameId = "frame_a" };

    static void SameHeader(Ros.Std.HeaderMsg h)
    {
        Assert.Equal(12, h.stamp.sec);
        Assert.Equal(345u, h.stamp.nanosec);
        Assert.Equal("frame_a", h.frame_id);
    }

    static void Same(Vector3d expected, Ros.Geometry.Vector3Msg actual) =>
        Assert.Equal(new[] { expected.X, expected.Y, expected.Z }, new[] { actual.x, actual.y, actual.z });

    static void Same(Quaterniond expected, Ros.Geometry.QuaternionMsg actual) =>
        Assert.Equal(new[] { expected.X, expected.Y, expected.Z, expected.W }, new[] { actual.x, actual.y, actual.z, actual.w });

    static double[] Count(int n, double from) => Enumerable.Range(0, n).Select(i => from + i).ToArray();

    [Fact]
    public void EveryCoreMessageHasAConnectorTypeWithTheSameName()
    {
        var types = typeof(IRosMessage).Assembly.GetTypes()
            .Where(t => typeof(IRosMessage).IsAssignableFrom(t) && !t.IsInterface && !t.IsAbstract).ToList();
        Assert.Equal(9, types.Count);
        foreach (var t in types)
        {
            var core = (IRosMessage)Activator.CreateInstance(t);
            var ros = MessageMap.ToRos(core);
            Assert.Equal(core.RosType, ros.RosMessageName);
            // The connector throws on a null string, so a default message must serialize.
            new MessageSerializer().SerializeMessage(ros);
        }
    }

    [Fact]
    public void Clock()
    {
        var m = (Ros.Rosgraph.ClockMsg)MessageMap.ToRos(new ClockMsg { Clock = new RosTime(7, 8) });
        Assert.Equal(7, m.clock.sec);
        Assert.Equal(8u, m.clock.nanosec);
    }

    [Fact]
    public void LaserScan()
    {
        var core = new LaserScanMsg
        {
            Header = Head, AngleMin = 1, AngleMax = 2, AngleIncrement = 3, TimeIncrement = 4,
            ScanTime = 5, RangeMin = 6, RangeMax = 7, Ranges = new[] { 8f, 9f }, Intensities = new[] { 10f },
        };
        var m = (Ros.Sensor.LaserScanMsg)MessageMap.ToRos(core);
        SameHeader(m.header);
        Assert.Equal(new float[] { 1, 2, 3, 4, 5, 6, 7 },
                     new[] { m.angle_min, m.angle_max, m.angle_increment, m.time_increment, m.scan_time, m.range_min, m.range_max });
        Assert.Equal(core.Ranges, m.ranges);
        Assert.Equal(core.Intensities, m.intensities);
    }

    [Fact]
    public void TwistStamped()
    {
        var core = new TwistStampedMsg { Header = Head, Linear = new Vector3d(1, 2, 3), Angular = new Vector3d(4, 5, 6) };
        var m = (Ros.Geometry.TwistStampedMsg)MessageMap.ToRos(core);
        SameHeader(m.header);
        Same(core.Linear, m.twist.linear);
        Same(core.Angular, m.twist.angular);
    }

    [Fact]
    public void PoseStamped()
    {
        var core = new PoseStampedMsg { Header = Head, Position = new Vector3d(1, 2, 3), Orientation = new Quaterniond(4, 5, 6, 7) };
        var m = (Ros.Geometry.PoseStampedMsg)MessageMap.ToRos(core);
        SameHeader(m.header);
        Assert.Equal(new double[] { 1, 2, 3 }, new[] { m.pose.position.x, m.pose.position.y, m.pose.position.z });
        Same(core.Orientation, m.pose.orientation);
    }

    [Fact]
    public void Imu()
    {
        var core = new ImuMsg
        {
            Header = Head, Orientation = new Quaterniond(1, 2, 3, 4), OrientationCovariance = Count(9, 10),
            AngularVelocity = new Vector3d(20, 21, 22), AngularVelocityCovariance = Count(9, 30),
            LinearAcceleration = new Vector3d(40, 41, 42), LinearAccelerationCovariance = Count(9, 50),
        };
        var m = (Ros.Sensor.ImuMsg)MessageMap.ToRos(core);
        SameHeader(m.header);
        Same(core.Orientation, m.orientation);
        Assert.Equal(core.OrientationCovariance, m.orientation_covariance);
        Same(core.AngularVelocity, m.angular_velocity);
        Assert.Equal(core.AngularVelocityCovariance, m.angular_velocity_covariance);
        Same(core.LinearAcceleration, m.linear_acceleration);
        Assert.Equal(core.LinearAccelerationCovariance, m.linear_acceleration_covariance);
    }

    [Fact]
    public void TofGrid()
    {
        var core = new TofGridMsg { Header = Head, Rows = 2, Cols = 3, FovDeg = 45, RangeMax = 4, Ranges = new[] { 1f, 2f }, Status = new byte[] { 0, 255 } };
        var m = (Ros.TwinroverInterfaces.TofGridMsg)MessageMap.ToRos(core);
        SameHeader(m.header);
        Assert.Equal((byte)2, m.rows);
        Assert.Equal((byte)3, m.cols);
        Assert.Equal(45f, m.fov_deg);
        Assert.Equal(4f, m.range_max);
        Assert.Equal(core.Ranges, m.ranges);
        Assert.Equal(core.Status, m.status);
    }

    [Fact]
    public void Odometry()
    {
        var core = new OdometryMsg
        {
            Header = Head, ChildFrameId = "frame_b", Position = new Vector3d(1, 2, 3), Orientation = new Quaterniond(4, 5, 6, 7),
            PoseCovariance = Count(36, 100), Linear = new Vector3d(8, 9, 10), Angular = new Vector3d(11, 12, 13),
            TwistCovariance = Count(36, 200),
        };
        var m = (Ros.Nav.OdometryMsg)MessageMap.ToRos(core);
        SameHeader(m.header);
        Assert.Equal("frame_b", m.child_frame_id);
        Assert.Equal(new double[] { 1, 2, 3 }, new[] { m.pose.pose.position.x, m.pose.pose.position.y, m.pose.pose.position.z });
        Same(core.Orientation, m.pose.pose.orientation);
        Assert.Equal(core.PoseCovariance, m.pose.covariance);
        Same(core.Linear, m.twist.twist.linear);
        Same(core.Angular, m.twist.twist.angular);
        Assert.Equal(core.TwistCovariance, m.twist.covariance);
    }

    [Fact]
    public void JointState()
    {
        var core = new JointStateMsg { Header = Head, Name = new[] { "a", "b" }, Position = new double[] { 1, 2 }, Velocity = new double[] { 3, 4 }, Effort = new double[] { 5 } };
        var m = (Ros.Sensor.JointStateMsg)MessageMap.ToRos(core);
        SameHeader(m.header);
        Assert.Equal(core.Name, m.name);
        Assert.Equal(core.Position, m.position);
        Assert.Equal(core.Velocity, m.velocity);
        Assert.Equal(core.Effort, m.effort);
    }

    [Fact]
    public void TwistStampedFromRos()
    {
        var ros = new Ros.Geometry.TwistStampedMsg(
            new Ros.Std.HeaderMsg(new Ros.BuiltinInterfaces.TimeMsg(12, 345), "frame_a"),
            new Ros.Geometry.TwistMsg(new Ros.Geometry.Vector3Msg(1, 2, 3), new Ros.Geometry.Vector3Msg(4, 5, 6)));
        var core = MessageMap.FromRos(ros);
        Assert.Equal(new RosTime(12, 345), core.Header.Stamp);
        Assert.Equal("frame_a", core.Header.FrameId);
        Assert.Equal(new double[] { 1, 2, 3 }, new[] { core.Linear.X, core.Linear.Y, core.Linear.Z });
        Assert.Equal(new double[] { 4, 5, 6 }, new[] { core.Angular.X, core.Angular.Y, core.Angular.Z });
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void Bool(bool value) =>
        Assert.Equal(value, ((Ros.Std.BoolMsg)MessageMap.ToRos(new BoolMsg { Data = value })).data);
}
