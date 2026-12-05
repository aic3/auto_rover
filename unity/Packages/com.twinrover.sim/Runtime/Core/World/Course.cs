// A seeded test course, read from the JSON that twinrover_eval generates
// (ros2_ws/src/twinrover_eval/twinrover_eval/course.py has the format).
// Everything here is in the course's world frame, in ROS conventions: meters
// and radians, x forward, y left, z up. The Unity world builder converts to
// Unity axes with UnityFrames and nowhere else.
using System;
using System.Collections.Generic;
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

    public sealed class Course
    {
        public const int SupportedFormat = 1;

        public string Name { get; private set; }
        public double MinX { get; private set; }
        public double MaxX { get; private set; }
        public double MinY { get; private set; }
        public double MaxY { get; private set; }
        public Pose2d Start { get; private set; }
        public IReadOnlyList<Pose2d> Goals => goals;
        /// <summary>Walls first, then obstacles, in file order.</summary>
        public IReadOnlyList<Block> Blocks => blocks;

        readonly List<Pose2d> goals = new List<Pose2d>();
        readonly List<Block> blocks = new List<Block>();

        public static Course FromJson(string json)
        {
            JObject raw;
            try { raw = JObject.Parse(json); }
            catch (JsonReaderException e) { throw new CourseException("not a JSON course: " + e.Message); }
            if (raw["name"]?.Type != JTokenType.String || ((string)raw["name"]).Length == 0)
                throw new CourseException("course: 'name' must be a non-empty string");
            var course = new Course { Name = (string)raw["name"] };
            var reader = new Reader(course.Name);

            var format = raw["format"];
            if (format == null || format.Type != JTokenType.Integer || (long)format != SupportedFormat)
                throw new CourseException($"{course.Name}: format {format?.ToString(Formatting.None) ?? "missing"}, expected {SupportedFormat}");

            var bounds = reader.Object(raw, "bounds", "course");
            (course.MinX, course.MaxX) = reader.Range(bounds, "x");
            (course.MinY, course.MaxY) = reader.Range(bounds, "y");

            var i = 0;
            foreach (var entry in reader.Array(raw, "walls"))
            {
                var label = $"wall {i++}";
                var w = reader.Entry(entry, label);
                double x0 = reader.Number(w, "x0", label), y0 = reader.Number(w, "y0", label);
                double x1 = reader.Number(w, "x1", label), y1 = reader.Number(w, "y1", label);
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
            return course;
        }

        sealed class Reader
        {
            readonly string course;
            public Reader(string course) { this.course = course; }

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
                return lo < hi ? (lo, hi) : throw Error("bounds", $"'{axis}' must have min < max");
            }

            public Pose2d Pose(JToken token, string where) =>
                token is JObject o
                    ? new Pose2d(Number(o, "x", where), Number(o, "y", where), Number(o, "yaw", where))
                    : throw Error(where, "must be an object with x, y and yaw");

            double Value(JToken token, string where, string key)
            {
                if (token == null || (token.Type != JTokenType.Integer && token.Type != JTokenType.Float))
                    throw Error(where, $"'{key}' must be a number");
                var v = (double)token;
                return double.IsFinite(v) ? v : throw Error(where, $"'{key}' must be finite");
            }
        }
    }
}
