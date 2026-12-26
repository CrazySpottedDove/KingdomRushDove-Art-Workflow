"""Compile approved drawings into a shared trimmed page on the original Dove clock."""

from __future__ import annotations

import math

from PIL import Image

from . import loops
from .h3 import fingerprint, prompt
from .project import (
    FPS,
    check_image,
    fresh,
    game_name,
    image,
    name,
    poses_for,
    read,
    require,
    rows,
    sequence,
    sha,
    under,
    validate,
    write,
)
from .take import bind


def pack(drawings):
    """All quads use the same origin. Reserve a white 8×8 engine texel block at (0,0)."""
    require(drawings, "No drawings")
    sw, sh = next(iter(drawings.values())).size
    boxes = [im.getbbox(alpha_only=False) for im in drawings.values()]
    x0, y0, x1, y1 = zip(*boxes)
    box = min(x0), min(y0), max(x1), max(y1)
    l, t, r, b = box
    trim = [l, t, sw - r, sh - b]
    w, h = r - l, b - t
    # One blank compression block on every side keeps sampling inside this sprite.
    sx, sy = ((n + 7) // 8 * 8 + 16 for n in (w, h))
    n = len(drawings)
    layouts = []
    for cols in range(1, min(n, 4096 // sx) + 1):
        width, height = cols * sx, math.ceil(n / cols) * sy
        if height <= 4096:
            layouts.append((width * height + 0.14 * max(width, height) ** 2, width, height, cols))
    require(layouts, "Page exceeds 4096 pixels. Split the actions between pages.")
    _, width, height, cols = min(layouts)
    page = Image.new("RGBA", (width, height))
    page.paste((255, 255, 255, 255), (0, 0, 8, 8))
    cells = {}
    for i, (key, im) in enumerate(drawings.items()):
        x, y = (i % cols) * sx + 8, (i // cols) * sy + 8
        require(im.mode == "RGBA" and im.size == (sw, sh), "Mixed drawing type or size")
        page.paste(im.crop(box), (x, y))
        cells[key] = [x, y, w, h]
    return page, {"size": [sw, sh], "page": list(page.size), "trim": trim, "cells": cells}


def restore(page, layout, key):
    x, y, w, h = layout["cells"][key]
    l, t, r, b = layout["trim"]
    sw, sh = layout["size"]
    require(
        (l + w + r, t + h + b) == (sw, sh)
        and min(x, y, w, h) > 0
        and x + w <= page.width
        and y + h <= page.height,
        "Bad atlas bounds",
    )
    im = Image.new("RGBA", (sw, sh))
    im.paste(page.crop((x, y, x + w, y + h)), (l, t))
    return im


def lua_seq(values):
    return "{" + ", ".join(str(n) for n in values) + "}"


def atlas_lua(layout, suffix=".png"):
    asset = name(layout["name"]) + suffix
    lines = ["return {"]
    for key, quad in layout["cells"].items():
        lines.append(
            f'  {name(key)} = {{a_name = "{asset}", size = {lua_seq(layout["size"])}, '
            f"trim = {lua_seq(layout['trim'])}, a_size = {lua_seq(layout['page'])}, "
            f"f_quad = {lua_seq(quad)}, ref_scale = {float(layout['refScale'])}, alias = {{}}}},"
        )
    return "\n".join([*lines, "}", ""])


def animation_lua(*manifests):
    lines = ["return {"]
    used = set()
    for manifest in manifests:
        for clip in manifest["clips"].values():
            animation = name(clip["animation"])
            keys = sequence(clip["frames"])
            prefix = name(keys[0][:-5])
            require(animation not in used, "Duplicate animation")
            require(
                all(k in manifest["cells"] and k[:-5] == prefix for k in keys), "Check animation prefix"
            )
            numbers = [int(k[-4:]) for k in keys]
            lines.append(f'  {animation} = {{prefix = "{prefix}", frames = {lua_seq(numbers)}}},')
            used.add(animation)
    return "\n".join([*lines, "}", ""])


def takes_for(project, root, paths, *, optional_video=False, replay=None):
    takes = {}
    require(not (paths and replay is not None), "Choose --take or --replay")
    if replay is None:
        sources = [(path, read(path / "take.json")) for path in paths]
    else:
        records = read(under(replay, "takes.json"))
        require(isinstance(records, list) and records, "Empty selection archive")
        sources = [(under(replay, "frames"), meta) for meta in records]
    for path, meta in sources:
        a = meta["action"]
        clip = project["actions"][a]
        require(a not in takes and "video" in clip, f"Unexpected or duplicate take for {a}")
        source = project
        if optional_video and "video" in meta:
            # A second render may change motion, guides and seed, never the game timing or identity.
            clip = {**clip, "video": meta["video"]}
            source = validate({**project, "actions": {**project["actions"], a: clip}})
        video = clip["video"]
        require(
            meta["source"] == fingerprint(source, root, a)
            and meta["prompt"] == prompt(source, a)
            and meta["guides"] == video["guides"]
            and meta["length"] == video["length"],
            f"Take no longer matches {a}",
        )
        records = bind(project, a, meta["selection"], video["length"])
        require(len(records) == len(meta["frames"]), f"Incomplete take for {a}")
        loaded = {}
        for expected, actual in zip(records, meta["frames"]):
            require(all(actual[k] == v for k, v in expected.items()), f"Changed timing for {a}")
            key = expected["key"]
            drawing = under(path, key + ".png")
            require(sha(drawing) == actual["sha256"], f"Changed drawing {key}")
            im = check_image(image(drawing), project["size"])
            if expected["pose"]:
                original = image(under(root, project["poses"][expected["pose"]]))
                require(im.tobytes() == original.tobytes(), f"Changed held pose {key}")
            loaded[key] = im
        takes[a] = (meta, loaded)
    return takes


def check_effects(project, root):
    ids = {a: c["effect"] for a, c in project["actions"].items() if "effect" in c}
    if not ids:
        require("effects" not in project, "Unused effects file")
        return None
    file = under(root, project["effects"])
    fx = validate(read(file))
    require(
        fx["name"] != project["name"]
        and "effects" not in fx
        and all("video" not in c and "effect" not in c for c in fx["actions"].values()),
        "Use one independent static FX layer",
    )
    poses_for(fx, file.parent)
    for a, layer in ids.items():
        require(
            len(sequence(rows(project, a))) == len(sequence(rows(fx, layer))),
            f"Different lengths for {a} and {layer}",
        )
    return fx, file.parent


def collect(project, root, takes, allow_reference):
    poses = poses_for(project, root)
    refs, drawings, clips = {}, {}, {}
    for a, settings in project["actions"].items():
        src = settings.get("reuse", a)
        src_clip = project["actions"][src]
        items = rows(project, a)
        base = rows(project, src)
        originals = src_clip.get("source", src_clip.get("reference", []))
        pairs = list(zip(base, originals))
        if settings.get("reverse"):
            pairs.reverse()
        for row, pose in pairs:
            key = row["key"]
            if key in refs:
                require(
                    refs[key].tobytes() == poses[pose].tobytes(), f"Conflicting originals for {key}"
                )
            refs[key] = poses[pose]
        info = {
            k: v
            for k, v in settings.items()
            if k
            in (
                "title",
                "loop",
                "velocity",
                "note",
                "form",
                "group",
                "reuse",
                "reverse",
                "effect",
                "hit",
            )
        }
        info.update(animation=game_name(project, a), frames=items, order=sequence(items))
        if src in takes:
            meta, selected = takes[src]
            info.update({k: meta[k] for k in ("job", "guides", "prompt", "origin", "length")})
            if "review" in meta:
                info["review"] = meta["review"]
            records = {r["key"]: r for r in meta["frames"]}
            for row in items:
                row["frame"] = records[row["key"]]["frame"]
        else:
            require("source" in src_clip or (allow_reference and originals), f"Missing take for {src}")
            selected = refs
            info["origin"] = "source" if "source" in src_clip else "original"
        for row in items:
            key = row["key"]
            im = selected[key]
            if key in drawings:
                require(drawings[key].tobytes() == im.tobytes(), f"Conflicting uses of {key}")
            drawings[key] = im
        if not originals:
            # For new artwork the left side is the nearest guide, clearly marked as a storyboard.
            info["storyboard"] = True
            board = project.get("storyboards", {}).get(src)
            if board:
                # Review poses use the game clock, even if only the endpoints were sent to H3.
                for row in base:
                    guide = next(k for t, k in reversed(board) if t <= row["tick"])
                    refs[row["key"]] = poses[guide]
            else:
                for row in items:
                    guide = (
                        min(info["guides"], key=lambda x: abs(x[0] - row["frame"]))[1]
                        if row["frame"] is not None
                        else None
                    )
                    refs[row["key"]] = poses[guide] if guide else drawings[row["key"]]
        if info.get("loop"):
            info["seam"] = loops.inspect(items, drawings)
        clips[a] = info
    return drawings, refs, clips


def preview_poses(project, root, dest):
    """Preview only the approved pose board without simulating a completed H3 take."""
    from .viewer import preview

    poses = poses_for(project, root)
    drawings, clips = {}, {}
    for a, board in project.get("storyboards", {}).items():
        settings = project["actions"][a]
        duration = len(sequence(rows(project, a)))
        info = {k: settings[k] for k in ("title", "loop", "velocity", "form", "group") if k in settings}
        frames = []
        for i, (tick, pose) in enumerate(board):
            until = board[i + 1][0] if i + 1 < len(board) else duration
            key = f"pose_{len(drawings) + 1:04d}"
            drawings[key] = poses[pose]
            frames.append({"key": key, "tick": tick, "ticks": until - tick, "pose": pose})
        clips[a] = dict(
            **info,
            frames=frames,
            order=sequence(frames),
            draft=True,
            note="仅播放已绘制的关键姿势。未生成中间帧。",
        )
    require(clips, "Add storyboards to list pose changes in game ticks")
    page, layout = pack(drawings)
    layout.update(
        title=project.get("title", project["name"]) + " · 关键姿势",
        image=project["name"] + "_poses.png",
        anchor=project["anchor"],
        refScale=project["ref_scale"],
        fps=FPS,
        clips=clips,
        start=project.get("start") if project.get("start") in clips else next(iter(clips)),
    )
    require(not dest.exists(), f"Preview already exists: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    preview(dest, (page, layout), (page, layout))
    return layout


def emit(project, dest, drawings, clips):
    unit = project["name"]
    page, layout = pack(drawings)
    layout.update(
        name=unit,
        title=project.get("title", unit),
        refScale=project["ref_scale"],
        fps=FPS,
        anchor=project["anchor"],
        image=unit + ".png",
        clips=clips,
        start=project.get("start", next(iter(clips))),
    )
    dest.mkdir(exist_ok=True, parents=True)
    folder = fresh(dest / "frames")
    for key, im in drawings.items():
        im.save(folder / (key + ".png"))
    target = dest / layout["image"]
    page.save(target)
    layout["sha256"] = sha(target)
    decoded = image(target)
    for k, im in drawings.items():
        require(restore(decoded, layout, k).tobytes() == im.tobytes(), f"Pixel mismatch in {k}")
    write(dest / (unit + ".lua"), atlas_lua(layout))
    write(dest / "manifest.json", layout)
    return page, layout


def build(project, root, dest, paths=(), originals=False, keep=False, compare=(), replay=None):
    from .viewer import preview

    require(not originals or not (paths or compare or replay), "Use --originals alone")
    takes = takes_for(project, root, paths, replay=replay)
    extra = takes_for(project, root, compare, optional_video=True)
    require(extra.keys() <= takes.keys(), "Each alternate requires a primary take")
    layers = check_effects(project, root)
    drawings, refs, clips = collect(project, root, takes, originals or keep)
    fresh(dest)
    page, layout = emit(project, dest, drawings, clips)
    if takes:
        # Reuse the verified drawings in frames/. No source video or private paths needed.
        records = [takes[a][0] for a in project["actions"] if a in takes]
        # Different PNG encoders may produce different bytes for the same verified pixels.
        for record in records:
            clip = clips[record["action"]]
            if "seam" in clip:
                record["seam"] = clip["seam"]
            for item in record["frames"]:
                item["sha256"] = sha(dest / "frames" / (item["key"] + ".png"))
        write(dest / "takes.json", records)
    overlay = None
    outputs = [layout]
    if layers:
        fx, fx_root = layers
        fxdraw, _, fxclips = collect(fx, fx_root, {}, False)
        overlay = emit(fx, dest / "effects", fxdraw, fxclips)
        layout["effects"] = "effects/manifest.json"
        outputs.append(overlay[1])
        write(dest / "manifest.json", layout)
    alternate = None
    if extra:
        alt, _, altclips = collect(project, root, {**takes, **extra}, keep)
        keys = [a for a, s in project["actions"].items() if s.get("reuse", a) in extra]
        altpage, altlayout = pack({k: alt[k] for a in keys for k in altclips[a]["order"]})
        altlayout["clips"] = {a: altclips[a] for a in keys}
        alternate = altpage, altlayout
    write(dest / "animations.lua", animation_lua(*outputs))
    preview(dest / "index.html", (page, layout), pack(refs), alternate, overlay)
    return layout
