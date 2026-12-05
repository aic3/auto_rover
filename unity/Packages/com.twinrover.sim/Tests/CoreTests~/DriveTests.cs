using System;
using System.IO;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Drive;
using Xunit;

public class StaleCommandFilterTests
{
    static readonly RosTime Now = RosTime.FromSeconds(100.0);
    readonly StaleCommandFilter filter = new StaleCommandFilter(0.3);

    [Theory]
    [InlineData(99.9, CommandVerdict.Use)]
    [InlineData(99.7, CommandVerdict.Use)]          // exactly at the limit
    [InlineData(99.6, CommandVerdict.DropTooOld)]
    [InlineData(100.05, CommandVerdict.Use)]        // a little ahead is clock jitter
    [InlineData(100.1, CommandVerdict.Use)]         // exactly at the future limit
    [InlineData(100.2, CommandVerdict.DropFromFuture)]
    public void ChecksTheAgeBothWays(double stamp, CommandVerdict expected) =>
        Assert.Equal(expected, filter.Check(RosTime.FromSeconds(stamp), Now));

    [Fact]
    public void TheLimitIsExactAtWallClockTimes()
    {
        // At wall-clock times a difference of doubles can't tell 0.3 s from 0.3 s + 0.2 µs.
        var now = new RosTime(1_800_000_000, 300_000_000);
        Assert.Equal(CommandVerdict.Use, filter.Check(new RosTime(1_800_000_000, 0), now));
        Assert.Equal(CommandVerdict.DropTooOld, filter.Check(new RosTime(1_799_999_999, 999_999_999), now));
        Assert.Equal(CommandVerdict.DropFromFuture, filter.Check(new RosTime(1_800_000_000, 400_000_001), now));
        Assert.Equal(CommandVerdict.Use, filter.Check(new RosTime(1_800_000_000, 400_000_000), now));
    }

    [Fact]
    public void HandlesNegativeSeconds()
    {
        // ROS time before the epoch: -0.5 s is Sec = -1, Nanosec = 500_000_000.
        var now = new RosTime(0, 100_000_000);
        Assert.Equal(CommandVerdict.Use, filter.Check(new RosTime(-1, 900_000_000), now));
        Assert.Equal(CommandVerdict.Use, filter.Check(new RosTime(-1, 800_000_000), now));        // exactly 0.3 s old
        Assert.Equal(CommandVerdict.DropTooOld, filter.Check(new RosTime(-1, 799_999_999), now));
        Assert.Equal(CommandVerdict.DropTooOld, filter.Check(new RosTime(-1, 500_000_000), now));
    }

    [Fact]
    public void ZeroStampMeansNow()
    {
        Assert.Equal(CommandVerdict.UseZeroStamp, filter.Check(new RosTime(0, 0), Now));
        Assert.True(StaleCommandFilter.IsUsable(CommandVerdict.UseZeroStamp));
    }

    [Fact]
    public void WallClockStampAgainstSimTimeIsDropped() =>
        // A source left on the wall clock stamps about 1.8e9 s, and the sim is at 100 s.
        Assert.Equal(CommandVerdict.DropFromFuture, filter.Check(new RosTime(1_800_000_000, 0), Now));

    [Fact]
    public void RejectsANonPositiveLimit() =>
        Assert.Throws<ArgumentOutOfRangeException>(() => new StaleCommandFilter(0));
}

public class SkidSteerTests
{
    readonly SkidSteer drive = new SkidSteer(track: 0.2, wheelRadius: 0.05, maxSpeed: 0.6, maxYawRate: 2.0);

    [Fact]
    public void StraightAndTurnInPlace()
    {
        var straight = drive.ToWheels(0.4, 0);
        Assert.Equal((0.4, 0.4), (straight.Left, straight.Right));
        var spin = drive.ToWheels(0, 1.0);           // counterclockwise: right wheel forward
        Assert.Equal(-0.1, spin.Left, 9);
        Assert.Equal(0.1, spin.Right, 9);
        Assert.Equal(2.0, drive.WheelRate(0.1), 9);
    }

    [Fact]
    public void CapsAtTheProfileLimits()
    {
        var (v, yaw) = drive.FromWheels(drive.ToWheels(5.0, -10.0));
        Assert.Equal(0.6, v, 9);
        Assert.Equal(-2.0, yaw, 9);
    }

    [Theory]
    [InlineData(double.NaN, 1.0)]
    [InlineData(0.3, double.NaN)]
    [InlineData(double.PositiveInfinity, 0.0)]
    [InlineData(0.0, double.NegativeInfinity)]
    public void ANonFiniteCommandStops(double linear, double angular)
    {
        var w = drive.ToWheels(linear, angular);
        Assert.Equal((0.0, 0.0), (w.Left, w.Right));
    }

    [Fact]
    public void FromWheelsInvertsToWheels()
    {
        var (v, yaw) = drive.FromWheels(drive.ToWheels(0.25, -0.7));
        Assert.Equal(0.25, v, 9);
        Assert.Equal(-0.7, yaw, 9);
    }

    [Fact]
    public void BuildsFromAProfile()
    {
        var json = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", "twinrover_v1.json"));
        var d = SkidSteer.FromProfile(RobotProfile.FromJson(json));
        Assert.Equal(0.202, d.Track, 9);
        Assert.Equal(0.6, d.MaxSpeed, 9);
    }

    [Fact]
    public void TheConstructorNamesABadParameter()
    {
        var e = Assert.Throws<ArgumentOutOfRangeException>(() => new SkidSteer(0.2, 0.05, double.PositiveInfinity, 2.0));
        Assert.Equal("maxSpeed", e.ParamName);
        Assert.Equal("wheelRadius", Assert.Throws<ArgumentOutOfRangeException>(() => new SkidSteer(0.2, 0, 0.6, 2.0)).ParamName);
    }

    [Theory]
    [InlineData("geometry", "track")]
    [InlineData("geometry", "wheel_radius")]
    [InlineData("drive", "max_speed")]
    [InlineData("drive", "max_yaw_rate")]
    public void AMissingDriveKeyNamesTheKey(string block, string key)
    {
        var json = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", "twinrover_v1.json"));
        var o = Newtonsoft.Json.Linq.JObject.Parse(json);
        ((Newtonsoft.Json.Linq.JObject)o[block]!).Remove(key);
        var e = Assert.Throws<ProfileException>(() => SkidSteer.FromProfile(RobotProfile.FromJson(o.ToString())));
        Assert.Contains($"{block}.{key}", e.Message);
    }
}
