// The Unity side of CI's Nav2 drive (the sim job in
// .github/workflows/unity.yml). It plays the Course scene with ROS connected,
// while ros2_ws/scripts/route_drive.sh runs bringup, Nav2 and the gate runner
// beside it, and holds the scene until that script writes its done file. The
// gate runner decides whether the route passed. This test only fails if the
// ROS side never finished, the scene isn't on the course the ROS side drives,
// the rover tipped, or the scene logged an error.
//
// One error is allowed while the bridge starts up. Each twin advertises its
// topic and starts publishing at once, and ROS-TCP-Endpoint answers "Not
// registered to publish topic" for the first messages it gets before it has
// made that topic's publisher. In CI it did so for ground_truth/pose and the
// ToF topics in the first seconds. Those messages are lost, and later ones get
// through. The same error after StartupGraceSeconds fails the test, as does any
// other error.
//
// TWINROVER_ROUTE_COURSE names the course. The scene builds it through
// WorldBuilder.CourseOverride, so one scene serves every course of the gate.
// TWINROVER_ROUTE_PROFILE names the gate's profile, such as
// twinrover_v1_outdoor for the iteration-7 yards, through
// RoverRig.ProfileOverride, so Unity's twins match the ROS side's profile.
// TWINROVER_ROUTE_FLEET, comma-separated profile names such as scout, adds
// rovers through WorldBuilder.FleetOverride, for ros2_ws/scripts/fleet_drive.sh
// (ADR 0010). Then every rover must stay upright.
//
// Without TWINROVER_ROUTE_DIR it's ignored, so the smoke test's run, which has
// no ROS, skips it. ROS-TCP-Connector connects to 127.0.0.1:10000, its default.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;
using TwinRover.Sim.Robot;
using TwinRover.Sim.World;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace TwinRover.Sim.SmokeTests
{
    public sealed class Nav2RouteTest
    {
        // The up axis's dot product with world up, as in SceneSmokeTests.
        const float MinUpright = 0.85f;
        // Seconds of wall time between progress lines in the editor log.
        const float LogEverySeconds = 15f;
        // Wall seconds after the scene loads in which the endpoint may still
        // be making publishers. In CI the errors came in the first 2 s.
        const float StartupGraceSeconds = 30f;
        const string NotRegistered = "Not registered to publish topic";

        [UnityTest, Timeout(45 * 60 * 1000)]
        public IEnumerator HoldTheCourseWhileNav2DrivesIt()
        {
            var dir = Environment.GetEnvironmentVariable("TWINROVER_ROUTE_DIR");
            if (string.IsNullOrEmpty(dir)) Assert.Ignore("TWINROVER_ROUTE_DIR isn't set, so there's no ROS side to drive the rover");
            var course = Environment.GetEnvironmentVariable("TWINROVER_ROUTE_COURSE");
            var profile = Environment.GetEnvironmentVariable("TWINROVER_ROUTE_PROFILE");
            // TrimEntries isn't in Unity's .NET Standard 2.1, so trim by hand.
            var fleet = (Environment.GetEnvironmentVariable("TWINROVER_ROUTE_FLEET") ?? "")
                .Split(',').Select(name => name.Trim()).Where(name => name.Length > 0).ToArray();
            var limit = float.TryParse(Environment.GetEnvironmentVariable("TWINROVER_ROUTE_TIMEOUT_S"), out var s) ? s : 1800f;
            var done = Path.Combine(dir, "done");

            // Leave CPU for ROS on the same runner. Physics still steps at its
            // fixed rate, and the lidar and IMU publish from those steps.
            Application.targetFrameRate = 100;

            // Collect errors here instead of failing on the first, so the
            // startup ones can be let through.
            var errors = new List<string>();
            var startupErrors = 0;
            var loaded = Time.realtimeSinceStartup;
            Application.LogCallback onLog = (message, stack, type) =>
            {
                if (type != LogType.Error && type != LogType.Exception && type != LogType.Assert) return;
                if (message.Contains(NotRegistered) && Time.realtimeSinceStartup - loaded < StartupGraceSeconds)
                    startupErrors++;
                else
                    errors.Add($"{type}: {message}");
            };
            LogAssert.ignoreFailingMessages = true;
            Application.logMessageReceived += onLog;
            WorldBuilder.CourseOverride = string.IsNullOrEmpty(course) ? null : course;
            RoverRig.ProfileOverride = string.IsNullOrEmpty(profile) ? null : profile;
            WorldBuilder.FleetOverride = fleet.Length > 0 ? fleet : null;
            try
            {
                yield return SceneManager.LoadSceneAsync("Course", LoadSceneMode.Single);
                yield return new WaitForFixedUpdate();

                var builder = UnityEngine.Object.FindAnyObjectByType<WorldBuilder>();
                Assert.That(builder, Is.Not.Null, "no WorldBuilder in Course");
                if (!string.IsNullOrEmpty(course))
                    Assert.That(builder.courseName, Is.EqualTo(course), "the scene builds another course than the ROS side drives");
                Assert.That(builder.Fleet.Count, Is.EqualTo(1 + fleet.Length), "WorldBuilder didn't place every rover");
                var rig = builder.Fleet[0];
                if (!string.IsNullOrEmpty(profile))
                    Assert.That(rig.profileName, Is.EqualTo(profile), "the rover has another profile than the ROS side");
                var roots = builder.Fleet.Select(r => r.GetComponentsInChildren<ArticulationBody>().First(b => b.isRoot)).ToList();
                var root = roots[0];

                var started = Time.realtimeSinceStartup;
                var nextLog = started;
                var minUp = 1f;
                while (!File.Exists(done))
                {
                    var now = Time.realtimeSinceStartup;
                    Assert.That(now - started, Is.LessThan(limit), $"the ROS side didn't write {done} in {limit:F0} s");
                    Assert.That(errors, Is.Empty, "the scene logged errors");
                    foreach (var r in roots) minUp = Mathf.Min(minUp, Vector3.Dot(r.transform.up, Vector3.up));
                    if (now >= nextLog)
                    {
                        var p = root.transform.position;
                        Debug.Log($"route: {now - started:F0} s wall, {Time.time:F1} s sim, rover at Unity ({p.x:F2}, {p.z:F2}), lowest up axis {minUp:F2}");
                        nextLog = now + LogEverySeconds;
                    }
                    yield return null;
                }
                Debug.Log($"route: the ROS side finished with exit code {File.ReadAllText(done).Trim()} after {Time.realtimeSinceStartup - started:F0} s, at {Time.time:F1} s sim");
                Debug.Log($"route: {startupErrors} \"{NotRegistered}\" errors while the bridge started up, {errors.Count} other errors");
                Assert.That(errors, Is.Empty, "the scene logged errors");
                Assert.That(minUp, Is.GreaterThan(MinUpright), $"a rover tipped: lowest up axis {minUp:F2}");
            }
            finally
            {
                WorldBuilder.CourseOverride = null;
                WorldBuilder.FleetOverride = null;
                RoverRig.ProfileOverride = null;
                Application.logMessageReceived -= onLog;
                LogAssert.ignoreFailingMessages = false;
            }
        }
    }
}
