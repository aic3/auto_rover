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
        var msg = scan.Build(All(4, 1.0), new Header());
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
