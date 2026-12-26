"""Command line for preparing artwork, running H3, reviewing and packing sprites."""

import argparse
import math
import subprocess
import sys
from pathlib import Path

from . import h3, loops
from .project import (
    check_lua,
    fresh,
    normalize,
    poses_for,
    read,
    require,
    rows,
    split,
    validate,
    write,
)
from .start import VIEWS, register, starter, write_briefs
from .take import contact, sample


def scale_value(text):
    """Accept a decimal or an exact target/source height ratio."""
    target, sep, source = text.partition("/")
    try:
        value = float(target) / (float(source) if sep else 1)
    except (ValueError, ZeroDivisionError):
        raise argparse.ArgumentTypeError("Expected a positive scale such as 0.25 or 92/496") from None
    if not math.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError("Scale must be finite and positive")
    return value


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
    q.add_argument(
        "--three-views",
        action="store_true",
        help="start a side, front and back walk with image prompts",
    )
    q = command("board", "split and register a 2x2 walk board", "project")
    q.add_argument("view", choices=list(VIEWS))
    q.add_argument("src", type=Path)
    mode = q.add_mutually_exclusive_group(required=True)
    mode.add_argument("--height", type=int)
    mode.add_argument("--scale", type=scale_value, help="positive decimal or ratio, e.g. 92/496")
    q.add_argument("--offset", nargs=2, type=int, default=[0, 0], metavar=("X", "Y"))
    q = command("split", "cut a transparent guide sheet in row order", "src", "dest")
    q.add_argument("--columns", type=int, default=2)
    q.add_argument("--poses", nargs="+", required=True)
    q = command("fit", "register a transparent master on the shared game canvas", "project", "src")
    q.add_argument("pose", help="output pose ID from the project's poses table")
    mode = q.add_mutually_exclusive_group(required=True)
    mode.add_argument("--height", type=int)
    mode.add_argument("--scale", type=scale_value, help="positive decimal or ratio, e.g. 92/496")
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
    input_group = q.add_mutually_exclusive_group()
    input_group.add_argument(
        "--take", type=Path, action="append", default=[], help="repeat for each action"
    )
    input_group.add_argument("--replay", type=Path, help="rebuild from prior frames and takes.json")
    q.add_argument(
        "--compare", type=Path, action="append", default=[], help="optional alternate take for preview"
    )
    q = command("walk-gif", "export a synced three-direction walk preview", "build", "out")
    q.add_argument("--font", type=Path, help="optional font for the project title and action names")
    command("check-loops", "inspect atlas loop seams and fail on warnings", "build")
    q = command("release", "stage DDS, ASTC and engine binaries in a new directory", "build", "dest")
    q.add_argument("--allow-loop-warnings", action="store_true", help="stage reviewed loop warnings")
    target = q.add_mutually_exclusive_group()
    target.add_argument("--desktop-only", action="store_true", help="export DDS/BIN without astcenc")
    target.add_argument("--block", choices=["8x8", "4x4"], default="8x8")
    return p


def execute(args):
    cmd = args.cmd
    if cmd == "init":
        project = validate(starter(args.name, args.look, args.three_views))
        fresh(args.dest)
        write(args.dest / "character.json", project)
        write_briefs(args.dest, project)
        print(args.dest / "character.json", args.dest / "prompts")
        return
    if cmd == "split":
        split(args.src, args.dest, args.columns, args.poses)
        print(len(args.poses), "guide poses")
        return
    if cmd == "walk-gif":
        from .walk import export

        export(args.build, args.out, args.font)
        print(args.out)
        return
    if cmd == "check-loops":
        from .release import check_loops, pages

        reports = check_loops(pages(args.build))
        for action, report in reports.items():
            print(loops.summary(action, report))
        if not reports:
            print("No looping clips")
        require(not any(r["warnings"] for r in reports.values()), "Review flagged loops in index.html")
        return
    if cmd == "release":
        from .release import stage

        block = None if args.desktop_only else args.block
        print(stage(args.build, args.dest, block, allow_loop_warnings=args.allow_loop_warnings))
        return
    root = args.project.resolve().parent
    project = validate(read(args.project))
    if cmd == "board":
        scale = register(project, root, args.view, args.src, args.height, args.scale, args.offset)
        print(f"{args.view}  4 registered poses  --scale {scale}")
    elif cmd == "fit":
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
        record = read(args.dest / "take.json")
        if "seam" in record:
            print(loops.summary(record["action"], record["seam"]))
    elif cmd == "build":
        from .atlas import build

        result = build(
            project,
            root,
            args.dest,
            args.take,
            args.originals,
            args.keep_originals,
            args.compare,
            args.replay,
        )
        print(f"{len(result['cells'])} drawings  {args.dest / 'index.html'}")
        for action, clip in result["clips"].items():
            if "seam" in clip:
                print(loops.summary(action, clip["seam"]))


def main():
    args = parser().parse_args()
    try:
        execute(args)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, subprocess.SubprocessError) as e:
        print(f"doveart: {e}", file=sys.stderr)
        if getattr(e, "stderr", None):
            print(e.stderr, file=sys.stderr)
        sys.exit(1)
