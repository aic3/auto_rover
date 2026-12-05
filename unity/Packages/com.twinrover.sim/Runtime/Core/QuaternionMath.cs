// Rotation math on Quaterniond (x, y, z, w), Hamilton convention, in double.
// Engine-free, so twins that need it (IMU, later ToF tilt and odometry) share
// one tested copy instead of each writing its own (PR 71 review, F4).
using System;

namespace TwinRover.Sim.Core
{
    public static class QuaternionMath
    {
        /// <summary>a then b in a's frame: the Hamilton product a * b.</summary>
        public static Quaterniond Multiply(Quaterniond a, Quaterniond b) => new Quaterniond(
            a.W * b.X + a.X * b.W + a.Y * b.Z - a.Z * b.Y,
            a.W * b.Y - a.X * b.Z + a.Y * b.W + a.Z * b.X,
            a.W * b.Z + a.X * b.Y - a.Y * b.X + a.Z * b.W,
            a.W * b.W - a.X * b.X - a.Y * b.Y - a.Z * b.Z);

        /// <summary>The inverse of a unit quaternion.</summary>
        public static Quaterniond Conjugate(Quaterniond q) => new Quaterniond(-q.X, -q.Y, -q.Z, q.W);

        public static Quaterniond Normalize(Quaterniond q)
        {
            var n = Math.Sqrt(q.X * q.X + q.Y * q.Y + q.Z * q.Z + q.W * q.W);
            if (!(n > 0) || double.IsInfinity(n)) throw new ArgumentException("not a rotation", nameof(q));
            return new Quaterniond(q.X / n, q.Y / n, q.Z / n, q.W / n);
        }

        /// <summary>v rotated by the unit quaternion q, as q v q*.</summary>
        public static Vector3d Rotate(Quaterniond q, Vector3d v)
        {
            var r = Multiply(Multiply(q, new Quaterniond(v.X, v.Y, v.Z, 0)), Conjugate(q));
            return new Vector3d(r.X, r.Y, r.Z);
        }

        /// <summary>The rotation vector (axis times angle, rad) of a unit quaternion, the shorter way round, so q and -q give the same.</summary>
        public static Vector3d Log(Quaterniond q)
        {
            if (q.W < 0) q = new Quaterniond(-q.X, -q.Y, -q.Z, -q.W);
            var n = Math.Sqrt(q.X * q.X + q.Y * q.Y + q.Z * q.Z);
            var k = n < 1e-12 ? 2 / q.W : 2 * Math.Atan2(n, q.W) / n;
            return new Vector3d(q.X * k, q.Y * k, q.Z * k);
        }

        /// <summary>The unit quaternion for a rotation vector (axis times angle, rad).</summary>
        public static Quaterniond Exp(Vector3d r)
        {
            var angle = Math.Sqrt(r.X * r.X + r.Y * r.Y + r.Z * r.Z);
            if (angle < 1e-12) return Normalize(new Quaterniond(r.X / 2, r.Y / 2, r.Z / 2, 1));
            var k = Math.Sin(angle / 2) / angle;
            return new Quaterniond(r.X * k, r.Y * k, r.Z * k, Math.Cos(angle / 2));
        }
    }
}
