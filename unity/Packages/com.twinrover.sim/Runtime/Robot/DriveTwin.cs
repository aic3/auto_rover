// The skid-steer drive twin: reads cmd_vel (TwistStamped, ADR 0007), drops
// stale commands by the contract's rule, and turns the wheels' articulation
// drives. Like the ESP32 watchdog, it stops when no usable command has
// arrived for ArrivalTimeout seconds.
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Drive;
using UnityEngine;

namespace TwinRover.Sim.Robot
{
    public sealed class DriveTwin : MonoBehaviour
    {
        public const float ArrivalTimeout = 0.5f;

        [Tooltip("The URDF importer's left wheel bodies, front and rear")]
        public ArticulationBody[] leftWheels;
        [Tooltip("The URDF importer's right wheel bodies, front and rear")]
        public ArticulationBody[] rightWheels;
        [Tooltip("Set to -1 if a positive command drives the rover backwards in the sim")]
        public float wheelSign = 1f;

        SkidSteer drive;
        System.IDisposable subscription;
        readonly StaleCommandFilter filter = new StaleCommandFilter();
        WheelSpeeds target;
        float lastCommandAt = float.NegativeInfinity;
        float lastWarningAt = float.NegativeInfinity;

        public void Init(IRosBridge bridge, RobotProfile profile)
        {
            drive = SkidSteer.FromProfile(profile);
            subscription = bridge.Subscribe<TwistStampedMsg>(RosNames.Resolve(profile.Namespace, "cmd_vel"), Qos.Default, OnCommand);
        }

        void OnCommand(TwistStampedMsg cmd)
        {
            var verdict = filter.Check(cmd.Header.Stamp, SimClock.Now);
            if (!StaleCommandFilter.IsUsable(verdict) || verdict == CommandVerdict.UseZeroStamp)
                WarnOncePerSecond($"cmd_vel: {verdict} (stamp {cmd.Header.Stamp}, sim time {SimClock.Now})");
            if (!StaleCommandFilter.IsUsable(verdict)) return;
            target = drive.ToWheels(cmd.Linear.X, cmd.Angular.Z);
            lastCommandAt = Time.time;
        }

        void FixedUpdate()
        {
            if (drive == null) return;
            var wheels = Time.time - lastCommandAt > ArrivalTimeout ? new WheelSpeeds(0, 0) : target;
            SetRate(leftWheels, wheels.Left);
            SetRate(rightWheels, wheels.Right);
        }

        void SetRate(ArticulationBody[] bodies, double rimSpeed)
        {
            var degreesPerSecond = (float)(drive.WheelRate(rimSpeed) * Mathf.Rad2Deg) * wheelSign;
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
