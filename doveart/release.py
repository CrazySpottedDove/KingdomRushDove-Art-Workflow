"""Staging only. Never install or modify the user's plugin or game tree."""

import math
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from . import binary, loops
from .atlas import animation_lua, restore
from .project import fresh, image, name, natural, read, require, sequence, sha, under, write


def check_page(build):
    manifest = read(build / "manifest.json")
    unit = name(manifest["name"])
    path = under(build, unit + ".png")
    require(manifest["image"] == path.name and sha(path) == manifest["sha256"], "Changed page")
    page = image(path)
    require(
        page.mode == "RGBA" and list(page.size) == manifest["page"] and max(page.size) <= 4096,
        "Unexpected page size or mode",
    )
    require(
        all(natural(v) and v <= 4096 for v in manifest["size"]) and len(manifest["size"]) == 2,
        "Invalid source size",
    )
    require(0 < manifest["refScale"] <= 16, "Invalid scale")
    for key, cell in manifest["cells"].items():
        require(all(natural(n, 0) for n in cell + manifest["trim"]), "Invalid crop")
        src = image(under(build, f"frames/{name(key)}.png"))
        require(
            src.mode == "RGBA"
            and src.size == tuple(manifest["size"])
            and src.tobytes() == restore(page, manifest, key).tobytes(),
            f"Drawing mismatch for {key}",
        )
    return manifest, page


def validate_decoded(page, decoded, manifest):
    require(decoded.mode == "RGBA" and decoded.size == page.size, "Unexpected decoded texture")
    array = np.asarray(decoded)
    require(array[:3, :3].min() > 248, "Engine white texels missing")
    errors = []
    for key, (x, y, w, h) in manifest["cells"].items():
        block = array[y : y + h, x : x + w]
        require(block[:, :, 3].max() > 0, f"Opaque content lost: {key}")
        src = np.asarray(page.crop((x, y, x + w, y + h))).astype(float)
        a = src[:, :, 3] / 255.0
        b = block[:, :, 3] / 255.0
        delta = np.abs(src[:, :, :3] * a[:, :, None] - block[:, :, :3] * b[:, :, None]).mean(axis=2)
        error = (delta + 255 * np.abs(a - b)) / 2
        errors.append(float(error.sum() / max(1, np.maximum(a, b).sum())))
    return {"mean": round(sum(errors) / len(errors), 3), "max": round(max(errors), 3)}


def compress(page, manifest, src, dest, block, tmp):
    base = manifest["name"]
    dds = dest / (base + ".dds")
    astc = dest / (base + ".astc")
    page.save(dds, pixel_format="DXT5")
    with dds.open("rb") as f:
        header = f.read(128)
    require(
        header[:4] == b"DDS "
        and header[84:88] == b"DXT5"
        and struct.unpack_from("<II", header, 12) == page.size[::-1]
        and dds.stat().st_size == 128 + 16 * math.ceil(page.width / 4) * math.ceil(page.height / 4),
        "Invalid BC3",
    )
    desktop = validate_decoded(page, image(dds), manifest)
    stats = {
        "name": base,
        "count": len(manifest["cells"]),
        "page": list(page.size),
        "bc3_error": desktop,
    }
    if block is None:
        return stats
    subprocess.run(
        ["astcenc", "-cl", str(src), str(astc), block, "-thorough", "-j", "4", "-silent"], check=True
    )
    with astc.open("rb") as f:
        header = f.read(16)
    b = int(block[0])
    dims = [int.from_bytes(header[i : i + 3], "little") for i in (7, 10, 13)]
    require(
        header[:4] == bytes.fromhex("13aba15c")
        and header[4:7] == bytes([b, b, 1])
        and dims == [*page.size, 1]
        and astc.stat().st_size == 16 + 16 * math.ceil(page.width / b) * math.ceil(page.height / b),
        "Invalid ASTC",
    )
    decoded = tmp / (base + "-decoded.png")
    subprocess.run(["astcenc", "-dl", str(astc), str(decoded), "-j", "4", "-silent"], check=True)
    mobile = validate_decoded(page, image(decoded), manifest)
    return {**stats, "astc_error": mobile}


def pages(build):
    sources = [(build, *check_page(build))]
    if sources[0][1].get("effects"):
        layers = under(build, "effects")
        sources.append((layers, *check_page(layers)))
    return sources


def check_loops(sources):
    """Recompute from the packed pixels, including builds predating seam reports."""
    reports = {}
    for _, manifest, page in sources:
        for action, clip in manifest["clips"].items():
            if not clip.get("loop"):
                continue
            rows = clip["frames"]
            require(
                rows and all(natural(r["ticks"]) and r["ticks"] <= 3600 for r in rows),
                f"Bad timing for {action}",
            )
            require(sequence(rows) == clip["order"], f"Playback order mismatch for {action}")
            require(clip["animation"] not in reports, "Duplicate animation")
            drawings = {key: restore(page, manifest, key) for key in dict.fromkeys(clip["order"])}
            reports[clip["animation"]] = loops.inspect(rows, drawings)
    return reports


def stage(build, dest, block="8x8", *, allow_loop_warnings=False):
    require(block in (None, "4x4", "8x8"), "Unsupported ASTC block")
    if block is not None:
        require(shutil.which("astcenc"), "Install astcenc for Android or use --desktop-only")
    build, dest = Path(build).resolve(), Path(dest).resolve()
    require(not dest.is_relative_to(build), "Stage outside the build")
    require(not dest.exists(), "Use an empty new destination")
    sources = pages(build)
    tables = [m for _, m, _ in sources]
    require(len({m["name"] for m in tables}) == len(tables), "Repeated atlas name")
    lua = animation_lua(*tables)
    require((build / "animations.lua").read_text(encoding="utf-8") == lua, "Changed animation table")
    reports = check_loops(sources)
    flagged = [loops.summary(a, r) for a, r in reports.items() if r["warnings"]]
    if flagged and not allow_loop_warnings:
        raise ValueError(
            "\n".join(flagged) + "\nReview index.html before using --allow-loop-warnings."
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    stats = []
    with tempfile.TemporaryDirectory(dir=dest.parent) as work:
        tmp = Path(work)
        root = fresh(tmp / "package")
        target = fresh(root / "assets/images")
        write(fresh(root / "data") / "animations.lua", lua)
        for folder, manifest, page in sources:
            stats.append(compress(page, manifest, folder / manifest["image"], target, block, tmp))
            binary.save(target, manifest)
            if block is not None:
                binary.save(target, manifest, mobile=True)
        report = {
            "astc": block,
            "loops": reports,
            "atlases": stats,
            "sha256": {
                p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob("*")) if p.is_file()
            },
        }
        write(root / "checks.json", report)
        require(not dest.exists(), "Stage destination appeared during compilation")
        root.rename(dest)
    return dest / "checks.json"
