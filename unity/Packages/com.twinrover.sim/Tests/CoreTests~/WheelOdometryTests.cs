using System;
using System.IO;
using Newtonsoft.Json.Linq;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Drive;
using Xunit;

public class WheelOdometryTests
{
    const double Track = 0.202, Radius = 0.050, Dt = 0.02;

    static WheelOdometry Model(double? counts = null) =>
        new WheelOdometry(new EncoderSettings { Track = Track, WheelRadius = Radius, CountsPerRev = counts });

    /// <summary>
    /// Drives the wheels at rim speeds left and right for the given steps,
    /// from t = 5 s, and returns the last messages. wrap feeds the angles
    /// wrapped to [-pi, pi], as an engine might report them.
    /// </summary>
    static (OdometryMsg odom, JointStateMsg joints, int published) Drive(
        WheelOdometry model, double left, double right, int steps, bool wrap = false)
    {
        var odom = new OdometryMsg();
        var joints = new JointStateMsg();
        var published = 0;
        for (var k = 0; k <= steps; k++)
        {
            double l = left / Radius * k * Dt, r = right / Radius * k * Dt;
            var angles = new[] { l, r, l, r };
            if (wrap) for (var i = 0; i < 4; i++) angles[i] = Math.IEEERemainder(angles[i], 2 * Math.PI);
            if (model.Step(5 + k * Dt, angles, odom, joints)) published++;
        }
        return (odom, joints, published);
    }

    static void Near(double expected, double actual, double tol = 1e-9) =>
        Assert.True(Math.Abs(expected - actual) <= tol, $"expected {expected}, got {actual}");

    [Fact]
    public void DrivesStraight()
    {
        var model = Model();
        var (odom, joints, published) = Drive(model, 0.4, 0.4, 100);
        Assert.Equal(100, published);
        Near(0.8, model.X);
        Near(0, model.Y);
        Near(0, model.Yaw);
        Near(0.4, odom.Linear.X);
        Near(0, odom.Angular.Z);
        Assert.All(joints.Velocity, v => Near(0.4 / Radius, v));
        Assert.All(joints.Position, p => Near(0.8 / Radius, p));
    }

    [Fact]
    public void SpinsInPlace()
    {
        var model = Model();
        // 1 rad/s: each side's rim moves at track / 2 per second.
        var (odom, _, _) = Drive(model, -Track / 2, Track / 2, 50);
        Near(1.0, model.Yaw);
        Near(0, model.X);
        Near(0, model.Y);
        Near(0, odom.Linear.X);
        Near(1.0, odom.Angular.Z);
        Near(Math.Sin(0.5), odom.Orientation.Z);
        Near(Math.Cos(0.5), odom.Orientation.W);
    }

    [Fact]
    public void FollowsAnArc()
    {
        // 0.3 m/s and 0.5 rad/s for pi s: half a circle of radius 0.6 m, counterclockwise.
        const double v = 0.3, w = 0.5;
        var model = Model();
        var steps = (int)Math.Round(Math.PI / Dt);
        Drive(model, v - w * Track / 2, v + w * Track / 2, steps);
        var t = steps * Dt;
        Near(v / w * Math.Sin(w * t), model.X, 1e-4);
        Near(v / w * (1 - Math.Cos(w * t)), model.Y, 1e-4);
        Near(Math.IEEERemainder(w * t, 2 * Math.PI), model.Yaw);
    }

    [Fact]
    public void WrappedAnglesGiveTheSameResult()
    {
        // 10 m at 0.6 m/s turns each wheel about 32 times.
        var exact = Model();
        var wrapped = Model();
        var a = Drive(exact, 0.6, 0.5, 834);
        var b = Drive(wrapped, 0.6, 0.5, 834, wrap: true);
        Near(exact.X, wrapped.X, 1e-6);
        Near(exact.Y, wrapped.Y, 1e-6);
        Near(exact.Yaw, wrapped.Yaw, 1e-6);
        for (var i = 0; i < 4; i++) Near(a.joints.Position[i], b.joints.Position[i], 1e-6);
        Assert.True(b.joints.Position[0] > 2 * Math.PI * 30);
    }

    [Fact]
    public void RoundsDownToWholeCounts()
    {
        var model = Model(counts: 100);
        var step = 2 * Math.PI / 100;
        var odom = new OdometryMsg();
        var joints = new JointStateMsg();
        model.Step(0, new double[4], odom, joints);
        Assert.True(model.Step(0.02, new[] { 0.9 * step, 0, 0, 0 }, odom, joints));
        Near(0, joints.Position[0]);
        Near(0, joints.Velocity[0]);
        model.Step(0.04, new[] { 1.1 * step, -0.1 * step, 0, 0 }, odom, joints);
        Near(step, joints.Position[0]);
        Near(step / 0.02, joints.Velocity[0]);
        Near(-step, joints.Position[1]);   // a small turn back reads one count back
    }

    [Fact]
    public void WaitsForATimeStep()
    {
        var model = Model();
        var odom = new OdometryMsg();
        var joints = new JointStateMsg();
        Assert.False(model.Step(1.0, new double[4], odom, joints));
        Assert.Null(odom.ChildFrameId);
        Assert.True(model.Step(1.02, new[] { 1.0, 1.0, 1.0, 1.0 }, odom, joints));
        Near(Radius, model.X);
        // Time going back, or a repeated step, starts again from the new angles without moving the pose.
        Assert.False(model.Step(0.5, new[] { 9.0, 9.0, 9.0, 9.0 }, odom, joints));
        Assert.True(model.Step(0.52, new[] { 9.0, 9.0, 9.0, 9.0 }, odom, joints));
        Near(Radius, model.X);
        Near(0, odom.Linear.X);
        model.Reset();
        Assert.False(model.Step(0.54, new[] { 5.0, 5.0, 5.0, 5.0 }, odom, joints));
        Assert.True(model.Step(0.56, new[] { 5.0, 5.0, 5.0, 5.0 }, odom, joints));
        Near(Radius, model.X);
        Assert.All(joints.Position, p => Near(1.0, p));
    }

