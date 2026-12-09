using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Sensors;
using Xunit;

public class TofTests
{
    static TofGrid Grid(int zones = 8, double fov = 45, double rangeMax = 4, int k = 3) =>
        new TofGrid(new TofSettings { Zones = zones, FovDeg = fov, RangeMax = rangeMax, RaysPerZoneSide = k });

    static readonly Header H = new Header { Stamp = new RosTime(5, 0), FrameId = "tof_left_link" };

    static TofSun Sun(double klux, int seed) => new TofSun(klux, new TofSettings(), seed);

    static double[] All(TofGrid g, double d) => Enumerable.Repeat(d, g.Directions.Length).ToArray();

    [Fact]
    public void SettingsComeFromTheProfile()
    {
        var profile = RobotProfile.FromJson(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", "twinrover_v1.json")));
        foreach (var name in new[] { "tof_left", "tof_right" })
        {
            var s = TofSettings.FromSpec(profile.Sensors[name]);
            Assert.Equal((8, 45.0, 4.0, 15.0), (s.Zones, s.FovDeg, s.RangeMax, s.RateHz));
            Assert.Equal((25.0, 0.0002), (s.SunHalfRangeKlux, s.SunNoisePerKluxM2));
        }
    }

    [Fact]
    public void EveryParamIsRead()
    {
        var s = TofSettings.FromSpec(new SensorSpec { Type = "tof_imager", Params = JObject.Parse(
            "{\"zones\": 4, \"fov_deg\": 60, \"range_max\": 2.5, \"rate_hz\": 30, \"sun_half_range_klux\": 40, \"sun_noise_per_klux_m2\": 0.001}") });
        Assert.Equal((4, 60.0, 2.5, 30.0), (s.Zones, s.FovDeg, s.RangeMax, s.RateHz));
        Assert.Equal((40.0, 0.001), (s.SunHalfRangeKlux, s.SunNoisePerKluxM2));
    }

    [Theory]
    [InlineData("{\"zones\": 6}")]
    [InlineData("{\"fov_deg\": 0}")]
    [InlineData("{\"fov_deg\": 180}")]
    [InlineData("{\"range_max\": 0}")]
    [InlineData("{\"rate_hz\": -1}")]
    [InlineData("{\"rate_hz\": 0}")]
    [InlineData("{\"rate_hz\": NaN}")]
    [InlineData("{\"rate_hz\": Infinity}")]
    [InlineData("{\"range_max\": Infinity}")]
    [InlineData("{\"sun_half_range_klux\": 0}")]
    [InlineData("{\"sun_noise_per_klux_m2\": -0.1}")]
    public void BadParamsAreRejected(string json) =>
        Assert.Throws<ProfileException>(() => TofSettings.FromSpec(new SensorSpec { Type = "tof_imager", Params = JObject.Parse(json) }));

    [Theory]
    [InlineData(8, 3)]
    [InlineData(4, 1)]
    public void EachZoneCastsKSquaredRays(int zones, int k)
    {
        var g = Grid(zones, k: k);
        Assert.Equal(zones * zones * k * k, g.Directions.Length);
        Assert.Equal(zones * zones, g.Build(All(g, 1.0), H).Ranges.Length);
    }

    [Fact]
    public void TheFirstZoneIsTopLeftSeenFromBehind()
    {
        // Seen from behind, looking along +x: top is +z and left is +y.
        var g = Grid();
        var first = g.Directions[0];
        Assert.True(first.Y > 0 && first.Z > 0, "zone 0 points up and left");
        var last = g.Directions[^1];
        Assert.True(last.Y < 0 && last.Z < 0, "the last zone points down and right");
        // Zone 7 is the top row's right end, and zone 8 starts the second row on the left.
        var k2 = 9;
        Assert.True(g.Directions[7 * k2].Y < 0 && g.Directions[7 * k2].Z > 0);
        Assert.True(g.Directions[8 * k2].Y > 0 && g.Directions[8 * k2].Z > 0);
        Assert.True(g.Directions[8 * k2].Z < g.Directions[0].Z);
    }

    [Theory]
    [InlineData(8, 45.0)]
    [InlineData(4, 45.0)]
    [InlineData(8, 60.0)]
    public void EveryZonePointsAtItsOwnCell(int zones, double fov)
    {
        // Each zone's mean ray is its cell's center on the image plane, row-major from the top left.
        const int k = 3;
        var g = Grid(zones, fov: fov, k: k);
        var half = Math.Tan(fov * Math.PI / 360);
        for (var row = 0; row < zones; row++)
        for (var col = 0; col < zones; col++)
        {
            var rays = g.Directions.Skip((row * zones + col) * k * k).Take(k * k).ToArray();
            Assert.Equal(half * (1 - (2.0 * col + 1) / zones), rays.Average(d => d.Y / d.X), 12);
            Assert.Equal(half * (1 - (2.0 * row + 1) / zones), rays.Average(d => d.Z / d.X), 12);
        }
    }

    [Theory]
    [InlineData(45.0)]
    [InlineData(60.0)]
    public void RaysFillTheSquareFieldOfViewAndNoMore(double fov)
    {
        var g = Grid(fov: fov, k: 3);
        var half = Math.Tan(fov * Math.PI / 360);
        foreach (var d in g.Directions)
        {
            Assert.Equal(1, Math.Sqrt(d.X * d.X + d.Y * d.Y + d.Z * d.Z), 12);
            Assert.True(Math.Abs(d.Y / d.X) < half && Math.Abs(d.Z / d.X) < half);
        }
        // The outermost sub-rays sit half a sub-cell in from the edge: 1 - 1/24 of the half-width for 8x8 and k = 3.
        Assert.Equal(half * (1 - 1.0 / 24), g.Directions[0].Y / g.Directions[0].X, 12);
        Assert.Equal(half * (1 - 1.0 / 24), g.Directions[0].Z / g.Directions[0].X, 12);
    }

    [Fact]
    public void AWallAheadReadsItsDistanceAlongTheNearestRay()
    {
        // A wall 1.5 m ahead, square to the sensor: each ray hits at 1.5 / x.
        var g = Grid();
        var ranges = g.Directions.Select(d => 1.5 / d.X).ToArray();
        var msg = g.Build(ranges, H);
        Assert.All(msg.Status, s => Assert.Equal(0, s));
        // The middle four zones are nearest, and symmetric.
        foreach (var z in new[] { 27, 28, 35, 36 }) Assert.Equal(msg.Ranges[27], msg.Ranges[z], 6);
        Assert.True(msg.Ranges[27] > 1.5f && msg.Ranges[27] < 1.51f);
        Assert.True(msg.Ranges[0] > msg.Ranges[27]);
        Assert.Equal(msg.Ranges[0], msg.Ranges[63], 6);
    }

    [Fact]
    public void EachZoneReportsItsNearestRay()
    {
        var g = Grid();
        var ranges = All(g, 3.0);
        ranges[7 * 9 + 4] = 0.8;   // one ray in zone 7, the top right
        ranges[7 * 9 + 5] = 1.2;
        var msg = g.Build(ranges, H);
        Assert.Equal(0.8f, msg.Ranges[7]);
        Assert.Equal(3.0f, msg.Ranges[6]);
        Assert.Equal(3.0f, msg.Ranges[8]);
    }

    [Fact]
    public void NoHitWithinRangeReadsNaNWithANonZeroStatus()
    {
        var g = Grid(rangeMax: 4);
        var ranges = All(g, double.PositiveInfinity);
        for (var r = 0; r < 9; r++) ranges[r] = 4.5;                 // zone 0: beyond range_max
        for (var r = 9; r < 18; r++) ranges[r] = double.NaN;        // zone 1: NaN
        for (var r = 18; r < 27; r++) ranges[r] = 4.0;              // zone 2: exactly range_max still counts
        for (var r = 27; r < 36; r++) ranges[r] = -1;               // zone 3: a negative "no hit" isn't a return
        var msg = g.Build(ranges, H);
        Assert.True(float.IsNaN(msg.Ranges[0]) && float.IsNaN(msg.Ranges[1]) && float.IsNaN(msg.Ranges[63]));
        Assert.Equal(TofGrid.NoTarget, msg.Status[0]);
        Assert.Equal(TofGrid.NoTarget, msg.Status[1]);
        Assert.Equal(4.0f, msg.Ranges[2]);
        Assert.Equal(0, msg.Status[2]);
        Assert.True(float.IsNaN(msg.Ranges[3]));
        Assert.Equal(TofGrid.NoTarget, msg.Status[3]);
    }

    [Fact]
    public void TheFrameCarriesTheGridShapeAndHeader()
    {
        var msg = Grid(4, fov: 45, rangeMax: 4, k: 2).Build(All(Grid(4, k: 2), 1.0), H);
        Assert.Equal("twinrover_interfaces/TofGrid", msg.RosType);
        Assert.Equal(((byte)4, (byte)4, 45f, 4f), (msg.Rows, msg.Cols, msg.FovDeg, msg.RangeMax));
        Assert.Equal(16, msg.Ranges.Length);
        Assert.Equal(16, msg.Status.Length);
        Assert.Equal(H.Stamp, msg.Header.Stamp);
        Assert.Equal("tof_left_link", msg.Header.FrameId);
    }

    [Fact]
    public void TheWrongNumberOfRangesIsRefused() =>
        Assert.Throws<ArgumentException>(() => Grid().Build(new double[10], H));

    [Fact]
    public void TheSunModelReadsItsNumbersFromTheSettings()
    {
        var sun = new TofSun(50, new TofSettings { SunHalfRangeKlux = 50, SunNoisePerKluxM2 = 0.001 }, 1);
        Assert.Equal(2.0, sun.UsableRange(4), 12);
        Assert.Equal(0.05, sun.Sigma(1), 12);
    }

    [Fact]
    public void FullSunLeavesAFifthOfTheRange()
    {
        Assert.Equal(4.0, Sun(0, 1).UsableRange(4), 12);
        Assert.Equal(2.0, Sun(25, 1).UsableRange(4), 12);
        Assert.Equal(0.8, Sun(100, 1).UsableRange(4), 12);
    }

    [Fact]
    public void NoSunChangesNothing()
    {
        var g = Grid(4, k: 1);
        var dark = g.Build(All(g, 3.5), H);
        var indoors = g.Build(All(g, 3.5), H, Sun(0, 7));
        Assert.Equal(dark.Ranges, indoors.Ranges);
        Assert.Equal(dark.Status, indoors.Status);
    }

    [Fact]
    public void ATargetPastTheUsableRangeIsLost()
    {
        var g = Grid(4, k: 1);
        var msg = g.Build(All(g, 1.0), H, Sun(100, 7));   // usable range 0.8 m
        Assert.All(msg.Ranges, r => Assert.True(float.IsNaN(r)));
        Assert.All(msg.Status, s => Assert.Equal(TofGrid.NoTarget, s));
    }

    [Fact]
    public void ANearTargetReadsWithNoiseOfTheRightSize()
    {
        var sun = Sun(100, 7);
        Assert.Equal(0.0128, sun.Sigma(0.8), 12);
        var readings = Enumerable.Range(0, 20000).Select(_ => sun.Apply(0.8, 4)).ToArray();
        var mean = readings.Average();
        var sd = Math.Sqrt(readings.Select(r => (r - mean) * (r - mean)).Average());
        Assert.Equal(0.8, mean, 3);
        Assert.InRange(sd, 0.0128 * 0.95, 0.0128 * 1.05);
    }

    [Fact]
    public void TheSameSeedGivesTheSameNoise()
    {
        var g = Grid(4, k: 1);
        var a = g.Build(All(g, 0.5), H, Sun(80, 3));
        var b = g.Build(All(g, 0.5), H, Sun(80, 3));
        Assert.Equal(a.Ranges, b.Ranges);
        Assert.Contains(a.Ranges, r => r != 0.5f);
    }

    [Theory]
    [InlineData(-1.0)]
    [InlineData(double.NaN)]
    [InlineData(double.PositiveInfinity)]
    public void BadSunIsRefused(double klux) =>
        Assert.Throws<ArgumentOutOfRangeException>(() => Sun(klux, 1));
}
