// ROSConnection's public members that the bridge uses, copied from
// ROS-TCP-Connector v0.7.0 (Runtime/TcpConnector/ROSConnection.cs). The real
// class needs the rest of the editor-side connector, so the compile check uses
// this stand-in and the connector's real message classes.
using System;
using Unity.Robotics.ROSTCPConnector.MessageGeneration;
using UnityEngine;

namespace Unity.Robotics.ROSTCPConnector
{
    public class RosTopicState { }

    public class ROSConnection : MonoBehaviour
    {
        public static ROSConnection GetOrCreateInstance() => null;
        public void Subscribe<T>(string topic, Action<T> callback) where T : Message { }
        public void Unsubscribe(string topic) { }
        public RosTopicState RegisterPublisher<T>(string rosTopicName, int? queue_size = null, bool? latch = null) where T : Message => null;
        public void Publish(string rosTopicName, Message message) { }
    }
}
