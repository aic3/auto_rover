// The 2D lidar twin. It casts one ray per sample in the lidar link's
// horizontal plane, then LidarScan (in Core) adds noise, range limits and
// masks and builds the LaserScan. Put it on the "<name>_link" GameObject the
// URDF Importer made, or let SensorRig add it.
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Sensors;
using TwinRover.Sim.Robot;
using UnityEngine;

namespace TwinRover.Sim.Sensors
{
    public sealed class LidarTwin : MonoBehaviour
    {
        [Tooltip("Layers the lidar sees. Leave the rover's own layer out")]
        public LayerMask layers = Physics.DefaultRaycastLayers;

        IRosBridge bridge;
        string topic, frameId;
        LidarScan scan;
        Vector3[] directions;
        double[] ranges;
        float nextScanAt;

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
            bridge.Advertise<LaserScanMsg>(topic, Qos.SensorData);
        }

        void FixedUpdate()
        {
            if (scan == null || Time.time < nextScanAt) return;
            nextScanAt = Time.time + 1f / scan.Settings.RateHz;
            // The real LD19 sweeps for a whole period. We cast every ray at
            // once, which is fine below about 1 m/s and 2 rad/s.
            var origin = transform.position;
            var max = scan.Settings.RangeMax;
            for (var i = 0; i < ranges.Length; i++)
                ranges[i] = scan.IsRayMasked(i) ? double.NaN
                    : Physics.Raycast(origin, transform.TransformDirection(directions[i]), out var hit, max, layers)
                        ? hit.distance : double.PositiveInfinity;
            var header = new Header { Stamp = SimClock.Now, FrameId = frameId };
            bridge.Publish(topic, scan.Build(ranges, header));
        }
    }
}
