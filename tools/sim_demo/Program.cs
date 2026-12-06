// Demo harness: drives the TwinRover engine-free sim core (TwinRover.Sim.Core) through
// the iteration-0 courses and logs one frame per lidar scan as JSON lines.
//
// Repo code used as-is: RobotProfile, Course, SkidSteer, StaleCommandFilter, DriveCommand,
// WheelOdometry, LidarScan, TofGrid. Stand-ins written here (Unity and Nav2 do these for real):
// kinematic body motion, ray casting against the course solids, an A* + pure pursuit planner.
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

static class Program
{
    const double Dt = 0.02;              // 50 Hz physics, Unity's default
    const double YawSlip = 0.88;         // assumed: skid-steer turns less than the geometric track says
    static Course course;
    static List<Block> blocks;

    // Usage, from anywhere inside the repo:
    //   check                       run every iteration-0 course and the safety scenario, fail on a miss
    //   course NAME OUT.jsonl       log one course for render.py
    //   safety OUT.jsonl            log the command-safety scenario for render.py
    // Add --profile PATH to use another profile JSON than twinrover_v1.
    static int Main(string[] args)
    {
        var list = args.ToList();
        var root = RepoRoot();
        var profilePath = Path.Combine(root, "unity/Packages/com.twinrover.sim/Runtime/Resources/TwinRover/Profiles/twinrover_v1.json");
        var at = list.IndexOf("--profile");
        if (at >= 0) { profilePath = list[at + 1]; list.RemoveRange(at, 2); }
        var profile = RobotProfile.FromJson(File.ReadAllText(profilePath));
        var courses = Path.Combine(root, "ros2_ws/src/twinrover_eval/courses/iteration0");
        var openRoom = Path.Combine(root, "tools/sim_demo/open_room.json");
        switch (list.Count > 0 ? list[0] : "")
        {
            case "course":
                Load(Path.Combine(courses, list[1] + ".json"));
                return RunCourse(profile, list[2]) ? 0 : 1;
            case "safety":
                Load(openRoom);
                return RunSafety(profile, list[1]) ? 0 : 1;
            case "check":
                var ok = true;
                foreach (var file in Directory.GetFiles(courses, "*.json").OrderBy(f => f))
                {
                    Load(file);
                    ok &= RunCourse(profile, null);
                }
                Load(openRoom);
                ok &= RunSafety(profile, null);
                Console.WriteLine(ok ? "sim demo: all scenarios passed" : "sim demo: FAILED");
                return ok ? 0 : 1;
            default:
                Console.Error.WriteLine("usage: check | course NAME OUT.jsonl | safety OUT.jsonl [--profile PATH]");
                return 2;
        }
    }

    static void Load(string coursePath)
    {
        course = Course.FromJson(File.ReadAllText(coursePath));
        blocks = course.Blocks.ToList();
    }

    static string RepoRoot()
    {
        var dir = new DirectoryInfo(Directory.GetCurrentDirectory());
        while (dir != null && !File.Exists(Path.Combine(dir.FullName, "tools/sim_demo/SimDemo.csproj"))) dir = dir.Parent;
        if (dir == null) throw new InvalidOperationException("run this from inside the auto_rover repo");
        return dir.FullName;
    }

    // ---------- shared rover state ----------
    sealed class Rover
    {
        public double X, Y, Yaw;
        public double[] Angles = new double[4];
        public SkidSteer Drive;
        public DriveCommand Command;
        public WheelOdometry Odom;
        public LidarScan Lidar;
        public TofGrid Tof;
        public SensorSpec Left, Right, LidarSpec;
        public OdometryMsg OdomMsg = new OdometryMsg();
        public JointStateMsg Joints = new JointStateMsg();
        public double OdomX, OdomY, OdomYaw;
        public double V, W;               // true body speeds
        public double OdomOffsetX, OdomOffsetY, OdomOffsetYaw;
    }

