// A seeded test course, read from the JSON that twinrover_eval generates
// (ros2_ws/src/twinrover_eval/twinrover_eval/course.py has the format).
// Everything here is in the course's world frame, in ROS conventions: meters
// and radians, x forward, y left, z up. The Unity world builder converts to
// Unity axes with UnityFrames and nowhere else.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Numerics;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace TwinRover.Sim.Core.World
{
    public sealed class CourseException : Exception
    {
        public CourseException(string message) : base(message) { }
    }

    public readonly struct Pose2d
    {
        public readonly double X, Y, Yaw;
        public Pose2d(double x, double y, double yaw) { X = x; Y = y; Yaw = yaw; }
    }

    public enum BlockShape { Box, Cylinder }

    /// <summary>One solid in the world. Center is the middle of the solid, so z is half its height.</summary>
    public readonly struct Block
    {
        public readonly BlockShape Shape;
        public readonly Vector3d Center;
        /// <summary>Box: length along its own x, width along y, height. Cylinder: diameter, diameter, height.</summary>
        public readonly Vector3d Size;
        public readonly double Yaw;

        public Block(BlockShape shape, Vector3d center, Vector3d size, double yaw)
        {
            Shape = shape; Center = center; Size = size; Yaw = yaw;
        }
    }

    /// <summary>A smooth bump in the ground: Height meters at its center, falling to 0 at Radius as a raised cosine.</summary>
    public readonly struct Hill
    {
        public readonly double X, Y, Radius, Height;
        public Hill(double x, double y, double radius, double height) { X = x; Y = y; Radius = radius; Height = height; }

        /// <summary>The steepest slope, halfway out, in degrees.</summary>
        public double SlopeDeg => Math.Atan(Math.PI * Height / (2 * Radius)) * 180 / Math.PI;

        public double HeightAt(double x, double y)
        {
            var dx = x - X; var dy = y - Y;
            var d = Math.Sqrt(dx * dx + dy * dy);
            return d < Radius ? Height * (1 + Math.Cos(Math.PI * d / Radius)) / 2 : 0;
        }
    }

    public sealed class Course
    {
        public const int SupportedFormat = 1;
        /// <summary>The most the bounds may span on each axis, in meters. Same as MAX_SPAN in course.py.</summary>
        public const double MaxSpan = 100;
        /// <summary>The farthest a bound may be from the origin, in meters. Same as MAX_COORD in course.py.</summary>
        public const double MaxCoord = 1000;
        /// <summary>The steepest a hill may be, in degrees. Same as MAX_HILL_SLOPE_DEG in course.py.</summary>
        public const double MaxHillSlopeDeg = 10;
        /// <summary>The brightest sun a course may have, in klux. Same as MAX_SUN_KLUX in course.py.</summary>
        public const double MaxSunKlux = 150;

        public string Name { get; private set; }
        public double MinX { get; private set; }
        public double MaxX { get; private set; }
        public double MinY { get; private set; }
        public double MaxY { get; private set; }
        public Pose2d Start { get; private set; }
        public IReadOnlyList<Pose2d> Goals => goals;
        /// <summary>Walls first, then obstacles, in file order.</summary>
        public IReadOnlyList<Block> Blocks => blocks;
        /// <summary>The terrain's hills. Empty for a flat course.</summary>
        public IReadOnlyList<Hill> Hills => hills;
        /// <summary>The daylight on the course, in klux. 0 indoors.</summary>
        public double SunKlux { get; private set; }

        /// <summary>The ground's height at (x, y), in meters, as course.py's ground_height: 0 plus every hill.</summary>
        public double GroundHeight(double x, double y)
        {
            var z = 0.0;
            foreach (var hill in hills) z += hill.HeightAt(x, y);
            return z;
        }

        readonly List<Pose2d> goals = new List<Pose2d>();
        readonly List<Hill> hills = new List<Hill>();
        readonly List<Block> blocks = new List<Block>();

        static readonly UTF8Encoding StrictUtf8 = new UTF8Encoding(false, throwOnInvalidBytes: true);

        /// <summary>Read a course file's bytes as course.load does: strict UTF-8, with at most one BOM.</summary>
        public static Course FromUtf8(byte[] bytes)
        {
            string json;
            try { json = StrictUtf8.GetString(bytes); }
            catch (DecoderFallbackException e) { throw new CourseException("not a JSON course: not valid UTF-8: " + e.Message); }
            return FromJson(json);
        }

        public static Course FromJson(string json)
        {
            // course.load drops one UTF-8 BOM, and refuses a second.
            if (json.StartsWith("\uFEFF", StringComparison.Ordinal)) json = json.Substring(1);
            var problem = StrictJson.Problem(json);
            if (problem != null) throw new CourseException("not a JSON course: " + problem);
            JObject raw;
            try { raw = JObject.Parse(json); }
            catch (JsonReaderException e) { throw new CourseException("not a JSON course: " + e.Message); }
            if (raw["name"]?.Type != JTokenType.String || ((string)raw["name"]).Length == 0)
                throw new CourseException("course: 'name' must be a non-empty string");
            var course = new Course { Name = (string)raw["name"] };
            var reader = new Reader(course.Name);

            var format = raw["format"];
            // A format too big for a long is a BigInteger, not a long, so (long) would throw.
            if (!(format is JValue { Value: long f } && f == SupportedFormat))
                throw new CourseException($"{course.Name}: format {format?.ToString(Formatting.None) ?? "missing"}, expected {SupportedFormat}");

            var bounds = reader.Object(raw, "bounds", "course");
            (course.MinX, course.MaxX) = reader.Range(bounds, "x");
            (course.MinY, course.MaxY) = reader.Range(bounds, "y");
            reader.SetBounds(course);

            var i = 0;
            foreach (var entry in reader.Array(raw, "walls"))
            {
                var label = $"wall {i++}";
                var w = reader.Entry(entry, label);
                double x0 = reader.Number(w, "x0", label), y0 = reader.Number(w, "y0", label);
                double x1 = reader.Number(w, "x1", label), y1 = reader.Number(w, "y1", label);
                reader.Inside(label, "x0", x0, "x");
                reader.Inside(label, "y0", y0, "y");
                reader.Inside(label, "x1", x1, "x");
                reader.Inside(label, "y1", y1, "y");
                var thickness = reader.Positive(w, "thickness", label);
                var height = reader.Positive(w, "height", label);
                // The generator treats a wall as everything within thickness/2 of its
                // segment, so the box runs thickness/2 past each end and corners close.
                var length = Math.Sqrt((x1 - x0) * (x1 - x0) + (y1 - y0) * (y1 - y0)) + thickness;
                course.blocks.Add(new Block(BlockShape.Box,
                    new Vector3d((x0 + x1) / 2, (y0 + y1) / 2, height / 2),
                    new Vector3d(length, thickness, height), Math.Atan2(y1 - y0, x1 - x0)));
            }

            i = 0;
            foreach (var entry in reader.Array(raw, "obstacles"))
            {
                var label = $"obstacle {i++}";
                var o = reader.Entry(entry, label);
                var shape = o["shape"]?.Type == JTokenType.String ? (string)o["shape"] : null;
                double x = reader.Number(o, "x", label), y = reader.Number(o, "y", label);
                // Only the center, as course.py checks. An obstacle on the edge can stick out.
                reader.Inside(label, "x", x, "x");
                reader.Inside(label, "y", y, "y");
                if (shape == "box")
                {
                    var size = reader.Array(o, "size", label);
                    if (size.Count != 3)
                        throw new CourseException($"{course.Name}: {label}: size must be [length, width, height]");
                    double l = reader.PositiveValue(size[0], label + " size"), wd = reader.PositiveValue(size[1], label + " size"),
                           h = reader.PositiveValue(size[2], label + " size");
                    course.blocks.Add(new Block(BlockShape.Box, new Vector3d(x, y, h / 2), new Vector3d(l, wd, h),
                        reader.Number(o, "yaw", label)));
                }
                else if (shape == "cylinder")
                {
                    var r = reader.Positive(o, "radius", label);
                    var h = reader.Positive(o, "height", label);
                    course.blocks.Add(new Block(BlockShape.Cylinder, new Vector3d(x, y, h / 2), new Vector3d(2 * r, 2 * r, h), 0));
                }
                else throw new CourseException($"{course.Name}: {label}: shape must be 'box' or 'cylinder'");
            }

            course.Start = reader.Pose(reader.Object(raw, "start", "course"), "start");
            i = 0;
            foreach (var g in reader.Array(raw, "goals"))
                course.goals.Add(reader.Pose(g, $"goal {i++}"));
            if (course.goals.Count == 0) throw new CourseException($"{course.Name}: needs at least one goal");

            // Optional, for outdoor courses. Unity reads the same limits as course.py.
            if (raw.ContainsKey("terrain"))
            {
                var terrain = reader.Object(raw, "terrain", "course");
                if (terrain.ContainsKey("hills"))
                {
                    i = 0;
                    foreach (var entry in reader.Array(terrain, "hills", "terrain"))
                    {
                        var label = $"hill {i++}";
                        var h = reader.Entry(entry, label);
                        double x = reader.Number(h, "x", label), y = reader.Number(h, "y", label);
                        var hill = new Hill(x, y, reader.Positive(h, "radius", label), reader.Positive(h, "height", label));
                        reader.Inside(label, "x", x, "x");
                        reader.Inside(label, "y", y, "y");
                        if (hill.SlopeDeg > MaxHillSlopeDeg)
                            throw new CourseException($"{course.Name}: {label}: {hill.SlopeDeg:F1} deg steep, more than {MaxHillSlopeDeg}");
                        // Overlapping slopes would add up past the limit. Touching is fine.
                        for (var j = 0; j < course.hills.Count; j++)
                        {
                            var other = course.hills[j];
                            double dx = hill.X - other.X, dy = hill.Y - other.Y;
                            if (Math.Sqrt(dx * dx + dy * dy) < hill.Radius + other.Radius)
                                throw new CourseException($"{course.Name}: {label} overlaps hill {j}");
                        }
                        course.hills.Add(hill);
                    }
                }
            }
            if (raw.ContainsKey("sun"))
            {
                var sun = reader.Object(raw, "sun", "course");
                var klux = reader.Number(sun, "illuminance_klux", "sun");
                if (klux < 0 || klux > MaxSunKlux)
                    throw new CourseException($"{course.Name}: sun: 'illuminance_klux' must be from 0 to {MaxSunKlux}, got {klux}");
                course.SunKlux = klux;
            }
            return course;
        }

        sealed class Reader
        {
            readonly string course;
            double minX, maxX, minY, maxY;
            public Reader(string course) { this.course = course; }

            // "R" prints the shortest form that reads back exactly. G6 would round -1000.0001 to -1000.
            static string Show(double v) => v.ToString("R", CultureInfo.InvariantCulture);

            public void SetBounds(Course c) { minX = c.MinX; maxX = c.MaxX; minY = c.MinY; maxY = c.MaxY; }

            /// <summary>Throw if a point's coordinate is outside the bounds, edges included.</summary>
            public void Inside(string where, string key, double v, string axis)
            {
                var (lo, hi) = axis == "x" ? (minX, maxX) : (minY, maxY);
                if (v < lo || v > hi)
                    throw Error(where, $"'{key}' = {Show(v)} is outside bounds '{axis}' [{Show(lo)}, {Show(hi)}]");
            }

            CourseException Error(string where, string what) => new CourseException($"{course}: {where}: {what}");

            public JObject Object(JToken parent, string key, string where) =>
                parent[key] as JObject ?? throw Error(where, $"'{key}' must be an object");

            public JObject Entry(JToken token, string where) =>
                token as JObject ?? throw Error(where, "must be an object");

            public JArray Array(JToken parent, string key, string where = "course") =>
                parent[key] as JArray ?? throw Error(where, $"'{key}' must be a list");

            public double Number(JToken parent, string key, string where) => Value(parent[key], where, key);

            public double Positive(JToken parent, string key, string where)
            {
                var v = Number(parent, key, where);
                return v > 0 ? v : throw Error(where, $"'{key}' must be above 0, got {v}");
            }

            public double PositiveValue(JToken token, string where)
            {
                var v = Value(token, where, "value");
                return v > 0 ? v : throw Error(where, $"must be above 0, got {v}");
            }

            public (double, double) Range(JObject bounds, string axis)
            {
                var pair = Array(bounds, axis, "bounds");
                if (pair.Count != 2) throw Error("bounds", $"'{axis}' must be [min, max]");
                double lo = Value(pair[0], "bounds", axis), hi = Value(pair[1], "bounds", axis);
                // The same limits as course.py's validate, so the sim loads only courses the gate runner can.
                // The limit comes before min < max, as in validate, so two huge ints that round to
                // the same double get the same message from both readers.
                if (Math.Abs(lo) > MaxCoord || Math.Abs(hi) > MaxCoord)
                    throw Error("bounds", $"'{axis}' = [{Show(lo)}, {Show(hi)}] goes past the {Show(MaxCoord)} m limit from the origin");
                if (!(lo < hi)) throw Error("bounds", $"'{axis}' must have min < max");
                if (hi - lo > MaxSpan)
                    throw Error("bounds", $"'{axis}' spans {Show(hi - lo)} m, more than the {Show(MaxSpan)} m limit");
                return (lo, hi);
            }

            public Pose2d Pose(JToken token, string where)
            {
                if (!(token is JObject o)) throw Error(where, "must be an object with x, y and yaw");
                var pose = new Pose2d(Number(o, "x", where), Number(o, "y", where), Number(o, "yaw", where));
                Inside(where, "x", pose.X, "x");
                Inside(where, "y", pose.Y, "y");
                return pose;
            }

            double Value(JToken token, string where, string key)
            {
                if (token == null || (token.Type != JTokenType.Integer && token.Type != JTokenType.Float))
                    throw Error(where, $"'{key}' must be a number");
                // Newtonsoft reads an int too big for a long as a BigInteger, and its conversion to
                // double isn't correctly rounded: 10^26 becomes 9.999999999999999E+25. Parsing the
                // digits rounds correctly, as Python's float() does.
                double v;
                try
                {
                    v = token is JValue { Value: BigInteger big }
                        ? double.Parse(big.ToString(CultureInfo.InvariantCulture), CultureInfo.InvariantCulture)
                        : (double)token;
                }
                catch (OverflowException)
                {
                    // .NET Core returns infinity past the double range, but older runtimes throw.
                    v = double.PositiveInfinity;
                }
                return double.IsFinite(v) ? v : throw Error(where, $"'{key}' must be finite");
            }
        }
    }
}
