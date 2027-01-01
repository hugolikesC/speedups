"""Grid filters that use a curved boundary where a linear one is required."""

from random import Random


def cases(seed):
    rng = Random(seed)
    k = rng.randint(2, 9)
    bounds = (
        "x * y <= cap",
        "x + y**2 == cap",
        "cap < (x - 3)**2 + y",
        "(x + y) * (x - y) > cap",
        "x**2 + y**2 >= cap",
        "x**3 - y < cap",
        # Some products cancel across the comparison, leaving a nonlinear term.
        "(x + y)**2 <= x**2 + y**2 + cap",
        "cap + x * y >= (x + y) * y + x",
        f"{k} * x * y + x <= {k - 1} * y * x + cap",
    )
    for i, bound in enumerate(bounds):
        n = rng.randint(16, 32)
        h = rng.randint(16, 32)
        cap = rng.randint(12, 48)
        filters = ["x >= 1", "y >= 1"]
        filters.insert(i % 3, bound)
        for guard in (bound, " and ".join(filters)):
            source = f"sum(x + y for x in range(n) for y in range(h) if {guard})"
            yield source, {"n": n, "h": h, "cap": cap}
