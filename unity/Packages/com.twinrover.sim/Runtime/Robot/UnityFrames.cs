// Typed wrappers over Core's RosFrames for Unity's own types, so a position
// can't be converted as an angular velocity by mistake (PR 58 review, F6).
// Use these in Unity code; RosFrames stays engine-free for the tests.
using TwinRover.Sim.Core;
using UnityEngine;

namespace TwinRover.Sim.Robot
{
    public static class UnityFrames
    {
        public static Vector3d ToRos(this Vector3 position) => RosFrames.ToRos(position.x, position.y, position.z);

        /// <summary>An angular velocity, such as ArticulationBody.angularVelocity, in ROS.</summary>
        public static Vector3d AngularToRos(this Vector3 angularVelocity) =>
            RosFrames.AngularToRos(angularVelocity.x, angularVelocity.y, angularVelocity.z);

        public static Quaterniond ToRos(this Quaternion q) => RosFrames.ToRos(q.x, q.y, q.z, q.w);

        public static Vector3 ToUnity(this Vector3d position)
        {
            var (x, y, z) = RosFrames.ToUnity(position);
            return new Vector3((float)x, (float)y, (float)z);
        }

        public static Vector3 AngularToUnity(this Vector3d angularVelocity)
        {
            var (x, y, z) = RosFrames.AngularToUnity(angularVelocity);
            return new Vector3((float)x, (float)y, (float)z);
        }

        /// <summary>A size in ROS axes (length, width, height) as a Unity localScale.</summary>
        public static Vector3 SizeToUnity(this Vector3d size)
        {
            var (x, y, z) = RosFrames.SizeToUnity(size);
            return new Vector3((float)x, (float)y, (float)z);
        }

        public static Quaternion ToUnity(this Quaterniond q)
        {
            var (x, y, z, w) = RosFrames.ToUnity(q);
            return new Quaternion((float)x, (float)y, (float)z, (float)w);
        }
    }
}
