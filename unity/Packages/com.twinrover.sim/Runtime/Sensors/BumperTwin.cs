// The bumper twin (sensor type "contact"). It publishes std_msgs/Bool on the
// sensor's topic: true while any of the rover's colliders touches something
// that isn't the rover or the floor. The real bumper's two microswitches only
// feel the front, so the sim one is stricter. That's what the gate wants,
// because the gate runner counts every press as a collision.
//
// SensorRig puts it on the rover root. It adds a ContactRelay to each
// ArticulationBody, since Unity reports contacts to the body's GameObject.
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Sensors;
using TwinRover.Sim.Robot;
using UnityEngine;

namespace TwinRover.Sim.Sensors
{
    public sealed class BumperTwin : MonoBehaviour
    {
        /// <summary>A contact whose normal is closer than this to vertical is the floor, not a hit.</summary>
        public const float FloorNormalY = 0.7f;

        IRosBridge bridge;
        string topic;
        PeriodicSchedule schedule;
        readonly ContactLatch latch = new ContactLatch();
        readonly BoolMsg message = new BoolMsg();

        public void Init(IRosBridge rosBridge, RobotProfile profile, string sensorName)
        {
            bridge = rosBridge;
            topic = profile.TopicFor(sensorName);
            // Messages per second. A hit between two messages still reads as one press.
            var rateHz = profile.Sensor(sensorName).Param("rate_hz", 20.0);
            if (!(rateHz > 0)) throw new ProfileException($"{profile.Name}: {sensorName} rate_hz must be above 0, got {rateHz}");
            schedule = new PeriodicSchedule(rateHz);
            bridge.Advertise<BoolMsg>(topic, Qos.Default);
            foreach (var body in GetComponentsInChildren<ArticulationBody>())
                body.gameObject.AddComponent<ContactRelay>().twin = this;
        }

        internal void Report(ContactRelay body, Collision collision, bool ended)
        {
            var other = collision.collider;
            if (other.transform.IsChildOf(transform)) return;     // the rover touching itself
            int bodyId = body.GetInstanceID(), otherId = other.GetInstanceID();
            if (ended) { latch.End(bodyId, otherId); return; }
            for (var i = 0; i < collision.contactCount; i++)
                if (Mathf.Abs(collision.GetContact(i).normal.y) < FloorNormalY)
                {
                    latch.Begin(bodyId, otherId);
                    return;
                }
        }

        void FixedUpdate()
        {
            if (bridge == null || !schedule.Due(Time.timeAsDouble)) return;
            message.Data = latch.Sample();
            bridge.Publish(topic, message);
        }
    }

    /// <summary>Passes one body's contacts to the rover's BumperTwin.</summary>
    public sealed class ContactRelay : MonoBehaviour
    {
        internal BumperTwin twin;

        void OnCollisionEnter(Collision c) => twin.Report(this, c, false);
        // A contact can start with a floor-like normal and turn horizontal, as on
        // the edge of an obstacle, so check again while touching.
        void OnCollisionStay(Collision c) => twin.Report(this, c, false);
        void OnCollisionExit(Collision c) => twin.Report(this, c, true);
    }
}
