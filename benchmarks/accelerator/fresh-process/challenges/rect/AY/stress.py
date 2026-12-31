"""Move the position and key boundaries independently across a single row."""

MIN = -(1 << 31)
MAX = (1 << 31) - 1


def _corner(rows, l, r, left, low, width, step):
    """Pick a corner row and make four rectangles around it."""
    pivot = l if left else r - 1
    key = rows[pivot][0]
    inner = (l + 1, r) if left else (l, r - 1)
    if low:
        lo, hi = key, min(MAX, key + width)
        narrower = (lo + 1, hi)
    else:
        lo, hi = max(MIN, key + 1 - width), key + 1
        narrower = (lo, hi - 1)

    # The skipped probe reuses coordinates from the live rectangles.
    skip = ((l, r, hi, lo), (pivot, pivot, lo, hi), (l, r, key, key))[step % 3]
    full = (l, r, lo, hi)
    return (full, inner + (lo, hi), inner + narrower, skip, (l, r) + narrower, full)


def _case(label, rows, cuts, interleave=False):
    groups = tuple(_corner(rows, *cut, j) for j, cut in enumerate(cuts))
    order = zip(*groups) if interleave else groups
    return label, rows, tuple(request for group in order for request in group)


def _slope_cuts(n, step):
    for j in range(20):
        l, r = j + 1, n - 2 * j - 1
        left = j % 2 == 0
        low = left == (step > 0)
        # The opposite key limit is the value just outside the position range.
        width = abs(step) * (r - l) + (0 if low else 1)
        yield l, r, left, low, width


def cases():
    yield _case("minimum", ((MIN, MIN),), ((0, 1, True, True, 1),))
    yield _case("ceiling", ((MAX, MIN), (MAX - 1, MAX)), ((0, 2, False, False, 2),))
    yield _case("zero_weight", ((6, -3), (6, 19), (6, 0)), ((0, 3, False, True, 2),))

    rows = ((0, MAX), (0, -MAX), (1, MIN), (1, MAX), (1, 1), (0, 0))
    yield _case("cancellation", rows, (
        (0, 6, True, True, 2), (0, 5, False, False, 2), (2, 5, True, False, 1),
    ))

    rows = ((-1, MIN),) * 4 + ((0, 0),) + ((1, MAX),) * 4
    yield _case("wide_sums", rows, (
        (0, 9, True, True, 1), (0, 9, False, False, 1),
        (0, 9, True, True, 3), (0, 9, False, False, 3),
    ))

    keys = (-50, -41, -39, -10, -2, 0, 2, 10, 39, 41, 50)
    rows = tuple((key, i - 5) for i, key in enumerate(keys))
    yield _case("outer_keys", rows, (
        (1, 10, True, True, 91), (1, 10, False, False, 92),
        (0, 11, True, True, 101), (0, 11, False, False, 101),
    ))

    rows = tuple((5, i - 32) for i in range(65))
    yield _case("plateau", rows, (
        (j, 65 - j, j % 2 == 0, j % 4 < 2, 1 + j % 3) for j in range(24)
    ))

    for label, n, step in (("ascending", 137, 7), ("descending", 269, -11)):
        rows = tuple((step * (i - n // 2), (i % 17 - 8) ** 3) for i in range(n))
        yield _case(label, rows, _slope_cuts(n, step))

    rows = tuple((min(0, i - 64) + max(0, i - 704), i % 45 - 22) for i in range(769))
    yield _case("outer_bands", rows, (
        (63 - j, 706 + j, j % 2 == 0, j % 4 < 2, 1 + j % 5) for j in range(32)
    ))

    # Separate the four corners and the repeated requests across the batch.
    for label, n, modulus in (("permuted", 4096, 4096), ("recurring", 4093, 31)):
        rows = tuple(
            ((1499 * i) % modulus - modulus // 2, MIN if i % 37 == 0 else i * 817 - 900001)
            for i in range(n)
        )
        cuts = (
            (7 + 23 * j % 751, n - (113 * j + 57) % 747,
             j % 2 == 0, j % 4 < 2, 1 + 293 * j % modulus)
            for j in range(40)
        )
        yield _case(label, rows, cuts, interleave=True)
