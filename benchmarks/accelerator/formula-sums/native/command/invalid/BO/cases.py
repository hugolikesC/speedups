"""A renamed counter or a lookalike range bound breaks the fixed loop syntax.

The alternative bounds are independent inputs used elsewhere in the same
formula. Some have the correct numeric value but the wrong name.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(8, 36)
    h = rng.randint(2, n - 1)
    fee = rng.randint(2, 12)
    tag = str(rng.randint(2, 99))

    # A constant price leaves the misspelled counter unused.
    for name in ("X", "y", "x_" + tag):
        yield f"sum(fee for {name} in range(n))", {"n": n, "fee": fee}

    # Consistent renaming still changes the required binder.
    yield "sum(day + 1 for day in range(n) if day < cap)", {"n": n, "cap": h}
    yield "sum(i if i < cap else cap for i in range(n))", {"n": n, "cap": h}

    # Keep the other axis valid, including examples of counter shadowing.
    for outer in ("row", "y"):
        yield f"sum(y + 1 for {outer} in range(n) for y in range(h))", {"n": n, "h": h}
    for inner in ("col", "Y", "x"):
        yield f"sum(x**2 for x in range(n) for {inner} in range(h))", {"n": n, "h": h}

    # Restoring the intended bound leaves the parameter set unchanged.
    for bound in ("N", "count", "n" + tag):
        source = f"sum(n - x for x in range({bound}) if x < {bound})"
        yield source, {"n": n, bound: n}
    for outer, inner in (("n", "n"), ("h", "h")):
        source = f"sum((n - x)*(h - y) for x in range({outer}) for y in range({inner}))"
        yield source, {"n": n, "h": h}

    yield "sum(n - x + y for x in range(width) for y in range(h) if x < width)", {
        "n": n, "h": h, "width": n,
    }
    for bound in ("H", "height", "h_" + tag):
        source = f"sum(x + h - y for x in range(n) for y in range({bound}) if y < {bound})"
        yield source, {"n": n, "h": h, bound: h}
