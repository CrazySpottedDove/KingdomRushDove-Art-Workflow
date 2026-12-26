"""Read/write Dove KRAB v1 indices for single-page, unaliased sprite sheets."""

import math
import struct
from io import BytesIO

from .project import name, require

HEADER = struct.Struct("<4sBIH")
U16 = struct.Struct("<H")
FRAME = struct.Struct("<9Hf3H")


def _string(value):
    text = value.encode("ascii")
    return U16.pack(len(text)) + text


def encode(layout, texture):
    """Each page built by doveart has one texture and no aliases."""
    cells = layout["cells"]
    require(bool(cells), "Empty atlas index")
    result = bytearray(HEADER.pack(b"KRAB", 1, len(cells), 1))
    result.extend(_string(texture))
    for key in sorted(cells):
        result.extend(_string(name(key)))
        result.extend(
            FRAME.pack(
                1,
                *cells[key],
                *layout["page"],
                *layout["trim"][:2],
                layout["refScale"],
                *layout["size"],
                0,
            )
        )
    return bytes(result)


def verify(data, layout, texture):
    """Read back each field, reject missing, extra or mismatched frame records."""
    stream = BytesIO(data)

    def read(count):
        chunk = stream.read(count)
        require(len(chunk) == count, "Truncated atlas index")
        return chunk

    def u16():
        return int.from_bytes(read(2), "little")

    def string():
        return read(u16()).decode("ascii")

    require(read(5) == b"KRAB\x01", "Expected a KRAB v1 index")
    require(int.from_bytes(read(4), "little") == len(layout["cells"]), "Wrong frame count")
    require(u16() == 1 and string() == texture, "Wrong atlas texture")
    for key in sorted(layout["cells"]):
        require(string() == key and u16() == 1, f"Unexpected index entry for {key}")
        for expected in (layout["cells"][key], layout["page"], layout["trim"][:2]):
            require([u16() for _ in expected] == list(expected), f"Wrong rectangle for {key}")
        (scale,) = struct.unpack("<f", read(4))
        require(math.isclose(scale, layout["refScale"], rel_tol=1e-6), f"Wrong scale for {key}")
        require([u16(), u16()] == list(layout["size"]) and not u16(), f"Bad size or aliases for {key}")
    require(not stream.read(1), "Trailing data in atlas index")


def save(directory, layout, mobile=False):
    unit = name(layout["name"])
    texture = unit + (".astc" if mobile else ".dds")
    index = directory / (unit + (".abin" if mobile else ".bin"))
    require((directory / texture).is_file(), f"Missing texture: {texture}")
    with index.open("xb") as output:
        output.write(encode(layout, texture))
    verify(index.read_bytes(), layout, texture)
