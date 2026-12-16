// The drive twin's command state, kept out of the engine so it can be tested.
// Accept applies the ADR 0007 stale rule to each cmd_vel. WheelRates gives the
// wheel speeds to apply now, or zero once no usable command has arrived for
// ArrivalTimeout seconds, like the ESP32 watchdog. All times are sim time.

namespace TwinRover.Sim.Core.Drive
{
    public sealed class DriveCommand
    {
        /// <summary>
        /// For a DriveCommand built by hand. The twin uses FromProfile, which reads
        /// drive.cmd_timeout_s, the same timeout as the ESP32 watchdog's CMD_TIMEOUT_US.
        /// </summary>
        public const double DefaultArrivalTimeout = 0.5;

        public double ArrivalTimeout { get; }
        readonly SkidSteer drive;
        readonly StaleCommandFilter filter;
        WheelSpeeds target;
        double lastUsedAt = double.NegativeInfinity;

        public DriveCommand(SkidSteer drive, StaleCommandFilter filter = null, double arrivalTimeout = DefaultArrivalTimeout)
        {
            if (!(arrivalTimeout > 0)) throw new System.ArgumentOutOfRangeException(nameof(arrivalTimeout), arrivalTimeout, "must be above 0 s");
            this.drive = drive ?? throw new System.ArgumentNullException(nameof(drive));
            this.filter = filter ?? new StaleCommandFilter();
            ArrivalTimeout = arrivalTimeout;
        }

        /// <summary>The profile's skid-steer, with drive.cmd_timeout_s as the arrival timeout.</summary>
        public static DriveCommand FromProfile(RobotProfile profile, StaleCommandFilter filter = null)
        {
            var drive = SkidSteer.FromProfile(profile);
            var timeout = profile.Drive.CmdTimeoutS;
            if (!(timeout > 0) || double.IsInfinity(timeout))
                throw new ProfileException($"{profile.Name}: the drive twin needs drive.cmd_timeout_s above 0, got {timeout}");
            return new DriveCommand(drive, filter, timeout);
        }

        /// <summary>Checks a command against the stale rule and keeps it if it's usable.</summary>
        public CommandVerdict Accept(TwistStampedMsg cmd, RosTime now)
        {
            var verdict = filter.Check(cmd.Header.Stamp, now);
            if (!StaleCommandFilter.IsUsable(verdict)) return verdict;
            target = drive.ToWheels(cmd.Linear.X, cmd.Angular.Z);
            lastUsedAt = now.ToSeconds();
            return verdict;
        }

        /// <summary>Left and right wheel rates in rad/s, zero after ArrivalTimeout with no usable command.</summary>
        public WheelSpeeds WheelRates(RosTime now) =>
            now.ToSeconds() - lastUsedAt > ArrivalTimeout
                ? new WheelSpeeds(0, 0)
                : new WheelSpeeds(drive.WheelRate(target.Left), drive.WheelRate(target.Right));
    }
}
