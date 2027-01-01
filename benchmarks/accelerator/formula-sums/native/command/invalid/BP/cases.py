"""Charges exceed the coefficient limit, sometimes only after expansion.

An empty range or an unreachable branch can hide an oversized charge.
The last two examples exceed the intermediate limit before cancellation.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(4, 32)
    h = rng.randint(3, 17)
    rate = 1_000_000 + rng.randint(2, 999)

    for pay in (
        "1000001",
        "-1000001*x",
        "1000000*x**2 + x**2",
        "(101*x)**3",
        "-1000001*((2*x+1)//3)",
        "1000000*((x+3)//7) + ((x+3)//7)",
    ):
        yield f"sum({pay} for x in range(n))", dict(n=n)

    for pay in ("1000001*x*y", "-1000*x*(1000*y+y)", "1000000*x**2*y + y*x*x"):
        yield f"sum({pay} for x in range(n) for y in range(h))", dict(n=n, h=h)

    # Hide the invalid coefficient in each arm in turn.
    left = "((x+2)//5)"
    right = "((x+7)//5)"
    for never, always, pay in (
        ("x < 0", "x >= 0", "rate"),
        ("x >= n", "x < n", "rate*x**3"),
        ("x**2 < 0", "x**2 >= 0", "rate*x + 2"),
        (f"{left} > {right}", f"{left} < {right}", f"rate*{left}**2"),
    ):
        yield f"sum({pay} if {never} else x for x in range(n))", dict(n=n, rate=rate)
        yield f"sum(x if {always} else {pay} for x in range(n))", dict(n=n, rate=-rate)

    yield "sum(rate*x for x in range(n))", dict(n=0, rate=rate)
    yield "sum(rate*y for x in range(n) for y in range(h) if y < 0)", dict(n=n, h=h, rate=-rate)

    yield "sum((limit + 1) - limit for x in range(n))", dict(n=n, limit=10**15)
    yield "sum(x if x < n else (-limit - 1) + limit for x in range(n))", dict(n=n, limit=10**15)
