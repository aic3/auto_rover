// Skid-steer kinematics, commanded like a differential drive (design.md).
// A command (linear x, angular z, in base_footprint) becomes a speed for the
// left and right wheels. The command is first capped at the profile's
// drive.max_speed and drive.max_yaw_rate, as Nav2's own limits are.
using System;

namespace TwinRover.Sim.Core.Drive
{
    public readonly struct WheelSpeeds
    {
        /// <summary>Wheel rim speeds in m/s, forward positive.</summary>
        public readonly double Left, Right;
        public WheelSpeeds(double left, double right) { Left = left; Right = right; }
    }

    public sealed class SkidSteer
    {
        public double Track { get; }
        public double WheelRadius { get; }
        public double MaxSpeed { get; }
        public double MaxYawRate { get; }

        public SkidSteer(double track, double wheelRadius, double maxSpeed, double maxYawRate)
        {
            if (!(track > 0 && wheelRadius > 0 && maxSpeed > 0 && maxYawRate > 0))
                throw new ArgumentOutOfRangeException(nameof(track), "track, wheel radius and limits must be positive");
            Track = track; WheelRadius = wheelRadius; MaxSpeed = maxSpeed; MaxYawRate = maxYawRate;
        }

        public static SkidSteer FromProfile(RobotProfile profile)
        {
            if (profile.Geometry == null || profile.Drive == null)
                throw new ProfileException($"{profile.Name}: the drive twin needs geometry and drive");
            return new SkidSteer(profile.Geometry.Track, profile.Geometry.WheelRadius,
                                 profile.Drive.MaxSpeed, profile.Drive.MaxYawRate);
        }

        public WheelSpeeds ToWheels(double linear, double angular)
        {
            var v = Clamp(linear, MaxSpeed);
            var w = Clamp(angular, MaxYawRate);
            return new WheelSpeeds(v - w * Track / 2, v + w * Track / 2);
        }

        /// <summary>Wheel angular speed in rad/s for a rim speed.</summary>
        public double WheelRate(double rimSpeed) => rimSpeed / WheelRadius;

        /// <summary>(linear, angular) of the body for the given wheel rim speeds, as odometry sees it.</summary>
        public (double linear, double angular) FromWheels(WheelSpeeds wheels) =>
            ((wheels.Left + wheels.Right) / 2, (wheels.Right - wheels.Left) / Track);

        static double Clamp(double value, double limit) =>
            double.IsNaN(value) ? 0 : Math.Max(-limit, Math.Min(limit, value));
    }
}
