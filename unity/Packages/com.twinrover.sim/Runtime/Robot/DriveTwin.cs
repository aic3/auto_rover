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
        // The cap was 4 N·m per wheel until issue #112. Four wheels at 4 N·m
        // and r 0.05 m push with about 320 N against a weight of about 32 N
        // (3.27 kg in the URDF). In phase C, pushing into an obstacle at
        // 0.3 m/s flipped twinrover_v1 over backward: with the front blocked,
        // the wheels' reaction torque and the obstacle's push pitch the nose
        // up. A CI sweep on clutter_s1 (PR 119) measured the window:
        //
        //   N·m per wheel   0.40   0.30   0.25   0.20   0.15   0.10
        //   flips at wall   yes    no     no     no     no     no
        //   turn, rad/s     0.65   0.65   0.65   0.65   0     0
        //
        // Every cap drove straight at 0.509 m/s when told 0.5, and the turn
        // was 0.65 rad/s when told 1.0, as at 4 N·m. We take 0.25 N·m, in the
        // middle of the window. It's proposed, not measured. We have no stall
        // torque for the gearmotor yet: docs/bom.md lists its RPM against
        // torque as unconfirmed, and the RobotShop listing names 1 kg·cm
        // (about 0.1 N·m), likely its rated torque, not its stall torque.
        // Iteration 1 measures it. If the real stall torque is above 0.3 N·m,
        // the real rover may flip the same way, so check that on the rover.
        public const float Damping = 2.0f;       // N·m per rad/s
        public const float ForceLimit = 0.25f;   // N·m per wheel, proposed until iteration 1

        // A wheel told 0 is held at its angle once it has nearly stopped, with
        // a stiff drive capped at the same ForceLimit. WheelHold in Core has the
        // rule and its tests (issue #121, item 2).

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

        // Stiffness 0 so nothing pulls a turning wheel back to an angle. SetRate
        // only adds it to hold a stopped wheel. The drive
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
        //
        // The sphere goes on a child on the layer of the importer's collider,
        // so a scene that puts the rover's colliders on Ignore Raycast keeps
        // the lidar and ToF twins from seeing the wheels too (issue #112,
        // item 9). Unity still reports its contacts to the wheel's body.
        static void MakeRound(ArticulationBody body, double radius)
        {
            // A fleet's clone copies the first rover's sphere, with the importer's
            // colliders already off, so reuse it (PR 141 review, F6).
            var existing = body.transform.Find("tire_sphere");
            var sphere = existing != null ? existing.GetComponent<SphereCollider>() : null;
            if (sphere != null)   // Unity's null check, which a pattern match would skip
            {
                sphere.radius = (float)radius;
                return;
            }
            var layer = body.gameObject.layer;
            foreach (var c in body.GetComponentsInChildren<Collider>())
            {
                layer = c.gameObject.layer;
                c.enabled = false;
            }
            var tire = new GameObject("tire_sphere");
            tire.layer = layer;
            tire.transform.SetParent(body.transform, false);
            tire.AddComponent<SphereCollider>().radius = (float)radius;
        }

        /// <summary>
        /// Drives as if this cmd_vel had just arrived, stamped now. For tests
        /// and scripts that run without ROS, such as the Play mode smoke test.
        /// </summary>
        public void Command(double linear, double angular) =>
            OnCommand(new TwistStampedMsg
            {
                Header = new Header { Stamp = SimClock.Now, FrameId = "base_link" },
                Linear = new Vector3d(linear, 0, 0),
                Angular = new Vector3d(0, 0, angular),
            });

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
            SetRate(leftWheels, rates.Left, wheelSign);
            SetRate(rightWheels, rates.Right, wheelSign);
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

        // Sets each wheel's target speed, and WheelHold's hold at a target of 0.
        static void SetRate(ArticulationBody[] bodies, double radiansPerSecond, float sign)
        {
            var degreesPerSecond = (float)(radiansPerSecond * Mathf.Rad2Deg) * sign;
            foreach (var body in bodies)
            {
                var d = body.xDrive;
                d.targetVelocity = degreesPerSecond;
                var hold = WheelHold.Next(new WheelHoldDrive(d.stiffness, d.target), radiansPerSecond,
                                          body.jointPosition[0], body.jointVelocity[0]);
                d.stiffness = (float)hold.Stiffness;
                d.target = (float)hold.TargetDegrees;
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
