// Put this on the root of a rover imported with the URDF Importer. It loads the
// robot profile, connects the ROS bridge, and sets up the clock, the drive
// twin and the encoder twin. SensorRig, in the Sensors assembly, adds the sensor twins.
using TwinRover.Sim.Bridge;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Drive;
using UnityEngine;

namespace TwinRover.Sim.Robot
{
    public sealed class RoverRig : MonoBehaviour
    {
        [Tooltip("A profile name from Resources/TwinRover/Profiles, such as twinrover_v1")]
        public string profileName = "twinrover_v1";
        [Tooltip("Set to -1 if a positive command drives the rover backwards in the sim, and report it")]
        public float wheelSign = 1f;

        /// <summary>When set, every RoverRig loads this profile instead of its own, as WorldBuilder.CourseOverride does for courses. Set it before the scene loads, and set it back to null after.</summary>
        // It changes the twins' settings, not the body the URDF Importer built,
        // so use it only for a profile with the same body, such as
        // twinrover_v1_outdoor for twinrover_v1. Awake logs an error for one
        // with another body (PR 136 review F7, PR 141 review F4).
        public static string ProfileOverride;

        /// <summary>The profile for the next RoverRig to wake, which wins over ProfileOverride. The fleet spawner sets it just before it clones a rover, and Awake clears it (issue 38).</summary>
        public static string NextProfile;

        public RobotProfile Profile { get; private set; }
        public IRosBridge Bridge => bridge;
        IRosBridge bridge;

        void Awake()
        {
            // The profile the scene's rover was imported with. A clone's is
            // already checked by FleetSpawner.
            string imported = null;
            if (!string.IsNullOrEmpty(NextProfile)) profileName = NextProfile;
            else if (!string.IsNullOrEmpty(ProfileOverride) && ProfileOverride != profileName)
            {
                imported = profileName;
                profileName = ProfileOverride;
            }
            NextProfile = null;
            var json = Resources.Load<TextAsset>("TwinRover/Profiles/" + profileName);
            if (json == null)
            {
                Debug.LogError($"no profile {profileName} in Resources/TwinRover/Profiles");
                enabled = false;
                return;
            }
            Profile = RobotProfile.FromJson(json.text);
            if (imported != null)
            {
                var importedJson = Resources.Load<TextAsset>("TwinRover/Profiles/" + imported);
                if (importedJson != null && !RobotProfile.FromJson(importedJson.text).SameBody(Profile))
                    Debug.LogError($"ProfileOverride {profileName} has another body than {imported}, which {name} was imported with (geometry, mass or sensor mounts)");
            }
            bridge = new RosTcpBridge();

            var clock = FindAnyObjectByType<SimClock>();
            if (clock == null) clock = new GameObject("SimClock").AddComponent<SimClock>();
            if (!clock.HasBridge) clock.Init(bridge);

            var drive = GetComponent<DriveTwin>();
            if (drive == null) drive = gameObject.AddComponent<DriveTwin>();
            drive.Init(bridge, Profile,
                       new[] { Wheel("front_left"), Wheel("rear_left") },
                       new[] { Wheel("front_right"), Wheel("rear_right") },
                       wheelSign);

            var encoders = GetComponent<EncoderTwin>();
            if (encoders == null) encoders = gameObject.AddComponent<EncoderTwin>();
            encoders.Init(bridge, Profile,
                          System.Array.ConvertAll(WheelOdometry.JointNames, joint => Wheel(joint.Replace("_wheel_joint", ""))),
                          wheelSign);
        }

        ArticulationBody Wheel(string prefix)
        {
            // The URDF Importer names each GameObject after its link.
            foreach (var body in GetComponentsInChildren<ArticulationBody>())
                if (body.name == prefix + "_wheel") return body;
            throw new MissingComponentException($"{Profile.Name}: no {prefix}_wheel link under {name}");
        }

        /// <summary>The child transform named after a URDF link, or null.</summary>
        public Transform FindLink(string linkName)
        {
            foreach (var t in GetComponentsInChildren<Transform>())
                if (t.name == linkName) return t;
            return null;
        }

        void OnDestroy() => bridge?.Dispose();
    }
}
