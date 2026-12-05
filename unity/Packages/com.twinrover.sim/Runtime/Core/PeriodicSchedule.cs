// Says when a periodic job, such as a sensor scan, is due on sim time. The
// schedule is a fixed grid in double, so the average rate is exact even when
// the physics step doesn't divide the period. Twins call Due once per step.

namespace TwinRover.Sim.Core
{
    public sealed class PeriodicSchedule
    {
        // Steps land a little before a grid point after rounding. Count them as on it.
        const double Tolerance = 1e-6;

        public double Period { get; }
        double nextAt = double.NegativeInfinity;

        public PeriodicSchedule(double rateHz)
        {
            if (!(rateHz > 0) || double.IsInfinity(rateHz))
                throw new System.ArgumentOutOfRangeException(nameof(rateHz), rateHz, "must be above 0 and finite");
            Period = 1 / rateHz;
        }

        /// <summary>True when the job should run at this time. The first call is always due.</summary>
        public bool Due(double now)
        {
            if (now + Tolerance < nextAt) return false;
            // After a pause of a whole period or more, start a new grid instead of catching up.
            nextAt = now >= nextAt + Period ? now + Period : nextAt + Period;
            return true;
        }

        /// <summary>
        /// Adds every grid time since the last call, up to and including now, to
        /// times, for a job that runs more often than it's called (the IMU above
        /// the physics rate). The first call adds now. Unlike Due, it catches up
        /// after a gap, so call Reset when a gap means the old grid no longer
        /// applies. Use either Due or this on one schedule, not both.
        /// </summary>
        public int DueTimes(double now, System.Collections.Generic.List<double> times)
        {
            if (double.IsNegativeInfinity(nextAt)) nextAt = now;
            var added = 0;
            for (; now + Tolerance >= nextAt; nextAt += Period, added++) times.Add(nextAt);
            return added;
        }

        /// <summary>Start a new grid on the next call.</summary>
        public void Reset() => nextAt = double.NegativeInfinity;
    }
}
