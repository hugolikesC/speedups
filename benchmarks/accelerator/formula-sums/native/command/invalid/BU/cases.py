"""Packing formulas that calculate a divisor inside a floor division.

A pack size must be one positive literal or parameter. Each example instead
uses a power, product or sum, even though the divisor stays positive. In
particular, //size**2 squares the divisor before doing the division.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(16, 64)
    size = rng.randint(2, 6)
    rows = rng.randint(3, 9)
    divisors = (
        ("size**2", {"size": size}),
        ("(size**3)", {"size": size}),
        (f"({size}**2)", {}),
        ("((x + 1)**2)", {}),
        ("(size * rows)", {"size": size, "rows": rows}),
        ("(2 * size)", {"size": size}),
        (f"({rows} * {size})", {}),
        ("(size * (x + 1))", {"size": size}),
        ("(rows + size)", {"rows": rows, "size": size}),
        ("(size + 1)", {"size": size}),
        (f"({size} + {rows})", {}),
        ("(x + size)", {"size": size}),
    )
    fixed = "((2*x + 1)//5)"
    for i, (divisor, names) in enumerate(divisors):
        packs = f"((3*x + 2)//{divisor})"
        yield f"sum((x + 1)*{packs} for x in range(n))", dict(n=n, **names)
        if i % 2:
            source = f"sum({fixed} if {fixed} >= {packs} else x for x in range(n))"
        else:
            source = f"sum(x for x in range(n) if {packs} < {fixed})"
        yield source, dict(n=n, **names)
