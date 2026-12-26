"""Native MiniMax H3 FL2VA graphs. All inference and data movement stays on loopback."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
import urllib.error
import urllib.request
from pathlib import Path

from .imaging import canvas_for, plate
from .project import (
    VIDEO_FPS,
    fresh,
    image,
    label,
    name,
    poses_for,
    read,
    require,
    rows,
    sha,
    under,
    write,
)

HERE = Path(__file__).resolve().parent
WEIGHTS = {
    Path(p).parent.name: (Path(p), h)
    for h, p in (line.split() for line in (HERE / "models.sha256").read_text().splitlines())
}


def home():
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return Path(os.environ.get("DOVE_H3_HOME", cache / "kingdomrushdove-art/h3")).resolve()


def output_dir(job):
    return Path("doveart") / name(job["name"])


def api(url, obj=None):
    port = int(os.environ.get("H3_PORT", "8813"))
    host = f"http://127.0.0.1:{port}/api/"
    http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    data = json.dumps(obj).encode() if obj is not None else None
    req = urllib.request.Request(host + url, data=data, headers={"Content-Type": "application/json"})
    try:
        with http.open(req, timeout=60) as res:
            return json.load(res)
    except urllib.error.HTTPError as ex:
        raise RuntimeError(ex.read().decode(errors="replace")[:1800]) from ex


def graph(job, prompt):
    g = {}

    def node(kind, **inputs):
        num = str(len(g) + 1)
        g[num] = {"class_type": kind, "inputs": inputs}
        return [num, 0]

    unet = node("UNETLoader", unet_name=WEIGHTS["diffusion_models"][0].name, weight_dtype="default")
    if job["strength"]:
        unet = node(
            "LoraLoaderModelOnly",
            model=unet,
            lora_name=WEIGHTS["loras"][0].name,
            strength_model=job["strength"],
        )
    clip = node(
        "CLIPLoader",
        clip_name=WEIGHTS["text_encoders"][0].name,
        type="minimax",
        device=job["text_device"],
    )
    vae = node("VAELoader", vae_name=WEIGHTS["vae"][0].name)
    inputs = {key: node("LoadImage", image=info["file"]) for key, info in job["inputs"].items()}
    pts = job["guides"]
    pos = node(
        "MiniMaxH3ImageToVideo",
        clip=clip,
        vae=vae,
        prompt=prompt,
        width=job["canvas"]["width"],
        height=job["canvas"]["height"],
        length=job["length"],
        first_frame=inputs[pts[0][1]],
        last_frame=inputs[pts[-1][1]],
    )
    lat = [pos[0], 1]
    # Only the first and last images enter Qwen. Internal poses condition the video VAE.
    for frame, key in pts[1:-1]:
        pos = node(
            "MiniMaxH3AddGuide", positive=pos, vae=vae, latent=lat, image=inputs[key], frame_idx=frame
        )
    guider = node("BasicGuider", model=unet, conditioning=pos)
    sigmas = node("BasicScheduler", model=unet, scheduler="simple", steps=job["steps"], denoise=1.0)
    sampler = node("KSamplerSelect", sampler_name="res_multistep")
    noise = node("RandomNoise", noise_seed=job["seed"])
    result = node(
        "SamplerCustomAdvanced",
        noise=noise,
        guider=guider,
        sampler=sampler,
        sigmas=sigmas,
        latent_image=lat,
    )
    # This node unpacks just the video element of the joint latent. No audio is decoded.
    frames = node("VAEDecode", samples=result, vae=vae)
    node("SaveImage", images=frames, filename_prefix=f"{output_dir(job)}/clip")
    return g


def prompt(project, action):
    clip = project["actions"][action]
    video = clip["video"]
    seconds = f"{video['length'] / VIDEO_FPS:.2f}"
    key = video.get("key", "green")
    look = label(video.get("look", project["look"]))
    motion = label(video["motion"]).replace("{duration}", seconds)
    if "prompt_template" in project:
        return label(project["prompt_template"]).format(
            look=look, motion=motion, duration=seconds, key=key
        )
    return (
        "How the reference pictures align with the target video — Picture 1 (from Shot 1) "
        "aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) "
        f"aligns with the {seconds}-second mark of the target video.\n\n"
        "integrated_multimodal_description: [Shot 1] A locked-off full-body shot of a single "
        "hand-inked 2D fantasy game sprite with clean dark outlines and flat cel shading. "
        f"{look} {motion} The full silhouette stays in the frame "
        f"at a constant scale. The background is completely uniform saturated chroma-key {key} "
        "from edge to edge, without a ground line, cast shadow, other figures or text. "
        "The light and camera remain fixed.\n\noverall_soundscape: Silence.\n\nnon_diegetic_music: N/A"
    )


def fingerprint(project, root, action):
    clip = project["actions"][action]
    keys = {k for n, k in clip["video"]["guides"]}
    keys.update(clip.get("reference", []))
    keys.update(clip.get("locks", {}).values())
    if "shadow" in clip["video"]:
        keys.add(clip["video"]["shadow"])
    fields = {
        k: v for k, v in project.items() if k not in ("poses", "actions", "shadows", "storyboards")
    }
    fields["clip"] = clip
    fields["images"] = {k: sha(under(root, project["poses"][k])) for k in keys if k in project["poses"]}
    fields["shadows"] = {
        k: sha(under(root, v)) for k, v in project.get("shadows", {}).items() if k in keys
    }
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()


def plan_data(project, root, action, dest):
    video = project["actions"][action]["video"]
    poses = poses_for(project, root)
    canvas, bodies = canvas_for(project, root, action, poses)
    text = prompt(project, action)
    steps = video.get("steps", 4)
    job = {
        "name": name(dest.name),
        "action": action,
        "length": video["length"],
        "fps": VIDEO_FPS,
        "steps": steps,
        "strength": 1.0 if steps == 4 else 0.0,
        "seed": video["seed"],
        "text_device": "default",
        "canvas": canvas,
        "guides": video["guides"],
        "inputs": {},
        "exposures": rows(project, action),
        "source": fingerprint(project, root, action),
    }
    return job, text, bodies


def prepare(project, root, action, dest):
    """Write a reproducible API graph with its reference plates. No GPU required."""
    job, text, bodies = plan_data(project, root, action, dest)
    video = project["actions"][action]["video"]
    canvas = job["canvas"]
    fresh(dest)
    for key in dict.fromkeys(pose for _, pose in job["guides"]):
        file = output_dir(job) / (name(key) + ".png")
        path = dest / "input" / file
        path.parent.mkdir(parents=True, exist_ok=True)
        plate(bodies[key], canvas, video.get("key", "green")).save(path)
        job["inputs"][key] = {"file": file.as_posix(), "sha256": sha(path)}
    write(dest / "job.json", job)
    write(dest / "prompt.txt", text)
    write(dest / "api.json", graph(job, text))
    return job


def verify_models(job):
    for kind, (rel, expected) in WEIGHTS.items():
        if kind == "loras" and not job["strength"]:
            continue
        file = home() / rel
        require(file.is_file() and not Path(str(file) + ".aria2").exists(), f"Incomplete weight: {rel}")
        stat = file.stat()
        marker = home() / "logs" / (file.name + ".verified")
        stamp = f"{expected} {stat.st_size} {stat.st_mtime_ns} {stat.st_ctime_ns}"
        if not marker.is_file() or marker.read_text().strip() != stamp:
            require(sha(file) == expected, f"Wrong weight: {file}")
            marker.parent.mkdir(parents=True, exist_ok=True)
            write(marker, stamp)


def check_job(project, root, folder):
    job = read(folder / "job.json")
    action = job["action"]
    require(
        job["source"] == fingerprint(project, root, action)
        and job["exposures"] == rows(project, action),
        "Project or referenced artwork changed. Plan a new run.",
    )
    require(job["name"] == folder.name, "Keep the original run directory name")
    planned, _, bodies = plan_data(project, root, action, folder)
    require({**job, "inputs": {}} == planned, "Job settings changed after planning")
    require(
        list(job["inputs"]) == list(dict.fromkeys(pose for _, pose in planned["guides"])),
        "Unexpected set or order of input images",
    )
    text = (folder / "prompt.txt").read_text(encoding="utf-8").strip()
    require(text == prompt(project, action), "Prompt changed. Edit the project and plan a fresh run.")
    expected = graph(job, text)
    require(read(folder / "api.json") == expected, "The workflow changed after planning")
    for key, info in job["inputs"].items():
        file = output_dir(job) / (name(key) + ".png")
        require(
            file.as_posix() == info["file"] and sha(folder / "input" / file) == info["sha256"],
            f"Changed plate {key}",
        )
        expected_plate = plate(
            bodies[key], planned["canvas"], project["actions"][action]["video"].get("key", "green")
        )
        actual = image(folder / "input" / file)
        require(
            actual.mode == "RGB"
            and actual.size == expected_plate.size
            and actual.tobytes() == expected_plate.tobytes(),
            f"Plate does not match artwork: {key}",
        )
    return job, expected


def check_video(folder, job):
    listing = read(folder / "video.json")
    require(len(listing) == job["length"], "Truncated video")
    origin = listing[0]["origin"]
    require(
        origin in ("manual", "comfy_history") and all(item["origin"] == origin for item in listing),
        "Inconsistent frame origin",
    )
    if origin == "comfy_history":
        history = read(folder / "history.json")
        require(
            history["status"]["completed"]
            and history["status"]["status_str"] == "success"
            and history["prompt"][1] == (folder / "prompt_id.txt").read_text().strip()
            and history["prompt"][2] == read(folder / "api.json"),
            "Inconsistent ComfyUI history",
        )
    for i, entry in enumerate(listing):
        file = folder / "frames" / f"{i:04d}.png"
        require(sha(file) == entry["sha256"] and i == entry["frame"], f"Changed frame {i}")
    return listing


def record(folder, job, paths, origin):
    require(len(paths) == job["length"], "Decoded frame count does not match the plan")
    dest = folder / "frames"
    dest.mkdir(exist_ok=True)
    result = []
    for i, src in enumerate(paths):
        with image(src) as frame:
            require(
                frame.size == (job["canvas"]["width"], job["canvas"]["height"]),
                f"Unexpected canvas for frame {i}",
            )
        target = dest / f"{i:04d}.png"
        if target.exists():
            require(sha(target) == sha(src), f"Conflicting frame {target}")
        else:
            with target.open("xb") as f, src.open("rb") as stream:
                shutil.copyfileobj(stream, f)
        result.append({"frame": i, "sha256": sha(target), "origin": origin})
    write(folder / "video.json", result)
    return result


def ingest(project, root, folder, src):
    """Import a folder of consecutive zero-padded PNG files from a manual run."""
    import re

    job, _ = check_job(project, root, folder)
    require(
        not (folder / "prompt_id.txt").exists() and not (folder / "video.json").exists(),
        "Run already submitted or imported",
    )
    paths = sorted(src.glob("*.png"))
    groups = [re.fullmatch(r"(.*?)([0-9]+)(_?)\.png", p.name) for p in paths]
    require(
        groups and all(groups) and len({(m[1], len(m[2]), m[3]) for m in groups}) == 1,
        "Use a single sequence such as clip_00001_.png",
    )
    require(
        [int(m[2]) for m in groups] == list(range(int(groups[0][2]), int(groups[0][2]) + len(paths))),
        "Missing or misordered frames",
    )
    return record(folder, job, paths, "manual")


def render(project, root, folder, timeout):
    job, payload = check_job(project, root, folder)
    if (folder / "video.json").exists():
        return check_video(folder, job)
    pid_file = folder / "prompt_id.txt"
    if pid_file.exists():
        import uuid

        pid = str(uuid.UUID(pid_file.read_text().strip()))
    else:
        verify_models(job)
        api("system_stats")
        target = under(home() / "input", output_dir(job))
        out = under(home() / "output", output_dir(job))
        require(not out.exists(), f"Output name used before: {out}. Choose a new run name.")
        target.mkdir(parents=True, exist_ok=True)
        for key, info in job["inputs"].items():
            dst = target / (key + ".png")
            if not dst.exists():
                with dst.open("xb") as f, (folder / "input" / info["file"]).open("rb") as stream:
                    shutil.copyfileobj(stream, f)
            require(sha(dst) == info["sha256"], f"Name collision on server: {dst}")
        pid = api("prompt", {"prompt": payload})["prompt_id"]
        write(pid_file, pid)
    print(f"ComfyUI job {pid}", flush=True)
    start = time.monotonic()
    missing_since = None
    while time.monotonic() - start < timeout:
        history = api("history/" + pid).get(pid)
        if history:
            break
        # A run can finish between our two requests. Wait for a sustained absence.
        queue = api("queue")
        if any(
            item[1] == pid
            for group in ("queue_running", "queue_pending")
            for item in queue.get(group, [])
        ):
            missing_since = None
        elif missing_since is None:
            missing_since = time.monotonic()
        elif time.monotonic() - missing_since >= 15:
            raise RuntimeError("Job missing from queue and history. Check the local server logs.")
        time.sleep(3)
    else:
        raise TimeoutError("Local wait timed out. Resume the same run after checking the server.")
    write(folder / "history.json", history)
    require(
        history["status"]["completed"] and history["status"]["status_str"] == "success",
        f"ComfyUI execution failed. See {folder}/history.json",
    )
    require(
        history["prompt"][1] == pid and history["prompt"][2] == payload, "Unexpected graph in history"
    )
    saved = [p for out in history["outputs"].values() for p in out.get("images", [])]
    paths = []
    for obj in saved:
        require(
            obj["subfolder"] == output_dir(job).as_posix() and obj["type"] == "output",
            "Unexpected output path",
        )
        paths.append(under(home() / "output", Path(obj["subfolder"]) / obj["filename"]))
    require(len(set(paths)) == len(paths), "Duplicate output paths")
    return record(folder, job, paths, "comfy_history")
