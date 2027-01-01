"""Downward quadratic guards with endpoint, double and adjacent roots."""

from random import Random


def cases(seed):
    """Keep the charges and roots fixed within each pair of comparisons."""
    rng = Random(seed)
    charges = (
        "rate * (x + 1)**2 - offset",
        "(rate * x - offset) * (x - 2)**2",
        "offset - rate * x**3",
        "(x + 3) * (offset - rate * x)",
    )
    relations = (("<", "<="), ("==", "!="), (">=", ">"))
    for large in (False, True):
        for shape in range(4):
            for pair, ops in enumerate(relations):
                if large:
                    n = 10**15 if pair == 0 else rng.randint(10**12, 10**15)
                elif shape == 0:
                    n = (0, 1, 80)[pair]
                else:
                    n = rng.randint(8, 80)
                p = dict(n=n, rate=rng.randint(1, 23), offset=rng.randint(-20, 20))
                charge = rng.choice(charges)

                if shape == 0:
                    # Both endpoints tie whenever the range is nonempty.
                    p["edge"] = n - 1
                    left, right = "x * (edge - x)", "0"
                elif shape == 1:
                    # Cancelling the shared line leaves a double root at peak.
                    p.update(
                        peak=rng.randint(1, min(n - 2, 30_000_000)),
                        slope=rng.randint(-99, 99),
                        lift=rng.randint(-99, 99),
                    )
                    left = "lift + slope * x - (x - peak)**2"
                    right = "slope * x + lift"
                elif shape == 2:
                    # No integer lies strictly between the two roots.
                    p.update(
                        start=rng.randint(1, min(n - 3, 10_000_000)),
                        gain=rng.randint(1, 9),
                    )
                    left, right = "gain * (x - start) * (start + 1 - x)", "0"
                else:
                    # Subtracting the two quadratics gives roots at mark
                    # and pivot + 1/2. Only mark is an integer tie.
                    mark = rng.randint(4, min(n - 1, 20_000_000))
                    p.update(mark=mark, pivot=rng.randint(1, mark - 2))
                    left = "(x - pivot) * (mark - x)"
                    right = "(x - mark) * (x - pivot - 1)"

                conditional = (shape + pair + int(large)) % 2
                if conditional:
                    p["fee"] = rng.randint(1, 37)
                for op in ops:
                    guard = f"{left} {op} {right}"
                    if conditional:
                        pay = f"{charge} if {guard} else fee * (x - 1) - x**2"
                        source = f"sum({pay} for x in range(n))"
                    else:
                        source = f"sum({charge} for x in range(n) if {guard})"
                    yield source, p.copy()
