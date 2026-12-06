using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.World;
using Xunit;

public class CourseTests
{
    const string Small = @"{
      ""format"": 1, ""name"": ""tiny"", ""kind"": ""clutter"", ""seed"": 1,
      ""bounds"": {""x"": [0, 6], ""y"": [0, 5]},
      ""walls"": [{""x0"": 0, ""y0"": 0, ""x1"": 6, ""y1"": 0, ""thickness"": 0.1, ""height"": 0.5},
                  {""x0"": 6, ""y0"": 0, ""x1"": 6, ""y1"": 5, ""thickness"": 0.1, ""height"": 0.5}],
      ""obstacles"": [{""shape"": ""box"", ""x"": 2, ""y"": 1, ""yaw"": 0.3, ""size"": [0.4, 0.3, 0.6]},
                      {""shape"": ""cylinder"", ""x"": 4, ""y"": 3, ""radius"": 0.15, ""height"": 0.6}],
      ""start"": {""x"": 0.6, ""y"": 2.5, ""yaw"": 0},
      ""goals"": [{""x"": 5, ""y"": 4, ""yaw"": 1.57}]
    }";

    static string CoursesDir => Path.Combine(AppContext.BaseDirectory, "Courses");

    [Fact]
    public void WallsBecomeBoxesThatCloseTheCorners()
    {
        var course = Course.FromJson(Small);
        var along = course.Blocks[0];
        Assert.Equal(BlockShape.Box, along.Shape);
        Assert.Equal((3.0, 0.0, 0.25), (along.Center.X, along.Center.Y, along.Center.Z));
        Assert.Equal(6.1, along.Size.X, 9);       // 6 m plus half the thickness at each end
        Assert.Equal((0.1, 0.5), (along.Size.Y, along.Size.Z));
        Assert.Equal(0.0, along.Yaw);
        Assert.Equal(Math.PI / 2, course.Blocks[1].Yaw, 9);
    }

    [Fact]
    public void ObstaclesStandOnTheFloor()
    {
        var course = Course.FromJson(Small);
        var box = course.Blocks[2];
        Assert.Equal((2.0, 1.0, 0.3), (box.Center.X, box.Center.Y, box.Center.Z));
        Assert.Equal((0.4, 0.3, 0.6), (box.Size.X, box.Size.Y, box.Size.Z));
        Assert.Equal(0.3, box.Yaw);
        var cylinder = course.Blocks[3];
        Assert.Equal(BlockShape.Cylinder, cylinder.Shape);
        Assert.Equal((0.3, 0.3, 0.6), (cylinder.Size.X, cylinder.Size.Y, cylinder.Size.Z));
        Assert.Equal(0.3, cylinder.Center.Z);
    }

    [Fact]
    public void ReadsTheStartAndGoals()
    {
        var course = Course.FromJson(Small);
        Assert.Equal("tiny", course.Name);
        Assert.Equal((0.0, 6.0, 0.0, 5.0), (course.MinX, course.MaxX, course.MinY, course.MaxY));
        Assert.Equal((0.6, 2.5, 0.0), (course.Start.X, course.Start.Y, course.Start.Yaw));
        Assert.Equal(1.57, Assert.Single(course.Goals).Yaw);
    }

    [Theory]
    [InlineData(@"""format"": 1", @"""format"": 2", "format 2, expected 1")]
    [InlineData(@"""shape"": ""cylinder""", @"""shape"": ""cone""", "obstacle 1: shape must be 'box' or 'cylinder'")]
    [InlineData(@"""radius"": 0.15", @"""radius"": 0", "obstacle 1: 'radius' must be above 0")]
    [InlineData(@"""x"": [0, 6]", @"""x"": [6, 0]", "bounds: 'x' must have min < max")]
    [InlineData(@"""y1"": 5, ""thickness"": 0.1, ""height"": 0.5", @"""y1"": 5, ""thickness"": 0.1, ""height"": ""tall""", "wall 1: 'height' must be a number")]
    [InlineData(@"""x"": [0, 6]", @"""x"": [6, 6]", "bounds: 'x' must have min < max")]
    [InlineData(@"""size"": [0.4, 0.3, 0.6]", @"""size"": [0.4, 0.3, 0.6, 1]", "obstacle 0: size must be [length, width, height]")]
    [InlineData(@"""size"": [0.4, 0.3, 0.6]", @"""size"": [0.4, 0, 0.6]", "obstacle 0 size: must be above 0")]
    [InlineData(@"""yaw"": 0.3", @"""yaw"": NaN", "obstacle 0: 'yaw' must be finite")]
    [InlineData(@"""walls"": [{", @"""walls"": [3, {", "wall 0: must be an object")]
    [InlineData(@"""obstacles"": [{", @"""obstacles"": [null, {", "obstacle 0: must be an object")]
    [InlineData(@"""goals"": [{""x"": 5, ""y"": 4, ""yaw"": 1.57}]", @"""goals"": []", "needs at least one goal")]
    [InlineData(@"""x1"": 6, ""y1"": 0, ""thickness"": 0.1", @"""x1"": 6, ""y1"": 0, ""thickness"": 0", "wall 0: 'thickness' must be above 0")]
    [InlineData(@"""y1"": 0, ""thickness"": 0.1, ""height"": 0.5", @"""y1"": 0, ""thickness"": 0.1, ""height"": 0", "wall 0: 'height' must be above 0")]
    [InlineData(@"""radius"": 0.15, ""height"": 0.6", @"""radius"": 0.15, ""height"": 0", "obstacle 1: 'height' must be above 0")]
    [InlineData(@"""x"": [0, 6]", @"""x"": [0, 6, 9]", "bounds: 'x' must be [min, max]")]
    // The same limits and inside checks as course.py's validate.
    [InlineData(@"""y"": [0, 5]", @"""y"": [-60, 60.5]", "bounds: 'y' spans 120.5 m, more than the 100 m limit")]
    [InlineData(@"""x"": [0, 6]", @"""x"": [1e20, 1.00000000000001e20]", "bounds: 'x' = [1E+20, 1.00000000000001E+20] goes past the 1000 m limit from the origin")]
    [InlineData(@"""x"": [0, 6]", @"""x"": [-1000.0001, -999]", "bounds: 'x' = [-1000.0001, -999] goes past")]
    [InlineData(@"""x1"": 6, ""y1"": 5", @"""x1"": 6.0000001, ""y1"": 5", "wall 1: 'x1' = 6.0000001 is outside bounds 'x' [0, 6]")]
    [InlineData(@"""x"": [0, 6]", @"""x"": [-1000.5, -999]", "bounds: 'x' = [-1000.5, -999] goes past the 1000 m limit")]
    // 2^90, too big for a long, so Newtonsoft reads a BigInteger. A double holds it exactly.
    [InlineData(@"""x"": [0, 6]", @"""x"": [0, 1237940039285380274899124224]", "bounds: 'x' = [0, 1.2379400392853803E+27] goes past the 1000 m limit")]
    [InlineData(@"""start"": {""x"": 0.6", @"""start"": {""x"": -0.1", "start: 'x' = -0.1 is outside bounds 'x' [0, 6]")]
    [InlineData(@"""goals"": [{""x"": 5, ""y"": 4", @"""goals"": [{""x"": 5, ""y"": 50", "goal 0: 'y' = 50 is outside bounds 'y' [0, 5]")]
    [InlineData(@"""x1"": 6, ""y1"": 5", @"""x1"": 6, ""y1"": 5.5", "wall 1: 'y1' = 5.5 is outside bounds 'y' [0, 5]")]
    [InlineData(@"""x0"": 0, ""y0"": 0", @"""x0"": -1e308, ""y0"": 0", "wall 0: 'x0' = -1E+308 is outside bounds 'x' [0, 6]")]
    public void BadCoursesNameTheProblem(string from, string to, string message)
    {
        Assert.Contains(from, Small);
        var e = Assert.Throws<CourseException>(() => Course.FromJson(Small.Replace(from, to)));
        Assert.Contains("tiny: " + message, e.Message);
    }

    [Theory]
    [InlineData(@"""name"": ""tiny""", @"""label"": ""tiny""")]
    [InlineData(@"""name"": ""tiny""", @"""name"": 7")]
    [InlineData(@"""name"": ""tiny""", @"""name"": """"")]
    public void ACourseNeedsAName(string from, string to)
    {
        Assert.Contains(from, Small);
        var e = Assert.Throws<CourseException>(() => Course.FromJson(Small.Replace(from, to)));
        Assert.Contains("'name' must be a non-empty string", e.Message);
    }

    [Fact]
    public void APoseOnTheEdgeAndLimitBoundsPass()
    {
        var course = Course.FromJson(Small
            .Replace(@"""x"": [0, 6]", @"""x"": [900, 1000]")
            .Replace(@"""y"": [0, 5]", @"""y"": [-1000, -995]")
            .Replace(@"""x0"": 0, ""y0"": 0, ""x1"": 6, ""y1"": 0", @"""x0"": 900, ""y0"": -1000, ""x1"": 1000, ""y1"": -1000")
            .Replace(@"""x0"": 6, ""y0"": 0, ""x1"": 6, ""y1"": 5", @"""x0"": 1000, ""y0"": -1000, ""x1"": 1000, ""y1"": -995")
            .Replace(@"""start"": {""x"": 0.6, ""y"": 2.5", @"""start"": {""x"": 900, ""y"": -995")
            .Replace(@"""goals"": [{""x"": 5, ""y"": 4", @"""goals"": [{""x"": 999, ""y"": -996"));
        Assert.Equal((900.0, 1000.0, -1000.0, -995.0), (course.MinX, course.MaxX, course.MinY, course.MaxY));
        Assert.Equal((900.0, -995.0), (course.Start.X, course.Start.Y));
    }

    [Fact]
    public void AnIntegerTooBigForADoubleIsACourseError()
    {
        // Newtonsoft refuses it while parsing, so it never reaches the bounds checks.
        var e = Assert.Throws<CourseException>(() => Course.FromJson(Small.Replace(@"""x"": [0, 6]", @"""x"": [0, " + new string('1', 400) + "]")));
        Assert.StartsWith("not a JSON course", e.Message);
    }

    [Fact]
    public void RejectsTextThatIsNotJson() =>
        Assert.Throws<CourseException>(() => Course.FromJson("walls: []"));

    [Fact]
    public void EveryCommittedCourseLoads()
    {
        var files = Directory.GetFiles(CoursesDir, "*.json");
        Assert.Equal(6, files.Length);
        foreach (var file in files)
        {
            var text = File.ReadAllText(file);
            var course = Course.FromJson(text);
            var raw = JObject.Parse(text);
            Assert.Equal(Path.GetFileNameWithoutExtension(file), course.Name);
            Assert.Equal(((JArray)raw["walls"]).Count + ((JArray)raw["obstacles"]).Count, course.Blocks.Count);
            Assert.Equal(((JArray)raw["goals"]).Count, course.Goals.Count);
        }
    }

    [Fact]
    public void NoStartOrGoalIsInsideASolid()
    {
        // The generator keeps every pose clear of walls and obstacles, so if the
        // blocks are built right, none of them contains a start or goal.
        foreach (var file in Directory.GetFiles(CoursesDir, "*.json"))
        {
            var course = Course.FromJson(File.ReadAllText(file));
            foreach (var pose in course.Goals.Append(course.Start))
                foreach (var block in course.Blocks)
                    Assert.False(Contains(block, pose.X, pose.Y), $"{course.Name}: ({pose.X}, {pose.Y}) is inside a {block.Shape}");
        }
    }

    [Fact]
    public void ABoxContainsItsOwnRotatedCorner()
    {
        var box = new Block(BlockShape.Box, new Vector3d(0, 0, 0.5), new Vector3d(2, 0.2, 1), Math.PI / 2);
        Assert.True(Contains(box, 0, 0.95));       // the long side now runs along y
        Assert.False(Contains(box, 0.95, 0));
    }

    static bool Contains(Block b, double x, double y)
    {
        double dx = x - b.Center.X, dy = y - b.Center.Y;
        if (b.Shape == BlockShape.Cylinder) return dx * dx + dy * dy <= b.Size.X * b.Size.X / 4;
        double c = Math.Cos(b.Yaw), s = Math.Sin(b.Yaw);
        double lx = c * dx + s * dy, ly = -s * dx + c * dy;
        return Math.Abs(lx) <= b.Size.X / 2 && Math.Abs(ly) <= b.Size.Y / 2;
    }
}
