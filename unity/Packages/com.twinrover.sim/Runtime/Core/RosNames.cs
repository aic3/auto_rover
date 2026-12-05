using System;
using System.Text.RegularExpressions;

namespace TwinRover.Sim.Core
{
    /// <summary>Resolve contract topic names under a rover's namespace, as rclcpp does.</summary>
    public static class RosNames
    {
        static readonly Regex Valid = new Regex("^[A-Za-z_][A-Za-z0-9_]*(/[A-Za-z_][A-Za-z0-9_]*)*$");

        /// <summary>
        /// "scan" under "rover_1" is "/rover_1/scan". An absolute name such as
        /// "/clock" stays as it is. TF is relative too (ADR 0006), so "tf" is
        /// "/rover_1/tf". An empty namespace puts relative names at the root.
        /// </summary>
        public static string Resolve(string ns, string topic)
        {
            if (string.IsNullOrEmpty(topic)) throw new ArgumentException("empty topic name");
            if (topic.StartsWith("/")) return Check(topic.Substring(1), topic);
            var root = (ns ?? "").Trim('/');
            var name = root.Length == 0 ? topic : root + "/" + topic;
            return Check(name, topic);
        }

        static string Check(string name, string original)
        {
            if (!Valid.IsMatch(name)) throw new ArgumentException($"not a valid ROS name: {original}");
            return "/" + name;
        }
    }
}
