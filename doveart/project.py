"""One clock for the game. Source video indices belong to a separate clock."""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

from PIL import Image

FPS = 30
VIDEO_FPS = 24


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    data = (
        value
        if isinstance(value, str)
        else json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)
    )
    Path(path).write_text(data.rstrip() + "\n", encoding="utf-8")


def sha(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def name(value):
    if not isinstance(value, str) or not re.fullmatch("[a-zA-Z_][a-zA-Z0-9_]{0,75}", value):
        raise ValueError(f"Use an ASCII identifier without spaces or path separators: {value!r}")
    return value


def label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected non-empty text")
    return value.strip()


def require(test, message):
    if not test:
        raise ValueError(message)


def natural(n, minimum=1):
    return type(n) is int and n >= minimum


def under(root, relative):
    base = Path(root).resolve()
    path = (base / relative).resolve()
    require(
        not Path(relative).is_absolute() and path.is_relative_to(base), f"Outside project: {relative}"
    )
    return path


def fresh(directory):
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=False)
    return path


def image(path):
    with Image.open(path) as f:
        f.load()
        return f.copy()


def check_image(im, size=None):
    require(im.mode == "RGBA" and im.getbbox(), "Expected a non-empty RGBA drawing")
    require(size is None or im.size == tuple(size), f"Expected {size}, got {im.size}")
    x, y, r, b = im.getchannel("A").getbbox()
    require(min(x, y, im.width - r, im.height - b) > 0, "Character touches the canvas edge")
    return im


def clean_pose(im):
    require(im.mode == "RGBA", "Need an RGBA pose")
    # Ignore isolated, nearly transparent specks on oversized transparent masters.
    im.putalpha(im.getchannel("A").point(lambda a: 0 if a < 8 else a))
    return check_image(im)


def split(src, dest, columns, keys):
    """Cut a registered pose sheet at its gutters without inventing or resizing artwork."""
    require(natural(columns) and keys and len(keys) % columns == 0, "Fill each row of the board")
    require(len(set(keys)) == len(keys), "Each pose needs a unique name")
    im = image(src)
    lines = len(keys) // columns
    cells = {}
    for i, key in enumerate(keys):
        row, col = divmod(i, columns)
        box = (
            round(col * im.width / columns),
            round(row * im.height / lines),
            round((col + 1) * im.width / columns),
            round((row + 1) * im.height / lines),
        )
        cell = im.crop(box)
        try:
            clean_pose(cell.copy())
        except ValueError as ex:
            raise ValueError(f"Check the transparent margins of pose {key}: {ex}") from ex
        cells[name(key)] = cell
    fresh(dest)
    for key, cell in cells.items():
        cell.save(dest / (key + ".png"))


def normalize(src, dst, canvas, anchor, *, height=None, scale=None, offset=(0, 0)):
    """Align transparent masters once. Never fit individual frames of a video."""
    require((height is None) != (scale is None), "Specify height or a fixed scale")
    im = clean_pose(image(src))
    body = im.crop(im.getbbox())
    scale = height / body.height if height is not None else scale
    dims = tuple(round(v * scale) for v in body.size)
    require(min(dims) > 0 and all(a <= b for a, b in zip(dims, canvas)), "Pose will not fit")
    x = round(canvas[0] * anchor[0] - dims[0] / 2) + offset[0]
    y = round(canvas[1] * (1 - anchor[1]) - dims[1]) + offset[1]
    require(0 < x < canvas[0] - dims[0] and 0 < y < canvas[1] - dims[1], "Pose would be clipped")
    out = Image.new("RGBA", tuple(canvas))
    out.paste(body.resize(dims, Image.Resampling.LANCZOS), (x, y))
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("xb") as f:
        out.save(f, "PNG")
    return scale


def rows(project, action):
    clip = project["actions"][action]
    if "reuse" in clip:
        source = project["actions"][clip["reuse"]]
        require("reuse" not in source, "Reuse must point directly to an original clip")
        items = rows(project, clip["reuse"])
        if clip.get("reverse", False):
            items.reverse()
    else:
        numbers, ticks = clip["numbers"], clip["ticks"]
        require(len(numbers) == len(ticks) > 0, f"{action}: one duration per drawing required")
        prefix = name(clip.get("prefix", project["name"]))
        items = []
        for n, count in zip(numbers, ticks):
            require(
                natural(n, 0) and n < 10000 and natural(count) and count <= 3600,
                f"{action}: check drawing number and duration",
            )
            items.append({"key": f"{prefix}_{n:04d}", "ticks": count})
    tick = 0
    for item in items:
        item["tick"] = tick
        tick += item["ticks"]
    return items


def sequence(items):
    return [r["key"] for r in items for _ in range(r["ticks"])]


