// The encoder twin. Each physics step it reads the four wheel joints' angles
// and hands them to WheelOdometry (Core), which fills wheel/odom and
// joint_states. RoverRig adds it next to DriveTwin, because encoders aren't a
// sensor entry in the profile and the wheels are already found there.
//
// Unity reports a revolute joint's jointPosition in rad, while its drive
// targets are in deg/s. A wheel turns forward when wheelSign times its
// angle grows, the same sign DriveTwin uses to drive it forward. Both topics
// use the default reliable QoS, which robot_localization and
// robot_state_publisher accept.
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Drive;
using UnityEngine;

namespace TwinRover.Sim.Robot
{
    public sealed class EncoderTwin : MonoBehaviour
    {
        IRosBridge bridge;
        string odomTopic, jointsTopic;
        ArticulationBody[] wheels;
        float wheelSign = 1f;
        WheelOdometry model;
        readonly double[] angles = new double[4];
        readonly OdometryMsg odom = new OdometryMsg();
        readonly JointStateMsg joints = new JointStateMsg();

        /// <param name="wheelBodies">The wheels in WheelOdometry.JointNames order.</param>
        public void Init(IRosBridge rosBridge, RobotProfile profile, ArticulationBody[] wheelBodies, float sign)
        {
            // jointType is the authored setting, so it's valid before the
            // articulation joins the physics scene, unlike jointPosition.dofCount.
            foreach (var body in wheelBodies)
                if (body.jointType != ArticulationJointType.RevoluteJoint)
                {
                    Debug.LogError($"{body.name}: the wheel joint is a {body.jointType}, not a RevoluteJoint, so no encoder twin");
                    enabled = false;
                    return;
                }
            bridge = rosBridge;
            wheels = wheelBodies;
            wheelSign = sign;
            model = new WheelOdometry(EncoderSettings.FromProfile(profile));
            odomTopic = RosNames.Resolve(profile.Namespace, "wheel/odom");
            jointsTopic = RosNames.Resolve(profile.Namespace, "joint_states");
            bridge.Advertise<OdometryMsg>(odomTopic, Qos.Default);
            bridge.Advertise<JointStateMsg>(jointsTopic, Qos.Default);
        }

        // A change across a gap would be a jump, so start again from the next angles.
        void OnEnable() => model?.Reset();

        void FixedUpdate()
        {
            if (model == null) return;
            for (var i = 0; i < 4; i++) angles[i] = wheels[i].jointPosition[0] * wheelSign;
            // The same time label as ImuTwin and SimClock (see ImuTwin.FixedUpdate).
            if (!model.Step(Time.timeAsDouble, angles, odom, joints)) return;
            bridge.Publish(odomTopic, odom);
            bridge.Publish(jointsTopic, joints);
        }
    }
}
