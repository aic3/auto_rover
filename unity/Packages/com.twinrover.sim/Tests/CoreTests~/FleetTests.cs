using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.World;
using Xunit;

// Issue 38: a fleet's start poses and which profiles can share a body.
public class FleetTests
{
    // An empty 10 m x 8 m course with the start in the middle, facing +x.
    static Course Open(string extra = "", double startX = 5, double startY = 4, double yaw = 0) => Course.FromJson($@"{{
      ""format"": 1, ""name"": ""open"", ""kind"": ""clutter"", ""seed"": 1,
      ""bounds"": {{""x"": [0, 10], ""y"": [0, 8]}},
      ""walls"": [], ""obstacles"": [{extra}],
      ""start"": {{""x"": {startX}, ""y"": {startY}, ""yaw"": {yaw}}},
      ""goals"": [{{""x"": 9, ""y"": 4, ""yaw"": 0}}]
    }}");

    static RobotProfile Load(string name) =>
        RobotProfile.FromJson(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", name + ".json")));

    [Fact]
    public void OneRoverStartsAtTheCourseStart()
    {
        var starts = FleetLayout.Starts(Open(), 1, 0.17, 0.2);
        Assert.Equal((5.0, 4.0, 0.0), (starts[0].X, starts[0].Y, starts[0].Yaw));
    }

    [Fact]
    public void TheNextRoversGoLeftThenRightThenBehind()
    {
        // One step is two radii plus the margin: 0.54 m.
        var starts = FleetLayout.Starts(Open(), 4, 0.17, 0.2);
        Assert.Equal(new[] { (5.0, 4.0), (5.0, 4.54), (5.0, 3.46), (4.46, 4.0) },
                     starts.Select(p => (Math.Round(p.X, 6), Math.Round(p.Y, 6))));
        Assert.All(starts, p => Assert.Equal(0.0, p.Yaw));
    }

    [Fact]
    public void LeftFollowsTheStartsHeading()
    {
        // Facing +y, the rover's left is -x.
        var starts = FleetLayout.Starts(Open(yaw: Math.PI / 2), 2, 0.17, 0.2);
        Assert.Equal(4.46, starts[1].X, 6);
        Assert.Equal(4.0, starts[1].Y, 6);
        Assert.Equal(Math.PI / 2, starts[1].Yaw);
    }

    [Fact]
    public void ASolidBesideTheStartPushesTheRoverElsewhere()
    {
        // A cylinder of radius 0.2 m 0.6 m to the left fills the first spot.
        var starts = FleetLayout.Starts(Open(@"{""shape"": ""cylinder"", ""x"": 5, ""y"": 4.6, ""radius"": 0.2, ""height"": 0.5}"), 2, 0.17, 0.2);
        Assert.Equal((5.0, 3.46), (Math.Round(starts[1].X, 6), Math.Round(starts[1].Y, 6)));
    }

    [Fact]
    public void TheBoundsCountAsSolid()
    {
        // At y = 0.5 the right-hand spot, y = -0.04, is outside the course.
        var starts = FleetLayout.Starts(Open(startY: 0.5), 3, 0.17, 0.2);
        Assert.DoesNotContain(starts, p => p.Y - 0.37 < 0);
        Assert.Equal(1.04, starts[1].Y, 6);
    }

    [Fact]
    public void EveryRoverKeepsItsDistanceOnEveryCommittedCourse()
    {
        // Two rovers of twinrover_v1's size fit on every course we drive with
        // FleetSpawner's 0.1 m margin. slalom_s1's 1.8 m corridor is the
        // tightest: 0.2 m doesn't fit there.
        var radius = Load("twinrover_v1").FootprintRadius;
        const double margin = 0.1;
        foreach (var file in Directory.GetFiles(Path.Combine(AppContext.BaseDirectory, "Courses"), "*.json"))
        {
            var course = Course.FromJson(File.ReadAllText(file));
            var starts = FleetLayout.Starts(course, 2, radius, margin);
            var second = starts[1];
            Assert.True(Math.Sqrt(Math.Pow(second.X - starts[0].X, 2) + Math.Pow(second.Y - starts[0].Y, 2)) >= 2 * radius + margin - 1e-9, course.Name);
            Assert.All(course.Blocks, b => Assert.True(FleetLayout.Distance(b, second.X, second.Y) >= radius + margin, course.Name));
        }
    }

    [Fact]
    public void ACrowdedCourseSaysHowManyFit()
    {
        // A 1.2 m square holds only the first rover.
        var course = Course.FromJson(@"{""format"": 1, ""name"": ""closet"", ""kind"": ""clutter"", ""seed"": 1,
          ""bounds"": {""x"": [0, 1.2], ""y"": [0, 1.2]}, ""walls"": [], ""obstacles"": [],
          ""start"": {""x"": 0.6, ""y"": 0.6, ""yaw"": 0}, ""goals"": [{""x"": 0.6, ""y"": 0.6, ""yaw"": 0}]}");
        var error = Assert.Throws<CourseException>(() => FleetLayout.Starts(course, 2, 0.17, 0.2));
        Assert.Contains("room for 1 rovers", error.Message);
    }

    [Fact]
    public void NoRoverStartsFartherThanMaxReach()
    {
        // Steps of 2 m on a 30 m square: rings at 2, 4 and 6 m. The third
        // ring's diagonal spots, 8.5 m out, are past the 6 m reach, so 1 + 5 +
        // 5 + 3 = 14 rovers fit.
        var course = Course.FromJson(@"{""format"": 1, ""name"": ""field"", ""kind"": ""clutter"", ""seed"": 1,
          ""bounds"": {""x"": [0, 30], ""y"": [0, 30]}, ""walls"": [], ""obstacles"": [],
          ""start"": {""x"": 15, ""y"": 15, ""yaw"": 0}, ""goals"": [{""x"": 20, ""y"": 15, ""yaw"": 0}]}");
        var starts = FleetLayout.Starts(course, 14, 1.0, 0);
        Assert.All(starts, p => Assert.True(Math.Sqrt(Math.Pow(p.X - 15, 2) + Math.Pow(p.Y - 15, 2)) <= FleetLayout.MaxReach + 1e-9));
        var error = Assert.Throws<CourseException>(() => FleetLayout.Starts(course, 15, 1.0, 0));
        Assert.Contains("room for 14 rovers", error.Message);
    }

    [Theory]
    [InlineData(0, 0.17, 0.2)]
    [InlineData(2, 0, 0.2)]
    [InlineData(2, 0.17, -0.1)]
    public void BadArgumentsAreRefused(int count, double radius, double margin) =>
        Assert.Throws<ArgumentException>(() => FleetLayout.Starts(Open(), count, radius, margin));

    [Fact]
    public void DistanceToARotatedBox()
    {
        // 2 m along y once turned, 0.2 m across x.
        var box = new Block(BlockShape.Box, new Vector3d(0, 0, 0.5), new Vector3d(2, 0.2, 1), Math.PI / 2);
        Assert.Equal(0.0, FleetLayout.Distance(box, 0, 0.9), 9);
        Assert.Equal(0.4, FleetLayout.Distance(box, 0.5, 0), 9);
        Assert.Equal(0.5, FleetLayout.Distance(box, 0, 1.5), 9);
    }

    [Fact]
    public void TheFootprintRadiusMatchesProfilePy()
    {
        // footprint() in profile.py: length max(0.19, 0.14 + 0.1) = 0.24,
        // width max(0.16, 0.202 + 0.036) = 0.238, radius hypot(0.12, 0.119).
        Assert.Equal(Math.Sqrt(0.12 * 0.12 + 0.119 * 0.119), Load("twinrover_v1").FootprintRadius, 9);
    }

    [Fact]
    public void ScoutSharesTwinroverV1sBodyAndTheChassisDoesNot()
    {
        var v1 = Load("twinrover_v1");
        Assert.True(v1.SameBody(Load("scout")));
        Assert.True(v1.SameBody(Load("twinrover_v1_outdoor")));
        Assert.False(v1.SameBody(Load("twinrover_v1_chassis")));   // its lidar is off
    }

    [Fact]
    public void AnyGeometryChangeIsADifferentBody()
    {
        var raw = JObject.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", "twinrover_v1.json")));
        raw["geometry"]["shell"]["height"] = 0.07;   // a key RobotProfile doesn't read
        Assert.False(Load("twinrover_v1").SameBody(RobotProfile.FromJson(raw.ToString())));
    }
}
