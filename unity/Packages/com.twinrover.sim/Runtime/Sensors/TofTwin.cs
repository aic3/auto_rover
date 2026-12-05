// The ToF imager twin, for the VL53L5CX. At the profile's rate_hz it casts
// every ray in TofGrid.Directions from the sensor link, then TofGrid (in Core)
// takes each zone's nearest hit within range_max and builds the TofGrid frame.
// SensorRig adds it to the "<name>_link" GameObject the URDF Importer made and
// calls Init. One placed by hand is reused, but still needs SensorRig to call Init.
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Sensors;
using TwinRover.Sim.Robot;
using UnityEngine;

namespace TwinRover.Sim.Sensors
{
    public sealed class TofTwin : MonoBehaviour
    {
        [Tooltip("Layers the sensor sees. Leave the rover's own layer out")]
        public LayerMask layers = Physics.DefaultRaycastLayers;

        IRosBridge bridge;
        string topic, frameId;
        TofGrid grid;
        Vector3[] directions;
        double[] ranges;
        PeriodicSchedule schedule;
        bool warned;

        public void Init(IRosBridge rosBridge, RobotProfile profile, string sensorName)
        {
            bridge = rosBridge;
            topic = profile.TopicFor(sensorName);
            frameId = sensorName + "_link";
            grid = new TofGrid(TofSettings.FromSpec(profile.Sensor(sensorName)));
            // TofGrid's directions are in the sensor frame (ROS: x ahead, y left, z up).
            directions = new Vector3[grid.Directions.Length];
            for (var i = 0; i < directions.Length; i++) directions[i] = grid.Directions[i].ToUnity();
            ranges = new double[directions.Length];
            schedule = new PeriodicSchedule(grid.Settings.RateHz);
            bridge.Advertise<TofGridMsg>(topic, Qos.SensorData);
        }

        void FixedUpdate()
        {
            if (grid == null)
            {
                if (!warned) Debug.LogWarning($"{name}: TofTwin has no Init. Add SensorRig next to RoverRig");
                warned = true;
                return;
            }
            if (!schedule.Due(Time.timeAsDouble)) return;
            // 8x8 zones with 9 rays each is 576 raycasts per frame, at 15 Hz per sensor.
            var origin = transform.position;
            var max = (float)grid.Settings.RangeMax;
            for (var i = 0; i < ranges.Length; i++)
                ranges[i] = Physics.Raycast(origin, transform.TransformDirection(directions[i]), out var hit, max, layers)
                    ? hit.distance : double.PositiveInfinity;
            var header = new Header { Stamp = SimClock.Now, FrameId = frameId };
            bridge.Publish(topic, grid.Build(ranges, header));
        }
    }
}
