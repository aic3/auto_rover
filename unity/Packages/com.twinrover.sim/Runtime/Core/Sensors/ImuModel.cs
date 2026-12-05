// Turns the IMU frame's pose after each physics step into sensor_msgs/Imu
// samples at the profile's rate_hz, which may be above the physics rate (the
// BNO085 runs at 100 Hz and Unity steps at 50 Hz by default). Engine-free, so
// the Unity twin only reads a transform and everything else is tested with
// dotnet.
//
// Velocity and acceleration come from backward differences of the pose, so
// the model needs no physics API. A physics engine that steps velocity, then
// position (semi-implicit Euler) holds acceleration and angular velocity
// constant through a step. So a sample between two steps keeps that step's
// angular velocity and acceleration, and only its orientation is
// interpolated. Samples land on a fixed grid of sim times (PeriodicSchedule),
// each stamped with its own time.
//
// The accelerometer reads specific force, acceleration minus gravity, so a
// level rover at rest reads +9.81 m/s^2 on z (REP-145). Orientation is the IMU
// frame in the sim's world frame.
//
// The readings have no noise or bias yet. The covariances still have to be
// above 0: robot_localization raises a variance below 1e-9 to 1e-9 and then
// trusts the reading almost completely (PR 71 review, F1). They come from the
// profile's proposed *_std params until iteration 1 measures the real IMU.
using System;
using System.Collections.Generic;
using static TwinRover.Sim.Core.QuaternionMath;

namespace TwinRover.Sim.Core.Sensors
{
    public sealed class ImuSettings
    {
        public double RateHz = 100;
        /// <summary>Standard deviations the EKF is told: rad/s, m/s^2 and rad.</summary>
        public double GyroNoiseStd = 0.005, AccelNoiseStd = 0.05, OrientationStd = 0.02;

        public static ImuSettings FromSpec(SensorSpec spec)
        {
            var s = new ImuSettings
            {
                RateHz = spec.Param("rate_hz", 100.0),
                GyroNoiseStd = spec.Param("gyro_noise_std", 0.005),
                AccelNoiseStd = spec.Param("accel_noise_std", 0.05),
                OrientationStd = spec.Param("orientation_std", 0.02),
            };
            foreach (var (key, value) in new[] { ("rate_hz", s.RateHz), ("gyro_noise_std", s.GyroNoiseStd),
                                                 ("accel_noise_std", s.AccelNoiseStd), ("orientation_std", s.OrientationStd) })
                if (!(value > 0) || double.IsInfinity(value))
                    throw new ProfileException($"sensors.{spec.Name}.params.{key}: must be above 0");
            return s;
        }

        /// <summary>A row-major 3x3 covariance with std^2 on the diagonal.</summary>
        public static double[] Diagonal(double std) => new[] { std * std, 0, 0, 0, std * std, 0, 0, 0, std * std };
    }

    public struct ImuSample
    {
        public double Time;
        public Quaterniond Orientation;
        /// <summary>rad/s in the IMU frame.</summary>
        public Vector3d AngularVelocity;
        /// <summary>Specific force in m/s^2 in the IMU frame, gravity included.</summary>
        public Vector3d LinearAcceleration;
    }

    public sealed class ImuModel
    {
        public double Period => schedule.Period;
        readonly Vector3d gravity;
        readonly PeriodicSchedule schedule;
        readonly List<double> times = new List<double>();

        int poses;
        double lastTime;
        Vector3d lastPosition, lastVelocity;
        Quaterniond lastOrientation;

        /// <param name="gravity">Gravity in the world frame, in ROS axes: (0, 0, -9.81) on Earth.</param>
        public ImuModel(ImuSettings settings, Vector3d gravity)
        {
            schedule = new PeriodicSchedule(settings.RateHz);
            this.gravity = gravity;
        }

        /// <summary>Forget the past poses, as after the twin is disabled. The next samples come 2 steps later.</summary>
        public void Reset()
        {
            poses = 0;
            schedule.Reset();
        }

        /// <summary>
        /// Takes the IMU frame's world pose after the physics step that ended at
        /// time, and adds a sample to output for each grid time since the last
        /// step. The first sample comes on the third pose, which is the first
        /// with an acceleration. Returns how many were added.
        /// </summary>
        public int Step(double time, Vector3d position, Quaterniond orientation, List<ImuSample> output)
        {
            if (poses > 0 && !(time > lastTime)) Reset();   // time went back, or a repeated step
            orientation = Normalize(orientation);
            if (poses < 2)
            {
                var v = poses == 0 ? default : Scale(Sub(position, lastPosition), 1 / (time - lastTime));
                Remember(time, position, orientation, v);
                return 0;
            }
            var dt = time - lastTime;
            var velocity = Scale(Sub(position, lastPosition), 1 / dt);
            var specificForce = Sub(Scale(Sub(velocity, lastVelocity), 1 / dt), gravity);
            // The step's rotation in the body frame, as a rotation vector (axis times angle).
            var turn = Log(Multiply(Conjugate(lastOrientation), orientation));
            var angularVelocity = Scale(turn, 1 / dt);
            times.Clear();
            schedule.DueTimes(time, times);
            foreach (var t in times)
            {
                var s = Math.Min(1, Math.Max(0, (t - lastTime) / dt));
                var q = Multiply(lastOrientation, Exp(Scale(turn, s)));
                output.Add(new ImuSample
                {
                    Time = t,
                    Orientation = q,
                    AngularVelocity = angularVelocity,
                    LinearAcceleration = Rotate(Conjugate(q), specificForce),
                });
            }
            Remember(time, position, orientation, velocity);
            return times.Count;
        }

        void Remember(double time, Vector3d position, Quaterniond orientation, Vector3d velocity)
        {
            lastTime = time;
            lastPosition = position;
            lastOrientation = orientation;
            lastVelocity = velocity;
            poses++;
        }

        static Vector3d Sub(Vector3d a, Vector3d b) => new Vector3d(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
        static Vector3d Scale(Vector3d v, double k) => new Vector3d(v.X * k, v.Y * k, v.Z * k);
    }
}
