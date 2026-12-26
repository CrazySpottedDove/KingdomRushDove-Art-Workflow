"""A shareable three-view proof sheet, using only validated atlas frames."""

from itertools import groupby
from math import ceil

from PIL import Image, ImageDraw, ImageFont

from .atlas import restore
from .project import FPS, require
from .release import check_page
from .start import VIEWS


def timings(clips):
    """Combine consecutive equal pictures and round cumulative time to GIF centiseconds."""
    orders = [c["order"] for c in clips]
    require(len({len(o) for o in orders}) == 1 and orders[0], "Use walks of the same logical duration")
    tick = 0
    for keys, group in groupby(zip(*orders, strict=True)):
        end = tick + sum(1 for _ in group)
        yield keys, 10 * (round(end * 100 / FPS) - round(tick * 100 / FPS))
        tick = end


def export(build, dest, font=None):
    require(not dest.exists(), "Use a new GIF filename")
    layout, page = check_page(build)
    actions = [spec[0] for spec in VIEWS.values()]
    require(all(a in layout["clips"] for a in actions), "Need side, front and back walk clips")
    clips = [layout["clips"][a] for a in actions]
    require(all(c.get("loop") for c in clips) and layout["fps"] == FPS, "Expected looping Dove walks")
    steps = list(timings(clips))
    drawings = {k: restore(page, layout, k) for keys, _ in steps for k in keys}
    ax, ay = layout["anchor"]
    sw, sh = layout["size"]
    foot = sw * ax, sh * (1 - ay)
    bounds = [im.getbbox() for im in drawings.values()]
    radius = max(max(foot[0] - l, r - foot[0]) for l, _, r, _ in bounds)
    above = max(foot[1] - t for _, t, _, _ in bounds)
    below = max(b - foot[1] for _, _, _, b in bounds)
    scale = layout["refScale"]
    zoom = min(2.78, 161 / max(1, radius), 277 / max(1, above), 17 / max(1, below))
    cell = max(170, ceil(radius * scale) + 8)
    baseline = 390 + max(83, ceil(above * scale) + 8)
    bottom = baseline + max(15, ceil(below * scale) + 8)
    width = 6 * cell + 60

    def face(size):
        return ImageFont.truetype(str(font), size) if font else ImageFont.load_default(size)

    big, small = face(22), face(18)
    title = layout["title"].replace(" · ", "    /    ") if font else layout["name"] + "    /    Walk"
    captions = [clip["title"] for clip in clips] if font else ["Side", "Front", "Back"]

    def place(canvas, image, factor, x, y):
        w, h = max(1, round(sw * factor)), max(1, round(sh * factor))
        src = image.resize((w, h), Image.Resampling.LANCZOS)
        canvas.paste(src, (round(x - w * ax), round(y - h * (1 - ay))), src.getchannel("A"))

    frames = []
    for i, (keys, _) in enumerate(steps, 1):
        frame = Image.new("RGB", (width, bottom + 62), "#191e31")
        draw = ImageDraw.Draw(frame)
        draw.text((30, 32), title, font=big, fill="#e8edff", anchor="lm")
        speed = "原速" if font else "1x"
        draw.text(
            (width - 30, 32),
            f"{speed}    ·    {i:02d} / {len(steps):02d}",
            font=small,
            fill="#9df4d4",
            anchor="rm",
        )
        for col, key in enumerate(keys):
            x = 18 + cell + col * (2 * cell + 12)
            frame.paste("#adb3c6", (x - cell, 66, x + cell, 378))
            frame.paste("#c8cede", (x - cell, 390, x + cell, bottom))
            place(frame, drawings[key], zoom, x, 354)
            place(frame, drawings[key], scale, x, baseline)
            draw.text((x, bottom + 29), captions[col], font=small, fill="#e8edff", anchor="mm")
        frames.append(frame)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as out:
        frames[0].save(
            out,
            format="GIF",
            save_all=True,
            append_images=frames[1:],
            loop=0,
            disposal=2,
            duration=[ms for _, ms in steps],
        )