    [Fact]
    public void FillsTheContractFields()
    {
        var (odom, joints, _) = Drive(Model(), 0.2, 0.2, 3);
        Assert.Equal("nav_msgs/Odometry", odom.RosType);
        Assert.Equal("odom", odom.Header.FrameId);
        Assert.Equal("base_footprint", odom.ChildFrameId);
        Assert.Equal(RosTime.FromSeconds(5.06), odom.Header.Stamp);
        Assert.Equal(odom.Header.Stamp, joints.Header.Stamp);
        Assert.Equal("sensor_msgs/JointState", joints.RosType);
        Assert.Equal(new[] { "front_left_wheel_joint", "front_right_wheel_joint", "rear_left_wheel_joint", "rear_right_wheel_joint" },
                     joints.Name);
        Assert.Empty(joints.Effort);
        // The EKF reads vx and the yaw rate. Every variance is above 0, or the EKF trusts it completely.
        for (var i = 0; i < 6; i++)
        {
            Assert.True(odom.PoseCovariance[i * 7] > 0);
            Assert.True(odom.TwistCovariance[i * 7] > 0);
        }
        Near(0.03 * 0.03, odom.TwistCovariance[0]);
        Near(1e3, odom.TwistCovariance[7]);   // vy: the wheels don't see sideways slip
        Near(1e3, odom.TwistCovariance[14]);
        Near(0.1 * 0.1, odom.TwistCovariance[35]);
        Near(0.1 * 0.1, odom.PoseCovariance[0]);
        Near(0.2 * 0.2, odom.PoseCovariance[35]);
    }

    [Fact]
    public void AveragesEachSidesTwoWheels()
    {
        // Rear-left stalled: the left side moves at half the front-left's speed.
        double fl = 0.4, fr = 0.5, rl = 0.0, rr = 0.3;   // rim speeds, m/s
        var model = Model();
        var odom = new OdometryMsg();
        var joints = new JointStateMsg();
        const int steps = 10;
        for (var k = 0; k <= steps; k++)
        {
            var angles = new[] { fl, fr, rl, rr };
            for (var i = 0; i < 4; i++) angles[i] = angles[i] / Radius * k * Dt;
            model.Step(k * Dt, angles, odom, joints);
        }
        double left = (fl + rl) / 2, right = (fr + rr) / 2;
        Near((left + right) / 2, odom.Linear.X);
        Near((right - left) / Track, odom.Angular.Z);
        Near((right - left) / Track * steps * Dt, model.Yaw);
        var expected = new[] { fl, fr, rl, rr };
        for (var i = 0; i < 4; i++)
        {
            Near(expected[i] / Radius, joints.Velocity[i]);
            Near(expected[i] / Radius * steps * Dt, joints.Position[i]);
        }
    }

    [Theory]
    [InlineData(0.0, 0.05, 100.0)]
    [InlineData(0.202, 0.0, 100.0)]
    [InlineData(0.202, 0.05, 0.0)]
    [InlineData(0.202, 0.05, -100.0)]
    [InlineData(double.PositiveInfinity, 0.05, 100.0)]
    public void RejectsBadSettings(double track, double radius, double counts)
    {
        var s = new EncoderSettings { Track = track, WheelRadius = radius, CountsPerRev = counts };
        Assert.Throws<ArgumentException>(() => new WheelOdometry(s));
    }

    [Fact]
    public void RejectsAStdThatIsntAbove0()
    {
        Assert.Throws<ArgumentException>(() => new WheelOdometry(new EncoderSettings { SpeedStd = 0 }));
        Assert.Throws<ArgumentException>(() => new WheelOdometry(new EncoderSettings { YawRateStd = -0.1 }));
        Assert.Throws<ArgumentException>(() => new WheelOdometry(new EncoderSettings { PositionStd = 0 }));
        Assert.Throws<ArgumentException>(() => new WheelOdometry(new EncoderSettings { YawStd = double.NaN }));
    }

    [Fact]
    public void NeedsFourAngles() =>
        Assert.Throws<ArgumentException>(() => Model().Step(0, new double[2], new OdometryMsg(), new JointStateMsg()));

    static JObject V1() =>
        JObject.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", "twinrover_v1.json")));

    [Fact]
    public void BuildsFromAProfile()
    {
        var s = EncoderSettings.FromProfile(RobotProfile.FromJson(V1().ToString()));
        Near(Track, s.Track);
        Near(Radius, s.WheelRadius);
        Assert.Null(s.CountsPerRev);

        var o = V1();
        o["drive"]["encoder_counts_per_wheel_rev"] = 1440.5;
        Near(1440.5, EncoderSettings.FromProfile(RobotProfile.FromJson(o.ToString())).CountsPerRev.Value);
    }

    [Theory]
    [InlineData(0.0)]
    [InlineData(-12.0)]
    public void RejectsABadCount(double counts)
    {
        var o = V1();
        o["drive"]["encoder_counts_per_wheel_rev"] = counts;
        var e = Assert.Throws<ProfileException>(() => EncoderSettings.FromProfile(RobotProfile.FromJson(o.ToString())));
        Assert.Contains("drive.encoder_counts_per_wheel_rev", e.Message);
    }
}
