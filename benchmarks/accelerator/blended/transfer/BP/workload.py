"""Measure how much a synthetic puzzle series needs rebalancing.

A test solver starts above the target score. Its forecast margin falls
by a fixed number of ticks per level. Round down to whole points so even
a fractional miss counts as a shortfall. The designers tolerate more
surplus than deficit. Each level outside that band earns review points
for opening a report plus a squared penalty for the excess. Shortfalls
carry more weight. Ranked levels and optional finals take priority over
practice levels. All scores and weights are synthetic.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    ticks = rng.choice((4, 8, 10, 12, 16))
    loss = rng.randint((ticks + 4) // 5, 3 * ticks // 4)
    margin = rng.randint(11, 18) * ticks + rng.randrange(ticks)

    practice = rng.randint(2, 5)
    ranked = rng.randint(2, 3)
    if rng.randrange(2):
        finals = max(practice + 1, n * rng.randint(70, 90) // 100)
        ranked = ("if", "x", ">=", 0, 1, -finals, rng.randint(4, 6), ranked)
    priority = ("if", "x", "<", 0, 1, -practice, 1, ranked)

    deficit = rng.randint(1, 3)
    surplus = deficit + rng.randint(1, 2)
    report = rng.randint(1, 4)
    severity = rng.randint(2, 5)
    below = ("+", "y", deficit)
    above = ("-", "y", surplus)
    penalty = ("if", "y", "<", 0, 1, 0,
               ("*", severity, ("*", below, below)), ("*", above, above))

    # (y + deficit)*(y - surplus) is positive only outside the band.
    points = ("if", "y", ">", 1, deficit - surplus, -deficit * surplus,
              ("+", report, penalty), 0)
    return n, -loss, margin, ticks, ("*", priority, points)


def direct(n, a, b, d, expr):
    _, priority, points = expr
    practice = -priority[5]
    ranked = priority[7]
    if isinstance(ranked, tuple):
        finals, final_weight, ranked = -ranked[5], ranked[6], ranked[7]
    else:
        finals, final_weight = n, ranked

    # Recover the two inclusive endpoints once for the ordinary scorecard.
    linear, constant = points[4:6]
    width = isqrt(linear * linear - 4 * constant)
    low, high = (-linear - width) // 2, (-linear + width) // 2
    _, report, penalty = points[6]
    severity = penalty[6][1]

    total = 0
    margin = b
    for level in range(n):
        gap = margin // d
        margin += a
        if low <= gap <= high:
            continue
        if level < practice:
            weight = 1
        elif level < finals:
            weight = ranked
        else:
            weight = final_weight
        if gap < low:
            extra = severity * (low - gap) ** 2
        else:
            extra = (gap - high) ** 2
        total += weight * (report + extra)
    return total
