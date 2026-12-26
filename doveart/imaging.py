"""Plate preparation, chroma extraction and full-canvas registration for small Dove sprites."""

import math

import numpy as np
from PIL import Image
from scipy import ndimage

from .project import check_image, image, require, under


def rgba(rgb, alpha):
    out = np.concatenate((rgb, alpha[..., None] * 255), axis=-1)
    out = np.rint(out).clip(0, 255).astype(np.uint8)
    out[out[..., 3] == 0] = 0
    return Image.fromarray(out)


def remove_shadow(src, bg):
    """Undo the original over-composite to avoid two overlapping shadows."""
    src, bg = (a.astype(np.float32) for a in (src, bg))
    a = src[..., 3] / 255
    b = bg[..., 3] / 255
    f = ((a - b) / (1 - b)).clip(0, 1)
    fg = src[..., :3] * a[..., None] - bg[..., :3] * (b * (1 - f))[..., None]
    return rgba(fg / np.maximum(f[..., None], 1 / 255), f)


def shot_canvas(boxes, scale, dimensions, anchor):
    lo, hi = boxes[:, :2].min(0), boxes[:, 2:].max(0)
    grid = 32 // math.gcd(32, scale)
    size = np.ceil((hi - lo + 24) / grid).astype(int) * grid
    start = ((lo + hi - size) // 2).clip(0, np.asarray(dimensions) - size)
    w, h = map(int, size)
    x, y = map(int, start)
    if not (0 <= x <= dimensions[0] - w and 0 <= y <= dimensions[1] - h):
        raise ValueError("Unusable crop")
    return {
        "rect": [x, y, w, h],
        "scale": scale,
        "width": w * scale,
        "height": h * scale,
        "anchor": [dimensions[0] * anchor[0] - x, dimensions[1] * (1 - anchor[1]) - y],
    }


def plate(body, framing, key="green"):
    x, y, w, h = framing["rect"]
    im = body.crop((x, y, x + w, y + h))
    # Enlarge the transparent source before flattening against the key colour.
    im = im.resize((framing["width"], framing["height"]), Image.Resampling.BICUBIC)
    return Image.alpha_composite(
        Image.new("RGBA", im.size, ((0, 255, 0, 255) if key == "green" else (0, 0, 255, 255))), im
    ).convert("RGB")


def matte(frame, canvas, violet=False, *, size, key="green"):
    """Estimate the green plate from this frame and unmix it in premultiplied RGB."""
    x, y, w, h = canvas["rect"]
    if frame.size != (canvas["width"], canvas["height"]):
        raise ValueError("Unexpected input dimensions")
    rgb = np.array(frame.convert("RGB"), dtype=np.float32)
    if key == "blue":
        rgb = rgb[..., [0, 2, 1]]
    border = np.concatenate((rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]))
    plate = np.median(border, axis=0)
    chroma = plate[1] - max(plate[0], plate[2])
    if chroma < 105:
        raise ValueError(f"Missing chroma plate ({plate})")
    excess = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    # Measured G - max(R, B) on the opaque mint skin is at most 7/255.
    alpha = 1 - np.clip((excess - 7) / (chroma - 7), 0, 1)
    if violet:
        # The translucent slash has G ≈ R - 0.31(B-R). A key calibrated only
        # on the mint skin mistakes violet under the green plate for cyan.
        # Estimate its coverage only near observed violet pixels in this video.
        r, g, b = rgb.transpose(2, 0, 1)
        dr = (b - plate[2]) - (r - plate[0])
        seed = (dr > 25) & (b > g + 23) & (b > 126)
        # The faint tip can be farther from the bright arc than the ink
        # border. Follow contiguous high blue/red ratios into its fade.
        tail = ndimage.binary_propagation(seed, mask=(dr > 0.42 * r + 6))
        near = ndimage.maximum_filter(seed, 8 * canvas["scale"] + 1)
        near |= ndimage.maximum_filter(tail, canvas["scale"] + 1)
        edge = ndimage.maximum_filter(alpha < 0.70, 2 * canvas["scale"] + 1)
        blend = np.clip((dr - r * 0.12 - 1) / (r * 0.17 + 3), 0, 1) * near * edge
        strength = plate[1] - plate[0] + 0.31 * (plate[2] - plate[0])
        arc = np.clip(1 - (g - r + 0.31 * (b - r)) / strength, 0, 1)
        alpha += blend * (arc - alpha)
    alpha *= np.clip((alpha - 0.045) / 0.09, 0, 1)
    labels, n = ndimage.label(alpha > 0, np.ones((3, 3)))
    mass = np.bincount(labels.ravel(), weights=alpha.ravel(), minlength=n + 1)
    peaks = ndimage.maximum(alpha, labels, np.arange(n + 1))
    keep = (peaks > 0.32) & (mass > 0.25 * canvas["scale"] ** 2)
    keep[0] = False
    alpha[~keep[labels]] = 0
    color = (rgb - plate * (1 - alpha[..., None])) / np.maximum(alpha[..., None], 1 / 255)
    color[..., 1] = np.minimum(color[..., 1], np.maximum(color[..., 0], color[..., 2]) + 7)
    if key == "blue":
        color = color[..., [0, 2, 1]]
        plate = plate[[0, 2, 1]]
    body = rgba(color, alpha)
    if not body.getbbox():
        raise ValueError("No subject left after keying")
    edge = np.concatenate((alpha[0], alpha[-1], alpha[:, 0], alpha[:, -1]))
    meta = {
        "plate": plate.astype(int).tolist(),
        "edge_pixels": int((edge > 0.1).sum()),
        "parts": int(keep.sum()),
    }
    # All frames return to the same original full-size canvas and ground plane.
    small = np.array(body.resize((w, h), Image.Resampling.LANCZOS))
    small[small[..., 3] < 5] = 0
    full = Image.new("RGBA", size)
    full.paste(Image.fromarray(small), (x, y))
    return full, meta


