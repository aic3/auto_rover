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
            model.Step(t, p, QuaternionMath.Multiply(Yaw(yawRate * k * dt), q0), output);
        }
        return output;
    }

    static void Near(double expected, double actual, double tol = 1e-6) =>
        Assert.True(Math.Abs(expected - actual) <= tol, $"expected {expected}, got {actual}");

    static void Near(Vector3d expected, Vector3d actual, double tol = 1e-6)
    {
        Near(expected.X, actual.X, tol);
        Near(expected.Y, actual.Y, tol);
        Near(expected.Z, actual.Z, tol);
    }

    static void SameRotation(Quaterniond expected, Quaterniond actual, double tol = 1e-9)
    {
        // q and -q are the same rotation.
        var dot = expected.X * actual.X + expected.Y * actual.Y + expected.Z * actual.Z + expected.W * actual.W;
        Near(1, Math.Abs(dot), tol);
    }

    [Fact]
    public void SettingsComeFromTheProfile()
    {
        var profile = RobotProfile.FromJson(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", "twinrover_v1.json")));
        var s = ImuSettings.FromSpec(profile.Sensors["imu"]);
        Assert.Equal(100, s.RateHz);
        Assert.Equal(0.005, s.GyroNoiseStd);
        Assert.Equal(0.05, s.AccelNoiseStd);
        Assert.Equal(0.02, s.OrientationStd);
    }

    [Fact]
    public void EveryParamIsRead()
    {
        var s = ImuSettings.FromSpec(new SensorSpec { Type = "imu", Params = JObject.Parse(
            "{\"rate_hz\": 200, \"gyro_noise_std\": 0.01, \"accel_noise_std\": 0.2, \"orientation_std\": 0.1}") });
        Assert.Equal((200.0, 0.01, 0.2, 0.1), (s.RateHz, s.GyroNoiseStd, s.AccelNoiseStd, s.OrientationStd));
    }

    [Fact]
    public void CovariancesAreTheSquaresOnTheDiagonal() =>
        Assert.Equal(new[] { 0.04, 0, 0, 0, 0.04, 0, 0, 0, 0.04 }, ImuSettings.Diagonal(0.2).Select(v => Math.Round(v, 12)));

    [Theory]
    [InlineData("{\"rate_hz\": 0}")]
    [InlineData("{\"rate_hz\": -50}")]
    [InlineData("{\"gyro_noise_std\": 0}")]      // the EKF would clamp 0 to 1e-9 and trust it completely
    [InlineData("{\"accel_noise_std\": -0.1}")]
    [InlineData("{\"orientation_std\": 0}")]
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
    public void AccelerationWhileTurningUsesTheOrientationAtEachSample()
    {
        // A world-frame push while yawing: the body sees it turn. A sample halfway
        // between steps must use the halfway yaw, 0.01 rad from either step's.
        const double rate = 1.0;
        var samples = Run(Model(100), 12, accel: new Vector3d(2, 0, 0), yawRate: rate);
        foreach (var s in samples)
        {
            var yaw = rate * (s.Time - 3);
            Near(new Vector3d(2 * Math.Cos(yaw), -2 * Math.Sin(yaw), G), s.LinearAcceleration, 1e-9);
        }
        Assert.Contains(samples, s => Math.Abs((s.Time - 3) / 0.02 % 1 - 0.5) < 1e-6);
    }

    [Fact]
    public void OrientationBetweenStepsTurnsInTheWorldFrame()
    {
        // Yawing about world z while pitched: the body-frame turn must be applied on the body's side.
        const double pitch = 0.4, rate = 0.8;
        foreach (var s in Run(Model(100), 12, yawRate: rate, start: Pitch(pitch)))
            SameRotation(QuaternionMath.Multiply(Yaw(rate * (s.Time - 3)), Pitch(pitch)), s.Orientation);
    }

    [Fact]
    public void AQuaternionWithItsSignFlippedIsTheSameRotation()
    {
        // Converting a Unity rotation can return -q for the same rotation. It mustn't read as a 2*pi turn.
        var model = Model(50);
        var output = new List<ImuSample>();
        for (var k = 0; k < 8; k++)
        {
            var q = Yaw(0.5 * k * 0.02);
            if (k % 2 == 1) q = new Quaterniond(-q.X, -q.Y, -q.Z, -q.W);
            model.Step(k * 0.02, default, q, output);
        }
        Assert.Equal(6, output.Count);
        foreach (var s in output) Near(new Vector3d(0, 0, 0.5), s.AngularVelocity);
    }

    [Fact]
    public void ARepeatedStepTimeStartsOverInsteadOfDividingByZero()
    {
        var model = Model();
        var output = new List<ImuSample>();
        Run(model, 5);
        Assert.Equal(0, model.Step(3.08, default, Quaterniond.Identity, output));   // Run's last step was at 3.08
        // It starts over, so the jump to the origin doesn't poison the next readings.
        Assert.Equal(0, model.Step(3.10, default, Quaterniond.Identity, output));
        Assert.Equal(1, model.Step(3.12, default, Quaterniond.Identity, output));
        Near(new Vector3d(0, 0, G), output.Single().LinearAcceleration);
    }

    [Fact]
    public void AnOrientationThatIsNotUnitLengthIsNormalized()
    {
        var model = Model(50);
        var output = new List<ImuSample>();
        for (var k = 0; k < 4; k++)
        {
            var q = Yaw(0.5 * k * 0.02);
            model.Step(k * 0.02, default, new Quaterniond(2 * q.X, 2 * q.Y, 2 * q.Z, 2 * q.W), output);
        }
        foreach (var s in output)
        {
            Near(new Vector3d(0, 0, 0.5), s.AngularVelocity);
            Near(new Vector3d(0, 0, G), s.LinearAcceleration);
        }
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
