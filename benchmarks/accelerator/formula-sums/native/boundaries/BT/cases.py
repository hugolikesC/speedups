"""Equipment hire prices in cents with opening and daily storage charges.

The first change is between days zero and one. A closing charge can bring
back the first rate near the end of the hire. Long horizons and signed
cubic adjustments stress exact arithmetic. Separate credit cases put a
cutoff just inside a day or extend an opening waiver through day one.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    horizon = 10**15
    limit = 2 * horizon
    for op in ("<", "<=", "==", "!=", ">=", ">"):
        # Place exact equality on the correct side of the first change.
        root = 1 if op in ("<", ">=") else 0
        opening = (rng.randint(700, 1800), 0, 0, 0)
        storage = (rng.randint(80, 150), rng.randint(1, 4), 0, 0)
        yes, no = opening, storage
        if op in ("!=", ">=", ">"):
            yes, no = storage, opening
        for n in (0, 1, 2, 3, rng.randint(5, 250), 10**12, horizon):
            yield n, (-root, 1, 0), op, yes, no

        # Twice (x - root) times (closing - x). End just before, at and
        # after the second root to test the exclusive upper endpoint.
        closing = rng.randint(10**12 + 1, horizon - 2)
        guard = (-2 * root * closing, 2 * (root + closing), -2)
        charge = (10**6, -10**6, 10**6, 10**6)
        credit = (-10**6, 10**6, -10**6, -10**6)
        for n in (closing - 1, closing, closing + 1, closing + 2):
            yield n, guard, op, charge, credit

        # Shift both roots just inside the first and last days. The guard
        # equals -1 at each endpoint, with a positive value one day inward.
        yield horizon, (-1, horizon - 1, -1), op, charge, credit

        # Both lines cross strictly between zero and one. Neither reaches
        # exact equality on an integer day.
        rebate = (-rng.randint(5, 90), 0, 0, 0)
        free = (0, 0, 0, 0)
        yield horizon, (-1, limit, 0), op, rebate, free
        yield horizon, (1 - limit, limit, 0), op, rebate, free

        # A double root at zero versus separate roots on the first two days.
        scale = -limit if op in ("<", ">=") else limit
        yield horizon, (0, 0, scale), op, rebate, free
        yield horizon, (0, -scale, scale), op, rebate, free
