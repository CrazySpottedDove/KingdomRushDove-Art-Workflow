"""Exercise the full public example offline, without a GPU or installed model weights."""

import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageChops

from doveart import atlas, binary, h3, loops, release, start, take, walk
from doveart import project as p
from doveart.cli import scale_value, starter
from scripts import lock_layers

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/starbook"
SIDE = "walkingRightLeft"
BACK = "walkingUp"


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.project = p.validate(p.read(EXAMPLE / "character.json"))

    def subset(self):
        obj = self.project
        obj["storyboards"] = {SIDE: obj["storyboards"][SIDE]}
        obj["actions"] = {SIDE: obj["actions"][SIDE]}
        clip = obj["actions"][SIDE]
        clip["numbers"] = [2, 3, 4, 5]
        clip["ticks"] = [6] * 4
        keys = [k for _, k in obj["storyboards"][SIDE]]
        clip["video"].update(
            length=22, scale=2, guides=[[t, k] for t, k in zip([0, 5, 10, 16, 21], keys + keys[:1])]
        )
        obj["poses"] = {k: obj["poses"][k] for k in keys}
        return p.validate(obj), keys

    def test_split_fit_does_not_overwrite(self):
        obj = starter("test_unit", "Costume description")
        keys = list(obj["poses"])
        p.validate(obj)
        cuts = self.work / "cells"
        board = EXAMPLE / "boards/side.png"
        p.split(board, cuts, 2, keys)
        with self.assertRaises(FileExistsError):
            p.split(board, cuts, 2, keys)
        for pose, key in zip(keys, self.project["poses"]):
            dest = self.work / obj["poses"][pose]
            src = cuts / (pose + ".png")
            p.normalize(
                src, dest, self.project["size"], self.project["anchor"], scale=92 / 496, offset=(3, 0)
            )
            self.assertEqual(
                p.image(dest).tobytes(), p.image(EXAMPLE / self.project["poses"][key]).tobytes()
            )
            with self.assertRaises(FileExistsError):
                p.normalize(src, dest, obj["size"], obj["anchor"], height=80)

    def test_start_from_text_and_register_three_boards(self):
        new = p.validate(start.starter("hero", "A white-haired mage.", three_views=True))
        root = p.fresh(self.work / "art project")
        start.write_briefs(root, new)
        prompts = root / "prompts"
        self.assertEqual({f.stem for f in prompts.iterdir()}, {"master", "side", "front", "back"})
        for path in prompts.iterdir():
            self.assertIn(new["look"], path.read_text())
        self.assertIn("both planted feet", (prompts / "master.txt").read_text())
        for view, (action, *_) in start.VIEWS.items():
            self.assertIn("supporting foot", (prompts / (view + ".txt")).read_text())
            self.assertIn("cancel forward travel", new["actions"][action]["video"]["motion"])
        for view, height, dx in [("side", 496, 3), ("front", 529, 5), ("back", 553, -6)]:
            board = EXAMPLE / "boards" / (view + ".png")
            sizing = {"height": 92} if view == "side" else {"scale": scale_value(f"92/{height}")}
            scale = start.register(new, root, view, board, **sizing, offset=(dx, 0))
            self.assertAlmostEqual(scale, 92 / height)
            with self.assertRaisesRegex(ValueError, "already exists"):
                start.register(new, root, view, board, height=92)
        for key, rel in new["poses"].items():
            self.assertEqual(
                p.image(root / rel).tobytes(),
                p.image(EXAMPLE / self.project["poses"][key]).tobytes(),
                key,
            )
        for action in new["actions"]:
            run = root / "jobs" / action
            h3.prepare(new, root, action, run)
            h3.check_job(new, root, run)

    def test_replay_public_result_and_stage_desktop(self):
        src = EXAMPLE / "result"
        dest = self.work / "replay"
        manifest, page = release.check_page(src)
        atlas.build(self.project, EXAMPLE, dest, replay=src)
        layout, rebuilt = release.check_page(dest)
        self.assertEqual(page.tobytes(), rebuilt.tobytes())
        for attr in ("cells", "clips", "page", "anchor", "trim"):
            self.assertEqual(layout[attr], manifest[attr])
        self.assertEqual(len(layout["cells"]), 36)
        self.assertEqual(len(atlas.takes_for(self.project, EXAMPLE, [], replay=dest)), 3)
        for fn in ("animations.lua", self.project["name"] + ".lua"):
            self.assertEqual((src / fn).read_bytes(), (dest / fn).read_bytes())
        desktop = self.work / "desktop"
        report = p.read(release.stage(dest, desktop, block=None))
        self.assertIsNone(report["astc"])
        self.assertEqual(len(report["loops"]), 3)
        for clip in layout["clips"].values():
            seam = report["loops"][clip["animation"]]
            self.assertEqual(clip["seam"], seam)
            self.assertFalse(seam["warnings"])
        for key, digest in report["sha256"].items():
            self.assertEqual(p.sha(desktop / key), digest)
        png = desktop / "assets/images"
        name = layout["name"]
        binary.verify((png / (name + ".bin")).read_bytes(), layout, name + ".dds")
        self.assertFalse((png / (name + ".astc")).exists())
        with Image.open(EXAMPLE / "walk.gif") as gif:
            self.assertEqual(gif.n_frames, 12)
            self.assertEqual(
                sum((gif.seek(i), gif.info["duration"])[1] for i in range(gif.n_frames)), 800
            )

    def test_loop_motion_and_exposures(self):
        pose = p.image(EXAMPLE / "art/side_right_contact.png")

        def inspect(xs, last_ticks=1):
            # Translate the same fixture to isolate timing and direction from changes of pose.
            frames = {i: ImageChops.offset(pose, x, 0) for i, x in enumerate(xs)}
            items = [{"key": i, "ticks": 1} for i in frames]
            items[-1]["ticks"] = last_ticks
            return loops.inspect(items, frames)

        still = inspect([0])
        self.assertIsNone(still["ratio"])
        self.assertFalse(still["warnings"])
        self.assertIn("重复首画", inspect([0, 1, 2, 0])["warnings"])
        jump = inspect([0, 1, 2, 3, 4, 5])
        self.assertIn("画面跳变", jump["warnings"])
        self.assertIn("重心位置跳变", jump["warnings"])
        turn = inspect([0, 1, 2, 2, 1, 0, -1, -1, 0, 1])
        self.assertAlmostEqual(turn["ratio"], 1.0)
        self.assertIn("重心速度或方向突变", turn["warnings"])
        slow = inspect([0, 1, 2, 1, 0, -1], last_ticks=8)
        self.assertIn("接缝停顿", slow["warnings"])
        self.assertEqual(slow["velocity_px_per_tick"][1], [0.125, 0])

    def test_release_rechecks_seam_without_trusting_cached_report(self):
        obj, keys = self.subset()
        obj.pop("storyboards")
        obj["actions"] = {
            "walk": dict(numbers=[1, 2, 3, 4], ticks=[2] * 4, source=keys[:3] + keys[:1], loop=True),
            "once": dict(reuse="walk", loop=False),
        }
        folder, output = self.work / "bad", self.work / "package"
        layout = atlas.build(p.validate(obj), EXAMPLE, folder)
        self.assertNotIn("seam", layout["clips"]["once"])
        layout["clips"]["walk"].pop("seam")
        p.write(folder / "manifest.json", layout)
        with self.assertRaisesRegex(ValueError, "重复首画"):
            release.stage(folder, output, None)
        self.assertFalse(output.exists())
        result = p.read(release.stage(folder, output, None, allow_loop_warnings=True))
        self.assertEqual(len(result["loops"]), 1)
        self.assertIn("重复首画", next(iter(result["loops"].values()))["warnings"])

    def test_walk_gif_uses_dove_timing(self):
        dest = self.work / "walk.gif"
        walk.export(EXAMPLE / "result", dest)
        with Image.open(dest) as gif:
            self.assertEqual(gif.n_frames, 12)
            self.assertEqual(gif.info["loop"], 0)
            self.assertEqual(
                [(gif.seek(i), gif.info["duration"])[1] for i in range(12)], [70, 60, 70] * 4
            )
        with self.assertRaises(ValueError):
            walk.export(EXAMPLE / "result", dest)
        hold = [{"order": ["a", "a", "a", "b"]}, {"order": ["c", "d", "d", "d"]}]
        self.assertEqual([ms for _, ms in walk.timings(hold)], [30, 70, 30])
        with self.assertRaisesRegex(ValueError, "duration"):
            list(walk.timings(hold + [{"order": ["e"]}]))

    def test_replay_rejects_damaged_frames_or_wrong_project(self):
        src = EXAMPLE / "result"
        archive = self.work / "selected"
        shutil.copytree(src / "frames", archive / "frames")
        shutil.copyfile(src / "takes.json", archive / "takes.json")
        self.project["actions"][BACK]["video"]["seed"] += 1
        with self.assertRaisesRegex(ValueError, "Take no longer matches"):
            atlas.build(self.project, EXAMPLE, self.work / "first", replay=archive)
        self.project["actions"][BACK]["video"]["seed"] -= 1
        next((archive / "frames").glob("*.png")).write_bytes(b"incomplete")
        dest = self.work / "second"
        with self.assertRaisesRegex(ValueError, "Changed drawing"):
            atlas.build(self.project, EXAMPLE, dest, replay=archive)
        self.assertFalse(dest.exists())

    def test_krab_index_bytes_and_invalid_records(self):
        layout = {
            "cells": {"a": [1, 2, 3, 4]},
            "page": [32, 64],
            "trim": [5, 6, 3, 4],
            "size": [16, 16],
            "refScale": 0.5,
        }
        expected = bytes.fromhex(
            "4b524142 01 01000000 0100 0500 612e646473 0100 61 0100 "
            "0100 0200 0300 0400 2000 4000 0500 0600 0000003f 1000 1000 0000"
        )
        self.assertEqual(binary.encode(layout, "a.dds"), expected)
        binary.verify(expected, layout, "a.dds")
        for invalid in (
            expected[:-1],
            expected + b"x",
            expected.replace(b"a.dds", b"b.dds"),
            expected[:4] + bytes([2]) + expected[5:],
            expected[:-2] + bytes([1, 0]),
        ):
            with self.assertRaises(ValueError):
                binary.verify(invalid, layout, "a.dds")

    def test_boards_match_all_registered_guides(self):
        obj = self.project
        for view, height, dx in [("side", 496, 3), ("front", 529, 5), ("back", 553, -6)]:
            with self.subTest(view=view):
                keys = [
                    view + "_" + k for k in ("right_contact", "left_pass", "left_contact", "right_pass")
                ]
                cut = self.work / view
                p.split(EXAMPLE / "boards" / (view + ".png"), cut, 2, keys)
                for key in keys:
                    src = cut / (key + ".png")
                    dst = self.work / (key + ".png")
                    p.normalize(src, dst, obj["size"], obj["anchor"], scale=92 / height, offset=(dx, 0))
                    self.assertEqual(
                        p.image(dst).tobytes(), p.image(EXAMPLE / obj["poses"][key]).tobytes(), key
                    )

    def test_independent_effect_timing_and_packing(self):
        obj, keys = self.subset()
        obj.pop("storyboards")
        local = self.work / "actor"
        shutil.copytree(EXAMPLE / "art", local / "art")
        obj["actions"] = {
            "walk": {"numbers": [1, 2, 3, 4], "ticks": [2, 2, 2, 2], "source": keys, "effect": "layer"}
        }
        fx = {
            **obj,
            "name": "test_fx",
            "ref_scale": 0.6,
            "actions": {"layer": {"numbers": [1, 2], "ticks": [3, 4], "source": keys[:2]}},
        }
        obj["effects"] = "fx.json"
        p.write(local / "fx.json", fx)
        with self.assertRaises(ValueError):
            atlas.check_effects(obj, local)
        fx["actions"]["layer"]["ticks"] = [3, 5]
        p.write(local / "fx.json", fx)
        dest = self.work / "layers"
        atlas.build(p.validate(obj), local, dest)
        manifest, _ = release.check_page(dest)
        fx_manifest, _ = release.check_page(dest / "effects")
        self.assertEqual(manifest["effects"], "effects/manifest.json")
        self.assertEqual(fx_manifest["refScale"], 0.6)
        self.assertEqual(len(fx_manifest["cells"]), 2)
        self.assertEqual(len(fx_manifest["clips"]["layer"]["order"]), 8)
        if shutil.which("luajit"):
            self.assertEqual(p.check_lua(fx, dest / "animations.lua"), 1)
            self.assertEqual(p.check_lua(obj, dest / "animations.lua"), 1)

    def test_public_project_is_only_three_directions(self):
        obj = self.project
        self.assertEqual(set(obj["actions"]), {SIDE, "walkingDown", BACK})
        board = {pose for poses in obj["storyboards"].values() for _, pose in poses}
        self.assertEqual(len(board), 12)
        self.assertEqual(set(obj["poses"]) - board, {"front_close_right", "front_close_left"})
        for a in obj["actions"]:
            self.assertEqual(len(p.sequence(p.rows(obj, a))), 24)
            run = self.work / a
            plan = h3.prepare(obj, EXAMPLE, a, run)
            job, graph = h3.check_job(obj, EXAMPLE, run)
            self.assertEqual(plan, job)
            self.assertEqual(job["guides"][0][1], job["guides"][-1][1])
            nodes = [node["class_type"] for node in graph.values()]
            self.assertEqual(nodes.count("MiniMaxH3AddGuide"), len(job["guides"]) - 2)
            self.assertEqual(nodes.count("MiniMaxH3ImageToVideo"), 1)
            self.assertEqual(nodes.count("SaveImage"), 1)
            self.assertIn("LoraLoaderModelOnly", nodes)
            self.assertNotIn("{duration}", h3.prompt(obj, a))
            self.assertEqual(job["canvas"]["width"] % 32, 0)
        self.assertIn("dragon tail", h3.prompt(obj, BACK))
        self.assertNotIn(obj["look"], h3.prompt(obj, BACK))

    def test_preview_is_only_the_drawn_poses(self):
        target = self.work / "poses.html"
        self.project["title"] = "</script><img src=x>"
        info = atlas.preview_poses(self.project, EXAMPLE, target)
        self.assertEqual(len(info["cells"]), 12)
        self.assertTrue(all(c["draft"] and len(c["frames"]) == 4 for c in info["clips"].values()))
        self.assertNotIn(self.project["title"], target.read_text())
        self.assertNotIn("/*PLAYER_DATA*/ null", target.read_text())
        with self.assertRaises(ValueError):
            atlas.preview_poses(self.project, EXAMPLE, target)

    def test_reject_invalid_project(self):
        for change in [
            {"start": "unknown"},
            {"anchor": [0.5, 1.1]},
            {"shadows": {"unknown": "oops.png"}},
            {"storyboards": {SIDE: [[1, "side_left_pass"]]}},
            {"fps": 24},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                p.validate({**self.project, **change})
        proj, keys = self.subset()
        clip = proj["actions"][SIDE]
        for change in [
            {"length": 23},
            {"motion": ""},
            {"seed": -1},
            {"guides": [[0, keys[0]], [21, keys[1]]]},
            {"shadow": "unknown"},
            {"guides": [[0, keys[0]], [0, keys[1]], [21, keys[0]]]},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                p.validate({**proj, "actions": {SIDE: {**clip, "video": {**clip["video"], **change}}}})
        for change in [
            {"hit": 3},
            {"reverse": True},
            {"velocity": [0]},
            {"numbers": [1, 1, 2, 3]},
            {"reuse": SIDE},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                p.validate({**proj, "actions": {SIDE: {**clip, **change}}})
        for bad in ("../escape", "/tmp/outside"):
            with self.assertRaises(ValueError):
                p.under(self.work, bad)
        with self.assertRaises(ValueError):
            p.name("folder/test")

    def test_changed_job_and_changed_art(self):
        obj, keys = self.subset()
        local = self.work / "sample"
        shutil.copytree(EXAMPLE / "art", local / "art")
        run = self.work / "test_job"
        job = h3.prepare(obj, local, SIDE, run)
        # Even a workflow rebuilt from a modified seed must fail against the actual project.
        modified = {**job, "seed": 1}
        p.write(run / "job.json", modified)
        p.write(run / "api.json", h3.graph(modified, h3.prompt(obj, SIDE)))
        with self.assertRaises(ValueError):
            h3.check_job(obj, local, run)
        p.write(run / "job.json", job)
        p.write(run / "api.json", h3.graph(job, h3.prompt(obj, SIDE)))
        first, second = list(job["inputs"].values())[:2]
        path = run / "input" / first["file"]
        shutil.copyfile(run / "input" / second["file"], path)
        first["sha256"] = p.sha(path)
        p.write(run / "job.json", job)
        with self.assertRaises(ValueError):
            h3.check_job(obj, local, run)
        shutil.copyfile(local / obj["poses"][keys[1]], local / obj["poses"][keys[0]])
        with self.assertRaises(ValueError):
            h3.check_job(obj, local, run)

    def test_originals_reverse_and_held_timing(self):
        obj, keys = self.subset()
        obj.pop("storyboards")
        obj["actions"] = {
            "base": {"source": keys, "numbers": [10, 11, 12, 13], "ticks": [1, 3, 2, 1], "hit": 4},
            "reverse": {"reuse": "base", "reverse": True},
        }
        page = self.work / "source"
        data = atlas.build(p.validate(obj), EXAMPLE, page)
        self.assertEqual(data["clips"]["reverse"]["order"], data["clips"]["base"]["order"][::-1])
        if shutil.which("luajit"):
            self.assertEqual(p.check_lua(obj, page / "animations.lua"), 2)
        manifest, png = release.check_page(page)
        self.assertEqual(manifest["page"], list(png.size))
        self.assertEqual(png.getpixel((0, 0)), (255,) * 4)
        self.assertTrue(all(x % 8 == y % 8 == 0 for x, y, _, _ in manifest["cells"].values()))
        self.assertEqual(len(data["cells"]), 4)

    def test_masks_preserve_rgba(self):
        obj, keys = self.subset()
        a, b = [EXAMPLE / obj["poses"][k] for k in keys[:2]]
        first, second = p.image(a), p.image(b)
        path = self.work / "mask.png"
        mask = second.getchannel("A").point(lambda x: 255 if x > 128 else 0)
        mask.save(path)
        self.assertEqual(
            lock_layers.patch(a, b, path).tobytes(), Image.composite(second, first, mask).tobytes()
        )
        self.assertEqual(
            lock_layers.stack([a, b]).tobytes(), Image.alpha_composite(first, second).tobytes()
        )
        second.getchannel("A").save(path)
        with self.assertRaises(ValueError):
            lock_layers.patch(a, b, path)

    def test_sequence_constraints(self):
        obj, keys = self.subset()
        for choices in [[1, 5, 5, 8], [1, 2, 8, 22], [0, 3, 2, 7], [1, 2, 3], [-1, 2, 4, 6]]:
            with self.assertRaises(ValueError):
                take.bind(obj, SIDE, choices, 22)
        obj["actions"][SIDE]["locks"] = {"2": keys[0]}
        rows = take.bind(obj, SIDE, [3, 6, 11], 22)
        self.assertEqual([r["frame"] for r in rows], [None, 3, 6, 11])
        self.assertEqual([r["tick"] for r in rows], [0, 6, 12, 18])

    def test_import_and_pack_without_inference(self):
        # Repeat only the four supplied plates as a file I/O fixture. Never ship the mock sequence.
        obj, _keys = self.subset()
        run = self.work / "manual"
        job = h3.prepare(obj, EXAMPLE, SIDE, run)
        folder = p.fresh(self.work / "png")
        paths = [run / "input" / v["file"] for v in job["inputs"].values()]
        for i in range(22):
            shutil.copyfile(paths[(i // 5) % 4], folder / f"clip_{i:05d}_.png")
        (folder / "clip_00003_.png").rename(folder / "clip_00022_.png")
        with self.assertRaises(ValueError):
            h3.ingest(obj, EXAMPLE, run, folder)
        (folder / "clip_00022_.png").rename(folder / "clip_00003_.png")
        listing = h3.ingest(obj, EXAMPLE, run, folder)
        self.assertEqual(len(listing), 22)
        with self.assertRaises(ValueError):
            h3.ingest(obj, EXAMPLE, run, folder)
        from doveart import raw

        bundle = self.work / "raw"
        self.assertEqual(raw.export(obj, EXAMPLE, run, bundle), 22)
        self.assertEqual(len(p.read(bundle / "raw.json")["frames"]), 22)
        with self.assertRaises(ValueError):
            raw.export(obj, EXAMPLE, run, bundle)
        take.contact(obj, EXAMPLE, run, self.work / "sheet.png")
        self.assertTrue((self.work / "sheet.png").is_file())
        with self.assertRaises(ValueError):
            take.sample(obj, EXAMPLE, run, self.work / "dup", [0, 1, 2, 3])
        selected = self.work / "chosen"
        take.sample(obj, EXAMPLE, run, selected, [0, 5, 10, 16])
        record = p.read(selected / "take.json")
        self.assertEqual(record["seam"]["mae"], record["frames"][-1]["next_mae"])
        dest = self.work / "build"
        layout = atlas.build(obj, EXAMPLE, dest, [selected])
        self.assertEqual(layout["clips"][SIDE]["origin"], "manual")
        self.assertTrue(layout["clips"][SIDE]["storyboard"])
        self.assertEqual(len(layout["cells"]), 4)
        release.check_page(dest)
        if shutil.which("luajit"):
            self.assertEqual(p.check_lua(obj, dest / "animations.lua"), 1)
        (run / "frames/0000.png").write_bytes(b"")
        with self.assertRaises(ValueError):
            h3.check_video(run, job)
        (selected / (next(iter(layout["cells"])) + ".png")).write_bytes(b"")
        with self.assertRaises(ValueError):
            atlas.build(obj, EXAMPLE, self.work / "invalid", [selected])
        (dest / layout["image"]).write_bytes(b"")
        with self.assertRaises(ValueError):
            release.check_page(dest)


if __name__ == "__main__":
    unittest.main()
