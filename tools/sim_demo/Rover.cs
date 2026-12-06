// The rover in the sim demo: Core drive, odometry and sensors on a kinematic body.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Drive;
using TwinRover.Sim.Core.Sensors;
using TwinRover.Sim.Core.World;

static partial class Program
{
    // ---------- shared rover state ----------
    sealed class Rover
    {
        public double X, Y, Yaw;
        public double[] Angles = new double[4];
        public SkidSteer Drive;
        public DriveCommand Command;
        public WheelOdometry Odom;
        public LidarScan Lidar;
        public TofGrid Tof;
        public SensorSpec Left, Right, LidarSpec;
        public OdometryMsg OdomMsg = new OdometryMsg();
        public JointStateMsg Joints = new JointStateMsg();
        public double OdomX, OdomY, OdomYaw;
        public double V, W;               // true body speeds
        public double OdomOffsetX, OdomOffsetY, OdomOffsetYaw;
    }

    static Rover MakeRover(RobotProfile p)
    {
        var r = new Rover
        {
            Drive = SkidSteer.FromProfile(p),
            Odom = new WheelOdometry(EncoderSettings.FromProfile(p)),
            LidarSpec = p.Sensor("lidar"),
            Left = p.Sensor("tof_left"),
            Right = p.Sensor("tof_right"),
        };
        r.Command = new DriveCommand(r.Drive);
        r.Lidar = new LidarScan(LidarSettings.FromSpec(r.LidarSpec), seed: 7);
        r.Tof = new TofGrid(TofSettings.FromSpec(r.Left));
        r.X = course.Start.X; r.Y = course.Start.Y; r.Yaw = course.Start.Yaw;
        r.OdomOffsetX = r.X; r.OdomOffsetY = r.Y; r.OdomOffsetYaw = r.Yaw;
        return r;
    }

    // One physics step: drive -> wheels -> body -> encoders.
    static void Step(Rover r, double t)
    {
        var rates = r.Command.WheelRates(RosTime.FromSeconds(t));       // rad/s, left and right
        // The wheels turn at the commanded rates. The body follows with a first-order lag on its
        // speeds, a rough stand-in for a damped velocity drive pushing the rover's mass.
        double rim = r.Drive.WheelRadius;
        var wl = rates.Left; var wr = rates.Right;
        r.Angles[0] += wl * Dt; r.Angles[2] += wl * Dt;
        r.Angles[1] += wr * Dt; r.Angles[3] += wr * Dt;
        var (v, w) = r.Drive.FromWheels(new WheelSpeeds(wl * rim, wr * rim));
        w *= YawSlip;
        r.V += (v - r.V) * 0.35; r.W += (w - r.W) * 0.35;
        var mid = r.Yaw + r.W * Dt / 2;
        r.X += r.V * Math.Cos(mid) * Dt; r.Y += r.V * Math.Sin(mid) * Dt; r.Yaw += r.W * Dt;
        // Encoders read the wheels, not the body: odometry sees the commanded turn, not the slipped one.
        if (r.Odom.Step(t, r.Angles, r.OdomMsg, r.Joints))
        {
            var ox = r.OdomMsg.Position.X; var oy = r.OdomMsg.Position.Y;
            var q = r.OdomMsg.Orientation; var oyaw = 2 * Math.Atan2(q.Z, q.W);
            var c = Math.Cos(r.OdomOffsetYaw); var s = Math.Sin(r.OdomOffsetYaw);
            r.OdomX = r.OdomOffsetX + c * ox - s * oy;
            r.OdomY = r.OdomOffsetY + s * ox + c * oy;
            r.OdomYaw = r.OdomOffsetYaw + oyaw;
        }
        else { r.OdomX = r.X; r.OdomY = r.Y; r.OdomYaw = r.Yaw; }
    }
}
