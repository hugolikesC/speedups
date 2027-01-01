"""Formulas with omitted, duplicated or misplaced parentheses.

Some have equal opening and closing counts but put a delimiter on the
wrong side of a keyword or omit both parentheses of a required call.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n, h = rng.randint(12, 35), rng.randint(5, 18)
    cut, divisor = rng.randint(3, 10), rng.randint(2, 7)

    for source in (
        "sum(x for x in range(n)",
        "sum x for x in range(n))",
        "sum x for x in range(n)",
        "sum(x for x in range n)",
        f"sum(x**2 for x in range(n if x >= {cut})",
        f"sum(x**2 for x in range(n if x >= {cut}))",
        "(sum(x + 1 for x in range(n))",
        "((sum(x - 1 for x in range(n)))))",
        ")sum(x for x in range(n))(",
        f"sum((x + {cut}**2 for x in range(n))",
        f"sum(x + {cut})**2 for x in range(n))",
        f"sum(((2*x + 1)//{divisor} for x in range(n))",
        f"sum(x if x < {cut} else (x - 1 for x in range(n))",
        f"sum((x + 1 if x < {cut}) else 0 for x in range(n))",
        f"sum(x if (x >= {cut} else 1) for x in range(n))",
        f"sum(x for x in range(n) if ((x - {cut})**2 <= 9)",
    ):
        yield source, {"n": n}

    for source in (
        "sum(x*y for x in range(n) for y in range h)",
        "sum(x+y for x in range(n for y in range(h))",
        "sum(x+y for x in range(n for y in range(h)))",
        "sum((x - y)**2 for x in range(n)) for y in range(h))",
        f"sum(x*y for x in range(n) for y in range(h if x+y <= {cut})",
        f"sum(y for x in range(n) for y in range(h) if x < y and (x+y > {cut})",
        f"sum(x for x in range(n) for y in range(h) if (x < y)) and x+y <= {cut})",
    ):
        yield source, {"n": n, "h": h}
