// The IMU twin. Each physics step it hands imu_link's world pose to ImuModel
// (in Core), which works out angular velocity and specific force and returns
// samples at the profile's rate_hz, even above the physics rate. Each sample is
// published on imu/data, stamped with its own sim time. SensorRig adds it to
// the "<name>_link" GameObject and calls Init. The covariances come from the
// profile's proposed *_std params. All zeros would make the EKF trust it
// completely.
using System.Collections.Generic;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Sensors;
using TwinRover.Sim.Robot;
using UnityEngine;

namespace TwinRover.Sim.Sensors
{
    public sealed class ImuTwin : MonoBehaviour
    {
        IRosBridge bridge;
        string topic, frameId;
        ImuModel model;
        readonly List<ImuSample> samples = new List<ImuSample>();
        readonly ImuMsg message = new ImuMsg();
        bool warned;

        public void Init(IRosBridge rosBridge, RobotProfile profile, string sensorName)
        {
            bridge = rosBridge;
            topic = profile.TopicFor(sensorName);
            frameId = sensorName + "_link";
            var settings = ImuSettings.FromSpec(profile.Sensor(sensorName));
            model = new ImuModel(settings, Physics.gravity.ToRos());
            message.OrientationCovariance = ImuSettings.Diagonal(settings.OrientationStd);
            message.AngularVelocityCovariance = ImuSettings.Diagonal(settings.GyroNoiseStd);
            message.LinearAccelerationCovariance = ImuSettings.Diagonal(settings.AccelNoiseStd);
            if (model.Period < Time.fixedDeltaTime)
                Debug.Log($"{name}: {1 / model.Period:0} Hz is above the {1 / Time.fixedDeltaTime:0} Hz physics rate, " +
                          "so each step publishes several samples with the step's rates");
            bridge.Advertise<ImuMsg>(topic, Qos.SensorData);
        }

        // Differences across a gap would be wrong, so start again.
        void OnEnable() => model?.Reset();

        void FixedUpdate()
        {
            if (model == null)
            {
                if (!warned) Debug.LogWarning($"{name}: ImuTwin has no Init. Add SensorRig next to RoverRig");
                warned = true;
                return;
            }
            samples.Clear();
            // The transform holds the pose after the steps run so far, and every
            // twin and SimClock label it Time.timeAsDouble. Whether Unity means
            // that as the end of the last step or the start of the next is only a
            // label, as long as all of them use the same one (PR 71 review, F3).
            model.Step(Time.timeAsDouble, transform.position.ToRos(), transform.rotation.ToRos(), samples);
            foreach (var s in samples)
            {
                message.Header = new Header { Stamp = RosTime.FromSeconds(s.Time), FrameId = frameId };
                message.Orientation = s.Orientation;
                message.AngularVelocity = s.AngularVelocity;
                message.LinearAcceleration = s.LinearAcceleration;
                bridge.Publish(topic, message);
            }
        }
    }
}
