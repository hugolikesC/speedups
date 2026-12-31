"""Zero starts with phase-dependent translations."""


def cases():
    # A large first delivery must not appear when the horizon is empty.
    first = ((1, 0, 1_000_000), (0, 1, -1_000_000))
    second = ((1, 0, -2), (0, 1, 9))
    yield "untouched", (0, 0), (first, second), 0

    # These translations cancel over each period, leaving only a prefix.
    daily = tuple(((1, 0, 0, x), (0, 1, 0, y), (0, 0, 1, z))
                  for x, y, z in ((7, -5, 9), (-10, 11, 7), (3, -6, -16)))
    yield "washout", (0, 0, 0), daily, 254

    # The linear shears are inverses. The two offsets sum to zero but
    # the first one must pass through the second shear.
    push = ((1, 3, 5), (0, 1, -7))
    pull = ((1, -3, -5), (0, 1, 7))
    yield "shears", (0, 0), (push, pull), 198

    # Fifteen consecutive zero states precede the first delivery.
    forward = ((1, 1, 0), (0, 1, 0))
    reverse = ((1, -1, 0), (0, 1, 0))
    load = ((1, 0, 7), (0, 1, -3))
    yield "late", (0, 0), (forward, reverse) * 7 + (forward, load), 255

    # Exact signed growth, ending just before the next negative scale.
    yield "amplify", (0,), (((1024, 37),), ((-32, -37),)), 251

    # The reset discards everything before it, including prior offsets.
    twist = ((0, 1, 0, 5), (0, 0, 1, -4), (1, 0, 0, 3))
    reset = ((0, 0, 0, -9), (0, 0, 0, 2), (0, 0, 0, 11))
    mix = ((1, 1, 0, -2), (0, -1, 1, -3), (1, 0, 0, 1))
    yield "reset", (0, 0, 0), (twist, reset, mix), 64

    # Simultaneous cyclic transfers with a different delivery on each phase.
    credit = ((1, 0, 0, -4), (0, 1, 0, 7), (0, 0, 1, 1))
    rotated = ((0, 1, 0, 2), (0, 0, 1, -5), (1, 0, 0, 3))
    yield "rotation", (0, 0, 0), (rotated, credit), 101

    # One delivery station on a 16-position belt. The previous final
    # position feeds the first station on that very stroke.
    def belt(delivery):
        rows = []
        for i in range(16):
            weights = [0] * 16
            weights[i - 1] = 1
            rows.append(tuple(weights) + (delivery if i == 0 else 0,))
        return tuple(rows)

    yield "carousel", (0,) * 16, (belt(3), belt(-5), belt(7)), 245
