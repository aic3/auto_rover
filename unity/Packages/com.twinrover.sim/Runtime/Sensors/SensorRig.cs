// Adds a twin for each enabled sensor in the rover's profile, on the sensor's
// "<name>_link" GameObject. Put it next to RoverRig. A sensor type with no
// twin yet is logged once and skipped.
using TwinRover.Sim.Robot;
using UnityEngine;

namespace TwinRover.Sim.Sensors
{
    [RequireComponent(typeof(RoverRig))]
    public sealed class SensorRig : MonoBehaviour
    {
        [Tooltip("Seeds every twin's noise, so a run can be repeated. The rover's namespace is mixed in, so the rovers of a fleet differ")]
        public int seed = 1;

        /// <summary>FNV-1a of the text. string.GetHashCode can change between runs, so a seed can't come from it.</summary>
        internal static int Hash(string text)
        {
            unchecked
            {
                var hash = (int)2166136261;
                foreach (var c in text) hash = (hash ^ c) * 16777619;
                return hash;
            }
        }

        void Start()   // after RoverRig.Awake has loaded the profile
        {
            var rig = GetComponent<RoverRig>();
            if (rig.Profile == null) return;
            // A fleet's clones copy this seed, so mix in the namespace (PR 141 review, F2).
            var roverSeed = unchecked(seed + Hash(rig.Profile.Namespace));
            var index = 0;
            foreach (var entry in rig.Profile.EnabledSensors)
            {
                var name = entry.Key;
                var link = rig.FindLink(name + "_link");
                if (link == null)
                {
                    Debug.LogWarning($"{rig.Profile.Name}: no {name}_link under {this.name}, so no {name} twin");
                    continue;
                }
                switch (entry.Value.Type)
                {
                    case "lidar_2d":
                        var lidar = link.GetComponent<LidarTwin>();
                        if (lidar == null) lidar = link.gameObject.AddComponent<LidarTwin>();
                        lidar.Init(rig.Bridge, rig.Profile, name, unchecked(roverSeed + index));
                        break;
                    case "imu":
                        var imu = link.GetComponent<ImuTwin>();
                        if (imu == null) imu = link.gameObject.AddComponent<ImuTwin>();
                        imu.Init(rig.Bridge, rig.Profile, name);
                        break;
                    case "tof_imager":
                        var tof = link.GetComponent<TofTwin>();
                        if (tof == null) tof = link.gameObject.AddComponent<TofTwin>();
                        tof.Init(rig.Bridge, rig.Profile, name);
                        break;
                    case "contact":
                        // Contacts come from every rover body, so this lives on the root, not the link.
                        gameObject.AddComponent<BumperTwin>().Init(rig.Bridge, rig.Profile, name);
                        break;
                    default:
                        Debug.Log($"{name}: no twin for sensor type {entry.Value.Type} yet");
                        break;
                }
                index++;
            }
        }
    }
}
