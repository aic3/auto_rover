using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using TwinRover.Sim.Core;
using Xunit;

public class RosNamesTests
{
    [Theory]
    [InlineData("rover_1", "scan", "/rover_1/scan")]
    [InlineData("/rover_1/", "cmd_vel/nav", "/rover_1/cmd_vel/nav")]
    [InlineData("rover_1", "tf", "/rover_1/tf")]
    [InlineData("rover_1", "/clock", "/clock")]
    [InlineData("", "scan", "/scan")]
    public void ResolvesLikeRclcpp(string ns, string topic, string expected) =>
        Assert.Equal(expected, RosNames.Resolve(ns, topic));

    [Theory]
    [InlineData("rover_1", "")]
    [InlineData("rover_1", "1scan")]
    [InlineData("rover 1", "scan")]
    [InlineData("rover_1", "tof//left")]
    public void RejectsInvalidNames(string ns, string topic) =>
        Assert.Throws<ArgumentException>(() => RosNames.Resolve(ns, topic));
}

public class RosFramesTests
{
    const double Eps = 1e-9;

    [Fact]
    public void UnityForwardIsRosForward()
    {
        var r = RosFrames.ToRos(0, 0, 1);          // Unity +z, forward
        Assert.Equal((1.0, 0.0, 0.0), (r.X, r.Y, r.Z));
        r = RosFrames.ToRos(-1, 0, 0);             // Unity -x, left
        Assert.Equal((0.0, 1.0, 0.0), (r.X, r.Y, r.Z));
        r = RosFrames.ToRos(0, 1, 0);              // Unity +y, up
        Assert.Equal((0.0, 0.0, 1.0), (r.X, r.Y, r.Z));
    }

    [Fact]
    public void VectorsRoundTrip()
    {
        var r = RosFrames.ToRos(0.3, -1.2, 2.5);
        Assert.Equal((0.3, -1.2, 2.5), RosFrames.ToUnity(r));
        var w = RosFrames.AngularToRos(0.3, -1.2, 2.5);
        Assert.Equal((0.3, -1.2, 2.5), RosFrames.AngularToUnity(w));
    }

    [Fact]
    public void UnityClockwiseYawIsNegativeRosYawRate()
    {
        // A positive rate about Unity's +y turns clockwise seen from above.
        var w = RosFrames.AngularToRos(0, 1.5, 0);
        Assert.Equal(-1.5, w.Z, 9);
    }

    [Fact]
    public void UnityYawTurnIsTheMirroredRosYaw()
    {
        // 90 degrees about Unity +y turns right, which is -90 degrees about ROS +z.
        var s = Math.Sqrt(0.5);
        var q = RosFrames.ToRos(0, s, 0, s);
        var yaw = 2 * Math.Atan2(q.Z, q.W);
        yaw = Math.Atan2(Math.Sin(yaw), Math.Cos(yaw));
        Assert.Equal(-Math.PI / 2, yaw, 9);
        Assert.True(Math.Abs(q.X) < Eps && Math.Abs(q.Y) < Eps);
        Assert.Equal((0.0, s, 0.0, s), RosFrames.ToUnity(q));
    }

