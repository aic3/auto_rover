// The stale-command rule from ADR 0007, shared by the Unity drive twin (and a
// model for the ESP32 firmware). A command is used only if its age, the
// receiver's clock minus header.stamp, is between -FutureTolerance and MaxAge.
// A zero stamp means "now", because hand tools such as `ros2 topic pub` leave
// it at zero.

namespace TwinRover.Sim.Core.Drive
{
    public enum CommandVerdict { Use, UseZeroStamp, DropTooOld, DropFromFuture }

    public static class CommandVerdicts
    {
        /// <summary>True when the drive ignores the command. A zero stamp still drives.</summary>
        public static bool Drops(this CommandVerdict verdict) =>
            verdict == CommandVerdict.DropTooOld || verdict == CommandVerdict.DropFromFuture;
    }

    public sealed class StaleCommandFilter
    {
        /// <summary>A stamp this far in the future means the clocks disagree.</summary>
        public const double FutureTolerance = 0.1;

        /// <summary>Proposed in ADR 0007 until iteration 1 measures it as drive.cmd_max_age_s.</summary>
        public const double DefaultMaxAge = 0.3;

        public double MaxAge { get; }
        readonly long maxAgeNs;
        static readonly long FutureToleranceNs = (long)System.Math.Round(FutureTolerance * 1e9);

        public StaleCommandFilter(double maxAge = DefaultMaxAge)
        {
            if (!(maxAge > 0) || maxAge > 3600) throw new System.ArgumentOutOfRangeException(nameof(maxAge), maxAge, "must be in (0, 3600] s");
            MaxAge = maxAge;
            maxAgeNs = (long)System.Math.Round(maxAge * 1e9);
        }

        public CommandVerdict Check(RosTime stamp, RosTime now)
        {
            if (stamp.Sec == 0 && stamp.Nanosec == 0) return CommandVerdict.UseZeroStamp;
            // Whole nanoseconds: two doubles near 1.8e9 s differ only to about 0.2 us,
            // which can put a command exactly at the limit on either side of it.
            var age = (now.Sec - (long)stamp.Sec) * 1_000_000_000L + ((long)now.Nanosec - stamp.Nanosec);
            if (age > maxAgeNs) return CommandVerdict.DropTooOld;
            if (age < -FutureToleranceNs) return CommandVerdict.DropFromFuture;
            return CommandVerdict.Use;
        }

        public static bool IsUsable(CommandVerdict verdict) =>
            verdict == CommandVerdict.Use || verdict == CommandVerdict.UseZeroStamp;
    }
}
