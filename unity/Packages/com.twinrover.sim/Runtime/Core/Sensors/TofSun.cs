// What daylight does to the VL53L5CX twin, for outdoor courses (issue 43).
// Sunlight adds ambient photons to every zone, so the imager loses range and
// its far readings get noisy. ST doesn't publish a curve we can copy, so both
// numbers here are proposed, and iteration 7 measures them in a yard against
// a matte target in shade and in full sun. Both come from the profile's ToF
// params (ADR 0003), sun_half_range_klux and sun_noise_per_klux_m2:
//
//   - The usable range is range_max / (1 + klux / half_range_klux). With the
//     proposed 25 klux, overcast daylight halves range_max, and full sun at
//     100 klux leaves a fifth: 0.8 m of the profile's 4 m.
//   - A reading within that range gets Gaussian noise with a standard
//     deviation of noise_per_klux_m2 * klux * d^2 meters. With the proposed
//     0.0002, that's 1.3 cm at 0.8 m in full sun, and 0 indoors.
//
// A zone whose nearest return is past the usable range reads NaN with status
// NoTarget, as a zone with no target does.
using System;

namespace TwinRover.Sim.Core.Sensors
{
    public sealed class TofSun
    {
        public readonly double Klux;
        readonly double halfRangeKlux, noisePerKluxM2;
        readonly Random random;

        /// <summary>Daylight of `klux` on a sensor with `settings`, with noise from a generator seeded with `seed`, so a run can be replayed.</summary>
        public TofSun(double klux, TofSettings settings, int seed)
        {
            if (!(klux >= 0) || double.IsInfinity(klux))
                throw new ArgumentOutOfRangeException(nameof(klux), $"must be 0 or more, got {klux}");
            Klux = klux;
            halfRangeKlux = settings.SunHalfRangeKlux;
            noisePerKluxM2 = settings.SunNoisePerKluxM2;
            random = new Random(seed);
        }

        /// <summary>How far the imager still sees in this light, in meters.</summary>
        public double UsableRange(double rangeMax) => rangeMax / (1 + Klux / halfRangeKlux);

        /// <summary>The noise's standard deviation at `distance` meters.</summary>
        public double Sigma(double distance) => noisePerKluxM2 * Klux * distance * distance;

        /// <summary>A zone's reading in this light: NaN past the usable range, otherwise `distance` plus noise, never below 0.</summary>
        public double Apply(double distance, double rangeMax)
        {
            if (Klux == 0) return distance;
            if (distance > UsableRange(rangeMax)) return double.NaN;
            // Box-Muller: two uniform draws give one standard normal.
            var u1 = 1.0 - random.NextDouble();   // in (0, 1], so the log is finite
            var u2 = random.NextDouble();
            var normal = Math.Sqrt(-2 * Math.Log(u1)) * Math.Cos(2 * Math.PI * u2);
            return Math.Max(0, distance + Sigma(distance) * normal);
        }
    }
}
