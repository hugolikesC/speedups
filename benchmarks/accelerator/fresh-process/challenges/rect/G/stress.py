"""Signed weight accumulation and half-open key boundaries."""

LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def _fringe(i):
    if i % 17 == 0:
        return HIGH, LOW
    distance = (73 * i) % 257
    key = LOW + distance if i % 2 == 0 else HIGH - 1 - distance
    return key, HIGH - i % 41


def cases():
    """Yield twelve independent (label, rows, requests) tuples."""
    yield "low-single", ((LOW, LOW),), (
        (0, 1, LOW, LOW + 1),
        (0, 1, LOW, HIGH),
        (0, 1, LOW, LOW),
        (0, 1, HIGH, LOW),
        (0, 0, LOW, HIGH),
        (1, 1, LOW, HIGH),
    )

    yield "high-exclusion", ((HIGH, LOW), (HIGH - 1, HIGH)), (
        (0, 2, HIGH - 1, HIGH),
        (0, 1, LOW, HIGH),
        (0, 2, HIGH, HIGH),
        (0, 2, HIGH, LOW),
        (0, 2, LOW, HIGH),
    )

    yield "positive-carry", ((LOW, HIGH), (LOW, 1), (0, -1)), (
        (0, 2, LOW, LOW + 1),
        (0, 3, LOW, 0),
        (0, 3, LOW, HIGH),
        (1, 3, LOW, 0),
        (2, 3, LOW, LOW + 1),
        (0, 2, LOW, LOW + 1),
    )

    rows = ((HIGH - 1, LOW), (HIGH - 1, -1), (HIGH - 2, 1), (HIGH, HIGH))
    yield "negative-borrow", rows, (
        (0, 4, HIGH - 1, HIGH),
        (0, 4, HIGH - 2, HIGH),
        (1, 4, HIGH - 2, HIGH),
        (2, 4, HIGH - 2, HIGH - 1),
        (0, 4, HIGH, HIGH - 1),
    )

    rows = ((-1, HIGH), (-1, 1), (-1, LOW), (0, LOW), (0, HIGH), (0, 1))
    yield "zero-with-hits", rows, (
        (0, 6, -1, 1),
        (0, 6, -1, 0),
        (0, 6, 0, 1),
        (0, 6, 0, -1),
        (0, 6, 1, 1),
        (0, 6, 1, HIGH),
        (0, 2, -1, 1),
    )

    keys = (LOW, LOW + 1, LOW + 2, -1, 0, 1, HIGH - 2, HIGH - 1, HIGH)
    rows = tuple((k, HIGH if k < 0 else LOW) for k in keys for _ in range(2))
    rows += ((0, 0),)
    yield "signed-thresholds", rows, tuple(
        (0, len(rows), lo, hi) for lo in keys for hi in keys
    )

    rows = ((0, HIGH),) * 33 + ((0, LOW),) * 33
    spans = ((0, 33), (33, 66), (0, 66), (1, 66), (0, 65), (32, 34),
             (33, 33), (15, 50))
    yield "run-cancellation", rows, tuple((l, r, 0, 1) for l, r in spans)

    rows = ((HIGH - 1, LOW),) * 127 + (
        (HIGH - 1, 3), (HIGH, HIGH), (HIGH - 1, -2), (LOW, LOW)
    )
    yield "prefix-difference", rows, (
        (127, 130, HIGH - 1, HIGH),
        (128, 129, LOW, HIGH),
        (0, 127, LOW, HIGH),
        (127, 131, LOW, HIGH),
        (126, 130, HIGH - 1, HIGH),
        (0, 131, LOW, HIGH),
    )

    rows = tuple((LOW, HIGH) if i % 2 == 0 else (HIGH - 1, LOW)
                 for i in range(257))
    bands = ((LOW, HIGH), (LOW, 0), (0, HIGH), (HIGH, LOW))
    yield "alternating-sign", rows, tuple(
        (i, len(rows) - i, lo, hi) for i in range(40) for lo, hi in bands
    )

    rows = ((HIGH - 1, LOW),) * 4096
    yield "negative-limit", rows, tuple(
        (i, len(rows) - i, HIGH - 1, HIGH) for i in range(240)
    )

    rows = tuple(_fringe(i) for i in range(4095))
    bands = (
        (LOW, HIGH), (LOW, LOW + 127), (HIGH - 127, HIGH),
        (LOW + 1, HIGH - 1), (LOW + 200, HIGH - 200),
        (HIGH, LOW), (HIGH, HIGH), (LOW, LOW + 1), (HIGH - 1, HIGH),
        (LOW, LOW),
    )
    yield "positive-fringe", rows, tuple(
        (i, len(rows) - (37 * i) % 241, *bands[i % len(bands)]) for i in range(240)
    )

    # A center row at the unselectable key separates opposite contributions.
    m = 1536
    left = tuple((LOW + i % 17, HIGH) for i in range(m))
    right = tuple((HIGH - 1 - i % 17, -HIGH) for i in reversed(range(m)))
    rows = left + ((HIGH, LOW),) + right
    yield "mirrored-halves", rows, tuple(
        (l, r, LOW + i % 16, HIGH - i % 16)
        for i in range(80)
        for l, r in ((i, len(rows) - i), (i, m), (m, len(rows) - i))
    )
