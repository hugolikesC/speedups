"""Measure day-to-day temperature swings over a sequence of daily means.

Readings are integers in tenths of a degree Celsius, in chronological order.
Sum the squared changes between consecutive readings. Divide the result by
100 to express it in °C². For example, [120, 145, 130] gives 25² + (-15)²
= 850, or 8.5 °C². Fewer than two readings give zero.
"""

from itertools import pairwise
from random import Random


def generate(seed, n):
    """Combine a synthetic 365-day seasonal cycle with persistent weather."""
    rng = Random(seed)
    start = rng.randrange(365)
    deviation = rng.randint(-40, 40)
    temperatures = []
    for day in range(start, start + n):
        days_from_midsummer = abs(day % 365 - 182)
        seasonal_mean = 230 - 3 * days_from_midsummer // 2
        # Carry over three quarters of yesterday's deviation, rounded to a tenth.
        deviation = (3 * deviation + 2) // 4 + rng.randint(-25, 25)
        temperatures.append(seasonal_mean + deviation)
    return (temperatures,)


def total(temperatures):
    score = 0
    for yesterday, today in pairwise(temperatures):
        change = today - yesterday
        score += change * change
    return score


def check(temperatures):
    # Expand each square. Interior readings contribute their squares twice.
    if not temperatures:
        return 0
    squares = sum(t * t for t in temperatures)
    products = sum(
        temperatures[i - 1] * temperatures[i] for i in range(1, len(temperatures))
    )
    return 2 * (squares - products) - temperatures[0] ** 2 - temperatures[-1] ** 2
