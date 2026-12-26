"""Standalone local comparison, even with file:// and no network."""

import base64
import io
import json
from pathlib import Path

from .project import write


def embedded(page):
    buf = io.BytesIO()
    page.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def preview(dest, current, base, alt=None, overlay=None):
    header = current[1]
    data = {
        k: header[k] for k in ("title", "image", "size", "anchor", "refScale", "fps", "clips", "start")
    }
    data["layers"] = {}
    data["alts"] = alt[1]["clips"] if alt else {}
    bounds = []
    for version, layer in [("current", current), ("base", base), ("other", alt), ("effects", overlay)]:
        if layer is None:
            continue
        page, layout = layer
        if version == "effects":
            data["effects"] = layout["clips"]
        x = {k: layout.get(k, header.get(k)) for k in ("trim", "size", "anchor", "cells", "refScale")}
        if version == "base" and not any(c.get("job") for c in data["clips"].values()):
            continue
        x["url"] = embedded(page)
        data["layers"][version] = x
        l, t, r, b = x["trim"]
        w, h = x["size"]
        ax, ay = x["anchor"]
        scale = x["refScale"] / header["refScale"]
        bounds.append(
            (
                (l - w * ax) * scale,
                (t - h * (1 - ay)) * scale,
                (w * (1 - ax) - r) * scale,
                (h * ay - b) * scale,
            )
        )
        xs, ys, rx, by = zip(*bounds)
        key = "fxBounds" if version == "effects" else "bounds"
        data[key] = [min(xs), min(ys), max(rx) - min(xs), max(by) - min(ys)]
    template = Path(__file__).with_name("player.html").read_text(encoding="utf-8")
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if template.count("/*PLAYER_DATA*/ null") != 1:
        raise ValueError("Missing data placeholder in player.html")
    write(dest, template.replace("/*PLAYER_DATA*/ null", encoded.replace("<", "\\u003c")))
