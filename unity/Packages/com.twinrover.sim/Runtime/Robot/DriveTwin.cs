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
        // The drive torque is damping * (targetVelocity - velocity), capped at
        // forceLimit. targetVelocity is set in deg/s, but Unity converts it to
        // rad/s before PhysX applies damping, so damping is N·m per rad/s.
        //
        // We first read damping as per deg/s and set 0.05. Phase C (issue #60)
        // showed it acts per rad/s: a wheel 116 deg/s (2 rad/s) off target got
        // about 0.1 N·m, which can't scrub the tires sideways to turn in place.
        // Turning in place needs about 0.3 N·m per wheel (3.2 kg, friction 0.6,
        // wheels 0.12 m from the center, 0.05 m radius), and starting at
        // 0.1 m/s needed more than 0.1 N·m. With 2 N·m per rad/s, a wheel
        // reaches the cap at 0.5 rad/s (29 deg/s) off target, so the drive
        // holds the commanded rate until the motor runs out of torque.
        public const float Damping = 2.0f;       // N·m per rad/s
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
