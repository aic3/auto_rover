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
        // We raised the 1 N·m cap to 4 N·m after the owner's PR 85 run. It
        // made no measurable difference, and nor did 8 or 16 (PR 107 runs).
        // What held the rover back on straight runs was sleep and the wheel
        // colliders, and for turning in place the solver iterations, all set
        // in Init. We keep 4 N·m, which is a placeholder either way.
        public const float Damping = 2.0f;       // N·m per rad/s
        public const float ForceLimit = 4.0f;    // N·m per wheel, a placeholder for the stall torque

        public const int SolverIterations = 32, SolverVelocityIterations = 16;

        [Tooltip("Log each wheel's target, speed and driveForce once a second, to check the drive in a run (PR 107 review, F1)")]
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
            foreach (var body in leftWheels) { MakeVelocityDrive(body); MakeRound(body, profile.Geometry.WheelRadius); }
            foreach (var body in rightWheels) { MakeVelocityDrive(body); MakeRound(body, profile.Geometry.WheelRadius); }
            // PhysX puts a still articulation to sleep below Unity's default
            // sleepThreshold of 0.005, and a new drive target doesn't wake it.
            // In phase C that froze the wheels, so twinrover_v1 never started
            // at 0.1 m/s (PR 107 comment). A rover that gets commands at any
            // moment shouldn't sleep, so we turn it off for the whole rover.
            //
            // Unity's default 6 position and 1 velocity solver iterations were
            // too few for four wheels scrubbing sideways. The rover couldn't
            // turn in place, and the wheels ran 3 deg/s off target. With 32
            // and 16 set here, and the project settings left at the defaults,
            // the chassis turned 1.90 rad in 3 s when told 1.0 rad/s, and the
            // offset was gone (PR 107 comment). We set them on every body, so
            // it doesn't matter which one PhysX reads for the articulation.
            foreach (var body in GetComponentsInChildren<ArticulationBody>())
            {
                body.sleepThreshold = 0;
                body.solverIterations = SolverIterations;
                body.solverVelocityIterations = SolverVelocityIterations;
            }
            subscription = bridge.Subscribe<TwistStampedMsg>(RosNames.Resolve(profile.Namespace, "cmd_vel"), Qos.Default, OnCommand);
        }

        // Stiffness 0 so nothing pulls the wheel back to an angle. The drive
        // type is set to Force, which uses our damping and force limit, so it
        // doesn't depend on what the importer leaves there.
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

        // The importer gives each wheel a convex mesh collider, which is a
        // polygon in profile, not a circle. In phase C it held twinrover_v1
        // still at 0.1 m/s and kept the chassis at 0.38 m/s when told 0.5. A
        // sphere of the wheel radius rolls like the real tire: twinrover_v1
        // went 0.976 m in 10 s at 0.1 m/s, and the chassis reached 0.497 m/s
        // (PR 107 comment). The articulation doesn't collide a wheel with
        // base_link, its parent.
        //
        // The trade-off: the sphere is 0.1 m wide where the tire is 0.036 m,
        // so the sim rover is 0.302 m wide at axle height against the
        // 0.238 m footprint that Nav2 and the course clearance use. A wheel
        // can touch a post the real rover would miss, and BumperTwin counts
        // that. It only makes the gate stricter. Check it before the first
        // gate run (PR 107 review, F2).
        static void MakeRound(ArticulationBody body, double radius)
        {
            foreach (var c in body.GetComponentsInChildren<Collider>()) c.enabled = false;
            body.gameObject.AddComponent<SphereCollider>().radius = (float)radius;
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

        // Target and speed in deg/s. In phase C, driveForce tracked damping times
        // the speed error times the 0.02 s step, so it reads as N·m·s per step.
        static string WheelLine(ArticulationBody[] bodies)
        {
            var parts = new string[bodies.Length];
            for (var i = 0; i < bodies.Length; i++)
            {
                var b = bodies[i];
                parts[i] = $"{b.name} target {b.xDrive.targetVelocity:F0} speed {b.jointVelocity[0] * Mathf.Rad2Deg:F0} driveForce {b.driveForce[0]:F3}";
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
