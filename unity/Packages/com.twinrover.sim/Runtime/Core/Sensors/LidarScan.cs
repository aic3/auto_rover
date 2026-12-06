// Turns the true distances a 2D lidar twin measures into a LaserScan, the way
// the LD19 driver reports them (design.md, "Sensors"). Engine-free, so the
// Unity twin only casts rays and everything else is tested with dotnet.
//
// Rays go counterclockwise, seen from above, from -pi, one every 2*pi/samples.
// Per REP 117, a ray that hits nothing within range_max reads +Inf, a hit
// closer than range_min reads -Inf, and a masked ray (a hood pillar) reads
// NaN, so costmaps and SLAM skip it.
using System;
using System.Collections.Generic;

namespace TwinRover.Sim.Core.Sensors
{
    public sealed class LidarSettings
    {
        public float RangeMin = 0.02f, RangeMax = 12f, RateHz = 10f, NoiseStd = 0f;
        public int Samples = 450;
        /// <summary>Masked arcs as (from, to) in degrees, counterclockwise from straight ahead.</summary>
        public List<(double From, double To)> Masked = new List<(double, double)>();

        public static LidarSettings FromSpec(SensorSpec spec)
        {
            var s = new LidarSettings
            {
                RangeMin = spec.Param("range_min", 0.02f),
                RangeMax = spec.Param("range_max", 12f),
                RateHz = spec.Param("rate_hz", 10f),
                Samples = spec.Param("samples_per_scan", 450),
                NoiseStd = spec.Param("noise_std", 0f),
            };
            foreach (var arc in spec.Param("masked_angles_deg", new double[0][]))
            {
                // A NaN or infinite angle wraps to NaN, and IsMasked() then masks from the
                // arc's other end to straight ahead, or nothing if both ends are NaN.
                if (arc == null || arc.Length != 2 || !double.IsFinite(arc[0]) || !double.IsFinite(arc[1]))
                    throw new ProfileException($"sensors.{spec.Name}.params.masked_angles_deg: each entry is [from, to] in finite degrees");
                s.Masked.Add((arc[0], arc[1]));
            }
            // Written so a NaN fails each test. LidarTwin's PeriodicSchedule would
            // refuse a NaN or infinite rate too, but without naming the sensor.
            if (s.Samples < 2 || !Finite(s.RateHz) || !(s.RateHz > 0) || !(s.RangeMin >= 0) ||
                !Finite(s.RangeMax) || !(s.RangeMax > s.RangeMin) || !Finite(s.NoiseStd) || !(s.NoiseStd >= 0))
                throw new ProfileException($"sensors.{spec.Name}.params: a lidar needs samples_per_scan >= 2, " +
                                           "a finite rate_hz above 0, 0 <= range_min < range_max with range_max finite, " +
                                           "and a finite noise_std at or above 0");
            return s;
        }

        static bool Finite(float v) => !float.IsNaN(v) && !float.IsInfinity(v);
    }

    public sealed class LidarScan
    {
        public readonly LidarSettings Settings;
        public readonly float AngleMin = (float)-Math.PI;
        public readonly float Increment;
        readonly bool[] masked;
        readonly Random random;

        public LidarScan(LidarSettings settings, int seed = 0)
        {
            Settings = settings;
            Increment = (float)(2 * Math.PI / settings.Samples);
            random = new Random(seed);
            masked = new bool[settings.Samples];
            for (var i = 0; i < settings.Samples; i++)
                masked[i] = IsMasked(AngleOf(i) * 180 / Math.PI);
        }

        /// <summary>The angle of ray i in radians, in the lidar's frame.</summary>
        public double AngleOf(int i) => AngleMin + i * (double)Increment;

        public bool IsRayMasked(int i) => masked[i];

        bool IsMasked(double degrees)
        {
            foreach (var (from, to) in Settings.Masked)
            {
                // Work in [0, 360). An arc across straight ahead (0°) has from > to after wrapping.
                double a = Wrap(degrees), f = Wrap(from), t = Wrap(to);
                if (f <= t ? a >= f && a <= t : a >= f || a <= t) return true;
            }
            return false;
        }

        static double Wrap(double degrees) => ((degrees % 360) + 360) % 360;

        /// <summary>
        /// Build a scan from the true distance along each ray. Pass +Inf or NaN
        /// for a ray that hit nothing.
        /// </summary>
        public LaserScanMsg Build(double[] trueRanges, Header header)
        {
            if (trueRanges.Length != Settings.Samples)
                throw new ArgumentException($"expected {Settings.Samples} ranges, got {trueRanges.Length}");
            var ranges = new float[Settings.Samples];
            for (var i = 0; i < ranges.Length; i++)
                ranges[i] = masked[i] ? float.NaN : Measure(trueRanges[i]);
            var period = 1f / Settings.RateHz;
            return new LaserScanMsg
            {
                Header = header,
                AngleMin = AngleMin,
                AngleMax = (float)AngleOf(Settings.Samples - 1),
                AngleIncrement = Increment,
                TimeIncrement = period / Settings.Samples,
                ScanTime = period,
                RangeMin = Settings.RangeMin,
                RangeMax = Settings.RangeMax,
                Ranges = ranges,
            };
        }

        float Measure(double distance)
        {
            if (double.IsNaN(distance) || distance > Settings.RangeMax) return float.PositiveInfinity;
            if (distance < Settings.RangeMin) return float.NegativeInfinity;
            var noisy = distance + Settings.NoiseStd * Gaussian();
            // Noise can't push a real hit out of range: it stays a hit at the limits.
            return (float)Math.Min(Math.Max(noisy, Settings.RangeMin), Settings.RangeMax);
        }

        double Gaussian()
        {
            // Box-Muller. 1 - NextDouble() is in (0, 1], so the log is finite.
            var u = 1 - random.NextDouble();
            var v = random.NextDouble();
            return Math.Sqrt(-2 * Math.Log(u)) * Math.Cos(2 * Math.PI * v);
        }
    }
}
