"""Reject spreadsheet values passed to integer planning formulas.

A quoted count, a checkbox and a decimal cell can all look like a whole
number. Empty ranges and unused price tiers still require integer inputs.
Each example changes the type of just one parameter.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    days = rng.randint(4, 20)
    fee = rng.randint(11, 90)
    size = rng.randint(2, 8)

    daily = "sum(base + rate * x for x in range(n))"
    quoted = (str(fee), f"+{fee}", f"{fee:04d}", f" {fee} ", f"{fee}.0", f"{fee}e0")
    for rate in quoted + (f"{fee} cents",):
        yield daily, dict(n=days, base=5, rate=rate)
    for count in (str(days), float(days), True, [days]):
        yield daily, dict(n=count, base=5, rate=fee)

    # All days use the first price. The second one must still be checked.
    tier = "sum(early if x < cutoff else late for x in range(n))"
    for late in (None, False, fee + 0.5, ""):
        yield tier, dict(n=days, cutoff=days, early=fee, late=late)

    packs = "sum(rate * ((2 * x + 1) // width) for x in range(n))"
    for width in (str(size), float(size), [size]):
        yield packs, dict(n=days, rate=fee, width=width)

    queue = "sum(x + 1 for x in range(n) if (x + lead) // 3 > (x + lag) // 4)"
    yield queue, dict(n=days, lead=f"-{size}", lag=1)
    yield queue, dict(n=days, lead=2, lag=[1, 2])

    grid = "sum(rate * (x + y) for x in range(n) for y in range(h) if x + y <= cap)"
    yield grid, dict(n=0, h=str(size), rate=fee, cap=days)
    yield grid, dict(n=days, h=0, rate=None, cap=size)
    yield grid, dict(n=days, h=size, rate=fee, cap=days - 0.5)
    yield grid, dict(n=days, h=False, rate=fee, cap=size)
