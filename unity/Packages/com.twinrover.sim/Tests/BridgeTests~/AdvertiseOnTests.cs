using System;
using System.Reflection;
using TwinRover.Sim.Bridge;
using TwinRover.Sim.Core;
using Unity.Robotics.ROSTCPConnector;
using Unity.Robotics.ROSTCPConnector.MessageGeneration;
using Xunit;

// AdvertiseOn picks the connector type by a chain of typeof checks, separate
// from ToRos. A copied line that registers the wrong type would advertise one
// type and publish another, so each Core message must register the connector
// type with its own ROS name.
public class AdvertiseOnTests
{
    static readonly MethodInfo Advertise = typeof(MessageMap).GetMethod(nameof(MessageMap.AdvertiseOn));

    sealed class UnmappedMsg : IRosMessage
    {
        public string RosType => "test_msgs/Unmapped";
    }

    // Two sets of values, so a line that passes a literal instead of depth or
    // latch fails one of them.
    [Theory]
    [InlineData(5, true)]
    [InlineData(1, false)]
    public void EveryCoreMessageRegistersTheConnectorTypeWithTheSameName(int depth, bool latch)
    {
        foreach (var t in CoreMessages.Types)
        {
            var connection = new ROSConnection();
            Advertise.MakeGenericMethod(t).Invoke(null, new object[] { connection, "/rover_1/topic", depth, latch });
            var (topic, type, registeredDepth, registeredLatch) = Assert.Single(connection.Registered);
            var expected = ((IRosMessage)Activator.CreateInstance(t)).RosType;
            Assert.Equal(expected, ((Message)Activator.CreateInstance(type)).RosMessageName);
            Assert.Equal("/rover_1/topic", topic);
            Assert.Equal(depth, registeredDepth);
            Assert.Equal(latch, registeredLatch);
        }
    }

    [Fact]
    public void AnUnmappedMessageThrows()
    {
        var connection = new ROSConnection();
        var e = Assert.Throws<NotSupportedException>(() => MessageMap.AdvertiseOn<UnmappedMsg>(connection, "/t", 1, false));
        Assert.Contains("UnmappedMsg", e.Message);
        Assert.Empty(connection.Registered);
    }
}
