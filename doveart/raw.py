"""Deliver every recorded frame without matting, retiming or selecting a take."""

import hashlib
import json
import subprocess
import tempfile
import zipfile
from fractions import Fraction
from pathlib import Path

from .h3 import check_job, check_video
from .project import read, require, sha, write


def original_names(folder, origin, n):
    if origin == "manual":
        return [f"{i:04}.png" for i in range(n)]
    outputs = read(folder / "history.json")["outputs"].values()
    names = [item["filename"] for out in outputs for item in out.get("images", [])]
    require(
        len(names) == len(set(names)) == n
        and all(
            Path(k).name == k and "\\" not in k and ":" not in k and k.endswith(".png") for k in names
        ),
        "Invalid decoder output names",
    )
    return names


def encode_preview(folder, out, job):
    fps = job["fps"]
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-n",
            "-framerate",
            str(fps),
            "-start_number",
            "0",
            "-i",
            str(folder / "frames" / "%04d.png"),
            "-frames:v",
            str(job["length"]),
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-crf",
            "14",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
    )
    report = subprocess.check_output(
        ["ffprobe", "-v", "error", "-of", "json", "-show_streams", "-count_frames", str(out)]
    )
    (stream,) = json.loads(report)["streams"]
    require(
        stream["codec_type"] == "video"
        and int(stream["nb_read_frames"]) == job["length"]
        and Fraction(stream["avg_frame_rate"]) == fps
        and all(stream[k] == job["canvas"][k] for k in ("width", "height")),
        "Review video mismatch",
    )


def export(project, root, run, dest, mp4=False):
    job, _ = check_job(project, root, run)
    records = check_video(run, job)
    n = len(records)
    origin = records[0]["origin"]
    names = original_names(run, origin, n)
    require(not dest.exists(), "Choose a new directory for the raw export")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "export"
        folder.mkdir()
        archive = folder / (job["name"] + ".zip")
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_STORED) as z:
            for i, filename in enumerate(names):
                z.write(run / "frames" / f"{i:04}.png", job["name"] + "/" + filename)
        with zipfile.ZipFile(archive) as z:
            for item, row in zip(z.infolist(), records, strict=True):
                with z.open(item) as blob:
                    require(
                        hashlib.file_digest(blob, "sha256").hexdigest() == row["sha256"],
                        "Archived frame differs from decoder output",
                    )
        if mp4:
            encode_preview(run, folder / (job["name"] + ".mp4"), job)
        write(
            folder / "raw.json",
            {
                "origin": origin,
                "fps": job["fps"],
                "canvas": job["canvas"],
                "sha256": {p.name: sha(p) for p in sorted(folder.iterdir())},
                "frames": [{**item, "filename": key} for key, item in zip(names, records, strict=True)],
            },
        )
        require(not dest.exists(), "Destination already in use")
        folder.rename(dest)
    return n