    [Fact]
    public void RosCommandsReachUnityTheRightWayRound()
    {
        // The drive twin's direction: cmd_vel in ROS, applied in Unity.
        Assert.Equal((0.0, 0.0, 1.0), RosFrames.ToUnity(new Vector3d(1, 0, 0)));         // ahead is Unity +z
        Assert.Equal((-1.0, 0.0, 0.0), RosFrames.ToUnity(new Vector3d(0, 1, 0)));        // left is Unity -x
        // A positive ROS yaw rate turns left, which is a negative rate about Unity +y.
        Assert.Equal((0.0, -0.8, 0.0), RosFrames.AngularToUnity(new Vector3d(0, 0, 0.8)));
        // 90 degrees of ROS yaw turns Unity forward (+z) to Unity left (-x).
        var s = Math.Sqrt(0.5);
        var (x, y, z, w) = RosFrames.ToUnity(new Quaterniond(0, 0, s, s));
        // Rotate (0, 0, 1) by (x, y, z, w): v' = v + 2w(q x v) + 2 q x (q x v), with q = (x, y, z).
        double cx = y, cy = -x, cz = 0;                       // q x (0, 0, 1)
        var rotated = (2 * w * cx + 2 * (y * cz - z * cy),
                       2 * w * cy + 2 * (z * cx - x * cz),
                       1 + 2 * (x * cy - y * cx));
        Assert.Equal(-1, rotated.Item1, 9);
        Assert.Equal(0, rotated.Item2, 9);
        Assert.Equal(0, rotated.Item3, 9);
    }

    [Theory]
    [InlineData(0.3)]
    [InlineData(1.2)]
    [InlineData(-2.5)]
    public void AYawedBoxKeepsItsLengthAlongItsYaw(double yaw)
    {
        // How WorldBuilder places a block: a unit cube scaled by SizeToUnity and
        // rotated by FromYaw, both in Unity. Each scaled local axis, turned back
        // into ROS, should be the box's length, width and height.
        var (sx, sy, sz) = RosFrames.SizeToUnity(new Vector3d(2.0, 0.5, 0.3));
        var q = RosFrames.ToUnity(RosFrames.FromYaw(yaw));
        Vector3d Edge(double x, double y, double z)
        {
            var (rx, ry, rz) = Rotate(q, (x, y, z));
            return RosFrames.ToRos(rx, ry, rz);
        }
        var length = Edge(0, 0, sz);
        var width = Edge(sx, 0, 0);
        var height = Edge(0, sy, 0);
        Assert.Equal(2.0 * Math.Cos(yaw), length.X, 9);
        Assert.Equal(2.0 * Math.Sin(yaw), length.Y, 9);
        Assert.Equal(0.0, length.Z, 9);
        // Unity +x is ROS -y, so a positive width lies to the right of the length.
        // A negative scale would mirror the mesh.
        Assert.Equal(0.5 * Math.Sin(yaw), width.X, 9);
        Assert.Equal(-0.5 * Math.Cos(yaw), width.Y, 9);
        Assert.Equal((0.0, 0.0, 0.3), (Math.Round(height.X, 9), Math.Round(height.Y, 9), Math.Round(height.Z, 9)));
    }

    static (double, double, double) Rotate((double x, double y, double z, double w) q, (double x, double y, double z) v)
    {
        // v' = v + 2w(q x v) + 2 q x (q x v), with q = (x, y, z)
        double cx = q.y * v.z - q.z * v.y, cy = q.z * v.x - q.x * v.z, cz = q.x * v.y - q.y * v.x;
        double dx = q.y * cz - q.z * cy, dy = q.z * cx - q.x * cz, dz = q.x * cy - q.y * cx;
        return (v.x + 2 * (q.w * cx + dx), v.y + 2 * (q.w * cy + dy), v.z + 2 * (q.w * cz + dz));
    }

    [Fact]
    public void FromYawTurnsAboutZ()
    {
        var q = RosFrames.FromYaw(Math.PI);
        Assert.Equal((0.0, 0.0, 1.0, 0.0), (q.X, q.Y, Math.Round(q.Z, 9), Math.Round(q.W, 9)));
    }
}

public class RosTimeTests
{
    [Theory]
    [InlineData(12.25, 12, 250_000_000u)]
    [InlineData(0.9999999999, 1, 0u)]
    [InlineData(0.0, 0, 0u)]
    [InlineData(-0.5, -1, 500_000_000u)]
    [InlineData(-2.0, -2, 0u)]
    public void FromSeconds(double seconds, int sec, uint nanosec) =>
        Assert.Equal(new RosTime(sec, nanosec), RosTime.FromSeconds(seconds));

