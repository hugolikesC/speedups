"""Range aggregates on both sides of power-of-two boundaries."""

LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def _windows(n, step):
    # Each anchor gives a 3 by 3 grid and an empty query just after the anchor.
    for width, starts in (
        (16, (0,)),
        (8, tuple(range(9))),
        (4, (0, 1, 3, 4, 7, 8, 11, 12)),
        (2, (0, 3, 6, 8, 11, 14)),
    ):
        for start in starts:
            left = start * step
            right = n if width == 16 else min(n, left + width * step)
            yield (left, right)
            yield (right, right)
            # Turn inward at physical ends so all nine windows are distinct.
            for l in (left, left + 1, left - 1 if left else 2):
                for r in (right, right - 1, right + 1 if right < n else right - 2):
                    if (l, r) != (left, right):
                        yield (l, r)


def cases():
    yield "empty", (), ((0, 0), (0, 0))
    yield "idle", (HIGH,), ()
    yield "opposites", (LOW, HIGH), (
        (0, 2), (1, 1), (1, 2), (2, 2), (0, 1), (0, 0), (0, 2)
    )
    yield "carry", (HIGH, HIGH, LOW, LOW), (
        (0, 2), (2, 2), (2, 4), (4, 4), (0, 4),
        (0, 0), (1, 4), (1, 1), (0, 3), (0, 2)
    )

    around_four = (0, 7, 1, LOW, HIGH, -3, 9, LOW, HIGH)
    for n in (7, 8, 9):
        windows = tuple((l, r) for r in range(n, -1, -1) for l in range(r + 1))
        yield f"split-{n}", around_four[:n], windows

    # One isolated spike, cancelling runs, then extrema on opposite sides of a cut.
    yield "spike-65", (0,) * 32 + (HIGH,) + (0,) * 32, tuple(_windows(65, 4))
    yield "cancel-255", (HIGH,) * 128 + (LOW,) * 127, tuple(_windows(255, 16))
    seams = tuple(LOW if i == 511 else HIGH if i == 512 else i - 512 for i in range(1025))
    yield "seam-1025", seams, tuple(_windows(1025, 64))

    descending = tuple(HIGH - i for i in range(4095))
    yield "descending-4095", descending, tuple(_windows(4095, 256))
    yield "floor-4096", (LOW,) * 4096, tuple(_windows(4096, 256))
