"""Review the actual transition between the last and first game drawings."""

from statistics import median

import numpy as np

from .imaging import compare
from .project import require


def center(image):
    """Opacity-weighted screen position in the shared, untrimmed sprite canvas."""
    alpha = np.asarray(image.getchannel("A"), dtype=np.float64)
    mass = alpha.sum()
    require(mass > 0, "Cannot measure a fully transparent loop drawing")
    x = alpha.sum(axis=0) @ np.arange(image.width)
    y = alpha.sum(axis=1) @ np.arange(image.height)
    return np.array([x, y]) / mass


def inspect(rows, drawings, errors=None):
    """Compare the wrap with the rest of this clip. Holds belong to the outgoing drawing."""
    images = [drawings[row["key"]] for row in rows]
    if errors is None:
        errors = [compare(a, b)["mae"] for a, b in zip(images, images[1:] + images[:1])]
    ticks = np.array([row["ticks"] for row in rows])
    positions = np.array([center(im) for im in images])
    steps = np.roll(positions, -1, axis=0) - positions
    velocity = steps / ticks[:, None]
    speed = np.linalg.norm(velocity, axis=1)
    # A change of direction can be abrupt even at constant scalar speed.
    turns = np.linalg.norm(velocity - np.roll(velocity, 1, axis=0), axis=1)
    seam_turn = max(turns[-1], turns[0])
    baseline = median(errors[:-1]) if len(rows) > 1 else 0
    rate = np.asarray(errors) / ticks
    warnings = []
    if errors[-1] == 0 and max(errors) > 0:
        warnings.append("重复首画")
    if len(rows) >= 4:
        # Floors suppress near-static raster noise. Neither end of the seam is
        # included in the reference distribution for changes in velocity.
        typical = median(rate[:-1])
        if errors[-1] > max(4, 2 * baseline):
            warnings.append("画面跳变")
        elif errors[-1] > 4 and rate[-1] > 2 * typical:
            warnings.append("画面变化过快")
        if errors[-1] > 0 and typical > 1 and rate[-1] < 0.2 * typical:
            warnings.append("接缝停顿")
        distance = np.linalg.norm(steps, axis=1)
        if distance[-1] > max(1, 2 * median(distance[:-1])):
            warnings.append("重心位置跳变")
        if speed[-1] > max(0.25, 2 * median(speed[:-1])):
            warnings.append("重心移动过快")
        inner = turns[1:-1]
        if seam_turn > max(0.25, 2 * median(inner), max(inner)):
            warnings.append("重心速度或方向突变")

    return {
        "mae": errors[-1],
        "median_mae": round(baseline, 3),
        "ratio": round(errors[-1] / baseline, 3) if baseline else None,
        "offset_px": steps[-1].round(4).tolist(),
        "velocity_px_per_tick": velocity.take([-2, -1, 0], axis=0, mode="wrap").round(4).tolist(),
        "velocity_change": round(float(seam_turn), 4),
        "warnings": warnings,
    }


def summary(action, report):
    ratio = report["ratio"]
    relative = f"{ratio:.2f}×" if ratio is not None else "无基准"
    dx, dy = report["offset_px"]
    warning = "  请复核 " + "、".join(report["warnings"]) if report["warnings"] else ""
    return (
        f"{action}  末张 → 首张  MAE {report['mae']:.2f} ({relative})  "
        f"重心位移 ({dx:+.2f}, {dy:+.2f}) px  "
        f"速度变化 {report['velocity_change']:.2f} px/帧{warning}"
    )
