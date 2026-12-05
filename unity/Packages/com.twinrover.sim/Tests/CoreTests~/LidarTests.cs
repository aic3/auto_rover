using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Sensors;
using Xunit;

public class LidarTests
{
    static RobotProfile Load(string name) =>
        RobotProfile.FromJson(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", name + ".json")));

    static LidarSettings Settings(int samples = 8, float noise = 0f, params (double, double)[] masked)
    {
        var s = new LidarSettings { Samples = samples, NoiseStd = noise, RangeMin = 0.02f, RangeMax = 12f };
        s.Masked.AddRange(masked);
        return s;
    }

    static double[] All(int n, double value) => Enumerable.Repeat(value, n).ToArray();

    [Fact]
    public void SettingsComeFromTheProfile()
    {
        var s = LidarSettings.FromSpec(Load("twinrover_v1").Sensors["lidar"]);
        Assert.Equal(450, s.Samples);
        Assert.Equal(12f, s.RangeMax);
        Assert.Equal(0.01f, s.NoiseStd);
        Assert.Empty(s.Masked);
    }

    [Fact]
    public void EveryParamIsRead()
    {
        // Values that differ from the defaults, so a param that's ignored shows.
        var spec = new SensorSpec { Type = "lidar_2d", Params = JObject.Parse(
            "{\"range_min\": 0.05, \"range_max\": 8.0, \"rate_hz\": 5, \"samples_per_scan\": 360, \"noise_std\": 0.02}") };
        var s = LidarSettings.FromSpec(spec);
        Assert.Equal(0.05f, s.RangeMin);
        Assert.Equal(8f, s.RangeMax);
        Assert.Equal(5f, s.RateHz);
        Assert.Equal(360, s.Samples);
        Assert.Equal(0.02f, s.NoiseStd);
    }

    [Theory]
    [InlineData("{\"samples_per_scan\": 1}")]
    [InlineData("{\"rate_hz\": 0}")]
    [InlineData("{\"range_min\": -0.1}")]
    [InlineData("{\"range_min\": 12.0, \"range_max\": 12.0}")]
    public void BadParamsAreRejected(string json) =>
        Assert.Throws<ProfileException>(() => LidarSettings.FromSpec(new SensorSpec { Type = "lidar_2d", Params = JObject.Parse(json) }));

    [Fact]
    public void MaskedArcsAreReadAsDegreePairs()
    {
        var spec = new SensorSpec { Type = "lidar_2d", Params = JObject.Parse("{\"masked_angles_deg\": [[170, -170], [40, 50]]}") };
        Assert.Equal(new[] { (170.0, -170.0), (40.0, 50.0) }, LidarSettings.FromSpec(spec).Masked);
        spec.Params = JObject.Parse("{\"masked_angles_deg\": [[10]]}");
        Assert.Throws<ProfileException>(() => LidarSettings.FromSpec(spec));
    }

    [Fact]
    public void RaysGoCounterclockwiseFromBehind()
    {
        var scan = new LidarScan(Settings(samples: 4));
        Assert.Equal(-Math.PI, scan.AngleOf(0), 6);
        Assert.Equal(0, scan.AngleOf(2), 6);          // straight ahead
        Assert.Equal(Math.PI / 2, scan.AngleOf(3), 6);  // left
        var header = new Header { Stamp = new RosTime(12, 345), FrameId = "lidar_link" };
        var msg = scan.Build(All(4, 1.0), header);
        Assert.Equal(new RosTime(12, 345), msg.Header.Stamp);
        Assert.Equal("lidar_link", msg.Header.FrameId);
        Assert.Equal((float)-Math.PI, msg.AngleMin, 5);
        Assert.Equal((float)(Math.PI / 2), msg.AngleIncrement, 5);
        Assert.Equal(0.02f, msg.RangeMin);
        Assert.Equal(12f, msg.RangeMax);
        Assert.Equal((float)(Math.PI / 2), msg.AngleMax, 5);
        Assert.Equal(0.1f, msg.ScanTime, 5);
        Assert.Equal(0.025f, msg.TimeIncrement, 5);
    }

    [Fact]
    public void OutOfRangeReadingsFollowRep117()
    {
        var scan = new LidarScan(Settings(samples: 4));
        var msg = scan.Build(new[] { double.PositiveInfinity, double.NaN, 0.01, 5.0 }, new Header());
        Assert.Equal(new[] { float.PositiveInfinity, float.PositiveInfinity, float.NegativeInfinity, 5f }, msg.Ranges);
    }

    [Fact]
    public void MaskedRaysReadNaNIncludingAnArcAcrossTheBack()
    {
        // 8 rays at -180, -135, ..., 135 degrees. Mask the back (170 to -170) and 40 to 50.
        var scan = new LidarScan(Settings(masked: new[] { (170.0, -170.0), (40.0, 50.0) }));
        var msg = scan.Build(All(8, 2.0), new Header());
        var nan = Enumerable.Range(0, 8).Where(i => float.IsNaN(msg.Ranges[i])).ToArray();
        Assert.Equal(new[] { 0, 5 }, nan);
    }

    [Fact]
    public void AnArcAcrossStraightAheadIsMasked()
    {
        // 36 rays every 10 degrees from -180. [-15, 15] runs through 0, so it masks the rays at -10, 0 and 10.
        var scan = new LidarScan(Settings(samples: 36, masked: new[] { (-15.0, 15.0) }));
        var msg = scan.Build(All(36, 2.0), new Header());
        var nan = Enumerable.Range(0, 36).Where(i => float.IsNaN(msg.Ranges[i])).ToArray();
        Assert.Equal(new[] { 17, 18, 19 }, nan);
    }

    [Fact]
    public void NoiseHasTheProfilesSpreadAndIsSeeded()
    {
        var truth = All(20000, 3.0);
        var a = new LidarScan(Settings(samples: 20000, noise: 0.01f), seed: 7).Build(truth, new Header()).Ranges;
        var b = new LidarScan(Settings(samples: 20000, noise: 0.01f), seed: 7).Build(truth, new Header()).Ranges;
        Assert.Equal(a, b);
        var mean = a.Average(r => (double)r);
        var std = Math.Sqrt(a.Average(r => (r - mean) * (r - mean)));
        Assert.Equal(3.0, mean, 3);
        Assert.InRange(std, 0.0095, 0.0105);
    }

    [Fact]
    public void NoiseNeverPushesAHitOutOfRange()
    {
        var msg = new LidarScan(Settings(samples: 1000, noise: 1f)).Build(All(1000, 11.9), new Header());
        Assert.All(msg.Ranges, r => Assert.InRange(r, 0.02f, 12f));
    }

    [Fact]
    public void WrongRayCountIsRejected() =>
        Assert.Throws<ArgumentException>(() => new LidarScan(Settings()).Build(All(7, 1.0), new Header()));
}

public class PeriodicScheduleTests
{
    static int CountDue(double rateHz, double step, double seconds)
    {
        var schedule = new PeriodicSchedule(rateHz);
        var count = 0;
        var t = 0.0;
        for (var i = 0; t < seconds; i++)
        {
            t = i * step;   // Unity's fixed time, read each step
            if (t < seconds && schedule.Due(t)) count++;
        }
        return count;
    }

    [Theory]
    [InlineData(0.02)]        // Unity's default fixed step
    [InlineData(1.0 / 60)]    // a step that doesn't divide 0.1 s
    [InlineData(0.03)]
    public void KeepsTheAverageRate(double step) =>
        Assert.InRange(CountDue(10, step, 600), 5999, 6001);

    [Fact]
    public void TheFirstCallIsDueAndTheNextWaitsAPeriod()
    {
        var s = new PeriodicSchedule(10);
        Assert.True(s.Due(5.0));
        Assert.False(s.Due(5.05));
        Assert.True(s.Due(5.1 - 1e-9));   // rounding just under the grid still counts
    }

    [Fact]
    public void APauseDoesntCauseABurst()
    {
        var s = new PeriodicSchedule(10);
        s.Due(0);
        Assert.True(s.Due(10));
        Assert.False(s.Due(10.02));
    }

    [Fact]
    public void RejectsABadRate() =>
        Assert.Throws<ArgumentOutOfRangeException>(() => new PeriodicSchedule(0));
}
