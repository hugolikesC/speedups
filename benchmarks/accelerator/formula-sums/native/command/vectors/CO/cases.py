"""Grid sums with small slopes, narrow boundary regions and wide interiors."""

from random import Random


def _regions(rng, wide, phase):
    if wide:
        n = (10**15, 2**49 + rng.randint(1, 31), 10**15 - rng.randint(1, 31))[phase]
        h = rng.randint(2 * n // 3, n)
    else:
        n = rng.randint(44, 80)
        h = rng.randint(30, 80)
    a = rng.randint(2, 6)
    depth = rng.randint(3, 12)
    gap = rng.randint(1, 4)
    middle = rng.randint(n // 3, n // 2)

    # Shallow rectangles include empty axes and a single last column.
    rows = 0 if not wide and phase == 0 else depth
    cols = 0 if not wide and phase == 1 else n
    yield n, rows, "x + a*y < n", dict(a=a)
    yield cols, depth, "x >= start and y < a", dict(start=n - 1 - phase, a=a)
    yield n, 1, "a*x - y > cut", dict(a=a, cut=middle)

    # A thin rising band, a divisibility test and a descending line
    # clipped within a few positions of its right endpoint.
    yield n, h, "x - a*y >= base and x - a*y < stop", dict(
        a=a, base=middle, stop=middle + gap
    )
    slope = rng.randint(2, 4)
    yield n, h, f"2*x + {2 * slope}*y == level", dict(level=2 * middle - phase % 2)
    yield n, h, "x + 2*y == last and x - y >= start", dict(
        last=n - 1, start=n - 1 - 3 * phase
    )

    # The two upper bounds exchange order at x = n/(a+1).
    yield n, h, "a*x + y <= n and x + a*y <= n and x + y > low", dict(
        a=a, low=n // (a + 1)
    )
    yield n, h, "y - x >= -gap and x - y >= -gap", dict(gap=gap)
    yield n, h, "2*y > x and 3*y < 2*x and x + y >= cut", dict(cut=middle)
    yield n, n, (
        "x >= gap and y > gap and x + y < cap and 2*x + y <= top "
        "and x + 2*y <= top and x + y >= cut"
    ), dict(gap=gap, cap=3 * n // 5, top=n - gap, cut=middle)


def cases(seed):
    """Yield thirty small grids and thirty wide ones with distinct formulas."""
    rng = Random(seed)
    factor = rng.randint(2, 6)
    costs = (
        "rate",
        "rate*x - y",
        "(x - y)**2 + rate",
        "rate*x*y - (y + 1)**2",
        f"(x - {factor}*y)**3 + rate*y",
        "(y - x)*(x + rate)*(y + 1)",
    )
    for wide in (False, True):
        for phase in range(3):
            for i, (n, h, guard, fields) in enumerate(_regions(rng, wide, phase)):
                cost = costs[(i + phase + 3 * wide) % len(costs)]
                source = f"sum({cost} for x in range(n) for y in range(h) if {guard})"
                params = dict(n=n, h=h, rate=rng.choice((-5, -2, 1, 3, 7)), **fields)
                yield source, params
