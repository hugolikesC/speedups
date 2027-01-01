"""Measure the total length of label leaders in a synthetic chart, in pixels.

Each column x has two caption anchors on parallel rising guides. Screen
coordinates increase downward from a baseline at zero. The guides use
1/64 pixel units. Floor division by the text row pitch in those units
snaps each anchor to the top edge of its row, including above the baseline.

Captions in one row share a label and a single leader from the baseline.
Captions in different rows each need a leader. Each leader has a vertical
stem to its row and a fixed horizontal arm. The chart can extend without
clipping. Length counts every stroke drawn, including overlapping parts.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    pitch = rng.randint(12, 24)
    row = 64 * pitch
    start = -rng.randrange(row, 5 * row)
    rise = rng.randint(row // 4, row // 3)
    gap = rng.randint(3 * row // 8, 5 * row // 8)
    arm = rng.randint(4, 14)

    # The anchors split when the lower guide's remainder is below gap.
    # Each remainder interval is wider than one step and at most 5/8 of
    # a row wide. A step of at least 1/4 row limits a run to three columns.
    lower = (-rise, start, row)
    upper = (-rise, start - gap, row)

    # The lower stem spans -y rows. When split, the upper spans 1-y.
    shared = (arm, 0, -pitch, 0, 0, 0, 0, 0, 0, 0)
    split = (2 * arm + pitch, 0, -2 * pitch, 0, 0, 0, 0, 0, 0, 0)
    return n, lower, "==", upper, shared, split


def direct(n, left, rel, right, yes, no):
    """Accumulate one or two leader lengths for each pair of captions."""
    assert rel == "=="
    a, b, d = left
    p, q, r = right
    shared_arm, shared_step = yes[0], yes[2]
    split_base, split_step = no[0], no[2]
    length = 0
    for x in range(n):
        y = (a*x + b) // d
        z = (p*x + q) // r
        if y == z:
            length += shared_arm + shared_step*y
        else:
            length += split_base + split_step*y
    return length
