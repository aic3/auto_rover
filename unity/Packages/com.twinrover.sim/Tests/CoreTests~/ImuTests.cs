using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Sensors;
using Xunit;

public class ImuTests
{
    const double G = 9.81;
    static readonly Vector3d Gravity = new Vector3d(0, 0, -G);

    static ImuModel Model(double rateHz = 100) => new ImuModel(new ImuSettings { RateHz = rateHz }, Gravity);

    static Quaterniond Yaw(double a) => RosFrames.FromYaw(a);
    static Quaterniond Pitch(double a) => new Quaterniond(0, Math.Sin(a / 2), 0, Math.Cos(a / 2));

    /// <summary>
    /// Steps a body the way a semi-implicit Euler engine does: velocity first,
    /// then position, with constant acceleration (world frame) and yaw rate.
    /// Feeds every pose to the model and returns all samples.
    /// </summary>
    static List<ImuSample> Run(ImuModel model, int steps, double dt = 0.02, Vector3d accel = default,
                               double yawRate = 0, Quaterniond? start = null)
    {
        var output = new List<ImuSample>();
        var p = new Vector3d(1, 2, 0.05);
        var v = new Vector3d(0.3, 0, 0);
        var q0 = start ?? Quaterniond.Identity;
        for (var k = 0; k < steps; k++)
        {
            if (k > 0)
            {
                v = new Vector3d(v.X + accel.X * dt, v.Y + accel.Y * dt, v.Z + accel.Z * dt);
                p = new Vector3d(p.X + v.X * dt, p.Y + v.Y * dt, p.Z + v.Z * dt);
            }
            var t = 3 + k * dt;   // not starting at 0, as a scene that has run a while
            model.Step(t, p, Compose(Yaw(yawRate * k * dt), q0), output);
        }
        return output;
    }

    static Quaterniond Compose(Quaterniond a, Quaterniond b) => new Quaterniond(
        a.W * b.X + a.X * b.W + a.Y * b.Z - a.Z * b.Y,
        a.W * b.Y - a.X * b.Z + a.Y * b.W + a.Z * b.X,
        a.W * b.Z + a.X * b.Y - a.Y * b.X + a.Z * b.W,
        a.W * b.W - a.X * b.X - a.Y * b.Y - a.Z * b.Z);

    static void Near(double expected, double actual, double tol = 1e-6) =>
        Assert.True(Math.Abs(expected - actual) <= tol, $"expected {expected}, got {actual}");

    static void Near(Vector3d expected, Vector3d actual, double tol = 1e-6)
    {
        Near(expected.X, actual.X, tol);
        Near(expected.Y, actual.Y, tol);
        Near(expected.Z, actual.Z, tol);
    }

