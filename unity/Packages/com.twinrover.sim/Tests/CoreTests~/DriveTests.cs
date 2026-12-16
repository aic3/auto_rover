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
    [InlineData(0.6, 2.0)]
    [InlineData(-0.6, 2.0)]
    [InlineData(0.6, -2.0)]
    [InlineData(-0.6, -2.0)]
    public void TheWheelCapKeepsTheTurnRadius(double linear, double angular)
    {
        // The v1 numbers: 0.202 m track, 0.65 m/s cap. Uncapped, the outer wheel needs 0.802 m/s.
        var capped = new SkidSteer(0.202, 0.05, 0.6, 2.0, maxWheelSpeed: 0.65);
        var w = capped.ToWheels(linear, angular);
        Assert.Equal(0.65, Math.Max(Math.Abs(w.Left), Math.Abs(w.Right)), 9);
        var (v, yaw) = capped.FromWheels(w);
        Assert.Equal(linear / angular, v / yaw, 9);   // same radius
        Assert.Equal(0.6 * 0.65 / 0.802, Math.Abs(v), 9);
    }

    [Fact]
    public void TheWheelCapLeavesSlowerCommandsAlone()
    {
        var capped = new SkidSteer(0.202, 0.05, 0.6, 2.0, maxWheelSpeed: 0.65);
        var straight = capped.ToWheels(0.6, 0);
        Assert.Equal((0.6, 0.6), (straight.Left, straight.Right));
        var w = capped.ToWheels(0.4, 1.0);         // the outer wheel needs 0.501 m/s
        Assert.Equal(0.299, w.Left, 9);
        Assert.Equal(0.501, w.Right, 9);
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
        Assert.Equal(0.65, d.MaxWheelSpeed, 9);
    }

    [Fact]
    public void TheConstructorNamesABadParameter()
    {
        var e = Assert.Throws<ArgumentOutOfRangeException>(() => new SkidSteer(0.2, 0.05, double.PositiveInfinity, 2.0));
        Assert.Equal("maxSpeed", e.ParamName);
        Assert.Equal("wheelRadius", Assert.Throws<ArgumentOutOfRangeException>(() => new SkidSteer(0.2, 0, 0.6, 2.0)).ParamName);
        Assert.Equal("maxWheelSpeed", Assert.Throws<ArgumentOutOfRangeException>(() => new SkidSteer(0.2, 0.05, 0.6, 2.0, 0)).ParamName);
        Assert.Equal("maxWheelSpeed", Assert.Throws<ArgumentOutOfRangeException>(() => new SkidSteer(0.2, 0.05, 0.6, 2.0, double.NaN)).ParamName);
    }

    [Theory]
    [InlineData("geometry", "track")]
    [InlineData("geometry", "wheel_radius")]
    [InlineData("drive", "max_speed")]
    [InlineData("drive", "max_yaw_rate")]
    [InlineData("drive", "max_wheel_speed")]
    public void AMissingDriveKeyNamesTheKey(string block, string key)
    {
        var json = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", "twinrover_v1.json"));
        var o = Newtonsoft.Json.Linq.JObject.Parse(json);
        ((Newtonsoft.Json.Linq.JObject)o[block]!).Remove(key);
        var e = Assert.Throws<ProfileException>(() => SkidSteer.FromProfile(RobotProfile.FromJson(o.ToString())));
        Assert.Contains($"{block}.{key}", e.Message);
    }
}

public class DriveCommandTests
{
    // Track 0.2 m, wheel radius 0.05 m: 0.5 m/s straight is 10 rad/s on every wheel.
    readonly DriveCommand command = new DriveCommand(new SkidSteer(0.2, 0.05, 1.0, 3.0));

    static TwistStampedMsg Cmd(double stamp, double linear, double angular = 0) => new TwistStampedMsg
    {
        Header = new Header { Stamp = stamp == 0 ? new RosTime(0, 0) : RosTime.FromSeconds(stamp) },
        Linear = new Vector3d { X = linear },
        Angular = new Vector3d { Z = angular },
    };

    static RosTime T(double seconds) => RosTime.FromSeconds(seconds);

    [Fact]
    public void StandsStillBeforeTheFirstCommand() =>
        Assert.Equal(0.0, command.WheelRates(T(100)).Left);

    [Fact]
    public void TurnsACommandIntoWheelRates()
    {
        Assert.Equal(CommandVerdict.Use, command.Accept(Cmd(100, 0.5), T(100)));
        var rates = command.WheelRates(T(100.1));
        Assert.Equal(10.0, rates.Left, 9);
        Assert.Equal(10.0, rates.Right, 9);

        command.Accept(Cmd(100.2, 0, 1.0), T(100.2));   // turn left in place: right wheels forward
        rates = command.WheelRates(T(100.2));
        Assert.Equal(-2.0, rates.Left, 9);
        Assert.Equal(2.0, rates.Right, 9);
    }

    [Fact]
    public void UsesAZeroStamp()
    {
        Assert.Equal(CommandVerdict.UseZeroStamp, command.Accept(Cmd(0, 0.5), T(100)));
        Assert.Equal(10.0, command.WheelRates(T(100)).Left, 9);
    }

    [Fact]
    public void StopsJustAfterTheArrivalTimeout()
    {
        command.Accept(Cmd(100, 0.5), T(100));
        Assert.Equal(10.0, command.WheelRates(T(100.5)).Left, 9);           // exactly 0.5 s: still driving
        Assert.Equal(0.0, command.WheelRates(new RosTime(100, 500_000_001)).Left);
    }

