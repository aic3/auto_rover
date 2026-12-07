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
using System.Collections;
using System.Linq;
using NUnit.Framework;
using TwinRover.Sim.Core;
using TwinRover.Sim.Robot;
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
