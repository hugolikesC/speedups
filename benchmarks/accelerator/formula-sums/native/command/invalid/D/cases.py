"""Mistakes when entering a power in a sum.

Only a bare 2 or 3 may follow **. A sign, a parameter or an arithmetic
expression in that position is invalid even if it represents 2 or 3.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(8, 40)
    base = rng.randint(2, 6)
    cut = rng.randint(1, n - 1)
    h = rng.randint(3, 24)

    # Positive bases keep negative exponents away from zero.
    for exp in ("+2", "-2", "+ 3", "- 3", "++2", "--3", "(+2)", "(-3)"):
        yield f"sum((x + base)**{exp} for x in range(n))", dict(n=n, base=base)

    for exp in ("+2", "- 2", "--2"):
        src = f"sum(x for x in range(n) if (x + 1) ** {exp} <= cut)"
        yield src, dict(n=n, cut=cut)

    for exp in ("+3", "-3"):
        src = f"sum((x + y + 1)**{exp} for x in range(n) for y in range(h))"
        yield src, dict(n=n, h=h)

    # A constant base isolates the literal restriction from the degree cap.
    for exp in ("0", "1", "4", "5"):
        yield f"sum(x + base**{exp} for x in range(n))", dict(n=n, base=base)

    for exp in ("(1 + 1)", "(5 - 2)"):
        src = f"sum(x if x < cut else (x + 1)**{exp} for x in range(n))"
        yield src, dict(n=n, cut=cut)

    yield "sum((x + 1)**power for x in range(n))", dict(n=n, power=rng.randint(2, 3))
