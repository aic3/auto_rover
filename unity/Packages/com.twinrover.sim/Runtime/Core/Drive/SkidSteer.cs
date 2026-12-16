// Skid-steer kinematics, commanded like a differential drive (design.md).
// A command (linear x, angular z, in base_footprint) becomes a speed for the
// left and right wheels. The command is first capped at the profile's
// drive.max_speed and drive.max_yaw_rate, as Nav2's own limits are.
// Then, if either wheel would pass drive.max_wheel_speed, both wheels slow by
// the same factor, so the rover keeps the turn's radius and goes slower. At
// 0.6 m/s and 2.0 rad/s on the 0.202 m track the outer wheel would need
// 0.802 m/s. With the 0.65 m/s cap the wheels run at 0.323 and 0.650 m/s.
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
        /// <summary>Fastest rim speed for either wheel in m/s, or infinity for no cap.</summary>
        public double MaxWheelSpeed { get; }

        public SkidSteer(double track, double wheelRadius, double maxSpeed, double maxYawRate,
                         double maxWheelSpeed = double.PositiveInfinity)
        {
            Positive(track, nameof(track));
            Positive(wheelRadius, nameof(wheelRadius));
            Positive(maxSpeed, nameof(maxSpeed));
            Positive(maxYawRate, nameof(maxYawRate));
            if (!(maxWheelSpeed > 0))
                throw new ArgumentOutOfRangeException(nameof(maxWheelSpeed), maxWheelSpeed, "must be above 0");
            Track = track; WheelRadius = wheelRadius; MaxSpeed = maxSpeed; MaxYawRate = maxYawRate;
            MaxWheelSpeed = maxWheelSpeed;
        }

        static void Positive(double value, string name)
        {
            if (!(value > 0) || double.IsInfinity(value))
                throw new ArgumentOutOfRangeException(name, value, "must be above 0 and finite");
        }

        public static SkidSteer FromProfile(RobotProfile profile)
        {
            if (profile.Geometry == null || profile.Drive == null)
                throw new ProfileException($"{profile.Name}: the drive twin needs geometry and drive");
            Require(profile, "geometry.track", profile.Geometry.Track);
            Require(profile, "geometry.wheel_radius", profile.Geometry.WheelRadius);
            Require(profile, "drive.max_speed", profile.Drive.MaxSpeed);
            Require(profile, "drive.max_yaw_rate", profile.Drive.MaxYawRate);
            Require(profile, "drive.max_wheel_speed", profile.Drive.MaxWheelSpeed);
            return new SkidSteer(profile.Geometry.Track, profile.Geometry.WheelRadius,
                                 profile.Drive.MaxSpeed, profile.Drive.MaxYawRate, profile.Drive.MaxWheelSpeed);
        }

        internal static void Require(RobotProfile profile, string key, double value)
        {
            if (!(value > 0) || double.IsInfinity(value))
                throw new ProfileException($"{profile.Name}: the drive twin needs {key} above 0, got {value}");
        }

        /// <summary>
        /// Wheel speeds for a command. A command with a NaN or infinite part
        /// stops the rover, because the other part alone could still drive it.
        /// </summary>
        public WheelSpeeds ToWheels(double linear, double angular)
        {
            if (!double.IsFinite(linear) || !double.IsFinite(angular))
                return new WheelSpeeds(0, 0);
            var v = Clamp(linear, MaxSpeed);
            var w = Clamp(angular, MaxYawRate);
            var left = v - w * Track / 2;
            var right = v + w * Track / 2;
            var fastest = Math.Max(Math.Abs(left), Math.Abs(right));
            if (fastest <= MaxWheelSpeed) return new WheelSpeeds(left, right);
            var scale = MaxWheelSpeed / fastest;
            return new WheelSpeeds(left * scale, right * scale);
        }

        /// <summary>Wheel angular speed in rad/s for a rim speed.</summary>
        public double WheelRate(double rimSpeed) => rimSpeed / WheelRadius;

        /// <summary>(linear, angular) of the body for the given wheel rim speeds, as odometry sees it.</summary>
        public (double linear, double angular) FromWheels(WheelSpeeds wheels) => FromWheels(wheels, Track);

        /// <summary>
        /// The same for a given track, for the encoder twin, which needs no speed
        /// limits. Iteration 1 replaces the track with the measured effective one.
        /// </summary>
        public static (double linear, double angular) FromWheels(WheelSpeeds wheels, double track) =>
            ((wheels.Left + wheels.Right) / 2, (wheels.Right - wheels.Left) / track);

        static double Clamp(double value, double limit) => Math.Max(-limit, Math.Min(limit, value));
    }
}