    static Rover MakeRover(RobotProfile p)
    {
        var r = new Rover
        {
            Drive = SkidSteer.FromProfile(p),
            Odom = new WheelOdometry(EncoderSettings.FromProfile(p)),
            LidarSpec = p.Sensor("lidar"),
            Left = p.Sensor("tof_left"),
            Right = p.Sensor("tof_right"),
        };
        r.Command = new DriveCommand(r.Drive);
        r.Lidar = new LidarScan(LidarSettings.FromSpec(r.LidarSpec), seed: 7);
        r.Tof = new TofGrid(TofSettings.FromSpec(r.Left));
        r.X = course.Start.X; r.Y = course.Start.Y; r.Yaw = course.Start.Yaw;
        r.OdomOffsetX = r.X; r.OdomOffsetY = r.Y; r.OdomOffsetYaw = r.Yaw;
        return r;
    }

    // One physics step: drive -> wheels -> body -> encoders.
    static void Step(Rover r, double t)
    {
        var rates = r.Command.WheelRates(RosTime.FromSeconds(t));       // rad/s, left and right
        // Wheels respond with a first-order lag, as a damped velocity drive does.
        double rim = r.Drive.WheelRadius;
        var wl = rates.Left; var wr = rates.Right;
        r.Angles[0] += wl * Dt; r.Angles[2] += wl * Dt;
        r.Angles[1] += wr * Dt; r.Angles[3] += wr * Dt;
        var (v, w) = r.Drive.FromWheels(new WheelSpeeds(wl * rim, wr * rim));
        w *= YawSlip;
        r.V += (v - r.V) * 0.35; r.W += (w - r.W) * 0.35;
        var mid = r.Yaw + r.W * Dt / 2;
        r.X += r.V * Math.Cos(mid) * Dt; r.Y += r.V * Math.Sin(mid) * Dt; r.Yaw += r.W * Dt;
        // Encoders read the wheels, not the body: odometry sees the commanded turn, not the slipped one.
        if (r.Odom.Step(t, r.Angles, r.OdomMsg, r.Joints))
        {
            var ox = r.OdomMsg.Position.X; var oy = r.OdomMsg.Position.Y;
            var q = r.OdomMsg.Orientation; var oyaw = 2 * Math.Atan2(q.Z, q.W);
            var c = Math.Cos(r.OdomOffsetYaw); var s = Math.Sin(r.OdomOffsetYaw);
            r.OdomX = r.OdomOffsetX + c * ox - s * oy;
            r.OdomY = r.OdomOffsetY + s * ox + c * oy;
            r.OdomYaw = r.OdomOffsetYaw + oyaw;
        }
        else { r.OdomX = r.X; r.OdomY = r.Y; r.OdomYaw = r.Yaw; }
    }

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
        var z = 0.05 + r.LidarSpec.Xyz[2];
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
        var oz = 0.05 + spec.Xyz[2];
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
        double hl = 0.12, hw = 0.119;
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
            if (blocks.Any(b => Inside(b, x, y, 0.17))) { cost[i, j] = double.PositiveInfinity; continue; }
            var near = blocks.Any(b => Inside(b, x, y, 0.32)) ? 6.0 : blocks.Any(b => Inside(b, x, y, 0.45)) ? 2.0 : 0.0;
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

