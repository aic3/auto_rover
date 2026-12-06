// A stand-in for Nav2: A* on an inflated grid, then pure pursuit along the path.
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
    // ---------- planner (stand-in for Nav2: A* on an inflated grid + pure pursuit) ----------
    const double Cell = 0.04;
    static double[,] cost;
    static int nx, ny;

    static void BuildGrid()
    {
        nx = (int)Math.Ceiling((course.MaxX - course.MinX) / Cell) + 1;
        ny = (int)Math.Ceiling((course.MaxY - course.MinY) / Cell) + 1;
        cost = new double[nx, ny];
        for (var i = 0; i < nx; i++)
        for (var j = 0; j < ny; j++)
        {
            double x = course.MinX + i * Cell, y = course.MinY + j * Cell;
            if (blocks.Any(b => Inside(b, x, y, FootRadius))) { cost[i, j] = double.PositiveInfinity; continue; }
            var near = blocks.Any(b => Inside(b, x, y, FootRadius + 0.15)) ? 6.0 : blocks.Any(b => Inside(b, x, y, FootRadius + 0.28)) ? 2.0 : 0.0;
            cost[i, j] = near;
        }
    }

    static List<(double, double)> Plan(double sx, double sy, double gx, double gy)
    {
        (int, int) C(double x, double y) => ((int)Math.Round((x - course.MinX) / Cell), (int)Math.Round((y - course.MinY) / Cell));
        var s = C(sx, sy); var g = C(gx, gy);
        var dist = new Dictionary<(int, int), double> { [s] = 0 };
        var prev = new Dictionary<(int, int), (int, int)>();
        var open = new PriorityQueue<(int, int), double>();
        open.Enqueue(s, 0);
        var closed = new HashSet<(int, int)>();
        while (open.Count > 0)
        {
            var u = open.Dequeue();
            if (!closed.Add(u)) continue;
            if (u == g) break;
            for (var di = -1; di <= 1; di++)
            for (var dj = -1; dj <= 1; dj++)
            {
                if (di == 0 && dj == 0) continue;
                var v = (u.Item1 + di, u.Item2 + dj);
                if (v.Item1 < 0 || v.Item2 < 0 || v.Item1 >= nx || v.Item2 >= ny) continue;
                var c = cost[v.Item1, v.Item2];
                // Let the rover leave a start cell that's inside the inflation.
                if (double.IsPositiveInfinity(c) && closed.Count > 40) continue;
                if (double.IsPositiveInfinity(c)) c = 50;
                var step = Math.Sqrt(di * di + dj * dj) * (1 + c);
                var nd = dist[u] + step;
                if (!dist.TryGetValue(v, out var old) || nd < old)
                {
                    dist[v] = nd; prev[v] = u;
                    var hx = v.Item1 - g.Item1; var hy = v.Item2 - g.Item2;
                    open.Enqueue(v, nd + Math.Sqrt(hx * hx + hy * hy));
                }
            }
        }
        var path = new List<(double, double)>();
        var cur = g;
        while (prev.ContainsKey(cur)) { path.Add((course.MinX + cur.Item1 * Cell, course.MinY + cur.Item2 * Cell)); cur = prev[cur]; }
        path.Reverse();
        return path;
    }

    static (double v, double w) Pursue(Rover r, List<(double x, double y)> path, ref int idx)
    {
        // Advance along the path to a point 0.35 m ahead.
        while (idx < path.Count - 1 && Hyp(path[idx].x - r.X, path[idx].y - r.Y) < 0.35) idx++;
        var (tx, ty) = path[idx];
        var err = Wrap(Math.Atan2(ty - r.Y, tx - r.X) - r.Yaw);
        if (Math.Abs(err) > 0.9) return (0, Math.Sign(err) * 1.2);
        var v = 0.45 * Math.Max(0.25, Math.Cos(err));
        return (v, Math.Clamp(2.4 * err, -1.6, 1.6));
    }

    static double Hyp(double a, double b) => Math.Sqrt(a * a + b * b);
    static double Wrap(double a) => Math.IEEERemainder(a, 2 * Math.PI);
}
