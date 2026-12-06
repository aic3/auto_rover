// Ray casting and contact against the course solids, a stand-in for Unity's Physics.Raycast and colliders.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using TwinRover.Sim.Core;
using TwinRover.Sim.Core.Drive;
using TwinRover.Sim.Core.Sensors;
using TwinRover.Sim.Core.World;

static partial class Program
{
    // ---------- ray casting (stand-in for Unity's Physics.Raycast) ----------
    static double Cast(double ox, double oy, double oz, double dx, double dy, double dz, bool floor)
    {
        var best = double.PositiveInfinity;
        foreach (var b in blocks)
        {
            var d = b.Shape == BlockShape.Box ? CastBox(b, ox, oy, oz, dx, dy, dz) : CastCylinder(b, ox, oy, oz, dx, dy, dz);
            if (d < best) best = d;
        }
        if (floor && dz < -1e-9) { var d = -oz / dz; if (d < best) best = d; }
        return best;
    }

    static double CastBox(Block b, double ox, double oy, double oz, double dx, double dy, double dz)
    {
        double c = Math.Cos(-b.Yaw), s = Math.Sin(-b.Yaw);
        double px = ox - b.Center.X, py = oy - b.Center.Y, pz = oz - b.Center.Z;
        double lx = c * px - s * py, ly = s * px + c * py;
        double ldx = c * dx - s * dy, ldy = s * dx + c * dy;
        double[] o = { lx, ly, pz }, d = { ldx, ldy, dz }, h = { b.Size.X / 2, b.Size.Y / 2, b.Size.Z / 2 };
        double tmin = 0, tmax = double.PositiveInfinity;
        for (var i = 0; i < 3; i++)
        {
            if (Math.Abs(d[i]) < 1e-12) { if (Math.Abs(o[i]) > h[i]) return double.PositiveInfinity; continue; }
            var t1 = (-h[i] - o[i]) / d[i]; var t2 = (h[i] - o[i]) / d[i];
            if (t1 > t2) (t1, t2) = (t2, t1);
            tmin = Math.Max(tmin, t1); tmax = Math.Min(tmax, t2);
            if (tmin > tmax) return double.PositiveInfinity;
        }
        return tmin;
    }

    static double CastCylinder(Block b, double ox, double oy, double oz, double dx, double dy, double dz)
    {
        double r = b.Size.X / 2, h = b.Size.Z;
        double px = ox - b.Center.X, py = oy - b.Center.Y;
        var best = double.PositiveInfinity;
        double a = dx * dx + dy * dy;
        if (a > 1e-12)
        {
            double bb = 2 * (px * dx + py * dy), cc = px * px + py * py - r * r;
            var disc = bb * bb - 4 * a * cc;
            if (disc >= 0)
            {
                var t = (-bb - Math.Sqrt(disc)) / (2 * a);
                if (t > 0) { var z = oz + t * dz; if (z >= 0 && z <= h) best = t; }
            }
        }
        if (dz < -1e-12 && oz > h)
        {
            var t = (h - oz) / dz; double x = px + t * dx, y = py + t * dy;
            if (x * x + y * y <= r * r && t < best) best = t;
        }
        return best;
    }

    static float[] ScanLidar(Rover r, double t)
    {
        var n = r.Lidar.Settings.Samples;
        var trueRanges = new double[n];
        var z = BaseHeight + r.LidarSpec.Xyz[2];
        for (var i = 0; i < n; i++)
        {
            var a = r.Yaw + r.Lidar.AngleOf(i);
            trueRanges[i] = Cast(r.X, r.Y, z, Math.Cos(a), Math.Sin(a), 0, false);
        }
        return r.Lidar.Build(trueRanges, new Header { Stamp = RosTime.FromSeconds(t), FrameId = "lidar_link" }).Ranges;
    }

    static float[] ScanTof(Rover r, SensorSpec spec, double t)
    {
        // Sensor pose in base_link (z above base_footprint by the wheel radius), rpy fixed-axis.
        double roll = spec.Rpy[0], pitch = spec.Rpy[1], yawS = spec.Rpy[2];
        double cy = Math.Cos(r.Yaw), sy = Math.Sin(r.Yaw);
        var ox = r.X + cy * spec.Xyz[0] - sy * spec.Xyz[1];
        var oy = r.Y + sy * spec.Xyz[0] + cy * spec.Xyz[1];
        var oz = BaseHeight + spec.Xyz[2];
        var ranges = new double[r.Tof.Directions.Length];
        for (var i = 0; i < ranges.Length; i++)
        {
            var d = r.Tof.Directions[i];
            // R = Rz(yaw) * Ry(pitch) * Rx(roll)
            double x = d.X, y = d.Y * Math.Cos(roll) - d.Z * Math.Sin(roll), z = d.Y * Math.Sin(roll) + d.Z * Math.Cos(roll);
            double x2 = x * Math.Cos(pitch) + z * Math.Sin(pitch), z2 = -x * Math.Sin(pitch) + z * Math.Cos(pitch);
            double x3 = x2 * Math.Cos(yawS) - y * Math.Sin(yawS), y3 = x2 * Math.Sin(yawS) + y * Math.Cos(yawS);
            double wx = cy * x3 - sy * y3, wy = sy * x3 + cy * y3;
            ranges[i] = Cast(ox, oy, oz, wx, wy, z2, true);
        }
        return r.Tof.Build(ranges, new Header { Stamp = RosTime.FromSeconds(t), FrameId = "tof_link" }).Ranges;
    }

    // Footprint contact check (stand-in for the bumper twin's colliders).
    static bool Touching(Rover r)
    {
        double hl = FootLength / 2, hw = FootWidth / 2;
        for (var i = 0; i <= 8; i++)
        for (var j = 0; j <= 8; j++)
        {
            double lx = -hl + 2 * hl * i / 8, ly = -hw + 2 * hw * j / 8;
            double x = r.X + Math.Cos(r.Yaw) * lx - Math.Sin(r.Yaw) * ly, y = r.Y + Math.Sin(r.Yaw) * lx + Math.Cos(r.Yaw) * ly;
            foreach (var b in blocks)
                if (Inside(b, x, y)) return true;
        }
        return false;
    }

    static bool Inside(Block b, double x, double y, double grow = 0)
    {
        double px = x - b.Center.X, py = y - b.Center.Y;
        if (b.Shape == BlockShape.Cylinder) { var rr = b.Size.X / 2 + grow; return px * px + py * py <= rr * rr; }
        double c = Math.Cos(-b.Yaw), s = Math.Sin(-b.Yaw);
        double lx = c * px - s * py, ly = s * px + c * py;
        return Math.Abs(lx) <= b.Size.X / 2 + grow && Math.Abs(ly) <= b.Size.Y / 2 + grow;
    }
}
