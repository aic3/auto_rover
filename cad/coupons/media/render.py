#!/usr/bin/env python3
"""Render the coupon measurement animations in this folder.

    cd cad/coupons/media && python3 render.py            # all three
    cd cad/coupons/media && python3 render.py holes      # one of holes, slots, inserts

Each animation is a list of shots. A shot moves the tool from one pose to
another over some frames and shows a caption under the picture. OpenSCAD
renders each pose from coupon_steps.scad, ImageMagick adds the caption, and
ffmpeg joins the frames into a GIF. You need OpenSCAD 2021.01 or newer,
ImageMagick and ffmpeg. On a machine without a display, install xvfb and the
script uses xvfb-run.

The fits shown are an example, the same one as the README's example values.
"""

import concurrent.futures
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
SCENE = HERE / "coupon_steps.scad"
FPS = 10
SIZE = (640, 400)
CAPTION_H = 64

PLATE_TOP = 3.0
BOSS_TOP = 7.5
INSERT_H = 5.7
PITCH = 12


def x_at(i):
    return 9 + i * PITCH


def shot(frames, caption, start, end=None):
    """Move from pose `start` to pose `end` (or hold `start`) over `frames` frames."""
    return {"frames": frames, "caption": caption, "start": start, "end": end or start}


def holes():
    """Bottom row: find the smallest hole an M3 screw slides through."""
    shots = [shot(20, "1. Holes (bottom row). Take an M3 screw from the hardware kit.",
                  {"idx": 0, "tool_z": 14})]
    labels = ["-10", "0", "+10"]
    for i, label in enumerate(labels):
        shots += [
            shot(8, f"Start at the smallest hole. Push the screw straight down by hand, without turning it.",
                 {"idx": i, "tool_z": 14}, {"idx": i, "tool_z": PLATE_TOP}),
            shot(12, f"{label}: the screw stops on top. Too tight, so move one hole along.",
                 {"idx": i, "tool_z": PLATE_TOP, "fit": "tight"}),
        ]
    shots += [
        shot(10, "+20: the screw slides all the way through.",
             {"idx": 3, "tool_z": 14}, {"idx": 3, "tool_z": PLATE_TOP - 8, "fit": "good"}),
        shot(36, "Record that hole's label in mm. Here it's +20, so hole_offset: 0.20",
             {"idx": 3, "tool_z": PLATE_TOP - 8, "fit": "good"}),
    ]
    camera = lambda pose: (39, -50, 125, 39, 18, 1)
    return shots, camera


def slots():
    """Top row: find the narrowest slot the loose tab enters by hand."""
    shots = [shot(20, "2. Slots (top row). Use the loose tab that printed next to the coupon.",
                  {"idx": 0, "tool_z": 16})]
    for i, label in enumerate(["+10", "+20"]):
        shots += [
            shot(8, "Start at the narrowest slot. Push the tab in end first, by hand.",
                 {"idx": i, "tool_z": 16}, {"idx": i, "tool_z": PLATE_TOP}),
            shot(12, f"{label}: the tab won't go in. Move one slot along.",
                 {"idx": i, "tool_z": PLATE_TOP, "fit": "tight"}),
        ]
    shots += [
        shot(10, "+30: the tab slides in.",
             {"idx": 2, "tool_z": 16}, {"idx": 2, "tool_z": -6, "fit": "good"}),
        shot(36, "Record that slot's label in mm. Here it's +30, so latch_clearance: 0.30",
             {"idx": 2, "tool_z": -6, "fit": "good"}),
    ]
    camera = lambda pose: (39, -48, 100, 39, 30, 8)
    return shots, camera