    // ---------- scenario: drive a course goal by goal ----------
    static bool RunCourse(RobotProfile p, string outPath)
    {
        BuildGrid();
        var r = MakeRover(p);
        var sb = new StringBuilder();
        var meta = new Dictionary<string, object>
        {
            ["type"] = "meta", ["course"] = course.Name,
            ["bounds"] = new[] { course.MinX, course.MaxX, course.MinY, course.MaxY },
            ["start"] = new[] { course.Start.X, course.Start.Y, course.Start.Yaw },
            ["goals"] = course.Goals.Select(g => new[] { g.X, g.Y, g.Yaw }).ToArray(),
            ["blocks"] = blocks.Select(b => new object[] { b.Shape == BlockShape.Box ? "box" : "cyl", b.Center.X, b.Center.Y, b.Size.X, b.Size.Y, b.Size.Z, b.Yaw }).ToArray(),
            ["lidar_angle_min"] = r.Lidar.AngleMin, ["lidar_increment"] = r.Lidar.Increment,
        };
        sb.AppendLine(Json(meta));

        double t = 0; int goal = 0; int contacts = 0; bool wasTouching = false;
        var reached = new List<double>();
        var path = Plan(r.X, r.Y, course.Goals[0].X, course.Goals[0].Y);
        int idx = 0, stepN = 0;
        TwistStampedMsg cmd = null;
        while (t < 240 && goal < course.Goals.Count)
        {
            // Controller at 20 Hz, like Nav2's controller_server.
            if (stepN % 2 == 0)
            {
                var g = course.Goals[goal];
                double v, w;
                if (Hyp(g.X - r.X, g.Y - r.Y) < 0.15)
                {
                    reached.Add(t); goal++;
                    if (goal < course.Goals.Count) { path = Plan(r.X, r.Y, course.Goals[goal].X, course.Goals[goal].Y); idx = 0; }
                    v = 0; w = 0;
                }
                else (v, w) = Pursue(r, path, ref idx);
                cmd = new TwistStampedMsg
                {
                    Header = new Header { Stamp = RosTime.FromSeconds(t), FrameId = "base_footprint" },
                    Linear = new Vector3d(v, 0, 0), Angular = new Vector3d(0, 0, w),
                };
                r.Command.Accept(cmd, RosTime.FromSeconds(t));
            }
            t += Dt; stepN++;
            Step(r, t);
            var touching = Touching(r);
            if (touching && !wasTouching) contacts++;
            wasTouching = touching;
            if (stepN % 5 == 0)   // 10 Hz, the lidar's rate
            {
                var frame = new Dictionary<string, object>
                {
                    ["type"] = "frame", ["t"] = Math.Round(t, 3),
                    ["pose"] = new[] { r.X, r.Y, r.Yaw }, ["odom"] = new[] { r.OdomX, r.OdomY, r.OdomYaw },
                    ["v"] = r.V, ["w"] = r.W, ["cmd"] = new[] { cmd.Linear.X, cmd.Angular.Z },
                    ["goal"] = goal, ["contacts"] = contacts,
                    ["scan"] = ScanLidar(r, t), ["tof_left"] = ScanTof(r, r.Left, t), ["tof_right"] = ScanTof(r, r.Right, t),
                    ["path"] = path.Skip(idx).Where((_, k) => k % 3 == 0).Select(pt => new[] { pt.Item1, pt.Item2 }).ToArray(),
                };
                sb.AppendLine(Json(frame));
            }
        }
        sb.AppendLine(Json(new Dictionary<string, object> { ["type"] = "summary", ["reached"] = reached.ToArray(), ["goals"] = course.Goals.Count, ["contacts"] = contacts, ["t"] = t }));
        if (outPath != null) File.WriteAllText(outPath, sb.ToString());
        var passed = reached.Count == course.Goals.Count && contacts == 0;
        Console.WriteLine($"{course.Name}: {reached.Count}/{course.Goals.Count} goals in {t:F1} s, {contacts} contacts, {(passed ? "pass" : "FAIL")}");
        return passed;
    }

