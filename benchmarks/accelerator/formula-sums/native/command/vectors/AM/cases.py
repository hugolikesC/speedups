"""Signed pack balances as stock is issued at a fixed rate.

A deficit of even one item puts the balance below zero full packs.
The scores mix the issue index and the rounded balance in cubic products.
Shifts of one item probe exact pack boundaries, including a transition
on the last issue. Some forms cancel the pure cubes after expansion.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    scores = (
        "w * x**2 * {q} - x * {q}**2",
        "x * {q} * (x + w * {q})",
        "(x + {q} - w)**3",
        "(w * x - {q})**2 * (x + {q})",
        "(x + {q})**3 - x**3 - {q}**3 + w * x * {q}",
        "({q} - x) * ({q} + x) * (x + {q} + w)",
    )
    for i, score in enumerate(scores):
        # Rotate lengths so each score has four short and four long runs.
        sizes = (
            0 if i == 0 else rng.randint(2, 15),
            1 if i == 0 else rng.randint(16, 39),
            rng.randint(40, 79), 80, rng.randint(81, 500),
            rng.randint(10**5, 10**7), rng.randint(10**12, 10**15 - 1), 10**15,
        )
        sizes = sizes[i:] + sizes[:i]
        d = rng.randint(11, 79)
        k = rng.randint(2, 9)
        delta = i % 3 - 1
        last_run = sizes[5]
        # Slopes include exact multiples of the divisor and both neighbors.
        # The sixth balance drops from zero to -1 at x = n - 1.
        lines = (
            ("a * x + b", "d", dict(a=-k, b=2 * d + delta, d=d)),
            ("b - x * a", "d", dict(a=d - 1, b=-d + delta, d=d)),
            ("-a * x - b", "d", dict(a=k * d, b=d + delta, d=d)),
            (f"-{d + 1} * x + b", str(d), dict(b=d + delta)),
            ("x * a + b", str(d), dict(a=1 - k * d, b=k * d + delta)),
            ("b - x", "d", dict(b=last_run - 2, d=last_run)),
            ("b - a * x", "1", dict(a=k, b=-d + delta)),
            (f"{2 * k + delta} - {k} * x", "d", dict(d=10**15 - rng.randrange(500))),
        )
        for n, (line, divisor, params) in zip(sizes, lines):
            rounded = f"(({line}) // {divisor})"
            charge = score.format(q=rounded)
            # Put the two explicit mixed products near the coefficient limit.
            weight = rng.randint(900_000, 1_000_000) if i < 2 else rng.randint(3, 9)
            params.update(n=n, w=rng.choice((-weight, weight)))
            yield f"sum({charge} for x in range(n))", params
