// IRosBridge over Unity's ROS-TCP-Connector. This folder is the only code that
// knows about ROS-TCP-Connector, so swapping the transport means replacing it.
// Messages cross as TwinRover.Sim.Core types and MessageMap converts them.
//
// ROS-TCP-Endpoint creates its ROS publishers and subscribers reliable and
// volatile, so this bridge can't offer best effort or transient local. Latched
// topics (tf_static, robot_description) still set the connector's latch flag,
// but the endpoint ignores it on main-ros2 (54c1a64), so the caller must
// republish them about once a second. Each unmet QoS is logged once.
//
// The connector unsubscribes a whole topic at once, so the bridge subscribes
// each topic once and hands every message to the handlers still registered.
using System;
using System.Collections.Generic;
using TwinRover.Sim.Core;
using Unity.Robotics.ROSTCPConnector;
using UnityEngine;

namespace TwinRover.Sim.Bridge
{
    public sealed class RosTcpBridge : IRosBridge
    {
        readonly ROSConnection connection;
        readonly HashSet<string> warned = new HashSet<string>();
        readonly Dictionary<string, List<Delegate>> handlers = new Dictionary<string, List<Delegate>>();

        /// <summary>A bridge on the scene's ROSConnection, which the connector creates if needed.</summary>
        public RosTcpBridge() : this(ROSConnection.GetOrCreateInstance()) { }

        // Internal, so assemblies that use the bridge don't need a reference to the connector.
        internal RosTcpBridge(ROSConnection connection)
        {
            this.connection = connection;
        }

        public void Advertise<T>(string topic, Qos qos) where T : IRosMessage, new()
        {
            WarnIfUnmet(topic, qos, subscribing: false);
            MessageMap.AdvertiseOn<T>(connection, topic, qos.Depth, qos.Durability == Durability.TransientLocal);
        }

        public void Publish<T>(string topic, T message) where T : IRosMessage, new() =>
            connection.Publish(topic, MessageMap.ToRos(message));

        public IDisposable Subscribe<T>(string topic, Qos qos, Action<T> handler) where T : IRosMessage, new()
        {
            WarnIfUnmet(topic, qos, subscribing: true);
            if (!handlers.TryGetValue(topic, out var list))
            {
                handlers[topic] = list = new List<Delegate>();
                MessageMap.SubscribeOn<T>(connection, topic, message =>
                {
                    foreach (var h in list.ToArray()) ((Action<T>)h)(message);
                });
            }
            else if (list.Count > 0 && !(list[0] is Action<T>))
            {
                throw new ArgumentException($"{topic} is already subscribed with another message type");
            }
            list.Add(handler);
            return new Subscription(() =>
            {
                list.Remove(handler);
                if (list.Count == 0 && handlers.Remove(topic)) connection.Unsubscribe(topic);
            });
        }

        public void Dispose()
        {
            foreach (var topic in handlers.Keys) connection.Unsubscribe(topic);
            handlers.Clear();
        }

        sealed class Subscription : IDisposable
        {
            Action undo;
            public Subscription(Action undo) { this.undo = undo; }
            public void Dispose() { undo?.Invoke(); undo = null; }
        }

        void WarnIfUnmet(string topic, Qos qos, bool subscribing)
        {
            string unmet = null;
            if (qos.Reliability == Reliability.BestEffort)
                unmet = subscribing
                    ? "ROS-TCP-Endpoint subscribes reliable only, so a best-effort publisher won't connect"
                    : "ROS-TCP-Endpoint publishes reliable only, not best effort";
            else if (qos.Durability == Durability.TransientLocal)
                unmet = subscribing
                    ? "ROS-TCP-Endpoint subscribes volatile only, so messages sent before it joined are lost"
                    : "ROS-TCP-Endpoint publishes volatile only, so republish it about once a second";
            if (unmet != null && warned.Add(topic)) Debug.LogWarning($"{topic}: {unmet}");
        }
    }
}
