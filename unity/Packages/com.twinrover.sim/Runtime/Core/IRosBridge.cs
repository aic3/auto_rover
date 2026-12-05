// Every ROS message in or out of Unity goes through IRosBridge, so swapping the
// transport (ROS-TCP-Connector today) touches one folder. Topics are resolved
// with RosNames before they reach the bridge, so a bridge never adds a namespace.
using System;

namespace TwinRover.Sim.Core
{
    public enum Reliability { Reliable, BestEffort }

    public enum Durability { Volatile, TransientLocal }

    /// <summary>The QoS a topic needs. A bridge that can't honor it must say so, not drop it silently.</summary>
    public readonly struct Qos
    {
        public readonly Reliability Reliability;
        public readonly Durability Durability;
        public readonly int Depth;

        public Qos(Reliability reliability, Durability durability, int depth)
        {
            Reliability = reliability; Durability = durability; Depth = depth;
        }

        /// <summary>Commands, states and most topics: reliable, volatile, depth 10.</summary>
        public static Qos Default => new Qos(Reliability.Reliable, Durability.Volatile, 10);

        /// <summary>Sensor streams, as rclcpp's SensorDataQoS: best effort, depth 5.</summary>
        public static Qos SensorData => new Qos(Reliability.BestEffort, Durability.Volatile, 5);

        /// <summary>tf_static and robot_description: late joiners get the last message.</summary>
        public static Qos Latched => new Qos(Reliability.Reliable, Durability.TransientLocal, 1);
    }

    public interface IRosBridge : IDisposable
    {
        /// <summary>Declare a publisher. Call once per topic before Publish.</summary>
        void Advertise<T>(string topic, Qos qos) where T : IRosMessage, new();

        void Publish<T>(string topic, T message) where T : IRosMessage, new();

        /// <summary>
        /// Call handler for every message on topic, on Unity's main thread, until
        /// the returned handle is disposed.
        /// </summary>
        IDisposable Subscribe<T>(string topic, Qos qos, Action<T> handler) where T : IRosMessage, new();
    }
}
