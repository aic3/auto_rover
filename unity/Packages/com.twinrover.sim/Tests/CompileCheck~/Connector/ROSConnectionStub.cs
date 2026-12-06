// ROSConnection's public members that the bridge uses, copied from
// ROS-TCP-Connector v0.7.0 (Runtime/TcpConnector/ROSConnection.cs). The real
// class needs the rest of the editor-side connector, so the compile check uses
// this stand-in and the connector's real message classes. Registered isn't in
// the real class: it records each RegisterPublisher call for the bridge tests.
// It's internal, so Bridge code that used it would fail the compile check.
using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using Unity.Robotics.ROSTCPConnector.MessageGeneration;
using UnityEngine;

[assembly: InternalsVisibleTo("TwinRover.Sim.Bridge.Tests")]

namespace Unity.Robotics.ROSTCPConnector
{
    public class RosTopicState { }

    public class ROSConnection : MonoBehaviour
    {
        public static ROSConnection GetOrCreateInstance() => null;
        public void Subscribe<T>(string topic, Action<T> callback) where T : Message { }
        public void Unsubscribe(string topic) { }
        internal readonly List<(string Topic, Type Type, int? QueueSize, bool? Latch)> Registered =
            new List<(string, Type, int?, bool?)>();

        public RosTopicState RegisterPublisher<T>(string rosTopicName, int? queue_size = null, bool? latch = null) where T : Message
        {
            Registered.Add((rosTopicName, typeof(T), queue_size, latch));
            return null;
        }
        public void Publish(string rosTopicName, Message message) { }
    }
}
