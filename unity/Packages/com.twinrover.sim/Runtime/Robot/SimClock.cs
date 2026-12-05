// Publishes Unity's simulated time on /clock (contract: Global topics), so every
// ROS node run with use_sim_time:=true follows the sim. One per scene.
using TwinRover.Sim.Core;
using UnityEngine;

namespace TwinRover.Sim.Robot
{
    public sealed class SimClock : MonoBehaviour
    {
        IRosBridge bridge;
        readonly ClockMsg message = new ClockMsg();

        /// <summary>The sim's time, which twins stamp their messages with.</summary>
        public static RosTime Now => RosTime.FromSeconds(Time.timeAsDouble);

        /// <summary>False for a SimClock placed in the scene by hand, until a RoverRig calls Init.</summary>
        public bool HasBridge => bridge != null;

        public void Init(IRosBridge rosBridge)
        {
            bridge = rosBridge;
            bridge.Advertise<ClockMsg>("/clock", Qos.Default);
        }

        void FixedUpdate()
        {
            if (bridge == null) return;
            message.Clock = Now;
            bridge.Publish("/clock", message);
        }
    }
}
