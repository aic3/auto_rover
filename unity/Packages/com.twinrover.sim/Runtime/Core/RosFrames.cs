// The one place that converts between Unity's frame and ROS's.
// Unity: x right, y up, z forward, left-handed. ROS (REP-103, FLU): x forward,
// y left, z up, right-handed. Positions and other plain vectors map as
// ros = (z, -x, y). Angular velocity is an axial vector, so the change of
// handedness also flips its sign: a positive Unity yaw rate turns clockwise
// seen from above, which is a negative ROS yaw rate.

namespace TwinRover.Sim.Core
{
    public static class RosFrames
    {
        public static Vector3d ToRos(double ux, double uy, double uz) => new Vector3d(uz, -ux, uy);

        public static (double x, double y, double z) ToUnity(Vector3d r) => (-r.Y, r.Z, r.X);

        public static Vector3d AngularToRos(double ux, double uy, double uz) => new Vector3d(-uz, ux, -uy);

        public static (double x, double y, double z) AngularToUnity(Vector3d r) => (r.Y, -r.Z, -r.X);

        /// <summary>A Unity rotation (x, y, z, w) as a ROS quaternion.</summary>
        public static Quaterniond ToRos(double qx, double qy, double qz, double qw) =>
            new Quaterniond(qz, -qx, qy, -qw);

        public static (double x, double y, double z, double w) ToUnity(Quaterniond q) => (-q.Y, q.Z, q.X, -q.W);

        /// <summary>
        /// A size (length along x, width along y, height along z) as a Unity
        /// localScale. A size is an extent, not a position, so the axes swap
        /// without the sign flip on y.
        /// </summary>
        public static (double x, double y, double z) SizeToUnity(Vector3d size) => (size.Y, size.Z, size.X);

        /// <summary>The ROS quaternion for a yaw about z, counterclockwise seen from above.</summary>
        public static Quaterniond FromYaw(double yaw) => new Quaterniond(0, 0, System.Math.Sin(yaw / 2), System.Math.Cos(yaw / 2));
    }
}
