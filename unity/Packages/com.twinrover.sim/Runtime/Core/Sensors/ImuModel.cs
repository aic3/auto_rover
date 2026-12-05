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
// interpolated. Samples land on a fixed grid of sim times, each stamped with
// its own time.
//
// The accelerometer reads specific force, acceleration minus gravity, so a
// level rover at rest reads +9.81 m/s^2 on z (REP-145). Orientation is the IMU
// frame in the sim's world frame. There's no noise or bias yet: iteration 1
// measures them on the real IMU (system identification), and the covariances
// stay 0, which REP-145 reads as unknown.
using System;
using System.Collections.Generic;

namespace TwinRover.Sim.Core.Sensors
{
    public sealed class ImuSettings
    {
        public double RateHz = 100;

        public static ImuSettings FromSpec(SensorSpec spec)
        {
            var s = new ImuSettings { RateHz = spec.Param("rate_hz", 100.0) };
            if (!(s.RateHz > 0) || double.IsInfinity(s.RateHz))
                throw new ProfileException($"sensors.{spec.Name}.params.rate_hz: must be above 0");
            return s;
        }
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
        // Steps land a little before a grid point after rounding. Count them as on it.
        const double Tolerance = 1e-6;

        public double Period { get; }
        readonly Vector3d gravity;

        int poses;
        double lastTime;
        Vector3d lastPosition, lastVelocity;
        Quaterniond lastOrientation;
        double nextAt;

        /// <param name="gravity">Gravity in the world frame, in ROS axes: (0, 0, -9.81) on Earth.</param>
        public ImuModel(ImuSettings settings, Vector3d gravity)
        {
            Period = 1 / settings.RateHz;
            this.gravity = gravity;
        }

        /// <summary>Forget the past poses, as after the twin is disabled. The next samples come 2 steps later.</summary>
        public void Reset() => poses = 0;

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
            if (poses == 0)
            {
                Remember(time, position, orientation, default);
                return 0;
            }
            var dt = time - lastTime;
            var velocity = Scale(Sub(position, lastPosition), 1 / dt);
            if (poses == 1)
            {
                Remember(time, position, orientation, velocity);
                nextAt = double.NegativeInfinity;   // the grid starts at the first sample
                return 0;
            }
            var specificForce = Sub(Scale(Sub(velocity, lastVelocity), 1 / dt), gravity);
            // The step's rotation in the body frame, as a rotation vector (axis times angle).
            var turn = Log(Multiply(Conjugate(lastOrientation), orientation));
            var angularVelocity = Scale(turn, 1 / dt);
            var added = 0;
            if (double.IsNegativeInfinity(nextAt)) nextAt = time;
            while (nextAt <= time + Tolerance)
            {
                var s = Math.Min(1, Math.Max(0, (nextAt - lastTime) / dt));
                var q = Multiply(lastOrientation, Exp(Scale(turn, s)));
                output.Add(new ImuSample
                {
                    Time = nextAt,
                    Orientation = q,
                    AngularVelocity = angularVelocity,
                    LinearAcceleration = Rotate(Conjugate(q), specificForce),
                });
                nextAt += Period;
                added++;
            }
            Remember(time, position, orientation, velocity);
            return added;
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

        static Quaterniond Normalize(Quaterniond q)
        {
            var n = Math.Sqrt(q.X * q.X + q.Y * q.Y + q.Z * q.Z + q.W * q.W);
            if (!(n > 0)) throw new ArgumentException("orientation is not a rotation", nameof(q));
            return new Quaterniond(q.X / n, q.Y / n, q.Z / n, q.W / n);
        }

        static Quaterniond Conjugate(Quaterniond q) => new Quaterniond(-q.X, -q.Y, -q.Z, q.W);

        static Quaterniond Multiply(Quaterniond a, Quaterniond b) => new Quaterniond(
            a.W * b.X + a.X * b.W + a.Y * b.Z - a.Z * b.Y,
            a.W * b.Y - a.X * b.Z + a.Y * b.W + a.Z * b.X,
            a.W * b.Z + a.X * b.Y - a.Y * b.X + a.Z * b.W,
            a.W * b.W - a.X * b.X - a.Y * b.Y - a.Z * b.Z);

        /// <summary>v rotated by q, as q v q*.</summary>
        static Vector3d Rotate(Quaterniond q, Vector3d v)
        {
            var r = Multiply(Multiply(q, new Quaterniond(v.X, v.Y, v.Z, 0)), Conjugate(q));
            return new Vector3d(r.X, r.Y, r.Z);
        }

        /// <summary>The rotation vector of a unit quaternion, taking the shorter way round.</summary>
        static Vector3d Log(Quaterniond q)
        {
            if (q.W < 0) q = new Quaterniond(-q.X, -q.Y, -q.Z, -q.W);
            var n = Math.Sqrt(q.X * q.X + q.Y * q.Y + q.Z * q.Z);
            var k = n < 1e-12 ? 2 / q.W : 2 * Math.Atan2(n, q.W) / n;
            return new Vector3d(q.X * k, q.Y * k, q.Z * k);
        }

        static Quaterniond Exp(Vector3d r)
        {
            var angle = Math.Sqrt(r.X * r.X + r.Y * r.Y + r.Z * r.Z);
            if (angle < 1e-12) return Normalize(new Quaterniond(r.X / 2, r.Y / 2, r.Z / 2, 1));
            var k = Math.Sin(angle / 2) / angle;
            return new Quaterniond(r.X * k, r.Y * k, r.Z * k, Math.Cos(angle / 2));
        }
    }
}
