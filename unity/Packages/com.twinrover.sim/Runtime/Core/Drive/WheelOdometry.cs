// The wheel encoders, as the ESP32 reads them. After each physics step the
// encoder twin hands over the four wheel joint angles, and this model turns
// them into wheel/odom (nav_msgs/Odometry) and joint_states
// (sensor_msgs/JointState). Engine-free, so it's tested with dotnet.
//
// Angles are in rad, forward positive, in JointNames order. The model only
// uses each angle's change since the last step, wrapped to [-pi, pi], so it
// doesn't matter whether the engine wraps a joint's angle. At the 0.80 m/s top
// rim speed on a 0.050 m wheel, a 50 Hz step turns a wheel 0.32 rad, far
// below pi. Joint positions start at 0, as a counter does at boot.
//
// With drive.encoder_counts_per_wheel_rev set, each angle is rounded down to
// whole counts, as a quadrature counter reads it. While it's null, until
// iteration 1 picks the gearmotor, the angles are exact.
//
// Each side travels the mean of its two wheels. The pose integrates that at
// the heading halfway through the step. Skid-steer wheels slip sideways in a
// turn, so the yaw rate from geometry.track runs high on the real rover.
// Iteration 1 system identification measures the effective track. In the sim
// the wheels slip too, and ground_truth/pose shows how far the odometry drifts.
//
// The covariances are proposed and the EKF only reads vx and the yaw rate
// (config/base/ekf.yaml). Values we don't measure get a variance of 1e3, so
// nothing reads them as known.
using System;
using System.Collections.Generic;

namespace TwinRover.Sim.Core.Drive
{
    public sealed class EncoderSettings
    {
        public double Track = 0.202, WheelRadius = 0.050;
        public double? CountsPerRev;
        /// <summary>Standard deviations the EKF is told, proposed: m/s, rad/s, m and rad.</summary>
        public double SpeedStd = 0.03, YawRateStd = 0.1, PositionStd = 0.1, YawStd = 0.2;

        public static EncoderSettings FromProfile(RobotProfile profile)
        {
            var drive = SkidSteer.FromProfile(profile);   // checks track and wheel_radius
            var counts = profile.Drive.EncoderCountsPerWheelRev;
            if (counts.HasValue && (!(counts.Value > 0) || double.IsInfinity(counts.Value)))
                throw new ProfileException($"{profile.Name}: drive.encoder_counts_per_wheel_rev must be above 0 or null, got {counts}");
            return new EncoderSettings { Track = drive.Track, WheelRadius = drive.WheelRadius, CountsPerRev = counts };
        }
    }

    public sealed class WheelOdometry
    {
        /// <summary>The URDF's wheel joints (wheel.xacro), in the order Step takes the angles.</summary>
        public static readonly string[] JointNames =
            { "front_left_wheel_joint", "front_right_wheel_joint", "rear_left_wheel_joint", "rear_right_wheel_joint" };
        const int FrontLeft = 0, FrontRight = 1, RearLeft = 2, RearRight = 3;
        const double Unknown = 1e3;

        public double X { get; private set; }
        public double Y { get; private set; }
        public double Yaw { get; private set; }

        readonly EncoderSettings settings;
        readonly double countAngle;   // rad per count, or 0 for exact angles
        readonly double[] lastAngle = new double[4], total = new double[4], reported = new double[4];
        readonly double[] poseCovariance, twistCovariance;
        bool started;
        double lastTime;

        public WheelOdometry(EncoderSettings settings)
        {
            this.settings = settings;
            countAngle = settings.CountsPerRev.HasValue ? 2 * Math.PI / settings.CountsPerRev.Value : 0;
            poseCovariance = Diagonal(settings.PositionStd, settings.PositionStd, settings.YawStd);
            twistCovariance = Diagonal(settings.SpeedStd, settings.SpeedStd, settings.YawRateStd);
        }

        /// <summary>Forget the last angles, as after the twin is disabled. The pose and counts carry on.</summary>
        public void Reset() => started = false;

        /// <summary>
        /// Takes the wheel angles after the physics step that ended at time and
        /// fills odom and joints. Returns false, filling nothing, on the first
        /// step and on a step whose time isn't after the last one, because
        /// there's no speed without a time step.
        /// </summary>
        public bool Step(double time, IReadOnlyList<double> angles, OdometryMsg odom, JointStateMsg joints)
        {
            if (angles.Count != 4) throw new ArgumentException($"expected 4 wheel angles, got {angles.Count}", nameof(angles));
            if (!started || !(time > lastTime))
            {
                for (var i = 0; i < 4; i++) lastAngle[i] = angles[i];
                started = true;
                lastTime = time;
                return false;
            }
            var dt = time - lastTime;
            var change = new double[4];
            var velocity = new double[4];
            for (var i = 0; i < 4; i++)
            {
                total[i] += Math.IEEERemainder(angles[i] - lastAngle[i], 2 * Math.PI);
                lastAngle[i] = angles[i];
                var now = countAngle > 0 ? Math.Floor(total[i] / countAngle) * countAngle : total[i];
                change[i] = now - reported[i];
                velocity[i] = change[i] / dt;
                reported[i] = now;
            }
            lastTime = time;

            var left = settings.WheelRadius * (change[FrontLeft] + change[RearLeft]) / 2;
            var right = settings.WheelRadius * (change[FrontRight] + change[RearRight]) / 2;
            var distance = (left + right) / 2;
            var turn = (right - left) / settings.Track;
            var heading = Yaw + turn / 2;
            X += distance * Math.Cos(heading);
            Y += distance * Math.Sin(heading);
            Yaw = Math.IEEERemainder(Yaw + turn, 2 * Math.PI);

            var stamp = RosTime.FromSeconds(time);
            odom.Header = new Header { Stamp = stamp, FrameId = "odom" };
            odom.ChildFrameId = "base_footprint";
            odom.Position = new Vector3d(X, Y, 0);
            odom.Orientation = RosFrames.FromYaw(Yaw);
            odom.PoseCovariance = poseCovariance;
            odom.Linear = new Vector3d(distance / dt, 0, 0);
            odom.Angular = new Vector3d(0, 0, turn / dt);
            odom.TwistCovariance = twistCovariance;

            joints.Header = new Header { Stamp = stamp, FrameId = "" };
            joints.Name = JointNames;
            joints.Position = (double[])reported.Clone();
            joints.Velocity = velocity;
            joints.Effort = Array.Empty<double>();
            return true;
        }

        // A row-major 6x6 over x, y, z, roll, pitch, yaw with the planar terms set.
        static double[] Diagonal(double x, double y, double yaw)
        {
            var c = new double[36];
            var std = new[] { x, y, 0, 0, 0, yaw };
            for (var i = 0; i < 6; i++) c[i * 7] = std[i] > 0 ? std[i] * std[i] : Unknown;
            return c;
        }
    }
}
