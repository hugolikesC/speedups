"""Score the timing of two projected clocks in a public square.

Each show pairs a reference flash with one from a synthetic seasonal clock.
Its flash starts late and shifts earlier by a fraction of a tick per day.
The controller rounds the signed delay down to whole ticks of 100 ms.
Delays are relative to the cue, with no wrapping at midnight.

The artist allows different early and late margins. Each show contributes
the square of the number of ticks outside those margins. The season score
sums these penalties over all shows. The opening festival and an optional
closing festival have more shows per day, including both boundary dates.
"""

from math import isqrt
from random import Random


def _festival(centre, radius, shows, otherwise):
    return ("if", "x", "<=", 1, -2*centre, centre*centre - radius*radius,
            shows, otherwise)


def generate(seed, n):
    """Choose a synthetic clock drift and a seasonal show calendar."""
    rng = Random(seed)
    divisor = rng.choice((10, 12, 16, 20))
    advance = rng.randint(3, 7)
    # On the alignment day the remaining delay is less than one daily
    # advance. The next day is the first with a negative rounded delay.
    alignment = rng.randint(60, 90)
    initial = advance*alignment + rng.randrange(advance)

    # Even the nearest festival date is at least 33 days from alignment,
    # far enough for the extra shows to affect the score on either side.
    ordinary = rng.randint(3, 8)
    shows = ordinary
    if rng.randrange(2):
        closing = alignment + rng.randint(40, 55)
        shows = _festival(closing, rng.randint(2, 7),
                          ordinary + rng.randint(1, 5), ordinary)
    shows = _festival(rng.randint(10, 20), rng.randint(2, 7),
                      ordinary + rng.randint(3, 8), shows)

    early = rng.randint(1, 3)
    late = rng.randint(1, 3)
    lead = ("-", -early, "y")
    lag = ("-", "y", late)
    score = ("if", "y", "<", 0, 1, early, ("*", lead, lead),
             ("if", "y", ">", 0, 1, -late, ("*", lag, lag), 0))
    return n, -advance, initial, divisor, ("*", shows, score)


def _dates(festival):
    centre = -festival[4] // 2
    radius = isqrt(centre*centre - festival[5])
    return centre - radius, centre + radius


def direct(n, a, b, d, expr):
    """Schedule the daily shows and score each day's common delay."""
    _, opening, score = expr
    first, last = _dates(opening)
    opening_shows, rest = opening[6:]
    if type(rest) is int:
        ordinary = rest
        closing_first = closing_last = -1
        closing_shows = 0
    else:
        closing_first, closing_last = _dates(rest)
        closing_shows, ordinary = rest[6:]
    early, late = score[5], -score[7][5]

    total = 0
    for day in range(n):
        if first <= day <= last:
            shows = opening_shows
        elif closing_first <= day <= closing_last:
            shows = closing_shows
        else:
            shows = ordinary
        delay = (a*day + b) // d
        if delay < -early:
            excess = -early - delay
        elif delay > late:
            excess = delay - late
        else:
            continue
        total += shows * excess * excess
    return total
