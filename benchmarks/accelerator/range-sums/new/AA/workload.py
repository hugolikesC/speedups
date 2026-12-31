"""Count rendered frames for alternative timeline trims with a freeze frame."""


def generate(seed, n):
    # Select a playback preset independently of the source clip length.
    preset, lead = divmod(seed, 3)
    preset, extra = divmod(preset, 3)
    _, duration = divmod(preset, 9)
    before = 1 + lead
    after = before + 1 + extra
    hold = 12 + 3 * duration

    last, marker, first = ("var", 0), ("var", 1), ("var", 2)
    approach = ("*", before, ("-", marker, first))
    follow = ("*", after, ("-", last, marker))
    frames = ("+", ("+", approach, follow), hold)
    return ((n,), (1, 1), (1, 0, 1)), frames


def direct(bounds, expr):
    (length,), (mark_base, mark_step), (start_base, _, start_step) = bounds
    _, moving, hold = expr
    _, approach, follow = moving
    before, after = approach[1], follow[1]
    total = 0
    for last in range(length):
        for marker in range(mark_base + mark_step * last):
            suffix = hold + after * (last - marker)
            for first in range(start_base + start_step * marker):
                total += before * (marker - first) + suffix
    return total
