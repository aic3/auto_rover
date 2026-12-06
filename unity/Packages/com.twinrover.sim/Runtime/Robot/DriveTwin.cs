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
        // about 0.1 N·m. At 2 N·m per rad/s, the same wheel asks for 4 N·m.
        //
        // The 1 N·m cap that went with it was still too low. On the owner's PC
        // (PR 85 comment), the chassis profile couldn't turn in place at
        // 1.0 rad/s, twinrover_v1 didn't start at 0.1 m/s, and 0.5 m/s reached
        // 450 of 573 deg/s. We raise the cap to 4 N·m, so a wheel gets the full
        // damping torque up to 2 rad/s (115 deg/s) off target.
        //
        // By our estimate even 1 N·m (20 N of push per wheel at the 0.05 m
        // radius) is more than the tires can grip on a 3.2 kg rover at
        // friction 0.6, so it should have turned. If 4 N·m still can't, the
        // limit is somewhere else, such as the friction or shape of the wheel
        // colliders the importer makes, and the next run should look there.
        public const float Damping = 2.0f;       // N·m per rad/s
        public const float ForceLimit = 4.0f;    // N·m per wheel, a placeholder for the stall torque

        [Tooltip("Log each wheel's target, speed and drive torque once a second, to check the drive in a run (PR 107 review, F1)")]
        public bool logWheelDrive;

        ArticulationBody[] leftWheels, rightWheels;
        float lastWheelLogAt = float.NegativeInfinity;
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
            // PhysX puts a still articulation to sleep below Unity's default
            // sleepThreshold of 0.005, and a new drive target doesn't wake it.
            // In phase C that froze the wheels, so twinrover_v1 never started
            // at 0.1 m/s (PR 107 comment). A rover that gets commands at any
            // moment shouldn't sleep, so we turn it off for the whole rover.
            foreach (var body in GetComponentsInChildren<ArticulationBody>()) body.sleepThreshold = 0;
            subscription = bridge.Subscribe<TwistStampedMsg>(RosNames.Resolve(profile.Namespace, "cmd_vel"), Qos.Default, OnCommand);
        }

        // Stiffness 0 so nothing pulls the wheel back to an angle. The drive
        // type is set to Force so PhysX uses our damping and force limit.
        // Unity's Target and Velocity types work out their own gains from the
        // wheel's inertia, about 2e-4 kg·m², which would explain why the
        // torque in phase C stayed at 0.03 to 0.12 N·m whatever damping and
        // force limit we set (PR 107 comment).
        static void MakeVelocityDrive(ArticulationBody body)
        {
            var d = body.xDrive;
            d.driveType = ArticulationDriveType.Force;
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
            if (logWheelDrive && Time.time - lastWheelLogAt >= 1f)
            {
                lastWheelLogAt = Time.time;
                Debug.Log($"wheel drive at {SimClock.Now}, drive type {leftWheels[0].xDrive.driveType}: {WheelLine(leftWheels)} {WheelLine(rightWheels)}");
            }
        }

        // Target and speed in deg/s, torque in N·m, as Unity reports them.
        static string WheelLine(ArticulationBody[] bodies)
        {
            var parts = new string[bodies.Length];
            for (var i = 0; i < bodies.Length; i++)
            {
                var b = bodies[i];
                parts[i] = $"{b.name} target {b.xDrive.targetVelocity:F0} speed {b.jointVelocity[0] * Mathf.Rad2Deg:F0} torque {b.driveForce[0]:F2}";
            }
            return string.Join(", ", parts);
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
