// The ToF imager twin, for the VL53L5CX. At the profile's rate_hz it casts
// every ray in TofGrid.Directions from the sensor link, then TofGrid (in Core)
// takes each zone's nearest hit within range_max and builds the TofGrid frame.
// SensorRig adds it to the "<name>_link" GameObject the URDF Importer made and
// calls Init. One placed by hand is reused, but still needs SensorRig to call Init.
// On an outdoor course, the world builder's Daylight shortens the range and
// adds noise through TofSun (issue 43), seeded from the sensor's topic so a
// run can be replayed. The topic has the rover's namespace in it, so two
// rovers in a fleet get different noise (PR 141 review, F2).
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Sensors;
using TwinRover.Sim.Core.World;
using TwinRover.Sim.Robot;
using UnityEngine;

namespace TwinRover.Sim.Sensors
{
    public sealed class TofTwin : MonoBehaviour
    {
        [Tooltip("Layers the sensor sees. It also sees Ignore Raycast, where the rovers are, but never its own rover")]
        public LayerMask layers = Physics.DefaultRaycastLayers;

        IRosBridge bridge;
        string topic, frameId;
        TofGrid grid;
        Vector3[] directions;
        double[] ranges;
        PeriodicSchedule schedule;
        TofSun sun;
        int seed;
        bool warned;
        RoverRays rays;

        public void Init(IRosBridge rosBridge, RobotProfile profile, string sensorName)
        {
            bridge = rosBridge;
            topic = profile.TopicFor(sensorName);
            frameId = sensorName + "_link";
            seed = SensorRig.Hash(topic);
            grid = new TofGrid(TofSettings.FromSpec(profile.Sensor(sensorName)));
            // TofGrid's directions are in the sensor frame (ROS: x ahead, y left, z up).
            directions = new Vector3[grid.Directions.Length];
            for (var i = 0; i < directions.Length; i++) directions[i] = grid.Directions[i].ToUnity();
            ranges = new double[directions.Length];
            schedule = new PeriodicSchedule(grid.Settings.RateHz);
            rays = new RoverRays(RoverRoot(), layers);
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
                ranges[i] = rays.Cast(origin, transform.TransformDirection(directions[i]), max);
            var header = new Header { Stamp = SimClock.Now, FrameId = frameId };
            bridge.Publish(topic, grid.Build(ranges, header, Sun()));
        }

        /// <summary>The daylight model for the course's sun, or null indoors.</summary>
        TofSun Sun()
        {
            var klux = Daylight.Klux;
            if (klux <= 0) return sun = null;
            if (sun == null || sun.Klux != klux) sun = new TofSun(klux, grid.Settings, seed);
            return sun;
        }

        Transform RoverRoot()
        {
            var rig = GetComponentInParent<RoverRig>();
            return rig != null ? rig.transform : transform.root;
        }
    }
}
