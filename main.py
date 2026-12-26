#!/usr/bin/env python3
"""A Monument to Nothing Happening.

Entry for make.fun's "Proud Cat, Obvious Crime Scene: Wordless Picture
Contest": a ginger cat sits bolt upright like a statue, chin high and
eyes serenely half closed, one paw resting on the terracotta flowerpot
it has just knocked over. Soil arcs across the floor; a single sprout
stands upright in the spill like a trophy. No caption needed.

Running this file validates the bundled picture against the contest
gate -- a whole JPEG, exactly 1024 by 1024, at most 1 MiB -- then
delivers it to /output/entry.png and reads the delivered copy back to
prove every byte survived the trip.
"""

import hashlib
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
PICTURE = os.path.join(BASE, "artwork.jpg")
DESTINATION = "/output/entry.png"
GATE_BYTES = 1048576
GATE_EDGE = 1024
FRAME_KINDS = frozenset((0xC0, 0xC1, 0xC2))


def picture_dimensions(blob):
    """Walk the JPEG segment list and report the frame size."""
    if len(blob) < 4 or blob[0] != 0xFF or blob[1] != 0xD8:
        raise ValueError("artwork.jpg does not start like a JPEG")
    if blob[-2:] != b"\xff\xd9":
        raise ValueError("artwork.jpg is cut short: no end-of-image marker")
    cursor = 2
    while cursor + 3 < len(blob):
        if blob[cursor] != 0xFF:
            raise ValueError("lost the JPEG segment trail at %d" % cursor)
        kind = blob[cursor + 1]
        if kind == 0xD9:
            break
        if kind in FRAME_KINDS:
            height = int.from_bytes(blob[cursor + 5:cursor + 7], "big")
            width = int.from_bytes(blob[cursor + 7:cursor + 9], "big")
            return width, height
        seg_len = int.from_bytes(blob[cursor + 2:cursor + 4], "big")
        if seg_len < 2:
            raise ValueError("a JPEG segment claims length %d" % seg_len)
        cursor += 2 + seg_len
    raise ValueError("no frame header inside artwork.jpg")


def checked_picture():
    """Read the artwork and hold it against every gate rule."""
    with open(PICTURE, "rb") as handle:
        blob = handle.read()
    if not blob:
        raise SystemExit("artwork.jpg is empty; the cat denies everything")
    if len(blob) > GATE_BYTES:
        raise SystemExit("picture is %d bytes, gate allows %d"
                         % (len(blob), GATE_BYTES))
    width, height = picture_dimensions(blob)
    if (width, height) != (GATE_EDGE, GATE_EDGE):
        raise SystemExit("picture is %dx%d, gate wants 1024x1024"
                         % (width, height))
    return blob, width, height


def deliver(blob):
    """Write via a sibling temp file so the entry never lands half-done."""
    folder = os.path.dirname(DESTINATION)
    os.makedirs(folder, exist_ok=True)
    staging = os.path.join(folder, ".entry-staging")
    with open(staging, "wb") as out:
        out.write(blob)
        out.flush()
        os.fsync(out.fileno())
    os.replace(staging, DESTINATION)
    with open(DESTINATION, "rb") as back:
        landed = back.read()
    if hashlib.sha256(landed).digest() != hashlib.sha256(blob).digest():
        raise SystemExit("delivered copy differs from the artwork")


def main():
    blob, width, height = checked_picture()
    deliver(blob)
    print("entry written to %s (%dx%d, %d bytes, sha256 %s)"
          % (DESTINATION, width, height, len(blob),
             hashlib.sha256(blob).hexdigest()[:16]))
    print("the sprout survived; so did the cat's dignity")
    return 0


if __name__ == "__main__":
    sys.exit(main())
