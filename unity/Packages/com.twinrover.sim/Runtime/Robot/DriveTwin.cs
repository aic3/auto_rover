// The skid-steer drive twin: reads cmd_vel (TwistStamped, ADR 0007) and turns
// the wheels' articulation drives. DriveCommand in Core holds the stale rule and
// the arrival timeout. This file only turns its rad/s into drive targets.
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Drive;
using UnityEngine;

namespace TwinRover.Sim.Robot
{
    public sealed class DriveTwin : MonoBehaviour
    {
        // Proposed until iteration 1 system identification measures the gearmotor.
        // Unity's angular drive force is damping * (targetVelocity - velocity) in
        // N·m with velocities in deg/s, capped at forceLimit.
        public const float Damping = 0.05f;      // N·m per deg/s: the cap is reached 20 deg/s off target
        public const float ForceLimit = 1.0f;    // N·m per wheel, a placeholder for the stall torque

        ArticulationBody[] leftWheels, rightWheels;
        float wheelSign = 1f;
        DriveCommand command;
        System.IDisposable subscription;
        float lastWarningAt = float.NegativeInfinity;
        bool warnedZeroStamp;

        public void Init(IRosBridge bridge, RobotProfile profile,
                         ArticulationBody[] left, ArticulationBody[] right, float sign)
        {
            subscription?.Dispose();
            leftWheels = left; rightWheels = right; wheelSign = sign;
            command = new DriveCommand(SkidSteer.FromProfile(profile));
            foreach (var body in leftWheels) MakeVelocityDrive(body);
            foreach (var body in rightWheels) MakeVelocityDrive(body);
            subscription = bridge.Subscribe<TwistStampedMsg>(RosNames.Resolve(profile.Namespace, "cmd_vel"), Qos.Default, OnCommand);
        }

        // Stiffness 0 so nothing pulls the wheel back to an angle.
        static void MakeVelocityDrive(ArticulationBody body)
        {
            var d = body.xDrive;
            d.stiffness = 0;
            d.target = 0;
            d.damping = Damping;
            d.forceLimit = ForceLimit;
            d.targetVelocity = 0;
            body.xDrive = d;
        }

        void OnCommand(TwistStampedMsg cmd)
        {
            var verdict = command.Accept(cmd, SimClock.Now);
            if (!StaleCommandFilter.IsUsable(verdict))
                WarnOncePerSecond($"cmd_vel: {verdict} (stamp {cmd.Header.Stamp}, sim time {SimClock.Now})");
            else if (verdict == CommandVerdict.UseZeroStamp && !warnedZeroStamp)
            {
                // A zero stamp counts as now and drives. ADR 0007 warns once, as
                // ros2_control's diff drive controller does, so a source that
                // forgets to stamp is noticed without a warning every command.
                warnedZeroStamp = true;
                Debug.LogWarning("cmd_vel has a zero stamp, so the drive uses it as now. Stamp commands on the ROS clock (ADR 0007). This warning shows once.");
            }
        }

        void FixedUpdate()
        {
            if (command == null) return;
            var rates = command.WheelRates(SimClock.Now);
            SetRate(leftWheels, rates.Left);
            SetRate(rightWheels, rates.Right);
        }

        void SetRate(ArticulationBody[] bodies, double radiansPerSecond)
        {
            var degreesPerSecond = (float)(radiansPerSecond * Mathf.Rad2Deg) * wheelSign;
            foreach (var body in bodies)
            {
                var d = body.xDrive;
                d.targetVelocity = degreesPerSecond;
                body.xDrive = d;
            }
        }

        void OnDestroy() => subscription?.Dispose();

        void WarnOncePerSecond(string text)
        {
            if (Time.time - lastWarningAt < 1f) return;
            lastWarningAt = Time.time;
            Debug.LogWarning(text);
        }
    }
}
