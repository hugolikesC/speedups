"""Invalid attempts to express price bands and exceptions in a sum.

A one-dimensional filter or conditional price accepts a single comparison.
Chained bounds also fail on a grid, even where separate bounds joined by
and would be valid.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    lo = rng.randint(2, 9)
    hi = lo + rng.randint(3, 12)
    n = hi + rng.randint(4, 20)
    rate = rng.randint(2, 15)
    size = rng.randint(2, 6)
    left = f"((x+lo)//{size})"
    right = f"((x+hi)//{size+1})"

    chains = (
        "lo <= x < hi",
        "hi > x >= lo",
        "(lo < (x + 1) <= hi)",
        "lo**2 <= x**2 < hi**2",
        "lo != x != hi",
    )
    compound = (
        "lo <= x and x < hi",
        "(x < lo) or (x >= hi)",
        "((x == lo) or (x == hi))",
        "(x-lo)**2 <= 4 and (x-hi)**2 > 1",
        f"({left} >= {right}) and ({left} != {right})",
    )
    for guard in chains + compound:
        yield f"sum({rate}*x for x in range(n) if {guard})", dict(n=n, lo=lo, hi=hi)
        price = f"{rate}*x if {guard} else 1"
        yield f"sum({price} for x in range(n))", dict(n=n, lo=lo, hi=hi)

    for guard in ("lo <= x + y < hi", "x >= 1 and (lo < x + y <= hi)"):
        source = f"sum(x+y for x in range(n) for y in range(h) if {guard})"
        yield source, dict(n=n, h=hi, lo=lo, hi=hi)
