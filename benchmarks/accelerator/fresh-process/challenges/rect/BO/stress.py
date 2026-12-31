"""Half-open key ranges with repeated values on the cutoffs."""

from random import Random

MIN = -(1 << 31)
MAX = (1 << 31) - 1
KEYS = (MIN, MIN + 1, MIN + 2, -1, 0, 1, MAX - 2, MAX - 1, MAX)


def _split(probes):
    """Ask for the two halves in opposite orders, then for their union."""
    return (
        tuple((l, r, a, b) for l, r, a, b, c in probes)
        + tuple((l, r, b, c) for l, r, a, b, c in reversed(probes))
        + tuple((l, r, a, c) for l, r, a, b, c in probes)
    )


def _broad(n, cuts):
    span = n // 4 + 1
    return _split(tuple(
        (37 * i % span, n - 71 * i % span, a, b, c)
        for i, (a, b, c) in enumerate(cuts)
    ))


def _with_empty(queries):
    """Interleave empty rectangles among broad requests."""
    for i, query in enumerate(queries):
        yield query
        if i % 3 == 2:
            l, r, _, _ = query
            controls = ((l, r, MAX, MIN), (l, r, 0, 0), (l, l, MIN, MAX))
            yield controls[(i // 3) % 3]


def cases():
    """Yield independent batches of rows and half-open rectangle requests."""
    yield "max_only", ((MAX, -7),), (
        (0, 1, MIN, MAX), (0, 1, MAX - 1, MAX), (0, 1, MAX, MAX),
        (0, 1, MAX, MIN), (0, 0, MIN, MAX), (1, 1, MIN, MAX),
    )
    yield "min_only", ((MIN, MAX), (MIN, -1)), (
        (0, 2, MIN, MIN + 1), (0, 2, MIN + 1, MAX), (0, 2, MIN, MIN),
        (0, 1, MIN, MAX), (1, 2, MIN, MAX), (0, 2, MIN + 1, MIN),
    )

    rows = ((-2, 7), (3, 200), (-2, -3), (3, -200), (1, 5))
    yield "paired_ties", rows, (
        (0, 5, -2, 3), (0, 5, 3, 4), (0, 5, -2, 4), (1, 4, -2, 3),
        (0, 5, 3, -2), (0, 5, 3, 3), (0, 5, -2, 3),
    )

    rows = ((MIN, MIN), (MAX, 9), (MAX - 1, MAX),
            (MIN, MIN), (MAX, -9), (MAX - 1, MAX))
    yield "wide_totals", rows, (
        (0, 6, MIN, MIN + 1), (0, 6, MAX - 1, MAX), (0, 6, MIN, MAX),
        (0, 6, MAX, MIN), (1, 5, MIN, MAX), (0, 6, MAX - 1, MAX - 1),
    )

    rows = tuple((k, 1 << i) for i, k in enumerate((4, 4, 5, 6, 4, 6, 5, 6, 4)))
    yield "position_edges", rows, (
        (1, 7, 4, 6), (1, 7, 6, 7), (0, 7, 4, 6), (1, 8, 6, 7),
        (2, 6, 5, 6), (3, 5, 4, 6), (4, 4, 4, 6), (8, 9, 4, 5),
    )

    rows = ((0, MAX), (0, MIN), (0, 0)) * 11
    yield "zero_plateau", rows, tuple(
        (l, r, a, b)
        for l, r in ((0, 33), (1, 32), (15, 17), (16, 17), (16, 16), (32, 33))
        for a, b in ((-1, 0), (0, 1), (-1, 1), (0, 0), (1, -1))
    )

    rows = tuple((KEYS[i % len(KEYS)], 3 * i - 101) for i in range(73))
    cuts = (KEYS[:3], KEYS[3:6], KEYS[6:]) * 4
    yield "adjacent_keys", rows, _broad(len(rows), cuts)

    rows = tuple((k, j - 8) for k in KEYS for j in range(17))
    queries = _split(tuple(
        (l, r, KEYS[i - 1], KEYS[i], KEYS[i + 1])
        for i, start in enumerate(range(17, len(rows) - 17, 17), 1)
        for l, r in ((0, len(rows)), (start - 1, start + 18),
                     (start, start + 17), (start + 1, start + 16))
    ))
    yield "sorted_runs", rows, queries
    n = len(rows)
    yield "mirrored_runs", rows[::-1], tuple(
        (n - r, n - l, a, b) for l, r, a, b in reversed(queries)
    )

    stripes = (MIN, 1, MAX, -1, MIN + 1, 0, MAX - 1, MIN, MAX)
    rows = tuple((stripes[i % len(stripes)], (MIN, MAX, 0, 17)[i % 4]) for i in range(513))
    queries = _broad(len(rows), ((MIN, 0, MAX),) * 60)
    yield "striped_signs", rows, tuple(_with_empty(queries))

    rng = Random(271)
    weights = (MIN, MAX, 0) + tuple(rng.randrange(MIN, MAX + 1) for _ in range(19))
    rows = tuple((rng.choice(stripes), rng.choice(weights)) for _ in range(4096))
    cuts = ((MIN, MIN + 1, MAX), (MIN, MAX - 1, MAX), (MIN, 0, MAX),
            (MIN + 1, 0, MAX - 1), (-1, 0, 1)) * 16
    yield "dense_limits", rows, _broad(len(rows), cuts)

    # Each pass visits all 255 keys once, with different weights and offsets.
    rng = Random(577)
    grid = (MIN, MIN + 1) + tuple(i << 24 for i in range(-125, 126)) + (MAX - 1, MAX)
    rows = tuple(
        (grid[(97 * j + 67 * k) % len(grid)], rng.randrange(MIN, MAX + 1))
        for k in range(16) for j in range(len(grid))
    )
    cuts = tuple((grid[i], grid[i + 80], grid[i + 175]) for i in range(80))
    yield "spread_ties", rows, _broad(len(rows), cuts)
