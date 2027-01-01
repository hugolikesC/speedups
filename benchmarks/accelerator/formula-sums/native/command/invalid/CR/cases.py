"""Multiplying otherwise valid factors makes a charge exceed degree three.

Each offending charge has total degree four, even when each variable
appears with a smaller exponent or the product is in only one branch.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n, h = rng.randint(12, 40), rng.randint(10, 30)
    k = rng.randint(2, 7)
    rounded = f"(({k} * x + 1)//11)"

    for amount in (
        "x * x * x * x",
        "x**3 * x",
        "(x**2)**2",
        "(x - 1)**2 * (x + 1)**2",
        f"(x**2 + {k}) * (x**2 - {k})",
        f"1 - x * (x + {k})**3",
        f"x**2 * {rounded}**2",
        f"{rounded}**3 * {rounded}",
    ):
        yield f"sum({amount} for x in range(n))", {"n": n}

    for body in (
        f"x**3 * (x + 1) if x < {k} else x",
        f"x + 1 if x <= {k} else x**2 * x**2",
        f"x**2 * (x - 1)**2 if {rounded} > ((x + 1)//13) else 0",
    ):
        yield f"sum({body} for x in range(n))", {"n": n}
    yield f"sum(x * x**3 for x in range(n) if x >= {k})", {"n": n}

    for amount, guard in (
        ("x * x**3", ""),
        ("y**3 * y", " if x < y"),
        ("x**3 * y", " if x + y <= n"),
        ("x**2 * y**2", ""),
        ("x * y**3", " if x >= y and y > 0"),
        ("(x * y)**2", " if x + y == h"),
        (f"(x + {k} * y)**2 * (x - y)**2", " if x > 0"),
        ("(x + y)**3 * (x - y)", " if y < x"),
    ):
        yield f"sum({amount} for x in range(n) for y in range(h){guard})", {"n": n, "h": h}