def validate(project):
    name(project["name"])
    size, anchor = project["size"], project["anchor"]
    require(len(size) == 2 and all(natural(x, 4) and x <= 4096 for x in size), "Invalid canvas")
    require(len(anchor) == 2 and all(0 <= x <= 1 for x in anchor), "Invalid anchor")
    require(0 < project["ref_scale"] <= 16, "Invalid ref_scale")
    require(project.get("fps", FPS) == FPS, "Dove timelines use 30 ticks per second")
    actions = project["actions"]
    require(isinstance(actions, dict) and actions, "Missing actions")
    if "start" in project:
        require(project["start"] in actions, "Unknown starting action")
    require(project.get("poses"), "Missing poses")
    require(set(project.get("shadows", {})) <= project["poses"].keys(), "Unknown shadow pose")
    for ref, path in project["poses"].items():
        name(ref)
        require(Path(path).suffix.lower() == ".png", f"Check pose {ref}")
    require(len({game_name(project, a) for a in actions}) == len(actions), "Repeated animation name")
    for action, clip in actions.items():
        name(action)
        require("reuse" not in clip or clip["reuse"] in actions, "Unknown reuse target")
        for option in ("loop", "reverse"):
            if option in clip:
                require(type(clip[option]) is bool, f"{action}: expected boolean {option}")
        require("reverse" not in clip or "reuse" in clip, "reverse requires a reuse target")
        if "velocity" in clip:
            v = clip["velocity"]
            require(
                isinstance(v, list)
                and len(v) == 2
                and all(type(x) in (float, int) and math.isfinite(x) for x in v),
                f"{action}: velocity must be two finite numbers",
            )
        items = rows(project, action)
        hit = clip.get("hit")
        if hit is not None:
            require(
                natural(hit, 0) and hit in [r["tick"] for r in items],
                f"{action}: hit must coincide with a drawing onset",
            )
        if "reuse" in clip:
            require(
                not ({"numbers", "ticks", "source", "video", "locks"} & clip.keys()),
                f"{action}: timing and drawings inherited from reuse",
            )
            continue
        require(("video" in clip) != ("source" in clip), f"{action}: choose video or source")
        poses = set(project["poses"])
        if "reference" in clip:
            require(
                len(clip["reference"]) == len(items) and set(clip["reference"]) <= poses,
                f"{action}: need one registered reference per exposure",
            )
        if "source" in clip:
            require(
                len(clip["source"]) == len(items) and set(clip["source"]) <= poses,
                f"{action}: supply one source pose for each drawing",
            )
            continue
        require(
            len({x["key"] for x in items}) == len(items),
            f"{action}: use ticks for holds or reuse for repeated clips",
        )
        locks = clip.get("locks", {})
        require(
            set(locks) <= {str(n) for n in clip["numbers"]} and set(locks.values()) <= poses,
            f"{action}: invalid held source poses",
        )
        video = clip["video"]
        length, guides = video["length"], video["guides"]
        require(
            natural(length, 22) and length <= 3600 and length % 17 == 5,
            f"{action}: H3 length must be 17k+5, at least 22",
        )
        require(length >= len(items) - len(locks) > 0, f"{action}: insufficient video length")
        require(natural(video["seed"], 0) and video["seed"] < 2**63, "Invalid seed")
        require(natural(video["scale"]) and video["scale"] <= 16, "Invalid video scale")
        require(natural(video.get("steps", 4)) and video.get("steps", 4) <= 60, "Invalid steps")
        require(
            len(guides) >= 2 and guides[0][0] == 0 and guides[-1][0] == length - 1,
            f"{action}: supply first and last image guides",
        )
        prev = -1
        for frame, pose in guides:
            require(
                natural(frame, 0) and frame > prev and pose in poses,
                f"{action}: ordered, distinct guide times and known poses required",
            )
            prev = frame
        if clip.get("loop"):
            require(guides[0][1] == guides[-1][1], f"{action}: loop endpoints must match")
        if "shadow" in video:
            require(video["shadow"] in project.get("shadows", {}), f"{action}: missing shadow")
        if "look" in video:
            label(video["look"])
        label(project["look"])
        label(video["motion"])
    for action, board in project.get("storyboards", {}).items():
        require(action in actions and "video" in actions[action], "Storyboards need a video action")
        starts = {item["tick"] for item in rows(project, action)}
        require(board and board[0][0] == 0, "Start the storyboard at tick 0")
        prev = -1
        for tick, pose in board:
            require(
                natural(tick, 0) and tick > prev and tick in starts and pose in project["poses"],
                f"{action}: storyboard needs ordered drawing onsets and known poses",
            )
            prev = tick
    return project


def poses_for(project, folder):
    return {
        k: check_image(image(under(folder, file)), project["size"])
        for k, file in project["poses"].items()
    }


def game_name(project, action):
    return name(project["actions"][action].get("animation", project["name"] + "_" + action))


def check_lua(project, lua):
    """Read a trusted, static plugin animation table using local LuaJIT."""
    script = Path(__file__).with_name("timing.lua")
    result = subprocess.run(
        ["luajit", str(script), str(Path(lua).resolve())],
        check=True,
        text=True,
        capture_output=True,
        timeout=15,
    )
    actual = {}
    for line in result.stdout.splitlines():
        key, order = line.split("\t")
        actual[key] = order.split()
    for a in project["actions"]:
        key = game_name(project, a)
        require(actual.get(key) == sequence(rows(project, a)), f"Lua playback differs for {key}")
    return len(project["actions"])
