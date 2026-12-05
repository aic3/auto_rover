// Publishes where the rover really is on ground_truth/pose (contract 1.0), as
// the gate runner reads it: base_footprint's pose in the course frame, which
// WorldBuilder puts at Unity's origin. The frame is "world". WorldBuilder adds
// this to the rover it places. It uses sensor-data QoS, as the gate runner
// subscribes with it.
using TwinRover.Sim.Core;
using TwinRover.Sim.Robot;
using UnityEngine;

namespace TwinRover.Sim.World
{
    [RequireComponent(typeof(RoverRig))]
    public sealed class GroundTruthTwin : MonoBehaviour
    {
        public const string FrameId = "world";

        [Tooltip("Messages per second")]
        public float rateHz = 30f;

        IRosBridge bridge;
        string topic;
        Transform footprint;
        PeriodicSchedule schedule;
        readonly PoseStampedMsg message = new PoseStampedMsg();

        void Start()   // after RoverRig.Awake has loaded the profile
        {
            var rig = GetComponent<RoverRig>();
            if (rig.Profile == null) { enabled = false; return; }
            bridge = rig.Bridge;
            topic = RosNames.Resolve(rig.Profile.Namespace, "ground_truth/pose");
            footprint = FindLink("base_footprint") ?? transform;
            schedule = new PeriodicSchedule(rateHz);
            bridge.Advertise<PoseStampedMsg>(topic, Qos.SensorData);
        }

        void FixedUpdate()
        {
            if (bridge == null || !schedule.Due(Time.timeAsDouble)) return;
            message.Header = new Header { Stamp = SimClock.Now, FrameId = FrameId };
            message.Position = footprint.position.ToRos();
            message.Orientation = footprint.rotation.ToRos();
            bridge.Publish(topic, message);
        }

        Transform FindLink(string linkName)
        {
            foreach (var t in GetComponentsInChildren<Transform>())
                if (t.name == linkName) return t;
            return null;
        }
    }
}