    [Theory]
    [InlineData(12.25, "12.250000000")]
    [InlineData(-0.5, "-0.500000000")]
    [InlineData(-1.25, "-1.250000000")]
    [InlineData(0.0, "0.000000000")]
    public void PrintsAsSeconds(double seconds, string text) =>
        Assert.Equal(text, RosTime.FromSeconds(seconds).ToString());

    [Theory]
    [InlineData(double.NaN)]
    [InlineData(double.PositiveInfinity)]
    [InlineData(3e9)]
    [InlineData(-3e9)]
    public void RefusesTimesAStampCannotHold(double seconds) =>
        Assert.Throws<ArgumentOutOfRangeException>(() => RosTime.FromSeconds(seconds));
}

public class RobotProfileTests
{
    static RobotProfile Load(string name) =>
        RobotProfile.FromJson(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", name + ".json")));

    [Fact]
    public void EveryGeneratedProfileLoads()
    {
        var files = Directory.GetFiles(Path.Combine(AppContext.BaseDirectory, "Profiles"), "*.json");
        Assert.NotEmpty(files);
        foreach (var file in files)
        {
            var p = RobotProfile.FromJson(File.ReadAllText(file));
            Assert.Equal(Path.GetFileNameWithoutExtension(file), p.Name);
            Assert.False(string.IsNullOrEmpty(p.Namespace));
            Assert.True(p.Geometry.WheelRadius > 0 && p.Drive.MaxSpeed > 0);
        }
    }

    [Fact]
    public void V1HasTheLidarTheTwinsNeed()
    {
        var p = Load("twinrover_v1");
        Assert.Equal("rover_1", p.Namespace);
        Assert.Equal("/rover_1/scan", p.TopicFor("lidar"));
        var lidar = p.Sensors["lidar"];
        Assert.Equal("lidar_2d", lidar.Type);
        Assert.Equal(12.0, lidar.Param("range_max", 0.0));
        Assert.Equal(0.095, lidar.Xyz[2], 9);
        Assert.Contains("lidar", p.EnabledSensors.Select(s => s.Key));
    }

    [Fact]
    public void ChassisHasNoEnabledLidar() =>
        Assert.DoesNotContain("lidar", Load("twinrover_v1_chassis").EnabledSensors.Select(s => s.Key));

    [Fact]
    public void MissingParamFallsBack() =>
        Assert.Equal(7, Load("twinrover_v1").Sensors["imu"].Param("no_such_key", 7));

    [Theory]
    [InlineData("2")]
    [InlineData("1.0")]
    [InlineData("0.6")]
    [InlineData("\"1\"")]
    [InlineData("\"abc\"")]
    [InlineData("[1]")]
    [InlineData("true")]
    [InlineData("99999999999999999999")]
    public void RejectsAnythingButSchemaOne(string version)
    {
        var e = Assert.Throws<ProfileException>(() => RobotProfile.FromJson($"{{\"schema_version\": {version}, \"name\": \"x\"}}"));
        Assert.Contains($"x: schema_version {version}, expected 1", e.Message);
    }

    static string V1WithChange(string path, JToken value)
    {
        var raw = JObject.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Profiles", "twinrover_v1.json")));
        raw.SelectToken(path).Replace(value);
        return raw.ToString();
    }

    [Fact]
    public void ABadLayoutIsAProfileError()
    {
        var e = Assert.Throws<ProfileException>(() => RobotProfile.FromJson(V1WithChange("geometry", new JArray(1, 2))));
        Assert.StartsWith("twinrover_v1: ", e.Message);
    }

    [Fact]
    public void EnabledSensorsMustMatchTheList()
    {
        var e = Assert.Throws<ProfileException>(() => RobotProfile.FromJson(V1WithChange("sensors.lidar.enabled", false)));
        Assert.Contains("doesn't match the sensors with enabled: true", e.Message);
    }

    [Fact]
    public void ASensorWithoutEnabledIsEnabled()
    {
        var raw = JObject.Parse(V1WithChange("name", "twinrover_v1"));
        ((JObject)raw["sensors"]["lidar"]).Remove("enabled");
        Assert.True(RobotProfile.FromJson(raw.ToString()).Sensor("lidar").Enabled);
    }

    [Fact]
    public void ANullSensorOrARepeatedNameIsAnError()
    {
        var e = Assert.Throws<ProfileException>(() => RobotProfile.FromJson(V1WithChange("sensors.lidar", JValue.CreateNull())));
        Assert.Contains("sensor lidar is null", e.Message);
        var raw = JObject.Parse(V1WithChange("name", "twinrover_v1"));
        ((JArray)raw["enabled_sensors"]).Add("bumper");
        Assert.Throws<ProfileException>(() => RobotProfile.FromJson(raw.ToString()));
    }

    [Fact]
    public void NullSensorsAreAnError() =>
        // enabled_sensors still names sensors, so an empty sensors map doesn't match it.
        Assert.Throws<ProfileException>(() => RobotProfile.FromJson(V1WithChange("sensors", JValue.CreateNull())));

    [Fact]
    public void ANewerLayoutGetsTheSchemaErrorNotAParseError()
    {
        // Version 2 might make sensors a list. The version check must come first.
        var e = Assert.Throws<ProfileException>(() =>
            RobotProfile.FromJson("{\"schema_version\": 2, \"name\": \"x\", \"sensors\": [1, 2]}"));
        Assert.Contains("schema_version 2", e.Message);
        Assert.Throws<ProfileException>(() => RobotProfile.FromJson("not json"));
    }

    [Fact]
    public void EnabledSensorsFollowTheLoadersList()
    {
        var p = Load("twinrover_v1");
        Assert.Equal(p.EnabledSensorNames, p.EnabledSensors.Select(s => s.Key));
        Assert.All(p.EnabledSensors, s => Assert.True(s.Value.Enabled));
        Assert.Equal("lidar", p.Sensor("lidar").Name);
    }

    [Fact]
    public void AnUnknownSensorNamesTheProfile()
    {
        var e = Assert.Throws<ProfileException>(() => Load("twinrover_v1").TopicFor("sonar"));
        Assert.Contains("twinrover_v1: no sensor sonar", e.Message);
    }

    [Fact]
    public void ParamsAreNotRoundedOrMisreadSilently()
    {
        var lidar = Load("twinrover_v1").Sensor("lidar");
        lidar.Params["samples_per_scan"] = 450.5;
        var e = Assert.Throws<ProfileException>(() => lidar.Param("samples_per_scan", 0));
        Assert.Contains("sensors.lidar.params.samples_per_scan", e.Message);
        lidar.Params["samples_per_scan"] = 450.0;
        Assert.Equal(450, lidar.Param("samples_per_scan", 0));
        lidar.Params["range_max"] = "far";
        e = Assert.Throws<ProfileException>(() => lidar.Param("range_max", 0.0));
        Assert.Contains("sensors.lidar.params.range_max", e.Message);

        lidar.Params["n"] = 12.7;
        Assert.Throws<ProfileException>(() => lidar.Param<int?>("n", null));
        Assert.Throws<ProfileException>(() => lidar.Param<ulong>("n", 0));
        lidar.Params["n"] = 30_000_000_000;
        e = Assert.Throws<ProfileException>(() => lidar.Param("n", 0));
        Assert.Contains("sensors.lidar.params.n", e.Message);
        lidar.Params["n"] = 7;
        Assert.Throws<ProfileException>(() => lidar.Param("n", Reliability.Reliable));
        lidar.Params["n"] = "BestEffort";
        Assert.Equal(Reliability.BestEffort, lidar.Param("n", Reliability.Reliable));
    }
}
