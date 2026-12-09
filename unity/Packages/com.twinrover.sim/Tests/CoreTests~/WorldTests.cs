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
    // The limit comes before min < max, as in course.py, so both readers give the same message.
    [InlineData(@"""x"": [0, 6]", @"""x"": [2000, 1000]", "bounds: 'x' = [2000, 1000] goes past")]
    [InlineData(@"""x"": [0, 6]", @"""x"": [100000000000000000000, 100000000000000000006]", "bounds: 'x' = [1E+20, 1E+20] goes past")]
    [InlineData(@"""x1"": 6, ""y1"": 5", @"""x1"": 6.0000001, ""y1"": 5", "wall 1: 'x1' = 6.0000001 is outside bounds 'x' [0, 6]")]
    [InlineData(@"""x"": [0, 6]", @"""x"": [-1000.5, -999]", "bounds: 'x' = [-1000.5, -999] goes past the 1000 m limit")]
    // 10^26 is too big for a long, so Newtonsoft reads a BigInteger. Its own conversion gives
    // 9.999999999999999E+25. Parsing the digits gives 1E+26, as Python's float() does.
    [InlineData(@"""x"": [0, 6]", @"""x"": [0, 100000000000000000000000000]", "bounds: 'x' = [0, 1E+26] goes past the 1000 m limit")]
    // 2^90 is also a BigInteger, and a double holds it exactly.
    [InlineData(@"""x"": [0, 6]", @"""x"": [0, 1237940039285380274899124224]", "bounds: 'x' = [0, 1.2379400392853803E+27] goes past the 1000 m limit")]
    [InlineData(@"""start"": {""x"": 0.6", @"""start"": {""x"": -0.1", "start: 'x' = -0.1 is outside bounds 'x' [0, 6]")]
    [InlineData(@"""goals"": [{""x"": 5, ""y"": 4", @"""goals"": [{""x"": 5, ""y"": 50", "goal 0: 'y' = 50 is outside bounds 'y' [0, 5]")]
    [InlineData(@"""x1"": 6, ""y1"": 5", @"""x1"": 6, ""y1"": 5.5", "wall 1: 'y1' = 5.5 is outside bounds 'y' [0, 5]")]
    [InlineData(@"""x0"": 0, ""y0"": 0", @"""x0"": -1e308, ""y0"": 0", "wall 0: 'x0' = -1E+308 is outside bounds 'x' [0, 6]")]
    [InlineData(@"""x"": 4, ""y"": 3", @"""x"": 6.0000001, ""y"": 3", "obstacle 1: 'x' = 6.0000001 is outside bounds 'x' [0, 6]")]
    [InlineData(@"""x"": 2, ""y"": 1", @"""x"": 2, ""y"": -1e300", "obstacle 0: 'y' = -1E+300 is outside bounds 'y' [0, 5]")]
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
            .Replace(@"""goals"": [{""x"": 5, ""y"": 4", @"""goals"": [{""x"": 999, ""y"": -996")
            .Replace(@"""x"": 2, ""y"": 1", @"""x"": 950, ""y"": -997")
            // An obstacle centered on the corner is allowed. Only its center must be inside.
            .Replace(@"""x"": 4, ""y"": 3", @"""x"": 1000, ""y"": -995"));
        Assert.Equal((900.0, 1000.0, -1000.0, -995.0), (course.MinX, course.MaxX, course.MinY, course.MaxY));
        Assert.Equal((900.0, -995.0), (course.Start.X, course.Start.Y));
    }

    [Fact]
    public void OneBomAtTheStartIsDropped()
    {
        // course.load drops one BOM and refuses a second.
        Assert.Equal("tiny", Course.FromJson("\uFEFF" + Small).Name);
        Assert.StartsWith("not a JSON course", Assert.Throws<CourseException>(() => Course.FromJson("\uFEFF\uFEFF" + Small)).Message);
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
        // Every gate's courses: 6 for iteration 0 and 3 yards for iteration 7.
        var files = Directory.GetFiles(CoursesDir, "*.json");
        Assert.Equal(9, files.Length);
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

    public static TheoryData<string> SharedCases()
    {
        // ros2_ws/src/twinrover_eval/test/course_cases, which test_course.py also runs.
        var data = new TheoryData<string>();
        foreach (var file in Directory.GetFiles(Path.Combine(AppContext.BaseDirectory, "CourseCases"), "*.json").OrderBy(f => f))
            data.Add(Path.GetFileName(file));
        return data;
    }

    [Theory]
    [MemberData(nameof(SharedCases))]
    public void SharedCourseCases(string file)
    {
        // Bytes, as WorldBuilder reads them, so the decoding is tested too.
        var bytes = File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "CourseCases", file));
        if (file.StartsWith("good_"))
        {
            Course.FromUtf8(bytes);
            return;
        }
        var e = Assert.Throws<CourseException>(() => Course.FromUtf8(bytes));
        Assert.Equal(file.StartsWith("syntax_"), e.Message.StartsWith("not a JSON course"));
    }

    [Fact]
    public void ThereAreSharedCourseCasesOfEachKind()
    {
        var names = Directory.GetFiles(Path.Combine(AppContext.BaseDirectory, "CourseCases"), "*.json").Select(Path.GetFileName).ToList();
        foreach (var prefix in new[] { "good_", "bad_", "syntax_" })
            Assert.Contains(names, n => n.StartsWith(prefix));
        Assert.All(names, n => Assert.Matches("^(good|bad|syntax)_", n));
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

    static string WithExtra(string extra) => Small.Substring(0, Small.LastIndexOf('}')) + ", " + extra + "}";

    [Fact]
    public void AFlatCourseHasNoHillsAndNoSun()
    {
        var course = Course.FromJson(Small);
        Assert.Empty(course.Hills);
        Assert.Equal(0.0, course.SunKlux);
        Assert.Equal(0.0, course.GroundHeight(3, 2));
    }

    [Fact]
    public void AHillIsARaisedCosine()
    {
        // The same numbers as test_a_hill_is_a_raised_cosine in test_course.py.
        var course = Course.FromJson(WithExtra(@"""terrain"": {""hills"": [{""x"": 2, ""y"": 1.5, ""radius"": 1.0, ""height"": 0.1}]}"));
        Assert.Equal(0.1, course.GroundHeight(2, 1.5), 12);
        Assert.Equal(0.05, course.GroundHeight(2.5, 1.5), 12);
        Assert.Equal(0.0, course.GroundHeight(3, 1.5), 12);
        Assert.Equal(0.0, course.GroundHeight(3.5, 1.5));
    }

    [Fact]
    public void OverlappingHillsAreRefused()
    {
        var e = Assert.Throws<CourseException>(() => Course.FromJson(WithExtra(@"""terrain"": {""hills"": [
            {""x"": 2, ""y"": 1.5, ""radius"": 1.0, ""height"": 0.1}, {""x"": 2.5, ""y"": 1.5, ""radius"": 1.0, ""height"": 0.1}]}")));
        Assert.Contains("hill 1 overlaps hill 0", e.Message);
        // Touching is fine.
        Course.FromJson(WithExtra(@"""terrain"": {""hills"": [
            {""x"": 1, ""y"": 1.5, ""radius"": 0.9, ""height"": 0.1}, {""x"": 2.9, ""y"": 1.5, ""radius"": 1.0, ""height"": 0.1}]}"));
    }

    [Fact]
    public void TheSlopeIsSteepestHalfwayOut()
    {
        var hill = new Hill(2, 1.5, 1.0, 0.1);
        const double step = 1e-6;
        var rise = hill.HeightAt(2.5 + step, 1.5) - hill.HeightAt(2.5 - step, 1.5);
        Assert.Equal(hill.SlopeDeg, Math.Atan(Math.Abs(rise) / (2 * step)) * 180 / Math.PI, 5);
    }

    [Fact]
    public void ReadsTheSun() =>
        Assert.Equal(61.5, Course.FromJson(WithExtra(@"""sun"": {""illuminance_klux"": 61.5}")).SunKlux);

    [Theory]
    [InlineData(@"""terrain"": []", "'terrain' must be an object")]
    [InlineData(@"""terrain"": {""hills"": [5]}", "hill 0: must be an object")]
    [InlineData(@"""terrain"": {""hills"": [{""x"": 1, ""y"": 1, ""radius"": 1}]}", "hill 0: 'height' must be a number")]
    [InlineData(@"""terrain"": {""hills"": [{""x"": 1, ""y"": 1, ""radius"": 0.5, ""height"": 0.1}]}", "hill 0: 17.4 deg steep, more than 10")]
    [InlineData(@"""terrain"": {""hills"": [{""x"": 1, ""y"": 9, ""radius"": 1, ""height"": 0.1}]}", "hill 0: 'y' = 9 is outside")]
    [InlineData(@"""sun"": 80", "'sun' must be an object")]
    [InlineData(@"""sun"": {""illuminance_klux"": true}", "sun: 'illuminance_klux' must be a number")]
    [InlineData(@"""sun"": {""illuminance_klux"": -1}", "sun: 'illuminance_klux' must be from 0 to 150")]
    public void TerrainAndSunProblemsAreNamed(string extra, string message)
    {
        var e = Assert.Throws<CourseException>(() => Course.FromJson(WithExtra(extra)));
        Assert.Contains(message, e.Message);
    }

    [Fact]
    public void EveryYardHasHillsAndSun()
    {
        foreach (var file in Directory.GetFiles(CoursesDir, "yard_*.json"))
        {
            var course = Course.FromJson(File.ReadAllText(file));
            Assert.NotEmpty(course.Hills);
            Assert.InRange(course.SunKlux, 20, 100);
            Assert.Equal(0.0, course.GroundHeight(course.Start.X, course.Start.Y));
        }
    }
}

public class StrictJsonTests
{
    // Python's json.loads accepts each of these.
    [Theory]
    [InlineData("{\"a\": [1, 2.5, -0.0, 1e5, 1E-3, true, false, null]}")]
    [InlineData("[NaN, Infinity, -Infinity]")]
    [InlineData("\"x\\u00e9\\n\\/\\\"\"")]
    [InlineData(" \t\r\n[ ] ")]
    [InlineData("0")]
    public void AcceptsWhatPythonAccepts(string text) => Assert.Null(StrictJson.Problem(text));

    // Python's json.loads refuses each of these.
    [Theory]
    [InlineData("[1,]")]
    [InlineData("{\"a\": 1,}")]
    [InlineData("-NaN")]
    [InlineData("1.")]
    [InlineData("1e")]
    [InlineData("-")]
    [InlineData("01")]
    [InlineData("00")]
    [InlineData("-00")]
    [InlineData("\"\\x\"")]
    [InlineData("\"\\u12\"")]
    [InlineData("\"open")]
    [InlineData("\f1")]
    [InlineData("")]
    [InlineData("{\"a\" 1}")]
    [InlineData("tru")]
    public void RefusesWhatPythonRefuses(string text) => Assert.NotNull(StrictJson.Problem(text));

    [Fact]
    public void RefusesNestingPastTheLimitWithoutOverflowingTheStack()
    {
        Assert.Null(StrictJson.Problem(new string('[', 64) + new string(']', 64)));
        Assert.StartsWith("nested more than 64 deep", StrictJson.Problem(new string('[', 65) + new string(']', 65)));
        Assert.StartsWith("nested more than 64 deep", StrictJson.Problem(new string('[', 100000)));
        Assert.Null(StrictJson.Problem(string.Concat(Enumerable.Repeat("{\"a\": ", 63)) + "{}" + new string('}', 63)));
        Assert.StartsWith("nested more than 64 deep", StrictJson.Problem(string.Concat(Enumerable.Repeat("{\"a\": ", 64)) + "{}" + new string('}', 64)));
        // Depth goes back down when a list or object closes.
        Assert.Null(StrictJson.Problem("[" + string.Join(",", Enumerable.Repeat(new string('[', 63) + new string(']', 63), 3)) + "]"));
    }

    // Python says "line 2 column 4" for the same text.
    [Fact]
    public void SaysWhereTheProblemIs() =>
        Assert.Equal("expected ',' or ']' at line 2 column 4", StrictJson.Problem("[1,\n 2 3]"));
}

public class TerrainMeshTests
{
    const string Hilly = @"{
      ""format"": 1, ""name"": ""hilly"",
      ""bounds"": {""x"": [0, 6], ""y"": [0, 4]},
      ""walls"": [], ""obstacles"": [],
      ""start"": {""x"": 0.6, ""y"": 2, ""yaw"": 0},
      ""goals"": [{""x"": 5, ""y"": 3, ""yaw"": 0}],
      ""terrain"": {""hills"": [{""x"": 3, ""y"": 2, ""radius"": 1.5, ""height"": 0.1}]}
    }";

    [Fact]
    public void TheGridCoversTheBoundsAndTheMargin()
    {
        var mesh = TerrainMesh.Build(Course.FromJson(Hilly), margin: 1, step: 0.1);
        Assert.Equal((81, 61), (mesh.Columns, mesh.Rows));   // 8 m and 6 m at 0.1 m
        Assert.Equal(81 * 61, mesh.Vertices.Length);
        Assert.Equal(6 * 80 * 60, mesh.Triangles.Length);
        Assert.Equal((-1.0, -1.0), (mesh.Vertices[0].X, mesh.Vertices[0].Y));
        var last = mesh.Vertices[mesh.Vertices.Length - 1];
        Assert.Equal(7.0, last.X, 9);
        Assert.Equal(5.0, last.Y, 9);
    }

    [Fact]
    public void VerticesSitOnTheGround()
    {
        var course = Course.FromJson(Hilly);
        var mesh = TerrainMesh.Build(course, margin: 1, step: 0.1);
        Assert.All(mesh.Vertices, v => Assert.Equal(course.GroundHeight(v.X, v.Y), v.Z, 12));
        Assert.Equal(0.1, mesh.Vertices.Max(v => v.Z), 9);   // the hill's top is on a vertex
    }

    [Fact]
    public void EveryTriangleFacesUp()
    {
        var mesh = TerrainMesh.Build(Course.FromJson(Hilly), margin: 1, step: 0.25);
        for (var t = 0; t < mesh.Triangles.Length; t += 3)
        {
            Vector3d a = mesh.Vertices[mesh.Triangles[t]], b = mesh.Vertices[mesh.Triangles[t + 1]], c = mesh.Vertices[mesh.Triangles[t + 2]];
            var normalZ = (b.X - a.X) * (c.Y - a.Y) - (b.Y - a.Y) * (c.X - a.X);
            Assert.True(normalZ > 0, $"triangle {t / 3} faces down");
        }
    }

    [Fact]
    public void UnityTrianglesFaceUpAfterTheAxesChange()
    {
        // Unity's front faces wind clockwise as seen from the front, so for the
        // ground to face up, Vector3.Cross(b - a, c - a) must point up (Unity's y).
        // Vector3.Cross is the usual component formula, written out below.
        var mesh = TerrainMesh.Build(Course.FromJson(Hilly), margin: 1, step: 0.25);
        var unity = mesh.Vertices.Select(v => RosFrames.ToUnity(v)).ToArray();
        var tris = mesh.UnityTriangles();
        Assert.Equal(mesh.Triangles.Length, tris.Length);
        for (var t = 0; t < tris.Length; t += 3)
        {
            var (a, b, c) = (unity[tris[t]], unity[tris[t + 1]], unity[tris[t + 2]]);
            var crossY = (b.z - a.z) * (c.x - a.x) - (b.x - a.x) * (c.z - a.z);
            Assert.True(crossY > 0, $"triangle {t / 3} faces down in Unity");
        }
    }

    [Fact]
    public void ABigCourseIsCapped()
    {
        var big = Hilly.Replace(@"""x"": [0, 6], ""y"": [0, 4]", @"""x"": [0, 100], ""y"": [0, 100]");
        var mesh = TerrainMesh.Build(Course.FromJson(big), margin: 1, step: 0.1);
        Assert.Equal((TerrainMesh.MaxVerticesPerSide, TerrainMesh.MaxVerticesPerSide), (mesh.Columns, mesh.Rows));
    }

    [Theory]
    [InlineData(-1.0, 0.1)]
    [InlineData(1.0, 0.0)]
    [InlineData(1.0, double.NaN)]
    public void BadSizesAreRefused(double margin, double step) =>
        Assert.Throws<ArgumentOutOfRangeException>(() => TerrainMesh.Build(Course.FromJson(Hilly), margin, step));
}
