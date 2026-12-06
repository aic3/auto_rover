"""Renders a sim demo log (JSON lines) to an MP4 with matplotlib and ffmpeg.

Usage: python3 render.py course|safety LOG.jsonl OUT.mp4 POSTER.png
README.md has the whole recipe.
"""
import json, math, subprocess, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
from matplotlib.colors import LinearSegmentedColormap

BG = "#0f1419"; PANEL = "#161d24"; FG = "#d8dee6"; MUTED = "#7d8a97"
WALL = "#3b4654"; OBST = "#55606e"; TRUE = "#4fb3ff"; ODOM = "#ffb347"; SCAN = "#ff5c7a"
GOAL = "#7bd88f"; PATH = "#c792ea"
plt.rcParams.update({"text.color": FG, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.edgecolor": "#2a333d", "font.family": "DejaVu Sans", "font.size": 10})
TOF_CMAP = LinearSegmentedColormap.from_list("tof", ["#ff3d5a", "#ffb347", "#ffe08a", "#2b6f9e", "#14273a"])
TOF_CMAP.set_bad("#6b4f8a")

def load(path):
    rows = [json.loads(l) for l in open(path)]
    meta = rows[0]; frames = [r for r in rows if r["type"] == "frame"]
    summary = next((r for r in rows if r["type"] == "summary"), None)
    return meta, frames, summary

def rect(cx, cy, l, w, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return [(cx + c * x - s * y, cy + s * x + c * y) for x, y in [(-l/2, -w/2), (l/2, -w/2), (l/2, w/2), (-l/2, w/2)]]

def draw_world(ax, meta, show_goals=True):
    ax.set_facecolor(PANEL)
    b = meta["bounds"]
    for kind, x, y, sx, sy, sz, yaw in meta["blocks"]:
        if kind == "box":
            is_wall = max(sx, sy) > 1.0 and min(sx, sy) <= 0.11
            ax.add_patch(Polygon(rect(x, y, sx, sy, yaw), closed=True, fc=WALL if is_wall else OBST, ec="none", zorder=2))
        else:
            ax.add_patch(Circle((x, y), sx / 2, fc=OBST, ec="none", zorder=2))
    if show_goals:
        for i, (gx, gy, gyaw) in enumerate(meta["goals"]):
            ax.add_patch(Circle((gx, gy), 0.15, fc="none", ec=GOAL, lw=1.5, ls="--", zorder=3))
            ax.text(gx, gy, str(i + 1), color=GOAL, ha="center", va="center", fontsize=9, fontweight="bold", zorder=3)
    sx, sy, _ = meta["start"]
    ax.plot([sx], [sy], marker="s", color=MUTED, ms=5, zorder=3)
    pad = 0.25
    ax.set_xlim(b[0] - pad, b[1] + pad); ax.set_ylim(b[2] - pad, b[3] + pad)
    ax.set_aspect("equal"); ax.tick_params(labelsize=8)
    for s in ax.spines.values(): s.set_visible(False)

def scan_points(meta, f):
    x, y, yaw = f["pose"]; a0 = meta["lidar_angle_min"]; inc = meta["lidar_increment"]
    pts = []
    for i, r in enumerate(f["scan"]):
        if isinstance(r, (int, float)) and r is not None:
            a = yaw + a0 + i * inc
            pts.append((x + 0.0 + r * math.cos(a), y + r * math.sin(a)))
    return np.array(pts) if pts else np.zeros((0, 2))

def tof_grid(vals):
    g = np.array([v if isinstance(v, (int, float)) and v is not None else np.nan for v in vals], dtype=float)
    return g.reshape(8, 8)

class Video:
    def __init__(self, path, fig, fps=20):
        self.fig = fig
        w, h = fig.canvas.get_width_height()
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                                   "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                                   "-crf", "27", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)
    def frame(self):
        self.fig.canvas.draw()
        self.p.stdin.write(self.fig.canvas.buffer_rgba().tobytes())
    def close(self):
        self.p.stdin.close(); self.p.wait()

def render_course(log, out, poster):
    meta, frames, summary = load(log)
    b = meta["bounds"]; wide = (b[1] - b[0]) / (b[3] - b[2]) > 2.5
    fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor=BG)
    if wide:
        ax = fig.add_axes([0.03, 0.39, 0.94, 0.45])
        axl = fig.add_axes([0.05, 0.06, 0.17, 0.27]); axr = fig.add_axes([0.25, 0.06, 0.17, 0.27])
        axs = fig.add_axes([0.50, 0.08, 0.46, 0.25])
    else:
        ax = fig.add_axes([0.02, 0.03, 0.56, 0.80])
        axl = fig.add_axes([0.61, 0.50, 0.15, 0.28]); axr = fig.add_axes([0.78, 0.50, 0.15, 0.28])
        axs = fig.add_axes([0.63, 0.08, 0.34, 0.30])
    draw_world(ax, meta)
    trail, = ax.plot([], [], color=TRUE, lw=2, zorder=4, label="ground truth")
    otrail, = ax.plot([], [], color=ODOM, lw=1.3, ls="--", zorder=4, label="wheel odometry (WheelOdometry)")
    path_ln, = ax.plot([], [], color=PATH, lw=1, alpha=0.8, zorder=3, label="planned path (stand-in planner)")
    scan_sc = ax.scatter([], [], s=4, c=SCAN, zorder=5, label="lidar returns (LidarScan, 450 rays)")
    body = Polygon(rect(0, 0, 0.24, 0.238, 0), closed=True, fc=TRUE, ec="white", lw=1, alpha=0.9, zorder=6)
    ax.add_patch(body)
    head, = ax.plot([], [], color="white", lw=2, zorder=7)
    fig.legend(handles=[trail, otrail, path_ln, scan_sc], loc="upper left", bbox_to_anchor=(0.015, 0.895), ncol=4,
               fontsize=8.5, frameon=False, labelcolor=FG)
    imgs = []
    for a, name in ((axl, "ToF left (8×8)"), (axr, "ToF right (8×8)")):
        im = a.imshow(np.full((8, 8), np.nan), cmap=TOF_CMAP, vmin=0, vmax=2.0, interpolation="nearest")
        a.set_title(name, fontsize=9, color=FG); a.set_xticks([]); a.set_yticks([])
        imgs.append(im)
    cb = fig.colorbar(imgs[1], ax=[axl, axr], fraction=0.03, pad=0.02, location="right")
    cb.set_label("range (m)", fontsize=8); cb.ax.tick_params(labelsize=7)
    pos = axl.get_position()
    fig.text(pos.x0, pos.y0 - 0.035, "purple zone = no target in range (status 255); bottom rows see the floor", fontsize=7.5, color=MUTED)
    axs.set_facecolor(PANEL)
    T = frames[-1]["t"]
    axs.set_xlim(0, T); axs.set_ylim(-1.7, 1.7)
    axs.set_title("body speed", fontsize=9, color=FG, loc="left")
    vline, = axs.plot([], [], color=TRUE, lw=1.4, label="v (m/s)")
    wline, = axs.plot([], [], color=PATH, lw=1.1, label="ω (rad/s)")
    axs.axhline(0, color="#2a333d", lw=0.8); axs.legend(loc="upper right", fontsize=8, frameon=False, labelcolor=FG, ncol=2)
    axs.tick_params(labelsize=8); axs.set_xlabel("sim time (s)", fontsize=8)
    title = fig.text(0.02, 0.95, "", fontsize=15, fontweight="bold", color=FG)
    sub = fig.text(0.02, 0.915, "", fontsize=10, color=MUTED)
    fig.text(0.98, 0.95, "TwinRover sim core · twinrover_v1", ha="right", fontsize=10, color=MUTED)
    vid = Video(out, fig)
    xs, ys, oxs, oys, ts, vs, ws = [], [], [], [], [], [], []
    for k, f in enumerate(frames):
        x, y, yaw = f["pose"]; ox, oy, _ = f["odom"]
        xs.append(x); ys.append(y); oxs.append(ox); oys.append(oy); ts.append(f["t"]); vs.append(f["v"]); ws.append(f["w"])
        trail.set_data(xs, ys); otrail.set_data(oxs, oys)
        p = np.array(f["path"]) if f["path"] else np.zeros((0, 2))
        path_ln.set_data(p[:, 0] if len(p) else [], p[:, 1] if len(p) else [])
        scan_sc.set_offsets(scan_points(meta, f))
        body.set_xy(rect(x, y, 0.24, 0.238, yaw))
        head.set_data([x, x + 0.16 * math.cos(yaw)], [y, y + 0.16 * math.sin(yaw)])
        imgs[0].set_data(tof_grid(f["tof_left"])); imgs[1].set_data(tof_grid(f["tof_right"]))
        vline.set_data(ts, vs); wline.set_data(ts, ws)
        err = math.hypot(x - ox, y - oy)
        title.set_text(f"Course {meta['course']}")
        sub.set_text(f"t = {f['t']:5.1f} s    goals reached {min(f['goal'], len(meta['goals']))}/{len(meta['goals'])}    "
                     f"contacts {f['contacts']}    odometry drift {err:4.2f} m")
        vid.frame()
        if k == int(len(frames) * 0.55): fig.savefig(poster, facecolor=BG)
    for _ in range(30): vid.frame()   # hold the last frame 1.5 s
    vid.close(); plt.close(fig)

def render_safety(log, out, poster):
    meta, frames, _ = load(log)
    fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor=BG)
    ax = fig.add_axes([0.03, 0.50, 0.94, 0.36])
    axs = fig.add_axes([0.06, 0.08, 0.90, 0.33])
    draw_world(ax, meta, show_goals=False)
    trail, = ax.plot([], [], color=TRUE, lw=2, zorder=4)
    scan_sc = ax.scatter([], [], s=4, c=SCAN, zorder=5)
    body = Polygon(rect(0, 0, 0.24, 0.238, 0), closed=True, fc=TRUE, ec="white", lw=1, alpha=0.9, zorder=6)
    ax.add_patch(body); head, = ax.plot([], [], color="white", lw=2, zorder=7)
    axs.set_facecolor(PANEL)
    T = frames[-1]["t"]; axs.set_xlim(0, T); axs.set_ylim(-0.05, 0.5)
    # Shade fault phases.
    phases = []
    for f in frames:
        if not phases or phases[-1][2] != f["phase"]: phases.append([f["t"], f["t"], f["phase"]])
        phases[-1][1] = f["t"]
    for a, bnd, name in phases:
        if name != "fresh commands":
            axs.axvspan(a, bnd, color="#ff5c7a", alpha=0.12, lw=0)
            axs.text((a + bnd) / 2, 0.47, name, ha="center", va="top", fontsize=8.5, color="#ff8fa3")
    cline, = axs.plot([], [], color=MUTED, lw=1.2, ls="--", label="commanded v (teleop)")
    vline, = axs.plot([], [], color=TRUE, lw=2, label="rover v (m/s)")
    axs.legend(loc="lower right", fontsize=8, frameon=False, labelcolor=FG, ncol=2)
    axs.set_xlabel("sim time (s)", fontsize=8); axs.tick_params(labelsize=8)
    fig.text(0.02, 0.95, "Drive twin: stale and missing commands", fontsize=15, fontweight="bold")
    fig.text(0.98, 0.95, "DriveCommand + StaleCommandFilter (ADR 0007)", ha="right", fontsize=10, color=MUTED)
    sub = fig.text(0.02, 0.915, "", fontsize=10, color=MUTED)
    verdict_txt = fig.text(0.5, 0.445, "", ha="center", fontsize=12, fontweight="bold")
    vid = Video(out, fig)
    xs, ys, ts, vs, cs = [], [], [], [], []
    colors = {"Use": GOAL, "DropTooOld": SCAN, "DropFromFuture": SCAN, "NoCommand": ODOM}
    for k, f in enumerate(frames):
        x, y, yaw = f["pose"]
        xs.append(x); ys.append(y); ts.append(f["t"]); vs.append(f["v"]); cs.append(f["cmd"][0])
        trail.set_data(xs, ys); scan_sc.set_offsets(scan_points(meta, f))
        body.set_xy(rect(x, y, 0.24, 0.238, yaw))
        head.set_data([x, x + 0.16 * math.cos(yaw)], [y, y + 0.16 * math.sin(yaw)])
        vline.set_data(ts, vs); cline.set_data(ts, cs)
        wl, wr = f["wheel_rates"]
        sub.set_text(f"t = {f['t']:5.1f} s    phase: {f['phase']}    wheel rates L {wl:5.2f}  R {wr:5.2f} rad/s")
        verdict_txt.set_text(f"last command verdict: {f['verdict']}")
        verdict_txt.set_color(colors.get(f["verdict"], FG))
        vid.frame()
        if k == int(len(frames) * 0.25): fig.savefig(poster, facecolor=BG)
    for _ in range(30): vid.frame()
    vid.close(); plt.close(fig)

if __name__ == "__main__":
    kind, log, out, poster = sys.argv[1:5]
    (render_safety if kind == "safety" else render_course)(log, out, poster)
