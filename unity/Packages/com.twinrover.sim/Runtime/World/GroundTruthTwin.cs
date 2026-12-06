// Publishes where the rover really is on ground_truth/pose (contract 1.0), as
// the gate runner reads it: base_footprint's pose in the course frame, which
// WorldBuilder puts at Unity's origin. The frame is "world". WorldBuilder adds
// this to the rover it places. It uses sensor-data QoS, as the gate runner
// subscribes with it.
//
// It reads base_link, not base_footprint. The importer leaves base_footprint
// without an ArticulationBody, so that GameObject never moves and read
// (0, 0, yaw 0) in phase C (issue #60). GroundTruth (Core) steps down from
// base_link to base_footprint by the fixed joint between them.
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.World;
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
        Transform baseLink;
        double wheelRadius;
        PeriodicSchedule schedule;
        readonly PoseStampedMsg message = new PoseStampedMsg();

        void Start()   // after RoverRig.Awake has loaded the profile
        {
            var rig = GetComponent<RoverRig>();
            if (rig.Profile == null) { enabled = false; return; }
            bridge = rig.Bridge;
            topic = RosNames.Resolve(rig.Profile.Namespace, "ground_truth/pose");
            baseLink = rig.FindLink("base_link");
            if (baseLink == null || baseLink.GetComponent<ArticulationBody>() == null)
            {
                // The rig's own transform and base_footprint don't move with the articulation, so neither is a fallback.
                Debug.LogError($"{rig.Profile.Name}: no base_link ArticulationBody under {name}, so no ground truth");
                enabled = false;
                return;
            }
            wheelRadius = rig.Profile.Geometry.WheelRadius;
            schedule = new PeriodicSchedule(rateHz);
            bridge.Advertise<PoseStampedMsg>(topic, Qos.SensorData);
        }

        void FixedUpdate()
        {
            if (bridge == null || !schedule.Due(Time.timeAsDouble)) return;
            message.Header = new Header { Stamp = SimClock.Now, FrameId = FrameId };
            var orientation = baseLink.rotation.ToRos();
            message.Position = GroundTruth.FootprintPosition(baseLink.position.ToRos(), orientation, wheelRadius);
            message.Orientation = orientation;   // the fixed joint doesn't rotate
            bridge.Publish(topic, message);
        }
    }
}
