"""Combine registered transparent PNGs without moving, resampling or drawing parts."""

import argparse
from pathlib import Path

from PIL import Image


def load(path, size=None, mask=False):
    with Image.open(path) as src:
        if src.format != "PNG" or getattr(src, "is_animated", False):
            raise ValueError(f"{path}: expected one still PNG")
        if size is not None and src.size != size:
            raise ValueError(f"{path}: {src.size} does not match canvas {size}")
        if mask:
            if src.mode not in ("1", "L") or "transparency" in src.info:
                raise ValueError(f"{path}: expected a grayscale mask without alpha")
            result = src.convert("L")
            bins = result.histogram()
            if not (bins[0] and bins[255]) or any(bins[1:255]):
                raise ValueError(f"{path}: use both black (keep) and white (replace) only")
            return result
        if src.mode != "RGBA":
            raise ValueError(f"{path}: expected RGBA, got {src.mode}")
        return src.copy()


def stack(paths):
    result = load(paths[0])
    for path in paths[1:]:
        result = Image.alpha_composite(result, load(path, result.size))
    return result


def patch(original, candidate, mask):
    base = load(original)
    new = load(candidate, base.size)
    edit = load(mask, base.size, mask=True)
    # Replace even transparent pixels so the old silhouette cannot show through.
    return Image.composite(new, base, edit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    layers = commands.add_parser("stack", help="Composite registered layers back to front")
    layers.add_argument("output", type=Path)
    layers.add_argument("layers", nargs="+", type=Path)
    replace = commands.add_parser("patch", help="Replace RGBA only where the mask is white")
    for name in ("output", "original", "candidate", "mask"):
        replace.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png":
        parser.error("output must be a new .png file")
    try:
        if args.mode == "stack":
            if len(args.layers) < 2:
                parser.error("stack requires at least two layers")
            result = stack(args.layers)
        else:
            result = patch(args.original, args.candidate, args.mask)
        with args.output.open("xb") as out:
            result.save(out, format="PNG")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
