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

static partial class Program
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
        SetGeometry(profile);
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

    // The rover's size, from the profile. Length and width match profile.footprint() in
    // twinrover_description, except that Core's GeometrySpec has no tub, so they cover the
    // tires only. On every profile we have, the tires reach further than the tub.
    static double FootLength, FootWidth, FootRadius, BaseHeight;
    static string ProfileName;
    static int LogEvery;   // physics steps per logged frame: one frame per lidar scan

    static void SetGeometry(RobotProfile p)
    {
        var g = p.Geometry;
        FootLength = g.Wheelbase + 2 * g.WheelRadius;
        FootWidth = g.Track + g.WheelWidth;
        FootRadius = Math.Sqrt(FootLength * FootLength + FootWidth * FootWidth) / 2;
        BaseHeight = g.WheelRadius;   // base_link sits a wheel radius above base_footprint (chassis.xacro)
        ProfileName = p.Name;
        LogEvery = Math.Max(1, (int)Math.Round(1 / (LidarSettings.FromSpec(p.Sensor("lidar")).RateHz * Dt)));
    }

    static Dictionary<string, object> Meta(Rover r, IEnumerable<Pose2d> goals) => new Dictionary<string, object>
    {
        ["type"] = "meta", ["course"] = course.Name, ["profile"] = ProfileName,
        ["bounds"] = new[] { course.MinX, course.MaxX, course.MinY, course.MaxY },
        ["start"] = new[] { course.Start.X, course.Start.Y, course.Start.Yaw },
        ["goals"] = goals.Select(g => new[] { g.X, g.Y, g.Yaw }).ToArray(),
        ["blocks"] = blocks.Select(b => new object[] { b.Shape == BlockShape.Box ? "box" : "cyl", b.Center.X, b.Center.Y, b.Size.X, b.Size.Y, b.Size.Z, b.Yaw }).ToArray(),
        ["footprint"] = new[] { FootLength, FootWidth },
        ["lidar_angle_min"] = r.Lidar.AngleMin, ["lidar_increment"] = r.Lidar.Increment,
    };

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

    // ---------- scenario: drive a course goal by goal ----------
    static bool RunCourse(RobotProfile p, string outPath)
    {
        BuildGrid();
        var r = MakeRover(p);
        var sb = new StringBuilder();
        sb.AppendLine(Json(Meta(r, course.Goals)));

        double t = 0; int goal = 0; int contacts = 0; bool wasTouching = false;
        var reached = new List<double>();
        var path = Plan(r.X, r.Y, course.Goals[0].X, course.Goals[0].Y);
        var noPath = path.Count == 0;
        int idx = 0, stepN = 0;
        TwistStampedMsg cmd = null;
        while (!noPath && t < 240 && goal < course.Goals.Count)
        {
            // Controller every second physics step, 25 Hz. Nav2's controller_server runs at 20 Hz.
            if (stepN % 2 == 0)
            {
                var g = course.Goals[goal];
                double v, w;
                if (Hyp(g.X - r.X, g.Y - r.Y) < 0.15)
                {
                    reached.Add(t); goal++;
                    if (goal < course.Goals.Count)
                    {
                        path = Plan(r.X, r.Y, course.Goals[goal].X, course.Goals[goal].Y); idx = 0;
                        if (path.Count == 0) { noPath = true; break; }
                    }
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
            if (stepN % LogEvery == 0)   // one frame per lidar scan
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
        if (noPath) Console.WriteLine($"{course.Name}: no path to goal {goal + 1}");
        var passed = reached.Count == course.Goals.Count && contacts == 0;
        Console.WriteLine($"{course.Name}: {reached.Count}/{course.Goals.Count} goals in {t:F1} s, {contacts} contacts, {(passed ? "pass" : "FAIL")}");
        return passed;
    }

    // ---------- scenario: the drive twin's command safety rules ----------
    static bool RunSafety(RobotProfile p, string outPath)
    {
        var r = MakeRover(p);
        var sb = new StringBuilder();
        sb.AppendLine(Json(Meta(r, new Pose2d[0])));
        // A teleop stream at 25 Hz, every second physics step, with faults injected by phase.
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
            // Checked on every physics step. Each fault must stop the wheels within the arrival
            // timeout (drive.cmd_timeout_s) plus one controller tick, and fresh commands must drive them again within one tick.
            var rates = r.Command.WheelRates(RosTime.FromSeconds(t));
            var into = t - ph.from;
            var moving = rates.Left != 0 || rates.Right != 0;
            var faulty = ph.phase != "fresh commands";
            if (faulty && into > r.Command.ArrivalTimeout + 0.05 && moving) problems.Add($"t={t:F2} s: wheels still turning in '{ph.phase}'");
            if (!faulty && into > 0.05 && !moving) problems.Add($"t={t:F2} s: wheels stopped with fresh commands");
            if (stepN % LogEvery == 0)
            {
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
