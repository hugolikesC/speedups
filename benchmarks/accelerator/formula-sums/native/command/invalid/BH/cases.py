"""A grid filter placed before the inner loop, or two separate if clauses."""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(22, 40)
    h = rng.randint(16, 32)
    limit = rng.randint(6, 12)
    gap = rng.randint(1, 4)
    inner = "for y in range(h)"
    for charge, first, second in (
        ("x + y", "x < limit", "y >= x"),
        ("2*x - y", "x >= limit", f"x + y < limit + {gap}"),
        ("x*y", "x == limit", "2*y <= x"),
        ("(x - y)**2", f"x + {gap} <= limit", "y > x + 1"),
    ):
        start = f"sum({charge} for x in range(n)"
        for clauses in (
            f"if {first} {inner}",
            f"if {first} {inner} if {second}",
            f"{inner} if {first} if {second}",
            f"{inner} if {second} if {first}",
        ):
            yield f"{start} {clauses})", {"n": n, "h": h, "limit": limit}

    for lower in (f"x > {gap}", f"2*x >= {gap}"):
        for upper in ("x < limit", "x <= limit"):
            source = f"sum(x**2 for x in range(n) if {lower} if {upper})"
            yield source, {"n": n, "limit": limit}
