"""Test two daily warehouse rates when a load forecast meets its target.

The forecast equals the target on two consecutive days. No daily reading
lies strictly between them. A rebate for meeting the target exactly must
include both days unless the billing period cuts one off. Ordinary rates
are in cents. Long synthetic horizons also test large charges and credits.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    periods = (
        (0, 0),
        (1, -1),
        (2, 0),
        (7, 6),
        (31, 29),
        (250, rng.randint(1, 247)),
        (rng.randint(10**12, 10**14), rng.randint(10_000, 500_000)),
        (10**15, 44_721_359),
    )
    for days, first in periods:
        # The signed deviation is scale * (x - first) * (x - first - 1).
        constant = first * (first + 1)
        linear = -2 * first - 1
        largest = (2 * 10**15) // max(constant, abs(linear), 1)

        base = rng.randint(120, 450)
        increment = rng.randint(1, 9)
        rebate = (base - rng.randint(15, 60), increment, 0, 0)
        standard = (base, increment + 1, 0, 0)
        if days >= 10**12:
            rebate = (-10**6, increment, -1, -1)
            standard = (base, 10**6, 1, 10**6)

        # Reverse the curve and push a coefficient close to its limit.
        for scale in (1, -largest):
            guard = (scale * constant, scale * linear, scale)
            for op in ("<", "<=", "==", "!=", ">=", ">"):
                yield days, guard, op, rebate, standard
