"""Score simulated printer head drift against a fixed calibration mark.

Each test strip moves the printed line left by a fraction of a sensor
pixel. The recorded offset is the nearest pixel column, positive to the
right of the mark. A half-pixel tie goes to the right.

The score uses twice the Huber loss in squared pixels so distant outliers
have linear cost. Warm-up strips have unit weight. Later strips gain one
unit of weight per strip to favour recent readings. Some test protocols
cap this weight. Long sequences extrapolate the same synthetic drift.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    units = rng.choice((8, 10, 12, 16, 20))
    drift = rng.randint(1, units // 2 - 1)
    origin = rng.randint(6, 9) * units + rng.randrange(-units // 2, units // 2)
    biased = origin + units // 2

    warmup = rng.randint(3, 9)
    recent = ("+", ("-", "x", warmup), 2)
    if rng.randrange(2):
        cap = rng.randint(8, 25)
        first_capped = warmup + cap - 2
        recent = ("if", "x", "<", 0, 1, -first_capped, recent, cap)
    weight = ("if", "x", "<", 0, 1, -warmup, 1, recent)

    knee = rng.randint(1, 4)
    distance = ("if", "y", "<", 0, 1, 0, ("-", 0, "y"), "y")
    outside = ("*", knee, ("-", ("*", 2, distance), knee))
    penalty = ("if", "y", "<=", 1, 0, -knee**2, ("*", "y", "y"), outside)
    return n, -drift, biased, units, ("*", weight, penalty)


def direct(n, a, b, d, expr):
    """Round each simulated reading and charge for its core and excess error."""
    _, weights, penalty = expr
    warmup = -weights[5]
    recent = weights[7]
    cap = recent[7] if recent[0] == "if" else None
    knee = penalty[7][1]

    position = b - d // 2
    score = 0
    for strip in range(n):
        column, remainder = divmod(position, d)
        if 2 * remainder >= d:
            column += 1
        distance = abs(column)
        core = min(distance, knee)
        loss = core * core + 2 * knee * (distance - core)
        weight = 1 if strip < warmup else strip - warmup + 2
        if cap is not None and weight > cap:
            weight = cap
        score += weight * loss
        position += a
    return score
