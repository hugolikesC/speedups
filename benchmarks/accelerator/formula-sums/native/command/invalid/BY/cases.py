"""Billing formulas with extra decisions outside the supported sum forms.

Common mistakes include adding a second price tier, filtering an already
conditional charge and writing two filters where one is allowed.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(24, 72)
    h = rng.randint(4, 16)
    early = rng.randint(2, n // 3)
    late = rng.randint(n // 2, n - 2)
    fee = rng.randint(3, 20)

    # A second price choice in either arm, or two choices added together.
    for pay in (
        f"x if x < {early} else 2 * x if x < {late} else 3 * x",
        f"({fee} if x == 0 else x) if x <= {early} else x + {fee}",
        f"x ** 2 if x > {late} else (1 if x < {early} else x)",
        f"(x if x < {early} else 0) + ({fee} if x >= {late} else 1)",
        f"(x if x == 0 else 1) if x < {early} else (2 if x < {late} else 3)",
    ):
        yield f"sum({pay} for x in range(n))", {"n": n}

    # Even a redundant filter or an empty range cannot remove a branch.
    for pay, gate, length in (
        (f"{fee} if x < {late} else x", f"x >= {early}", n),
        (f"(x if x != {early} else 0)", f"x != {early}", n),
        (f"x * {fee} if x == {late} else 1", f"x > {early}", n),
        (f"(1 if (x - {early}) ** 2 <= 4 else 2)", f"x < {late}", n),
        (f"x if x < {early} else {fee}", f"x >= {late}", 0),
    ):
        yield f"sum({pay} for x in range(n) if {gate})", {"n": length}

    for filters in (
        f"if x >= {early} if x <= {late}",
        f"if x == {early} if x != {early}",
        f"if (x < {late}) if (x < {late})",
    ):
        yield f"sum(x + {fee} for x in range(n) {filters})", {"n": n}

    # A grid allows a filter, but no conditional payment. Separate grid
    # filters also violate the requirement to join comparisons with and.
    grid = "for x in range(n) for y in range(h)"
    for body in (
        f"x + y if x <= y else {fee} {grid}",
        f"(x if y == 0 else y) {grid} if x + y < {late}",
        f"1 if x < {early} else 2 {grid} if y <= x and x < {late}",
        f"x * y {grid} if x > {early} if y <= x",
    ):
        yield f"sum({body})", {"n": n, "h": h}
