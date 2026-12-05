using System;
using System.IO;
using System.Linq;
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
}

public class RosTimeTests
{
    [Theory]
    [InlineData(12.25, 12, 250_000_000u)]
    [InlineData(0.9999999999, 1, 0u)]
    [InlineData(0.0, 0, 0u)]
    public void FromSeconds(double seconds, int sec, uint nanosec) =>
        Assert.Equal(new RosTime(sec, nanosec), RosTime.FromSeconds(seconds));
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

    [Fact]
    public void RejectsAnotherSchema() =>
        Assert.Throws<ProfileException>(() => RobotProfile.FromJson("{\"schema_version\": 2, \"name\": \"x\"}"));
}
