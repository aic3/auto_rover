// The 2D lidar twin. It casts one ray per sample in the lidar link's
// horizontal plane, then LidarScan (in Core) adds noise, range limits and
// masks and builds the LaserScan. SensorRig adds it to the "<name>_link"
// GameObject the URDF Importer made and calls Init. One placed by hand is
// reused, but still needs SensorRig to call Init.
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Sensors;
using TwinRover.Sim.Robot;
using UnityEngine;

namespace TwinRover.Sim.Sensors
{
    public sealed class LidarTwin : MonoBehaviour
    {
        [Tooltip("Layers the lidar sees. It also sees Ignore Raycast, where the rovers are, but never its own rover")]
        public LayerMask layers = Physics.DefaultRaycastLayers;

        IRosBridge bridge;
        string topic, frameId;
        LidarScan scan;
        Vector3[] directions;
        double[] ranges;
        PeriodicSchedule schedule;
        bool warned;
        RoverRays rays;

        public void Init(IRosBridge rosBridge, RobotProfile profile, string sensorName, int seed)
        {
            bridge = rosBridge;
            topic = profile.TopicFor(sensorName);
            frameId = sensorName + "_link";
            scan = new LidarScan(LidarSettings.FromSpec(profile.Sensor(sensorName)), seed);
            var n = scan.Settings.Samples;
            ranges = new double[n];
            directions = new Vector3[n];
            for (var i = 0; i < n; i++)
            {
                // Ray i points at angle a in the lidar frame (ROS: x ahead, y left).
                var a = scan.AngleOf(i);
                directions[i] = new Vector3d(System.Math.Cos(a), System.Math.Sin(a), 0).ToUnity();
            }
            schedule = new PeriodicSchedule(scan.Settings.RateHz);
            rays = new RoverRays(RoverRoot(), layers);
            bridge.Advertise<LaserScanMsg>(topic, Qos.SensorData);
        }

        void FixedUpdate()
        {
            if (scan == null)
            {
                if (!warned) Debug.LogWarning($"{name}: LidarTwin has no Init. Add SensorRig next to RoverRig");
                warned = true;
                return;
            }
            if (!schedule.Due(Time.timeAsDouble)) return;
            // The real LD19 sweeps for a whole period. We cast every ray at
            // once, which is fine below about 1 m/s and 2 rad/s.
            var origin = transform.position;
            var max = scan.Settings.RangeMax;
            for (var i = 0; i < ranges.Length; i++)
                ranges[i] = scan.IsRayMasked(i) ? double.NaN
                    : rays.Cast(origin, transform.TransformDirection(directions[i]), max);
            var header = new Header { Stamp = SimClock.Now, FrameId = frameId };
            bridge.Publish(topic, scan.Build(ranges, header));
        }

        Transform RoverRoot()
        {
            var rig = GetComponentInParent<RoverRig>();
            return rig != null ? rig.transform : transform.root;
        }
    }
}