def despill(body):
    """Optional spill correction for green-screen H3 clips, before restoring the clean shadow.

    Derived from the 6× side, front and back walking guides. On their translucent
    contours H3 adds ~8/255 green and loses ~7/255 blue. Opaque highlights instead
    lose 2–3 levels across the three channels. Never fit an individual frame.
    """
    small = np.asarray(body, dtype=np.float32).copy()
    valid = small[..., 3] > 0
    rgb, a = small[valid, :3], small[valid, 3]
    bright = np.maximum(rgb[:, 0], rgb[:, 2])
    dark = ((115 - bright) / 60).clip(0, 1)
    edge = ((254 - a) / 28).clip(0, 1)
    thin = ((170 - a) / 125).clip(0, 1)
    rgb[:, 0] += 2 + dark + edge * (6 * thin - 1)
    rgb[:, 1] += 2.5 - 5.5 * dark - edge * (7 - 5 * thin)
    rgb[:, 2] += 3 - 1.5 * dark + edge * (2 + 11 * thin)
    rgb[:, 1] = np.minimum(rgb[:, 1], np.maximum(rgb[:, 0], rgb[:, 2]) + 7)
    small[valid, :3] = rgb
    small[valid, 3] = a - edge * (a / 24)
    return Image.fromarray(np.rint(small).clip(0, 255).astype(np.uint8))


def compare(a, b):
    """Pixel errors on both dark and light backgrounds, within the occupied region."""
    aa = np.asarray(a, dtype=np.float32) / 255
    bb = np.asarray(b, dtype=np.float32) / 255
    mask = (aa[..., 3] > 0.05) | (bb[..., 3] > 0.05)
    if not mask.any():  # Faint effects can be entirely below the usual noise floor.
        mask = (aa[..., 3] > 0) | (bb[..., 3] > 0)
        if not mask.any():
            return {"mae": 0.0, "iou": 1.0}
    aa, bb = aa[mask], bb[mask]
    da = aa[:, 3:] - bb[:, 3:]
    dc = aa[:, :3] * aa[:, 3:] - bb[:, :3] * bb[:, 3:]
    mae = (np.abs(dc) + np.abs(dc - da)).mean() * 127.5
    iou = np.minimum(aa[:, 3], bb[:, 3]).sum() / max(np.maximum(aa[:, 3], bb[:, 3]).sum(), 1e-6)
    return {"mae": round(float(mae), 3), "iou": round(float(iou), 4)}


