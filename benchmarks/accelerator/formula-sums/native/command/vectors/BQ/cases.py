"""Compare whole packs of the same stock under two different pack sizes.

Both counts use the same signed inventory projection. A negative amount
represents a shortage. Adjacent sizes can agree, separate and agree again
near zero. Long projections also place that region near the middle or end.
Only the first pack count appears in fees or credits.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    relations = ("<", "<=", "==", "!=", ">=", ">")
    for op, tiny in zip(relations, (0, 1, 2, 5, 12, 17)):
        width = rng.randint(4, 12)
        step = rng.randint(1, 5)
        turn = rng.randint(18, 45)
        far = 10**12 + rng.randrange(10**9)
        bulk = rng.randint(500, 1500)

        # Horizon, daily change, opening stock, two sizes, fee and alternative.
        # The first four allow direct enumeration. The last four stress scale.
        plans = (
            (tiny, 1, -1, 1, width, "fee * {q}", None),
            (80, step, -step * turn, width, width + 1,
             "fee * (x - {q}) ** 2", "x - {q}"),
            (79, -step, step * turn + 1, width + 1, width,
             "fee + {q} * (x + {q})", None),
            (rng.randint(20, 70), 0, -width, width, width - 1,
             "fee * {q} + x ** 2", "fee - x"),
            (far, 1, 1 - far, 2, 3,
             "fee * x", "x + fee"),
            (far + 1, -1, far // 2, 3, 2,
             "fee + x ** 2", None),
            (10**15, 1, -bulk, bulk, bulk + 1,
             "fee * x ** 2 - {q} ** 3", "fee * ({q} + 1)"),
            (10**15 - 1, -1, turn, width, 1,
             "fee * x * {q} + {q} ** 2", None),
        )
        for i, (n, a, b, d, e, yes, no) in enumerate(plans):
            params = {"n": n, "a": a, "b": b, "fee": rng.randint(1, 9)}
            # Vary literal and parameter divisors independently.
            if i % 2:
                params["d"] = d
                d = "d"
            if i % 4 >= 2:
                params["e"] = e
                e = "e"
            left = f"((a * x + b) // {d})"
            guard = f"{left} {op} ((a * x + b) // {e})"
            if no is None:
                source = f"sum({yes} for x in range(n) if {guard})"
            else:
                source = f"sum({yes} if {guard} else {no} for x in range(n))"
            yield source.format(q=left), params
