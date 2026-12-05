// Put this on the root of a rover imported with the URDF Importer. It loads the
// robot profile, connects the ROS bridge, and sets up the clock and the drive
// twin. Sensor twins attach here as they're written.
using TwinRover.Sim.Bridge;
using TwinRover.Sim.Core;
using UnityEngine;

namespace TwinRover.Sim.Robot
{
    public sealed class RoverRig : MonoBehaviour
    {
        [Tooltip("A profile name from Resources/TwinRover/Profiles, such as twinrover_v1")]
        public string profileName = "twinrover_v1";

        public RobotProfile Profile { get; private set; }
        IRosBridge bridge;

        void Awake()
        {
            var json = Resources.Load<TextAsset>("TwinRover/Profiles/" + profileName);
            if (json == null)
            {
                Debug.LogError($"no profile {profileName} in Resources/TwinRover/Profiles");
                enabled = false;
                return;
            }
            Profile = RobotProfile.FromJson(json.text);
            bridge = new RosTcpBridge();

            if (FindAnyObjectByType<SimClock>() == null)
                new GameObject("SimClock").AddComponent<SimClock>().Init(bridge);

            var drive = gameObject.AddComponent<DriveTwin>();
            drive.leftWheels = new[] { Wheel("front_left"), Wheel("rear_left") };
            drive.rightWheels = new[] { Wheel("front_right"), Wheel("rear_right") };
            drive.Init(bridge, Profile);
        }

        ArticulationBody Wheel(string prefix)
        {
            // The URDF Importer names each GameObject after its link.
            foreach (var body in GetComponentsInChildren<ArticulationBody>())
                if (body.name == prefix + "_wheel") return body;
            throw new MissingComponentException($"{Profile.Name}: no {prefix}_wheel link under {name}");
        }

        void OnDestroy() => bridge?.Dispose();
    }
}
