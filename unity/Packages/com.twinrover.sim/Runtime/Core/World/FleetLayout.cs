// Where the extra rovers of a fleet start on a course (issue 38). A course
// has one start, for the first rover. The others go beside it or behind it,
// facing the same way, on the first spots in a fixed search order that are
// clear of walls, obstacles, hills, the bounds and each other. So a course
// with N rovers always starts the same way, and a seed replays it.
using System;
using System.Collections.Generic;

namespace TwinRover.Sim.Core.World
{
    public static class FleetLayout
    {
        /// <summary>The farthest from the course start an extra rover may start, in meters.</summary>
        public const double MaxReach = 6;

        /// <summary>
        /// Start poses for `count` rovers whose footprint circles have `radius`
        /// meters. The first is the course's start. Every pose keeps `margin`
        /// meters between footprints, and between a footprint and any solid,
        /// hill or bound.
        /// </summary>
        public static IReadOnlyList<Pose2d> Starts(Course course, int count, double radius, double margin)
        {
            if (count < 1) throw new ArgumentException($"need at least 1 rover, got {count}");
            if (!(radius > 0) || !(margin >= 0)) throw new ArgumentException($"need radius above 0 and margin at least 0, got {radius} and {margin}");
            var starts = new List<Pose2d> { course.Start };
            var step = 2 * radius + margin;
            var start = course.Start;
            double c = Math.Cos(start.Yaw), s = Math.Sin(start.Yaw);
            // Rings of spots one step apart, nearest first. In each ring: left,
            // right, behind, then behind-left and behind-right. Never ahead,
            // where the first rover is going.
            for (var ring = 1; starts.Count < count && ring * step <= MaxReach; ring++)
            {
                var d = ring * step;
                foreach (var (back, left) in new[] { (0.0, d), (0.0, -d), (d, 0.0), (d, d), (d, -d) })
                {
                    if (starts.Count == count) break;
                    if (Hypot(back, left) > MaxReach) continue;   // a diagonal spot of the last ring (PR 141 review, F5)
                    var x = start.X - back * c - left * s;
                    var y = start.Y - back * s + left * c;
                    if (IsClear(course, starts, x, y, radius, margin)) starts.Add(new Pose2d(x, y, start.Yaw));
                }
            }
            if (starts.Count < count)
                throw new CourseException($"{course.Name}: room for {starts.Count} rovers of radius {radius} m within {MaxReach} m of the start, not {count}");
            return starts;
        }

        static bool IsClear(Course course, List<Pose2d> taken, double x, double y, double radius, double margin)
        {
            var room = radius + margin;
            if (x - room < course.MinX || x + room > course.MaxX || y - room < course.MinY || y + room > course.MaxY) return false;
            foreach (var other in taken)
                if (Hypot(x - other.X, y - other.Y) < 2 * radius + margin) return false;
            foreach (var hill in course.Hills)
                if (Hypot(x - hill.X, y - hill.Y) < hill.Radius + room) return false;
            foreach (var block in course.Blocks)
                if (Distance(block, x, y) < room) return false;
            return true;
        }

        /// <summary>How far (x, y) is from a block's footprint, in meters. 0 inside it.</summary>
        public static double Distance(Block block, double x, double y)
        {
            double dx = x - block.Center.X, dy = y - block.Center.Y;
            if (block.Shape == BlockShape.Cylinder) return Math.Max(0, Hypot(dx, dy) - block.Size.X / 2);
            double c = Math.Cos(block.Yaw), s = Math.Sin(block.Yaw);
            var lx = Math.Max(0, Math.Abs(c * dx + s * dy) - block.Size.X / 2);
            var ly = Math.Max(0, Math.Abs(-s * dx + c * dy) - block.Size.Y / 2);
            return Hypot(lx, ly);
        }

        static double Hypot(double a, double b) => Math.Sqrt(a * a + b * b);
    }
}
