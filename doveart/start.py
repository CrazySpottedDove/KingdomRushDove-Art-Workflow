"""Start with a character brief, then register real transparent drawings as walk guides."""

from pathlib import Path
from tempfile import TemporaryDirectory

from .project import label, name, normalize, require, split, under, write

# Directions are always screen directions. Left/right feet belong to the character.
VIEWS = {
    "side": (
        "walkingRightLeft",
        "横向行走",
        [24, 0],
        "Stay in the same slightly elevated three-quarter view facing screen right. The character's right leg is nearest the viewer. The near heel lands first and the far foot passes behind it.",
    ),
    "front": (
        "walkingDown",
        "正面行走",
        [0, 22],
        "Face the viewer directly, walking toward the camera in place. The character's right foot appears on screen left. Keep both feet on separate tracks with the advancing foot a little lower.",
    ),
    "back": (
        "walkingUp",
        "背面行走",
        [0, -22],
        "Show the character entirely from behind, walking away in place. The character's right foot is on screen right. Preserve the back of the costume and objects. Keep the head facing away and show lifting heels, no face or front details.",
    ),
}
PHASES = ["right_contact", "left_pass", "left_contact", "right_pass"]
STYLE = (
    "Draw an original Kingdom Rush-style tiny in-game road unit, seen slightly from above. "
    "It must read at 65 pixels high. A compact silhouette about 2.2 heads tall, short limbs, "
    "a bold near-black outer contour thicker than sparse interior lines, flat saturated colors, "
    "one large crisp shadow per material. Leave the visible face a plain unmarked color plane "
    "under the forehead shadow with no eyes, brows, nose, mouth, dots or blush. Hands are small "
    "one-piece mittens without fingers. Preserve clothing lengths, layer order, footwear, props "
    "and anatomical attachment points. Distinguish legs by overlap and contours under the same "
    "light, never a dark stocking on one side. Real transparent RGBA PNG with clear margins. "
    "No floor, cast shadow, texture, lettering, scene, rules or grid."
)


def starter(unit, look, three_views=False):
    project = {
        "name": name(unit),
        "title": unit,
        "size": [192, 168] if three_views else [176, 168],
        "anchor": [0.5, 0.25] if three_views else [0.5, 0.23],
        "ref_scale": 0.7111111283,
        "look": label(look),
        "poses": {},
        "storyboards": {},
        "actions": {},
    }
    for i, (view, (action, title, speed, direction)) in enumerate(VIEWS.items()):
        if not three_views and i:
            break
        poses = (
            [view + "_" + phase for phase in PHASES]
            if three_views
            else ["contact", "pass_far", "opposite", "pass_near"]
        )
        project["poses"].update({key: f"art/{key}.png" for key in poses})
        project["storyboards"][action] = [[n * 6, key] for n, key in enumerate(poses)]
        start = 2 + i * 12
        project["actions"][action] = {
            "title": title,
            "numbers": list(range(start, start + 12)),
            "ticks": [2] * 12,
            "loop": True,
            "velocity": speed,
            "video": {
                "length": 39,
                "guides": [[t, key] for t, key in zip([0, 9, 19, 29, 38], poses + poses[:1])],
                "scale": 6,
                "seed": 319762 + i,
                "steps": 4,
                "motion": direction
                + " Complete one cycle of two short alternating steps in place over "
                "{duration} seconds. The right foot starts ahead. The left foot passes and plants "
                "halfway through, then the right foot lifts, passes and lands again. The body "
                "rises slightly at each pass. During stance the supporting foot travels back "
                "relative to the hips to cancel forward travel over the ground. Roll to toe-off "
                "before lifting. No skating or lateral drift. Maintain a fixed heading, a consistent costume "
                "silhouette and stable prop placement. Follow through softly and close the loop.",
            },
        }
    return project


def write_briefs(dest, project):
    prompts = dest / "prompts"
    prompts.mkdir()
    (dest / "boards").mkdir()
    identity = "Character brief: " + project["look"]
    write(
        prompts / "master.txt",
        "ONE full-body battle sprite in a neutral standing pose, facing screen right at a "
        "three-quarter angle. Balance the weight over both planted feet in a stable ready stance. "
        "No running lean or mid-stride pose. If an identity reference is provided, preserve its clothes, colors and props. "
        "Simplify its drawing to the battle scale.\n\n" + identity + "\n\n" + STYLE,
    )
    for view, (action, _, _, direction) in VIEWS.items():
        if action not in project["actions"]:
            continue
        write(
            prompts / (view + ".txt"),
            "Use the attached approved master as the identity reference. Produce FOUR distinct "
            "key poses of exactly the same unit on one square 2 by 2 sheet. Each equal cell "
            "contains one complete figure at the same scale and foot line. Wide transparent "
            "gutters between cells. No cropping. Keep all clothes and held objects consistent. "
            "Keep a grounded step with little change in hem height. Show the hips passing over "
            "the supporting foot before toe-off, with no sideways slip. Hair follows the head, "
            "a tail if present follows the hips with a distinct contour.\n\n"
            + identity
            + "\n\n"
            + direction
            + " Top left: right foot contacts, left toes push off. Top right: right foot supports, "
            "left toes pass underneath. Bottom left: left foot contacts, right toes push off. "
            "Bottom right: left foot supports, right toes pass underneath. Left and right name "
            "the character's own limbs. Use one fixed camera angle throughout.\n\n" + STYLE,
        )


def register(project, root, view, source, height=None, scale=None, offset=(0, 0)):
    action = VIEWS[view][0]
    require(action in project.get("storyboards", {}), f"No storyboard for {action}")
    keys = [k for _, k in project["storyboards"][action]]
    require(len(keys) == 4 and len(set(keys)) == 4, "Need four distinct walk poses in board order")
    targets = [under(root, project["poses"][k]) for k in keys]
    require(len(set(targets)) == 4, "Register each pose to a separate file")
    for path in targets:
        require(not path.exists(), f"Pose already exists: {path}")
    # Validate the entire board before creating a single registered frame.
    with TemporaryDirectory() as temp:
        cuts = Path(temp) / "cells"
        split(source, cuts, 2, keys)
        fitted = []
        for key in keys:
            item = Path(temp) / (key + ".png")
            scale = normalize(
                cuts / item.name,
                item,
                project["size"],
                project["anchor"],
                height=height if scale is None else None,
                scale=scale,
                offset=offset,
            )
            fitted.append(item.read_bytes())
    for target, data in zip(targets, fitted, strict=True):
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as f:
            f.write(data)
    return scale
