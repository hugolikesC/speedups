"""Estimate the change in payload from a new pallet packing pattern.

Sample n equally spaced pallet lengths from 80 to 160 cm. The measured
change in grams per usable centimetre per deck varies linearly between
the two endpoint trials. Long pallets use two decks with a crossbar.
Divide the signed total by n * (n - 1)**2 for the mean change in grams.
"""

from random import Random


def _scale(value):
    # Express fine sample spacings using only permitted integer leaves.
    if value <= 1000000:
        return value
    high, low = divmod(value, 1000000)
    return ("+", ("*", _scale(high), 1000000), low)


def generate(seed, n):
    draw = Random(seed).randint
    clearance = draw(4, 10)
    crossbar = draw(3, 7)
    switch_cm = draw(108, 136)
    short_loss = draw(5, 20)
    long_gain = draw(10, 35)

    # Both length and density retain the common denominator n - 1.
    scale = _scale(n - 1)
    extension = ("*", 80, "x")
    usable = 80 - clearance
    single = ("+", ("*", usable, scale), extension)
    deck = ("+", ("*", usable - crossbar, scale), extension)
    cutoff = (switch_cm - 80) * (n - 1)
    run = ("if", ">=", 0, 80, -cutoff, ("*", 2, deck), single)
    change = ("-", ("*", short_loss + long_gain, "x"), ("*", short_loss, scale))
    return n, ("*", run, change)


def direct(n, expr):
    _, run, change = expr
    _, _, _, width, offset, double, single = run
    _, decks, deck = double
    usable = single[1][1]
    bar = usable - deck[1][1]
    loss = change[2][1]
    gain = change[1][1] - loss
    intervals = n - 1
    total = 0
    for x in range(n):
        extra = width * x
        length = usable * intervals + extra
        if extra >= -offset:
            length = decks * (length - bar * intervals)
        # Interpolate the two signed endpoint measurements directly.
        density = gain * x - loss * (intervals - x)
        total += length * density
    return total
