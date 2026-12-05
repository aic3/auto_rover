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
    }
}