    [Fact]
    public void SettingsComeFromTheProfile()
    {
        var profile = RobotProfile.FromJson(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", "twinrover_v1.json")));
        Assert.Equal(100, ImuSettings.FromSpec(profile.Sensors["imu"]).RateHz);
    }

    [Theory]
    [InlineData("{\"rate_hz\": 0}")]
    [InlineData("{\"rate_hz\": -50}")]
    public void ABadRateIsRejected(string json) =>
        Assert.Throws<ProfileException>(() => ImuSettings.FromSpec(new SensorSpec { Type = "imu", Params = JObject.Parse(json) }));

    [Fact]
    public void TheFirstSampleComesOnTheThirdPose()
    {
        var model = Model();
        var output = new List<ImuSample>();
        Assert.Equal(0, model.Step(0.00, default, Quaterniond.Identity, output));
        Assert.Equal(0, model.Step(0.02, default, Quaterniond.Identity, output));
        Assert.Equal(1, model.Step(0.04, default, Quaterniond.Identity, output));
        Near(0.04, output[0].Time);
    }

    [Fact]
    public void ALevelRoverAtRestReadsGravityUp()
    {
        foreach (var s in Run(Model(), 10, accel: default))
        {
            Near(new Vector3d(0, 0, G), s.LinearAcceleration);
            Near(new Vector3d(0, 0, 0), s.AngularVelocity);
        }
    }

    [Fact]
    public void ARateAboveThePhysicsRateFillsTheGapsOnAFixedGrid()
    {
        // 100 Hz from 50 Hz steps: 2 samples a step, 10 ms apart, and none repeated.
        var samples = Run(Model(100), 51);
        Assert.Equal(1 + 2 * 48, samples.Count);
        for (var i = 1; i < samples.Count; i++) Near(0.01, samples[i].Time - samples[i - 1].Time, 1e-9);
    }

    [Fact]
    public void ARateBelowThePhysicsRateSkipsSteps()
    {
        var samples = Run(Model(10), 51);   // 1 s of steps after the first two
        Assert.Equal(10, samples.Count);
        for (var i = 1; i < samples.Count; i++) Near(0.1, samples[i].Time - samples[i - 1].Time, 1e-9);
    }

    [Fact]
    public void ForwardAccelerationIsMeasuredExactly()
    {
        foreach (var s in Run(Model(), 20, accel: new Vector3d(2, 0, 0)))
            Near(new Vector3d(2, 0, G), s.LinearAcceleration);
    }

    [Fact]
    public void YawRateIsMeasuredAndOrientationFollowsBetweenSteps()
    {
        var samples = Run(Model(100), 20, yawRate: 0.5);
        foreach (var s in samples)
        {
            Near(new Vector3d(0, 0, 0.5), s.AngularVelocity);
            // The yaw at the sample's own time, including the ones between steps.
            var expected = Yaw(0.5 * (s.Time - 3));
            Near(expected.Z, s.Orientation.Z);
            Near(expected.W, s.Orientation.W);
        }
        Assert.Contains(samples, s => Math.Abs((s.Time - 3) / 0.02 % 1 - 0.5) < 1e-6);   // a sample between steps
    }

    [Fact]
    public void AccelerationIsInTheImuFrame()
    {
        // Facing world +y (yaw 90 degrees), a push along world +x is to the rover's right, -y.
        foreach (var s in Run(Model(), 10, accel: new Vector3d(1.5, 0, 0), start: Yaw(Math.PI / 2)))
            Near(new Vector3d(0, -1.5, G), s.LinearAcceleration);
    }

    [Fact]
    public void ANoseDownPitchShowsGravityOnX()
    {
        // Positive pitch about y tips x down. Specific force points up, so it reads negative on x.
        const double pitch = 0.17;
        foreach (var s in Run(Model(), 10, start: Pitch(pitch)))
            Near(new Vector3d(-G * Math.Sin(pitch), 0, G * Math.Cos(pitch)), s.LinearAcceleration);
    }

    [Fact]
    public void AngularVelocityIsInTheImuFrame()
    {
        // Turning about world z while pitched nose down: the gyro sees part of the turn on its x axis.
        const double pitch = 0.3, rate = 0.8;
        foreach (var s in Run(Model(), 10, yawRate: rate, start: Pitch(pitch)))
            Near(new Vector3d(-rate * Math.Sin(pitch), 0, rate * Math.Cos(pitch)), s.AngularVelocity);
    }

    [Fact]
    public void ATimeThatGoesBackStartsOver()
    {
        var model = Model();
        var output = new List<ImuSample>();
        Run(model, 5);
        Assert.Equal(0, model.Step(1.00, default, Quaterniond.Identity, output));
        Assert.Equal(0, model.Step(1.02, default, Quaterniond.Identity, output));
        Assert.Equal(1, model.Step(1.04, default, Quaterniond.Identity, output));
        Near(new Vector3d(0, 0, G), output.Single().LinearAcceleration);
    }

    [Fact]
    public void ResetDropsTheOldPoses()
    {
        var model = Model();
        Run(model, 5);
        model.Reset();
        // Two poses after a reset aren't enough for an acceleration, wherever the body jumped to.
        var output = new List<ImuSample>();
        Assert.Equal(0, model.Step(10.00, new Vector3d(50, 0, 0), Quaterniond.Identity, output));
        Assert.Equal(0, model.Step(10.02, new Vector3d(50, 0, 0), Quaterniond.Identity, output));
        Assert.Equal(1, model.Step(10.04, new Vector3d(50, 0, 0), Quaterniond.Identity, output));
        Near(new Vector3d(0, 0, G), output.Single().LinearAcceleration);
    }
}
