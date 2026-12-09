// Turns the distances a ToF imager twin casts into a twinrover_interfaces/TofGrid
// frame, as the VL53L5CX reports them (design.md, "Sensor twins": a ray grid
// over a square frustum, nearest return per zone). Engine-free, so the Unity
// twin only casts rays and everything else is tested with dotnet.
//
// Zones are row-major from the top-left zone as seen from behind the sensor
// (contract, TofGrid.msg): row 0 is the top, column 0 is the left (+y). Each
// zone casts a k x k grid of rays spread evenly over its part of the image
// plane, as a pinhole would, and reports the nearest hit within range_max. A
// zone with no hit reads NaN with status NoTarget. Status 0 means valid.
//
// The range is the distance along the ray, so a flat wall 1.5 m ahead reads
// about 1.65 m in the corner zones. We haven't confirmed whether the VL53L5CX
// reports that or the perpendicular distance. Iteration 3 measures it against
// a flat wall (docs/iterations.md).
using System;
using System.Collections.Generic;

namespace TwinRover.Sim.Core.Sensors
{
    public sealed class TofSettings
    {
        public int Zones = 8;
        public double FovDeg = 45, RangeMax = 4, RateHz = 15;
        /// <summary>The sunlight that halves the range, in klux, and the noise per klux per square meter, in meters (TofSun). Both proposed.</summary>
        public double SunHalfRangeKlux = 25, SunNoisePerKluxM2 = 0.0002;
        /// <summary>Rays per zone along each side, so a zone casts this squared. Not in the profile: a sim choice.</summary>
        public int RaysPerZoneSide = 3;

        public static TofSettings FromSpec(SensorSpec spec)
        {
            var s = new TofSettings
            {
                Zones = spec.Param("zones", 8),
                FovDeg = spec.Param("fov_deg", 45.0),
                RangeMax = spec.Param("range_max", 4.0),
                RateHz = spec.Param("rate_hz", 15.0),
                SunHalfRangeKlux = spec.Param("sun_half_range_klux", 25.0),
                SunNoisePerKluxM2 = spec.Param("sun_noise_per_klux_m2", 0.0002),
            };
            if (s.Zones != 4 && s.Zones != 8)
                throw new ProfileException($"sensors.{spec.Name}.params.zones: the VL53L5CX has 4 (4x4) or 8 (8x8), not {s.Zones}");
            if (!(s.FovDeg > 0 && s.FovDeg < 180))
                throw new ProfileException($"sensors.{spec.Name}.params.fov_deg: must be between 0 and 180");
            if (!(s.RangeMax > 0) || double.IsInfinity(s.RangeMax))
                throw new ProfileException($"sensors.{spec.Name}.params.range_max: must be above 0");
            if (!(s.RateHz > 0) || double.IsInfinity(s.RateHz))
                throw new ProfileException($"sensors.{spec.Name}.params.rate_hz: must be above 0");
            if (!(s.SunHalfRangeKlux > 0) || double.IsInfinity(s.SunHalfRangeKlux))
                throw new ProfileException($"sensors.{spec.Name}.params.sun_half_range_klux: must be above 0");
            if (!(s.SunNoisePerKluxM2 > 0) || double.IsInfinity(s.SunNoisePerKluxM2))
                throw new ProfileException($"sensors.{spec.Name}.params.sun_noise_per_klux_m2: must be above 0");
            return s;
        }
    }

    public sealed class TofGrid
    {
        /// <summary>The status for a zone with no target within range_max (contract 2.2). 0 is valid.</summary>
        public const byte NoTarget = 255;

        public readonly TofSettings Settings;
        /// <summary>Unit ray directions in the sensor frame (ROS: x ahead, y left, z up), zone by zone.</summary>
        public readonly Vector3d[] Directions;
        readonly int raysPerZone;

        public TofGrid(TofSettings settings)
        {
            Settings = settings;
            var k = settings.RaysPerZoneSide;
            if (k < 1) throw new ArgumentOutOfRangeException(nameof(settings), "RaysPerZoneSide must be at least 1");
            raysPerZone = k * k;
            var n = settings.Zones;
            var half = Math.Tan(settings.FovDeg * Math.PI / 360);   // image-plane half-width at x = 1
            Directions = new Vector3d[n * n * raysPerZone];
            var i = 0;
            for (var row = 0; row < n; row++)
            for (var col = 0; col < n; col++)
            for (var a = 0; a < k; a++)
            for (var b = 0; b < k; b++)
            {
                // Sub-ray centers, from +1 (top, left) to -1 (bottom, right) across the image.
                var v = 1 - 2 * (row * k + a + 0.5) / (n * k);
                var u = 1 - 2 * (col * k + b + 0.5) / (n * k);
                Directions[i++] = Unit(new Vector3d(1, u * half, v * half));
            }
        }

        /// <summary>
        /// Builds a frame from the distance each ray in Directions hit at, in meters.
        /// Infinity or NaN means no hit. With `sun`, daylight shortens the range
        /// and adds noise to each zone (TofSun).
        /// </summary>
        public TofGridMsg Build(IReadOnlyList<double> rayRanges, Header header, TofSun sun = null)
        {
            if (rayRanges.Count != Directions.Length)
                throw new ArgumentException($"need {Directions.Length} ranges, got {rayRanges.Count}", nameof(rayRanges));
            var zones = Settings.Zones * Settings.Zones;
            var msg = new TofGridMsg
            {
                Header = header,
                Rows = (byte)Settings.Zones,
                Cols = (byte)Settings.Zones,
                FovDeg = (float)Settings.FovDeg,
                RangeMax = (float)Settings.RangeMax,
                Ranges = new float[zones],
                Status = new byte[zones],
            };
            for (var z = 0; z < zones; z++)
            {
                var nearest = double.PositiveInfinity;
                for (var r = z * raysPerZone; r < (z + 1) * raysPerZone; r++)
                {
                    var d = rayRanges[r];
                    if (d >= 0 && d <= Settings.RangeMax && d < nearest) nearest = d;   // false for NaN
                }
                if (sun != null && !double.IsPositiveInfinity(nearest))
                {
                    nearest = sun.Apply(nearest, Settings.RangeMax);
                    if (double.IsNaN(nearest)) nearest = double.PositiveInfinity;
                }
                var hit = !double.IsPositiveInfinity(nearest);
                msg.Ranges[z] = hit ? (float)nearest : float.NaN;
                msg.Status[z] = hit ? (byte)0 : NoTarget;
            }
            return msg;
        }

        static Vector3d Unit(Vector3d v)
        {
            var n = Math.Sqrt(v.X * v.X + v.Y * v.Y + v.Z * v.Z);
            return new Vector3d(v.X / n, v.Y / n, v.Z / n);
        }
    }
}
