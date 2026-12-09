// Headless smoke test for the two scenes (issue #112, item 6). CI's unity
// workflow runs it in the batch-mode editor, in GameCI's unityci/editor
// image, without ROS. Each
// test loads a scene, lets physics run for a few seconds and checks that the
// rover came up: its profile loaded, it's upright, and it stayed where it was
// put. The Unity Test Framework also fails a test on any error the scene logs,
// so a missing profile, a bad course or an exception in a twin fails it too.
//
// It runs in the editor, not a player build: WorldBuilder reads the course
// from ros2_ws, relative to the project folder (item 8).
//
// Two more tests drive the rover through DriveTwin.Command, without ROS. One
// pushes it into a wall, which flipped it in phase C (item 1), and checks the
// bumper (item 2). The other checks that it holds still with no command (item 3).
//
// The fleet test adds scout beside twinrover_v1 through WorldBuilder's
// FleetOverride (issue 38). It checks that both rovers come up with their own
// twins, stand apart, and that each one's ToF rays see the other.
using System.Collections;
using System.Linq;
using NUnit.Framework;
using TwinRover.Sim.Core;
using TwinRover.Sim.Robot;
using TwinRover.Sim.Sensors;
using TwinRover.Sim.World;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace TwinRover.Sim.SmokeTests
{
    public sealed class SceneSmokeTests
    {
        // Long enough for the rover to drop the 1 cm WorldBuilder adds and settle.
        const float SettleSeconds = 3f;
        // The up axis's dot product with world up. Phase C saw 0.40 and then
        // -0.26 when the rover flipped, and 1.00 when it stood.
        const float MinUpright = 0.95f;
        // With no command, the rover creeps about 0.3 mm/s (item 3), so 3 s
        // moves it about 1 mm. 5 cm means something pushed it.
        const float MaxDriftMeters = 0.05f;

        // Phase C's push: 0.3 m/s straight at an obstacle that skips the
        // collision monitor. It flipped the rover within 1 s, so 4 s of
        // pushing is plenty.
        const double PushSpeed = 0.3;
        const float PushSeconds = 4f;
        // The wall's near face, ahead of base_link. The front of the rover's
        // footprint is about 0.12 m ahead and the wheel spheres reach 0.13 m.
        const float WallAheadMeters = 0.30f;
        // A rover pushing a wall may rear up a little, but phase C went
        // through 0.40 on its way over.
        const float MinUprightWhilePushing = 0.85f;
        // At 0.3 m/s the rover covers the gap in well under 1 s. Less than
        // this means it never got to the wall, so the test proved nothing.
        const float MinTravelToWall = 0.10f;

        // Slower than this means the force limit holds the rover back.
        const float MinTurnRate = 0.5f;          // rad/s, told 1.0
        const float MinStraightSpeed = 0.45f;    // m/s, told 0.5

        // Item 3: about 0.3 mm/s, so 3 mm in 10 s, before the hold at 0.
        const float HoldSeconds = 10f;
        const float MaxCreepMeters = 0.001f;

        [UnityTest]
        public IEnumerator CourseSceneBuildsTheCourseAndPlacesTheRover()
        {
            yield return Load("Course");

            var builder = Object.FindAnyObjectByType<WorldBuilder>();
            Assert.That(builder, Is.Not.Null, "no WorldBuilder in Course");
            Assert.That(builder.Course, Is.Not.Null, "WorldBuilder didn't load its course");
            Assert.That(builder.Course.Name, Is.EqualTo(builder.courseName));
            Assert.That(Object.FindObjectsByType<CourseSolid>(FindObjectsSortMode.None).Length,
                        Is.EqualTo(builder.Course.Blocks.Count), "one solid per course block");

            var rig = LoadedRig("twinrover_v1");
            Assert.That(rig.GetComponent<GroundTruthTwin>(), Is.Not.Null, "WorldBuilder adds GroundTruthTwin at the start");
            var start = new Vector3d(builder.Course.Start.X, builder.Course.Start.Y, 0).ToUnity();

            yield return new WaitForSeconds(SettleSeconds);

            var root = Root(rig);
            AssertUpright(root);
            var offset = root.transform.position - start;
            offset.y = 0;
            Assert.That(offset.magnitude, Is.LessThan(MaxDriftMeters),
                        $"the rover is {offset.magnitude:F3} m from the course start");
        }

        [UnityTest]
        public IEnumerator ChassisSceneSettlesUpright()
        {
            yield return Load("Chassis");

            var rig = LoadedRig("twinrover_v1_chassis");
            var root = Root(rig);
            var before = root.transform.position;

            yield return new WaitForSeconds(SettleSeconds);

            AssertUpright(root);
            var offset = root.transform.position - before;
            offset.y = 0;
            Assert.That(offset.magnitude, Is.LessThan(MaxDriftMeters),
                        $"the rover moved {offset.magnitude:F3} m with no command");
        }

        [UnityTest]
        public IEnumerator RoverPushingIntoAWallStaysUprightAndPressesTheBumper()
        {
            yield return Load("Course");
            var rig = LoadedRig("twinrover_v1");
            var drive = rig.GetComponent<DriveTwin>();
            var bumper = rig.GetComponentInChildren<BumperTwin>();
            Assert.That(bumper, Is.Not.Null, "SensorRig adds BumperTwin in Course");
            var root = Root(rig);
            yield return new WaitForSeconds(SettleSeconds);
            AssertUpright(root);

            // A wall across the rover's path, built here so the test doesn't
            // depend on the course layout. ROS +x is the rover's forward.
            var baseLink = rig.FindLink("base_link");
            Assert.That(baseLink, Is.Not.Null, "no base_link");
            var forward = baseLink.TransformDirection(new Vector3d(1, 0, 0).ToUnity());
            forward.y = 0;
            forward.Normalize();
            var start = root.transform.position;
            var wall = GameObject.CreatePrimitive(PrimitiveType.Cube);
            wall.name = "SmokeTestWall";
            wall.transform.localScale = new Vector3(0.8f, 0.3f, 0.1f);
            wall.transform.SetPositionAndRotation(
                new Vector3(start.x, 0.15f, start.z) + forward * (WallAheadMeters + 0.05f),
                Quaternion.LookRotation(forward, Vector3.up));

            var minUp = 1f;
            var pressed = false;
            for (var t = 0f; t < PushSeconds; t += Time.fixedDeltaTime)
            {
                drive.Command(PushSpeed, 0);
                yield return new WaitForFixedUpdate();
                minUp = Mathf.Min(minUp, Vector3.Dot(root.transform.up, Vector3.up));
                pressed |= bumper.Touching;
            }
            var travel = Vector3.Dot(root.transform.position - start, forward);
            var touchingAtEnd = bumper.Touching;
            drive.Command(0, 0);
            yield return new WaitForSeconds(1f);
            var upAtEnd = Vector3.Dot(root.transform.up, Vector3.up);

            // Every message carries every measurement, so one failed run in CI
            // tells the whole story.
            var run = $"travel {travel:F3} m, lowest up axis {minUp:F2}, up axis after stopping {upAtEnd:F2}, " +
                      $"bumper pressed {pressed}, still pressed at the end {touchingAtEnd}";
            Assert.That(travel, Is.GreaterThan(MinTravelToWall), $"the rover didn't reach the wall: {run}");
            Assert.That(minUp, Is.GreaterThan(MinUprightWhilePushing), $"the rover reared up against the wall: {run}");
            Assert.That(upAtEnd, Is.GreaterThan(MinUpright), $"the rover tipped: {run}");
            Assert.That(pressed, Is.True, $"the bumper never read a contact: {run}");
            Assert.That(touchingAtEnd, Is.True, $"the bumper let go while the rover still pushed the wall: {run}");
        }

        // The lower ForceLimit must still drive the rover (PR 119 review, F2).
        // At 0.15 N·m it could no longer turn in place.
        // In phase C at 4 N·m, twinrover_v1 turned at 0.65 rad/s when told 1.0
        // and the chassis reached 0.497 m/s when told 0.5.
        [UnityTest]
        public IEnumerator RoverStillDrivesAndTurnsInPlace()
        {
            yield return Load("Course");
            var rig = LoadedRig("twinrover_v1");
            var drive = rig.GetComponent<DriveTwin>();
            var root = Root(rig);
            yield return new WaitForSeconds(SettleSeconds);

            // Straight ahead at 0.5 m/s for 3 s, timing the last 1 s. Drive straight
            // first: the start of clutter_s1 faces 4.6 m of open floor, and
            // after the turn the rover would face the west wall.
            Vector3 from = default;
            for (var t = 0f; t < 3f; t += Time.fixedDeltaTime)
            {
                if (t < 2f) from = root.transform.position;
                drive.Command(0.5, 0);
                yield return new WaitForFixedUpdate();
            }
            var step = root.transform.position - from;
            step.y = 0;
            var speed = step.magnitude / 1f;
            drive.Command(0, 0);
            yield return new WaitForSeconds(1f);

            // Then turn in place at 1.0 rad/s for 3 s, timing the last 2 s.
            var yaw = 0f;
            var heading = Heading(root);
            for (var t = 0f; t < 3f; t += Time.fixedDeltaTime)
            {
                drive.Command(0, 1.0);
                yield return new WaitForFixedUpdate();
                var now = Heading(root);
                if (t >= 1f) yaw += Mathf.Abs(Vector3.SignedAngle(heading, now, Vector3.up)) * Mathf.Deg2Rad;
                heading = now;
            }
            var turnRate = yaw / 2f;
            drive.Command(0, 0);

            var run = $"turned at {turnRate:F2} rad/s when told 1.0, drove at {speed:F3} m/s when told 0.5";
            Assert.That(turnRate, Is.GreaterThan(MinTurnRate), $"the rover turned too slowly: {run}");
            Assert.That(speed, Is.GreaterThan(MinStraightSpeed), $"the rover drove too slowly: {run}");
            AssertUpright(root);
        }

        [UnityTest]
        public IEnumerator FleetAddsASecondRoverThatTheyCanSee()
        {
            WorldBuilder.FleetOverride = new[] { "scout" };
            try { yield return Load("Course"); }
            finally { WorldBuilder.FleetOverride = null; }

            var builder = Object.FindAnyObjectByType<WorldBuilder>();
            Assert.That(builder.Fleet.Count, Is.EqualTo(2), "the first rover and one clone");
            var rigs = Object.FindObjectsByType<RoverRig>(FindObjectsSortMode.None);
            Assert.That(rigs.Length, Is.EqualTo(2), "two RoverRigs in the scene");
            var first = builder.Fleet[0];
            var scout = builder.Fleet[1];
            Assert.That(first.Profile.Namespace, Is.EqualTo("rover_1"));
            Assert.That(scout.Profile.Namespace, Is.EqualTo("scout"));
            Assert.That(scout.Bridge, Is.Not.SameAs(first.Bridge), "each rover has its own bridge");
            foreach (var rig in builder.Fleet)
            {
                Assert.That(rig.enabled, Is.True, $"{rig.name} turned itself off, so its profile didn't load");
                Assert.That(rig.GetComponents<GroundTruthTwin>().Length, Is.EqualTo(1), $"{rig.name} has one GroundTruthTwin");
                Assert.That(rig.GetComponentsInChildren<BumperTwin>().Length, Is.EqualTo(1), $"{rig.name} has one BumperTwin");
                Assert.That(rig.GetComponentsInChildren<LidarTwin>().Length, Is.EqualTo(1), $"{rig.name} has one LidarTwin");
            }

            yield return new WaitForSeconds(SettleSeconds);

            ArticulationBody a = Root(first), b = Root(scout);
            AssertUpright(a);
            AssertUpright(b);
            var gap = b.transform.position - a.transform.position;
            gap.y = 0;
            var footprints = 2 * first.Profile.FootprintRadius;
            Assert.That(gap.magnitude, Is.GreaterThan(footprints),
                        $"the rovers are {gap.magnitude:F3} m apart, less than two footprint radii ({footprints:F3} m)");

            // A ray from each rover's ToF imager, cast straight at the other
            // rover, stops at that rover's body and not at its own. The ToF
            // imagers sit 2 cm above base_link, inside the body's collision box.
            // The lidar sits 9.5 cm above base_link, 2.3 cm over the top of that
            // box, so its scan plane passes over the other rover.
            foreach (var (from, to) in new[] { (first, scout), (scout, first) })
            {
                var tof = from.GetComponentInChildren<TofTwin>().transform;
                var target = Root(to).transform.position;
                target.y = tof.position.y;
                var toward = target - tof.position;
                var hit = new RoverRays(from.transform, Physics.DefaultRaycastLayers).Cast(tof.position, toward.normalized, 5f);
                // The other rover's body is within its footprint radius of its
                // center. A hit nearer than that is on the sensor's own rover,
                // which RoverRays should skip (PR 141 review, F1).
                var nearest = toward.magnitude - to.Profile.FootprintRadius;
                Assert.That(hit, Is.LessThan(toward.magnitude).And.GreaterThan(nearest),
                            $"{from.name}'s ToF doesn't see {to.name}: hit at {hit:F3} m, {to.name}'s body is {nearest:F3} to {toward.magnitude:F3} m away");
            }
        }

        static Vector3 Heading(ArticulationBody root)
        {
            var f = root.transform.forward;
            f.y = 0;
            return f;
        }

        [UnityTest]
        public IEnumerator RoverHoldsStillWithNoCommand()
        {
            yield return Load("Course");
            var rig = LoadedRig("twinrover_v1");
            var root = Root(rig);
            yield return new WaitForSeconds(SettleSeconds);

            var before = root.transform.position;
            yield return new WaitForSeconds(HoldSeconds);

            var offset = root.transform.position - before;
            offset.y = 0;
            Assert.That(offset.magnitude, Is.LessThan(MaxCreepMeters),
                        $"the rover crept {offset.magnitude * 1000:F2} mm in {HoldSeconds} s with no command");
        }

        static IEnumerator Load(string scene)
        {
            // The scenes are listed in EditorBuildSettings, so they load by name.
            yield return SceneManager.LoadSceneAsync(scene, LoadSceneMode.Single);
            yield return new WaitForFixedUpdate();   // Awake and Start have run
        }

        static RoverRig LoadedRig(string profileName)
        {
            var rig = Object.FindAnyObjectByType<RoverRig>();
            Assert.That(rig, Is.Not.Null, "no RoverRig in the scene");
            Assert.That(rig.profileName, Is.EqualTo(profileName));
            Assert.That(rig.enabled, Is.True, "RoverRig turned itself off, so its profile didn't load");
            Assert.That(rig.Profile, Is.Not.Null);
            Assert.That(rig.GetComponent<DriveTwin>(), Is.Not.Null, "RoverRig adds DriveTwin");
            Assert.That(rig.GetComponent<EncoderTwin>(), Is.Not.Null, "RoverRig adds EncoderTwin");
            return rig;
        }

        static ArticulationBody Root(RoverRig rig)
        {
            var root = rig.GetComponentsInChildren<ArticulationBody>().FirstOrDefault(b => b.isRoot);
            Assert.That(root, Is.Not.Null, "the rover has no root ArticulationBody");
            return root;
        }

        static void AssertUpright(ArticulationBody root)
        {
            var up = Vector3.Dot(root.transform.up, Vector3.up);
            Assert.That(up, Is.GreaterThan(MinUpright), $"the rover tipped: up axis {up:F2}");
        }
    }
}