def inserts():
    """Middle row: set an insert in each bore and keep the one that went in cleanly."""
    on_top = BOSS_TOP
    flush = BOSS_TOP - INSERT_H
    iron_up = 24

    def press(i, label, verdict, seated):
        rest = {"idx": i, "tool_z": on_top, "iron_z": iron_up}
        touch = {"idx": i, "tool_z": on_top, "iron_z": on_top + INSERT_H - 1}
        sunk = {"idx": i, "tool_z": flush, "iron_z": flush + INSERT_H - 1}
        done = dict(seated, idx=i, iron_z=iron_up)
        return [
            shot(8, f"{label}: set the insert on the bore and lower the iron onto it.", rest, touch),
            shot(12, f"{label}: let it sink in under the iron's weight. Don't push hard.", touch, sunk),
            shot(6, f"{label}: lift the iron straight up.", sunk, dict(sunk, iron_z=iron_up)),
            shot(26, verdict, done),
        ]

    shots = [shot(24, "3. Insert bores (middle row). You need M3 heat-set inserts and a soldering iron at about 200 °C.",
                  {"idx": 0, "tool_z": on_top, "iron_z": iron_up})]
    shots += press(0, "-20", "-20: plastic pushed up around the top. Too tight.",
                   {"tool_z": flush, "bulge": True, "fit": "tight"})
    shots += press(5, "+30", "+30: it went in crooked and spins. Too loose.",
                   {"tool_z": flush + 1.5, "tilt": 18, "fit": "loose"})
    shots += press(3, "+10", "+10: straight, flush and it doesn't spin. This is the one.",
                   {"tool_z": flush, "fit": "good"})
    seated = {"idx": 3, "tool_z": flush, "fit": "good"}
    shots += [
        shot(20, "After 10 min, drive an M3 screw in and out three times. It should still hold.",
             dict(seated, screw_z=20), dict(seated, screw_z=flush + 0.5, spin=720)),
        shot(12, "After 10 min, drive an M3 screw in and out three times. It should still hold.",
             dict(seated, screw_z=flush + 0.5, spin=720), dict(seated, screw_z=20, spin=0)),
        shot(36, "Record 4.0 mm plus that bore's label. Here it's +10, so insert_bore: 4.10. If two pass, take the smaller.",
             dict(seated, screw_z=20)),
    ]

    def camera(pose):
        x = x_at(pose.get("idx", 0))
        return (x - 12, -22, 50, x, 25, 8)

    return shots, camera


ANIMATIONS = {"holes": holes, "slots": slots, "inserts": inserts}


def lerp_pose(start, end, u):
    """Blend two poses. Numbers interpolate, other values switch at the end."""
    pose = {}
    for key in set(start) | set(end):
        a, b = start.get(key, end.get(key)), end.get(key, start.get(key))
        if isinstance(a, (int, float)) and not isinstance(a, bool) and key != "idx":
            pose[key] = a + (b - a) * u
        else:
            pose[key] = b if u >= 1 else a
    return pose


def frames_of(shots):
    for s in shots:
        moving = s["start"] != s["end"]
        for f in range(s["frames"]):
            u = (f + 1) / s["frames"] if moving else 1
            # Ease in and out so moves don't start and stop abruptly.
            u = u * u * (3 - 2 * u)
            yield lerp_pose(s["start"], s["end"], u), s["caption"]


def scad_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return f'"{v}"'
    return f"{v:.3f}" if isinstance(v, float) else str(v)


def render_pose(step, pose, camera, out):
    cmd = ["openscad", "--hardwarnings", "-o", str(out), f"--imgsize={SIZE[0]},{SIZE[1]}",
           "--projection=p", "--colorscheme=Tomorrow",
           "--camera=" + ",".join(str(c) for c in camera(pose)), "-D", f'step="{step}"']
    for key, value in pose.items():
        cmd += ["-D", f"{key}={scad_value(value)}"]
    cmd.append(str(SCENE))
    if shutil.which("xvfb-run") and "DISPLAY" not in os.environ:
        cmd = ["xvfb-run", "-a"] + cmd
    subprocess.run(cmd, check=True, capture_output=True)


def caption(src, text, out):
    subprocess.run(["convert", str(src), "-background", "#1f2933", "-gravity", "south",
                    "-splice", f"0x{CAPTION_H}",
                    "(", "-size", f"{SIZE[0] - 32}x{CAPTION_H - 12}", "-font", "DejaVu-Sans",
                    "-pointsize", "17", "-fill", "white", "-gravity", "west", f"caption:{text}", ")",
                    "-gravity", "south", "-geometry", "+0+6", "-composite", str(out)], check=True)


def build(name):
    shots, camera = ANIMATIONS[name]()
    frames = list(frames_of(shots))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        # Render each distinct pose once. Held shots reuse the same picture.
        keys = {}
        for pose, _ in frames:
            keys.setdefault(tuple(sorted((k, scad_value(v)) for k, v in pose.items())), pose)
        names = {key: tmp / f"pose{n:04d}.png" for n, key in enumerate(keys)}
        with concurrent.futures.ThreadPoolExecutor() as pool:
            list(pool.map(lambda kv: render_pose(name, kv[1], camera, names[kv[0]]), keys.items()))
        for n, (pose, text) in enumerate(frames):
            key = tuple(sorted((k, scad_value(v)) for k, v in pose.items()))
            caption(names[key], text, tmp / f"frame{n:04d}.png")
        out = HERE / f"coupon_{name}.gif"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                        "-i", str(tmp / "frame%04d.png"), "-filter_complex",
                        "[0]split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none",
                        str(out)], check=True)
    print(f"{out.name}: {len(frames)} frames, {out.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    for name in sys.argv[1:] or ANIMATIONS:
        build(name)
