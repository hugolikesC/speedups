"""One typing error in sum, for or range spoils each otherwise valid formula.

Changing case, transposing letters, omitting a letter and doubling a letter
also test whether a correctly spelled first loop can hide a typo in the second.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = rng.randint(12, 60)
    h = rng.randint(8, 35)
    fee = rng.randint(2, 25)
    limit = rng.randint(2, min(n, h) - 1)

    for name, loop, span in (
        ("Sum", "For", "Range"),
        ("smu", "fro", "ragne"),
        ("sm", "fr", "rang"),
        ("summ", "forr", "rangee"),
    ):
        yield f"({name}(fee + x for x in range(n)))", {"fee": fee, "n": n}
        yield (
            f"sum(fee * x if x < {limit} else fee {loop} x in range(n))",
            {"fee": fee, "n": n},
        )
        yield f"sum(x**2 for x in {span}(n) if x >= {limit})", {"n": n}
        yield (
            f"sum((x + 1) * y for x in range(n) {loop} y in range(h))",
            {"n": n, "h": h},
        )
        yield (
            f"sum(x + y for x in range(n) for y in {span}(h) "
            f"if x + y <= {limit} and x <= y)",
            {"n": n, "h": h},
        )
