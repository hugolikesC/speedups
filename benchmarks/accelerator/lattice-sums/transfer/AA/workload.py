"""Synthetic tracking score for a conveyor meter and a reference encoder.

Each millisecond x the commanded belt position is v*x in sixteenths of
a millimetre. Either travel direction is possible. Both sensors report
the whole millimetre at or below their position, flooring even for
negative coordinates. Their initial phase offsets have opposite signs.
Small rate errors bring the readings together and then reverse the lead.
In sixteenths of a millimetre, the initial gap is 3 to 5 and closes by
0.000027 to 0.000061 per sample. The unrounded paths therefore cross
between 49 and 186 seconds after the start.

Estimate position at the centre of the meter's millimetre bin, 16*y+8.
Score the squared deviation from command in squared sixteenths of a
millimetre. When the encoder disagrees, give that error greater weight
and add one square millimetre for the discrepancy itself. This score
is intended solely for synthetic traces.
"""

from random import Random


def _score(v, weight, penalty):
    # Expand weight * (16*y + 8 - v*x)**2 + penalty.
    return (64*weight + penalty, -16*v*weight, 256*weight,
            v*v*weight, -32*v*weight, 256*weight, 0, 0, 0, 0)


def generate(seed, n):
    rng = Random(seed)
    v = rng.choice((-1, 1)) * rng.randrange(3, 14, 2)
    lead = rng.choice((-1, 1))
    # Two different fixed-point scales per sixteenth of a millimetre.
    meter = 1 << 20
    encoder = 1_000_000
    drift = rng.randrange(15, 32, 2)
    reference_drift = rng.choice((13, 17, 19, 21, 23, 27, 29, 31))
    phase = rng.randint(3*meter//2, 5*meter//2)
    reference_phase = rng.randint(3*encoder//2, 5*encoder//2)

    # The odd meter increment preserves its full period of 2**24.
    # During the first 1000 samples each phase shifts by less than
    # 0.032 sixteenths. At x = 0 mod 16 the readings straddle a mark.
    # At x = 8 mod 16 the odd v places both inside the same bin.
    left = (v*meter - lead*drift, lead*phase, 16*meter)
    right = (v*encoder + lead*reference_drift, -lead*reference_phase, 16*encoder)
    return n, left, "==", right, _score(v, 1, 0), _score(v, rng.randint(2, 5), 256)


def direct(n, left, rel, right, yes, no):
    """Evaluate the meter midpoint error directly for a generated schedule."""
    if rel != "==":
        raise ValueError("This score tests agreement between the two readings")
    a, b, d = left
    p, q, r = right
    # Recover the command and penalty parameters from the score expansion.
    v = -yes[1] // 16
    weight = no[5] // 256
    penalty = no[0] - 64*weight
    total = 0
    for x in range(n):
        y = (a*x + b) // d
        z = (p*x + q) // r
        error = 16*y + 8 - v*x
        square = error * error
        total += square if y == z else weight*square + penalty
    return total
