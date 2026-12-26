"""Review decoder frames and explicitly choose each distinct drawing."""

import itertools
import math

from PIL import Image, ImageDraw, ImageFont

from . import loops
from .h3 import check_job, check_video
from .imaging import compare, recover
from .project import fresh, image, natural, poses_for, require, rows, sha, write


def contact(project, root, run, out, columns=7, width=138):
    job, _ = check_job(project, root, run)
    frames = check_video(run, job)
    c = job["canvas"]
    h = round(width * c["height"] / c["width"])
    require(columns > 0 and width >= 32, "Invalid contact sheet size")
    require(
        columns * (width + 2) * math.ceil(len(frames) / columns) * (h + 23) < 80000000,
        "Use smaller contact thumbnails",
    )
    page = Image.new(
        "RGB", (columns * (width + 2), math.ceil(len(frames) / columns) * (h + 23)), "#20273b"
    )
    # The overlay is only a frame index on the review sheet. No marks enter the PNG sprites.
    labels = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=14)
    guided = dict(job["guides"])
    for i in range(len(frames)):
        x, y = (i % columns) * (width + 2), (i // columns) * (h + 23)
        src = image(run / "frames" / f"{i:04}.png")
        page.paste(src.resize((width, h), Image.Resampling.LANCZOS), (x, y))
        labels.text(
            (x + 6, y + h + 3),
            f"{i}" + ("   *" if i in guided else ""),
            "#ffe399" if i in guided else "#d5dff5",
            font=font,
        )
    with out.open("xb") as f:
        page.save(f, "PNG")


def bind(project, action, indices, length):
    clip = project["actions"][action]
    items = rows(project, action)
    locks = clip.get("locks", {})
    count = len(items) - len(locks)
    require(
        len(indices) == count
        and all(natural(i, 0) and i < length for i in indices)
        and all(a < b for a, b in itertools.pairwise(indices)),
        f"Choose exactly {count} distinct, ascending 0-based video frames inside [0,{length})",
    )
    videos = iter(indices)
    for r, n in zip(items, clip["numbers"]):
        pose = locks.get(str(n))
        r.update(pose=pose, frame=next(videos) if pose is None else None)
    return items


def sample(project, root, run, dest, indices):
    job, _ = check_job(project, root, run)
    video = check_video(run, job)
    a = job["action"]
    items = bind(project, a, indices, len(video))
    poses = poses_for(project, root)
    drawings = {}
    for i, r in enumerate(items):
        if r["frame"] is None:
            body = poses[r["pose"]]
        else:
            frame = r["frame"]
            src = image(run / "frames" / f"{frame:04}.png")
            body, meta = recover(project, root, a, i, src, job["canvas"])
            r.update(**meta, raw_sha256=video[frame]["sha256"])
        drawings[r["key"]] = body
    require(
        len({im.tobytes() for im in drawings.values()}) == len(items),
        "Repeated video drawing. Change selection or retake the shot.",
    )
    for i, r in enumerate(items):
        if i + 1 < len(items) or project["actions"][a].get("loop"):
            r["next_mae"] = compare(drawings[r["key"]], drawings[items[(i + 1) % len(items)]["key"]])[
                "mae"
            ]
    review = {}
    if project["actions"][a].get("loop"):
        review["seam"] = loops.inspect(items, drawings, [r["next_mae"] for r in items])
    fresh(dest)
    for r in items:
        target = dest / (r["key"] + ".png")
        drawings[r["key"]].save(target)
        r["sha256"] = sha(target)
    write(
        dest / "take.json",
        {
            "action": a,
            **review,
            "job": job["name"],
            "source": job["source"],
            "frames": items,
            "video": project["actions"][a]["video"],
            "selection": indices,
            "origin": video[0]["origin"],
            "length": job["length"],
            "guides": job["guides"],
            "prompt": (run / "prompt.txt").read_text(encoding="utf-8").strip(),
        },
    )
    return items
