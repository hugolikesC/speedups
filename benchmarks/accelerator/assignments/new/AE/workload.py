"""Nightly occupancy and billing for three-night parcel holds."""

from random import Random


NAMES = ("intake", "growth", "first", "second", "due", "released", "nights", "cents")
SOURCE = (
    "released += due\n"
    "due, second, first = second, first, intake\n"
    "nights += first + second + due\n"
    "cents += 35 * second + 65 * due\n"
    "intake += growth"
)


def generate(seed):
    rng = Random(seed)
    intake = rng.randint(0, 180)
    growth = rng.randint(0, 3)
    first, second, due = (rng.randint(0, 180) for _ in range(3))
    released = rng.randint(0, 8000)
    nights = first + 2 * second + 3 * (due + released)
    cents = 35 * second + 100 * (due + released)
    return intake, growth, first, second, due, released, nights, cents


def direct(state, ticks):
    intake, growth, first, second, due, released, nights, cents = state
    for _ in range(ticks):
        released += due
        due, second, first = second, first, intake
        nights += first + second + due
        cents += 35 * second + 65 * due
        intake += growth
    return intake, growth, first, second, due, released, nights, cents