def background(project, root, pose):
    file = project.get("shadows", {}).get(pose)
    if not file:
        return None
    shadow = image(under(root, file))
    require(
        shadow.mode == "RGBA"
        and shadow.size == tuple(project["size"])
        and shadow.getchannel("A").getextrema()[1] < 255,
        f"Invalid shadow for {pose}",
    )
    return shadow


def isolate(project, root, pose, im):
    layer = background(project, root, pose)
    if layer is None:
        return im
    return remove_shadow(np.asarray(im), np.asarray(layer))


def recover(project, root, action, index, raw, canvas):
    clip = project["actions"][action]
    video = clip["video"]
    key = video.get("key", "green")
    body, meta = matte(raw, canvas, video.get("violet_fx", False), size=tuple(project["size"]), key=key)
    require(meta["edge_pixels"] == 0, "Character touches the edge of the video")
    if video.get("grade") == "despill":
        body = despill(body)
    reference = clip.get("reference", [])
    pose = reference[index] if reference else video.get("shadow")
    layer = background(project, root, pose)
    if layer is not None:
        if video.get("clip_shadow"):
            alpha = np.asarray(image(under(root, project["poses"][pose])))[:, :, 3]
            clipped = np.array(layer)
            clipped[clipped[:, :, 3] > alpha] = 0
            layer = Image.fromarray(clipped)
        body = Image.alpha_composite(layer, body)
    check_image(body, project["size"])
    meta["bbox"] = body.getbbox()
    return body, meta


def canvas_for(project, root, action, poses):
    clip = project["actions"][action]
    video = clip["video"]
    key = video.get("key", "green")
    require(key in ("blue", "green"), "Use green or blue")
    require(video.get("grade") in (None, "despill"), "Unknown grade")
    require(
        key == "green" or not (video.get("grade") or video.get("violet_fx")),
        "Edge color correction and violet FX require green",
    )
    keys = dict.fromkeys([p for _, p in video["guides"]] + clip.get("reference", []))
    bodies = {k: isolate(project, root, k, poses[k]) for k in keys}
    for k, body in bodies.items():
        pixels = np.asarray(body).astype(int)
        r, g, b, a = pixels.transpose(2, 0, 1)
        chroma = g - np.maximum(r, b) if key == "green" else b - np.maximum(r, g)
        opaque = chroma[a > 190]
        if opaque.size and (opaque > 80).mean() > 0.025:
            raise ValueError(f"{k} contains too much {key} for clean keying, change the screen color")
    size = project["size"]
    scale = video["scale"]
    if "rect" in video:
        x, y, w, h = video["rect"]
        require(
            0 <= x < x + w <= size[0]
            and 0 <= y < y + h <= size[1]
            and w * scale % 32 == h * scale % 32 == 0,
            "Video rectangle must fit and scale to multiples of 32",
        )
        ax, ay = project["anchor"]
        canvas = {
            "rect": [x, y, w, h],
            "scale": scale,
            "width": w * scale,
            "height": h * scale,
            "anchor": [size[0] * ax - x, size[1] * (1 - ay) - y],
        }
    else:
        boxes = np.array([b.getbbox() for b in bodies.values()])
        canvas = shot_canvas(boxes, scale, size, project["anchor"])
    x, y, w, h = canvas["rect"]
    for pose, body in bodies.items():
        l, t, r, b = body.getbbox()
        require(x < l < r < x + w and y < t < b < y + h, f"Video crop clips {pose}")
    require(max(canvas["width"], canvas["height"]) <= 4096, "Check video resolution")
    return canvas, bodies
