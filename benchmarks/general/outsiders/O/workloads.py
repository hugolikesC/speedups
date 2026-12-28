"""Find usable two-frame stereo tracks for particles in a flow tank."""

from random import Random


def label():
    return (
        "Find two-frame stereo tracks in full tank views",
        "Check short particle tracks in narrow sampling strips",
    )


def _spans(duration):
    """All arrival times for which at least one frame is in the burst."""
    return tuple(
        (1 << min(start + duration, 8)) - (1 << max(start, 0))
        for start in range(1 - duration, 8)
    )


def cases(seed):
    draw = Random(seed).random

    # Each camera has a clear view or loses a short run to an occlusion.
    obscured = tuple(255 ^ gap for d in (1, 2, 3) for gap in _spans(d))
    views = (255,) * len(obscured) + obscured

    def sample(pool, size):
        n = len(pool)
        return bytes(pool[int(draw() * n)] for _ in range(size))

    def burst(size, duration):
        cameras = tuple(sample(views, size) for _ in range(3))
        region = sample(_spans(duration), size)
        return ("meeting", None, cameras + (region,))

    full = tuple(burst(96 + int(80 * draw()), 6 + int(7 * draw())) for _ in range(5))
    strips = tuple(burst(4 + int(13 * draw()), 2 + int(3 * draw())) for _ in range(14))
    return {"ordinary": full, "adverse": strips}


def _starts(column):
    word = int.from_bytes(column, "little")
    return word & (word >> 1)


def _block(op, settings, columns):
    if op == "meeting":
        left, middle, right, region = columns
        size = len(region)
        # A shift can borrow the next particle's bit zero only at bit seven.
        valid = _starts(region) & int.from_bytes(b"\x7f" * size, "little")
        if not valid:
            return bytes(size)
        a, b, c = _starts(left), _starts(middle), _starts(right)
        # Start with camera A's vote. Flip it exactly when both others disagree.
        majority = a ^ ((a ^ b) & (a ^ c))
        return (valid & majority).to_bytes(size, "little")

    # The other operations can appear in a mixed request.
    if op == "switches":
        before, after = columns
        changes = int.from_bytes(before, "little") ^ int.from_bytes(after, "little")
        return changes.to_bytes(len(before), "little")
    if op == "stencil":
        return bytes(front if level >= settings else back
                     for back, front, level in zip(*columns))
    if op == "rate":
        base, step, zone, fees = settings
        return bytes(base + weight // step + zone * (distance // 32) + fees[service]
                     for weight, distance, service in zip(*columns))
    raise ValueError(op)


def special(payload):
    """Evaluate each input block independently and keep its exact byte width."""
    return tuple(_block(*block) for block in payload)