    [Theory]
    [InlineData(99.0)]    // too old
    [InlineData(101.0)]   // from the future
    public void ADroppedCommandNeitherDrivesNorResetsTheTimer(double stamp)
    {
        command.Accept(Cmd(100, 0.5), T(100));
        Assert.False(StaleCommandFilter.IsUsable(command.Accept(Cmd(stamp, -0.5), T(100.4))));
        Assert.Equal(10.0, command.WheelRates(T(100.4)).Left, 9);         // the old command still holds
        Assert.Equal(0.0, command.WheelRates(T(100.6)).Left);             // and still times out at 100.5
    }

    [Fact]
    public void RejectsANonPositiveTimeout() =>
        Assert.Throws<ArgumentOutOfRangeException>(() => new DriveCommand(new SkidSteer(0.2, 0.05, 1, 3), null, 0));

    static Newtonsoft.Json.Linq.JObject V1() => Newtonsoft.Json.Linq.JObject.Parse(
        File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", "twinrover_v1.json")));

    [Fact]
    public void FromProfileTakesTheWatchdogTimeout()
    {
        var c = DriveCommand.FromProfile(RobotProfile.FromJson(V1().ToString()));
        Assert.Equal(0.5, c.ArrivalTimeout, 9);
        c.Accept(Cmd(99.9, 0.5, 0), T(100));
        Assert.Equal(10.0, c.WheelRates(T(100.5)).Left, 9);
        Assert.Equal(0.0, c.WheelRates(T(100.51)).Left);
    }

    [Fact]
    public void FromProfileFollowsAChangedTimeout()
    {
        var o = V1();
        o["drive"]!["cmd_timeout_s"] = 0.2;
        var c = DriveCommand.FromProfile(RobotProfile.FromJson(o.ToString()));
        c.Accept(Cmd(100, 0.5, 0), T(100));
        Assert.Equal(0.0, c.WheelRates(T(100.21)).Left);
    }

    [Theory]
    [InlineData(null)]
    [InlineData(0.0)]
    [InlineData(-0.5)]
    public void FromProfileNamesAMissingOrBadTimeout(double? timeout)
    {
        var o = V1();
        var d = (Newtonsoft.Json.Linq.JObject)o["drive"]!;
        if (timeout == null) d.Remove("cmd_timeout_s"); else d["cmd_timeout_s"] = timeout.Value;
        var e = Assert.Throws<ProfileException>(() => DriveCommand.FromProfile(RobotProfile.FromJson(o.ToString())));
        Assert.Contains("drive.cmd_timeout_s", e.Message);
    }
}

public class WheelHoldTests
{
    static readonly WheelHoldDrive Free = new WheelHoldDrive(0, 0);

    [Theory]
    [InlineData(2.0)]
    [InlineData(-2.0)]   // SetRate passes reverse commands as negative rates
    public void ATurningCommandLetsTheWheelGo(double target)
    {
        var held = new WheelHoldDrive(WheelHold.Stiffness, 30);
        var next = WheelHold.Next(held, target, 1.0, 0.0);
        Assert.Equal(0, next.Stiffness);
        Assert.Equal(30, next.TargetDegrees);   // kept, unused until the next stop
    }

    [Fact]
    public void AStoppingWheelIsNotHeldAndTheHoldAngleFollowsIt()
    {
        var next = WheelHold.Next(Free, 0, Math.PI / 2, 1.0);
        Assert.False(next.Holding);
        Assert.Equal(90, next.TargetDegrees, 9);
        next = WheelHold.Next(next, 0, Math.PI, 0.5);
        Assert.False(next.Holding);
        Assert.Equal(180, next.TargetDegrees, 9);
    }

    [Theory]
    [InlineData(0.0, true)]
    [InlineData(0.049, true)]
    [InlineData(-0.049, true)]
    [InlineData(0.05, false)]    // the threshold itself still turns freely
    [InlineData(-0.06, false)]
    public void HoldsOnceTheWheelHasNearlyStopped(double speed, bool holds)
    {
        var next = WheelHold.Next(Free, 0, 1.0, speed);
        Assert.Equal(holds, next.Holding);
        Assert.Equal(holds ? WheelHold.Stiffness : 0, next.Stiffness);
        Assert.Equal(1.0 * 180 / Math.PI, next.TargetDegrees, 9);
    }

    [Fact]
    public void AHeldWheelKeepsTheAngleItStoppedAt()
    {
        var held = WheelHold.Next(Free, 0, 1.0, 0.0);
        // Pushed off its angle, the wheel isn't re-held somewhere new: the spring pulls it back.
        var next = WheelHold.Next(held, 0, 1.2, 0.3);
        Assert.Equal(held.Stiffness, next.Stiffness);
        Assert.Equal(held.TargetDegrees, next.TargetDegrees);
    }

    [Fact]
    public void AStopAfterAHoldTakesTheNewAngle()
    {
        var held = WheelHold.Next(Free, 0, 1.0, 0.0);
        var driving = WheelHold.Next(held, 3.0, 4.0, 3.0);
        var stopped = WheelHold.Next(driving, 0, 6.0, 0.01);
        Assert.True(stopped.Holding);
        Assert.Equal(6.0 * 180 / Math.PI, stopped.TargetDegrees, 9);
    }
}
