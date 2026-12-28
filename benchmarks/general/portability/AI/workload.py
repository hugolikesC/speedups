"""Plan a product photo proof sheet from an immutable catalog snapshot."""

from random import Random


_IDLE = (0, 0, 0)
_WIDTH = 1600
_HEIGHT = 1200


def compute(row):
    """Return the action and the oriented proof rectangle for one frame."""
    if not row[2]:
        return _IDLE

    if row[7] == row[6]:
        action = 1  # Use the existing proof, even for an offline original.
    elif row[8]:
        action = 2  # Render a new proof.
    else:
        action = 3  # Reserve space for a missing original.

    w, h = row[3], row[4]
    if row[5] & 1:
        w, h = h, w
    if w > _WIDTH or h > _HEIGHT:
        if w * _HEIGHT >= h * _WIDTH:
            h = max(1, (h * _WIDTH + w // 2) // w)
            w = _WIDTH
        else:
            w = max(1, (w * _HEIGHT + h // 2) // h)
            h = _HEIGHT
    return action, w, h


def special(rows, requests):
    """One ordered pass, with a direct path past unselected frames."""
    return tuple([compute(row) if row[2] else _IDLE for row in rows])


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    picks = []
    all_frames = []
    for product in range(1, 33):
        chosen = pick(16)
        for frame in range(16):
            photo = len(picks) + 1
            width = 800 + pick(5201)
            height = 600 + pick(3401)
            turns = pick(4)
            revision = 1 + pick(6)
            proof = revision if pick(2) else pick(revision)
            local = int(pick(6) != 0)
            stars = 4 + pick(2) if frame == chosen else pick(5)
            metadata = (width, height, turns, revision, proof, local, stars)
            picks.append((photo, product, int(frame == chosen)) + metadata)
            all_frames.append((photo, product, 1) + metadata)

    return {
        "ordinary": (tuple(picks), ()),
        "adverse": (tuple(all_frames), ()),
    }