    // ---------- scenario: the drive twin's command safety rules ----------
    static bool RunSafety(RobotProfile p, string outPath)
    {
        var r = MakeRover(p);
        var sb = new StringBuilder();
        sb.AppendLine(Json(new Dictionary<string, object>
        {
            ["type"] = "meta", ["course"] = course.Name,
            ["bounds"] = new[] { course.MinX, course.MaxX, course.MinY, course.MaxY },
            ["start"] = new[] { course.Start.X, course.Start.Y, course.Start.Yaw }, ["goals"] = new double[0][],
            ["blocks"] = blocks.Select(b => new object[] { b.Shape == BlockShape.Box ? "box" : "cyl", b.Center.X, b.Center.Y, b.Size.X, b.Size.Y, b.Size.Z, b.Yaw }).ToArray(),
            ["lidar_angle_min"] = r.Lidar.AngleMin, ["lidar_increment"] = r.Lidar.Increment,
        }));
        // A teleop stream at 20 Hz with faults injected by phase.
        (double from, double to, string phase, double lag, bool send)[] phases =
        {
            (0, 2.5, "fresh commands", 0, true),
            (2.5, 4.5, "0.45 s network lag", 0.45, true),
            (4.5, 6.5, "fresh commands", 0, true),
            (6.5, 8.5, "teleop stops sending", 0, false),
            (8.5, 10.5, "fresh commands", 0, true),
            (10.5, 12.5, "stamps 0.3 s in the future", -0.3, true),
            (12.5, 15, "fresh commands", 0, true),
        };
        double t = 0; int stepN = 0; string verdict = "none"; double cv = 0, cw = 0;
        var problems = new List<string>();
        while (t < 15)
        {
            var ph = phases.First(q => t >= q.from && t < q.to);
            if (stepN % 2 == 0)
            {
                cv = 0.35; cw = 0.45 * Math.Cos(t * 0.9);
                if (ph.send)
                {
                    var cmd = new TwistStampedMsg
                    {
                        Header = new Header { Stamp = RosTime.FromSeconds(t - ph.lag), FrameId = "base_footprint" },
                        Linear = new Vector3d(cv, 0, 0), Angular = new Vector3d(0, 0, cw),
                    };
                    verdict = r.Command.Accept(cmd, RosTime.FromSeconds(t)).ToString();
                }
                else verdict = "NoCommand";
            }
            t += Dt; stepN++;
            Step(r, t);
            if (stepN % 5 == 0)
            {
                var rates = r.Command.WheelRates(RosTime.FromSeconds(t));
                // Each fault must stop the wheels within the 0.5 s arrival timeout plus one controller tick,
                // and fresh commands must drive them again within one tick.
                var into = t - ph.from;
                var moving = rates.Left != 0 || rates.Right != 0;
                var faulty = ph.phase != "fresh commands";
                if (faulty && into > DriveCommand.DefaultArrivalTimeout + 0.05 && moving) problems.Add($"t={t:F1} s: wheels still turning in '{ph.phase}'");
                if (!faulty && into > 0.05 && !moving) problems.Add($"t={t:F1} s: wheels stopped with fresh commands");
                sb.AppendLine(Json(new Dictionary<string, object>
                {
                    ["type"] = "frame", ["t"] = Math.Round(t, 3), ["phase"] = ph.phase, ["verdict"] = verdict,
                    ["pose"] = new[] { r.X, r.Y, r.Yaw }, ["odom"] = new[] { r.OdomX, r.OdomY, r.OdomYaw },
                    ["v"] = r.V, ["w"] = r.W, ["cmd"] = new[] { ph.send ? cv : 0, ph.send ? cw : 0 },
                    ["wheel_rates"] = new[] { rates.Left, rates.Right },
                    ["scan"] = ScanLidar(r, t),
                }));
            }
        }
        if (outPath != null) File.WriteAllText(outPath, sb.ToString());
        foreach (var problem in problems) Console.WriteLine("  " + problem);
        Console.WriteLine($"command safety: {(problems.Count == 0 ? "pass" : "FAIL")}");
        return problems.Count == 0;
    }

    // Minimal JSON writer, enough for numbers, strings, arrays and dictionaries.
    static string Json(object o)
    {
        switch (o)
        {
            case null: return "null";
            case string s: return "\"" + s.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"";
            case bool b: return b ? "true" : "false";
            case double d: return double.IsFinite(d) ? Math.Round(d, 4).ToString("R", CultureInfo.InvariantCulture) : "null";
            case float f: return float.IsFinite(f) ? Math.Round(f, 3).ToString("R", CultureInfo.InvariantCulture) : (float.IsPositiveInfinity(f) ? "\"inf\"" : float.IsNegativeInfinity(f) ? "\"-inf\"" : "null");
            case int i: return i.ToString(CultureInfo.InvariantCulture);
            case Dictionary<string, object> m: return "{" + string.Join(",", m.Select(kv => Json(kv.Key) + ":" + Json(kv.Value))) + "}";
            case System.Collections.IEnumerable e: return "[" + string.Join(",", e.Cast<object>().Select(Json)) + "]";
            default: return Convert.ToString(o, CultureInfo.InvariantCulture);
        }
    }
}
