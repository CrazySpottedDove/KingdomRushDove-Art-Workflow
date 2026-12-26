"""Command line for preparing artwork, running H3, reviewing and packing sprites."""

import argparse
import subprocess
import sys
from pathlib import Path

from . import h3
from .project import (
    check_lua,
    fresh,
    name,
    normalize,
    poses_for,
    read,
    require,
    rows,
    split,
    validate,
    write,
)
from .take import contact, sample


def starter(unit, look):
    poses = ["contact", "pass_far", "opposite", "pass_near"]
    guides = list(map(list, zip([0, 9, 19, 29, 38], poses + poses[:1])))
    return {
        "name": name(unit),
        "title": unit,
        "size": [176, 168],
        "anchor": [0.5, 0.23],
        "ref_scale": 0.7111111283,
        "look": look,
        "poses": {k: f"art/{k}.png" for k in poses},
        "storyboards": {"walkingRightLeft": [[i * 6, k] for i, k in enumerate(poses)]},
        "actions": {
            "walkingRightLeft": {
                "title": "横向行走",
                "numbers": list(range(2, 14)),
                "ticks": [2] * 12,
                "loop": True,
                "velocity": [30, 0],
                "video": {
                    "length": 39,
                    "guides": guides,
                    "scale": 6,
                    "seed": 319762,
                    "motion": "Facing screen right, the character walks in place, taking exactly two steps in one "
                    "continuous loop over {duration} seconds. The near foot starts in front and rolls heel "
                    "to toe as the far foot lifts, passes and plants in front halfway through. The near foot "
                    "then swings forward back to the opening stance. Arms counter-swing, the hips stay centered "
                    "and the head rises a little on each passing pose.",
                },
            }
        },
    }


def parser():
    p = argparse.ArgumentParser(prog="doveart", description="KingdomRushDove sprite workflow")
    sub = p.add_subparsers(dest="cmd", required=True)

    def command(cmd, help, *paths):
        q = sub.add_parser(cmd, help=help)
        for key in paths:
            q.add_argument(key, type=Path)
        return q

    q = command("init", "start a 4-pose character project", "dest")
    q.add_argument("--name", required=True)
    q.add_argument("--look", required=True, help="English character description")
    q = command("split", "cut a transparent guide sheet in row order", "src", "dest")
    q.add_argument("--columns", type=int, default=2)
    q.add_argument("--poses", nargs="+", required=True)
    q = command("fit", "register a transparent master on the shared game canvas", "project", "src")
    q.add_argument("pose", help="output pose ID from the project's poses table")
    mode = q.add_mutually_exclusive_group(required=True)
    mode.add_argument("--height", type=int)
    mode.add_argument("--scale", type=float)
    q.add_argument("--offset", nargs=2, type=int, default=[0, 0], metavar=("X", "Y"))
    q = command("check", "check artwork, guide plates, timing and optional static Lua table", "project")
    q.add_argument("--lua", type=Path)
    command("preview", "play the approved storyboards on the game clock without H3", "project", "out")
    q = command("plan", "prepare plates, prompt and ComfyUI API graph", "project")
    q.add_argument("action")
    q.add_argument("run", type=Path)
    q = command("render", "run or resume a local H3 job", "project", "run")
    q.add_argument("--timeout", type=int, default=3600)
    command("ingest", "bind external lossless video frames to a plan", "project", "run", "src")
    q = command(
        "raw", "archive every original PNG with optional full-speed MP4", "project", "run", "dest"
    )
    q.add_argument("--mp4", action="store_true", help="also encode a silent review copy using FFmpeg")
    q = command("contact", "make a numbered video contact sheet", "project", "run", "out")
    q.add_argument("--columns", type=int, default=7)
    q.add_argument("--width", type=int, default=138)
    q = command("take", "recover a registered RGBA drawing per exposure", "project", "run", "dest")
    q.add_argument("--frames", type=int, nargs="+", required=True)
    q = command("build", "create preview, atlas and static animation data", "project", "dest")
    mode = q.add_mutually_exclusive_group()
    mode.add_argument("--originals", action="store_true", help="build from reference art only")
    mode.add_argument(
        "--keep-originals", action="store_true", help="use reference art for missing takes"
    )
    q.add_argument("--take", type=Path, action="append", default=[], help="repeat for each action")
    q.add_argument(
        "--compare", type=Path, action="append", default=[], help="optional alternate take for preview"
    )
    q = command("release", "stage DDS, ASTC and engine binaries in a new directory", "build", "dest")
    q.add_argument("--engine", type=Path, required=True)
    q.add_argument("--block", choices=["8x8", "4x4"], default="8x8")
    return p


def execute(args):
    cmd = args.cmd
    if cmd == "init":
        project = validate(starter(args.name, args.look))
        fresh(args.dest)
        write(args.dest / "character.json", project)
        print(args.dest / "character.json")
        return
    if cmd == "split":
        split(args.src, args.dest, args.columns, args.poses)
        print(len(args.poses), "guide poses")
        return
    if cmd == "release":
        from .release import stage

        print(stage(args.build, args.dest, args.engine, args.block))
        return
    root = args.project.resolve().parent
    project = validate(read(args.project))
    if cmd == "fit":
        from .project import under

        dst = under(root, project["poses"][args.pose])
        value = normalize(
            args.src,
            dst,
            project["size"],
            project["anchor"],
            height=args.height,
            scale=args.scale,
            offset=args.offset,
        )
        print(f"{dst}  --scale {value}")
    elif cmd == "check":
        from .atlas import check_effects

        poses = poses_for(project, root)
        for action, clip in project["actions"].items():
            items = rows(project, action)
            tick_count = sum(x["ticks"] for x in items)
            sizes = ""
            if "video" in clip:
                canvas, _ = h3.canvas_for(project, root, action, poses)
                sizes = f"  {canvas['width']}x{canvas['height']} × {clip['video']['length']}"
            print(f"{action}  {len(items)} drawings, {tick_count} ticks{sizes}")
        check_effects(project, root)
        if args.lua:
            print(f"{check_lua(project, args.lua)} matching Lua animations")
    elif cmd == "preview":
        from .atlas import preview_poses

        preview_poses(project, root, args.out)
        print(args.out)
    elif cmd == "plan":
        require("video" in project["actions"][args.action], "Choose an action with video guides")
        job = h3.prepare(project, root, args.action, args.run)
        print(f"{args.run}  {job['canvas']['width']}x{job['canvas']['height']} × {job['length']}")
    elif cmd == "render":
        require(args.timeout > 0, "Timeout must be positive")
        print(len(h3.render(project, root, args.run, args.timeout)), "decoded frames")
    elif cmd == "ingest":
        print(len(h3.ingest(project, root, args.run, args.src)), "imported frames")
    elif cmd == "raw":
        from .raw import export

        print(export(project, root, args.run, args.dest, args.mp4), "verified original frames")
    elif cmd == "contact":
        contact(project, root, args.run, args.out, args.columns, args.width)
        print(args.out)
    elif cmd == "take":
        print(len(sample(project, root, args.run, args.dest, args.frames)), "registered drawings")
    elif cmd == "build":
        from .atlas import build

        result = build(
            project, root, args.dest, args.take, args.originals, args.keep_originals, args.compare
        )
        print(f"{len(result['cells'])} drawings  {args.dest / 'index.html'}")


def main():
    args = parser().parse_args()
    try:
        execute(args)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, subprocess.SubprocessError) as e:
        print(f"doveart: {e}", file=sys.stderr)
        if getattr(e, "stderr", None):
            print(e.stderr, file=sys.stderr)
        sys.exit(1)
