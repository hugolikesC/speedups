"""Aggregate column imbalance for every excerpt and internal paragraph break."""

from random import Random


def generate(seed, n):
    """Choose a type style and build one fixed-size three-index formula."""
    rng = Random(seed)
    line = rng.randint(15, 22)
    space = rng.randint(2, 7)
    lines = rng.randint(2, 5)
    extra = rng.randint(1, 3)
    heading = rng.randint(16, 42)
    wide = lines * line + space
    narrow = (lines + extra) * line + space

    last = ("var", 0)
    cut = ("var", 1)
    first = ("var", 2)
    left_count = ("+", ("-", cut, first), 1)
    right_count = ("-", last, cut)
    left_height = ("+", heading, ("*", wide, left_count))
    right_height = ("*", narrow, right_count)
    gap = ("-", left_height, right_height)
    return ((n,), (0, 1), (1, 0, 1)), ("*", gap, gap)


def direct(bounds, expr):
    """Visit each legal excerpt and split once, updating heights in pixels."""
    (length,), (base, stride), (initial, outer, inner) = bounds
    _, left_height, right_height = expr[1]
    heading = left_height[1]
    wide = left_height[2][1]
    narrow = right_height[1]
    move_break = wide + narrow
    total = 0
    for last in range(length):
        # With the break after paragraph zero, only that paragraph is left.
        full_gap = heading + wide - narrow * last
        starts = initial + outer * last
        for cut in range(base + stride * last):
            gap = full_gap
            for _ in range(starts + inner * cut):
                total += gap * gap
                gap -= wide
            # Moving the break right transfers one paragraph between columns.
            full_gap += move_break
    return total
