"""Count-weighted agreement of two event counters in a synthetic logging trial.

Once a second a dashboard publishes a cumulative count from a primary
logger and checks it against a backup. A matching snapshot earns one
quality point per event in the primary count. A mismatch earns zero.
The score weights each published snapshot by the number of events it
represents, so an event can contribute again in later snapshots.

Rates are in ten-millionths of an event per second. Each logger starts
partway through its first event and rounds down to completed events.
The backup starts ahead, but the primary runs slightly faster. Their
unrounded counts cross when the accumulated drift closes the initial gap.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    scale = 10_000_000
    grid = rng.choice((8, 16, 32))
    nominal = rng.randint(2, 11) * scale + rng.randrange(1, grid, 2) * (scale // grid)

    # The nominal numerator ends in zero. Each adjustment is coprime
    # to ten, so both fractional phases have period exactly scale.
    drift = (17, 19, 21, 23)
    primary = (nominal + rng.choice(drift), rng.randint(14, 22) * (scale // 100), scale)
    backup = (nominal - rng.choice(drift), rng.randint(54, 68) * (scale // 100), scale)

    # During the first 1,000 seconds each drift is below 0.003 events.
    # The nominal phase is zero at each grid cycle start and one half
    # halfway through. These two samples always agree and differ in turn.
    match = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)
    return n, primary, "==", backup, match, (0,) * 10


def direct(n, left, rel, right, yes, no):
    """Score each pair of cumulative snapshots in publication order."""
    rate, start, scale = left
    other_rate, other_start, other_scale = right
    score = 0
    for second in range(n):
        count = (rate * second + start) // scale
        backup = (other_rate * second + other_start) // other_scale
        if count == backup:
            score += count
    return score
