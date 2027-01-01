"""Daily calibration charges for a production line with a drifting setting.

The line passes a reference setting at a constant speed. Its squared error
touches zero without changing sign. The two service tariffs grow with daily
output, with a lower opening fee and smaller daily increase on the first.
Comparisons use either the squared error or its negative to test both
orientations of a cutoff. All prices are in cents.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    day = rng.randint(5, 240)
    speed = rng.randint(2, 100_000)
    horizon = rng.randint(10**12, 10**15 - 1)
    edge = 44_721_359  # Largest integer whose square fits the guard limit.

    # Each row fixes a contact time p/q. Vary just the number of billed
    # days to include or exclude the contact without changing either tariff.
    schedules = (
        (-1, 1, 1, (0, day, horizon)),
        (0, 1, -1, (1, horizon)),
        (day, 1, -1, (day - 1, day, day + 1, day + 2, horizon)),
        # Just outside the sampled days, even when inside the billing period.
        (day * speed + 1, speed, 1, (day, day + 1)),
        (-1, speed, -1, (day,)),
        # Large constant or quadratic coefficient near the permitted limit.
        (edge, 1, 1, (edge, edge + 1)),
        (-1, edge, -1, (10**15,)),
    )
    for p, q, sign, lengths in schedules:
        guard = (sign * p * p, -2 * sign * p * q, sign * q * q)
        fee = rng.randint(1200, 3600)
        increase = rng.randint(1, 20)
        yes = (fee, increase, 0, 0)
        no = (fee + 250, increase + 2, 0, 0)
        for n in lengths:
            for op in ("<", "<=", "==", "!=", ">=", ">"):
                yield n, guard, op, yes, no
