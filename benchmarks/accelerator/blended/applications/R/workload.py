"""Budget lighting hire for a touring show that adds one LED bar each night.

Each venue supplies a base rig and x extra bars on night x, starting at zero.
The base hire includes setup. Its price rises at one or two crew thresholds
based on the bar count. Each extra bar also has a flat rental price.

A separate supplier rents whole power packs to cover the combined wattage.
Once the order exceeds the supplier's volume threshold, the lower rate
applies to every pack that night. All prices are in whole dollars.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    bar_watts = rng.choice((120, 150, 180, 200, 240))
    base_watts = rng.choice((600, 720, 840, 960))
    capacity = rng.choice((1600, 1800, 2000, 2400))
    # Add capacity minus one so floor division counts a partially used pack.
    offset = base_watts + capacity - 1

    bar_price = rng.randint(6, 14)
    span = rng.choice((8, 10, 12))
    base = rng.randrange(100, 181, 10)
    crew = rng.choice((60, 80, 100))
    larger = base + crew
    if rng.randrange(2):
        larger = ("if", "x", "<=", 0, 1, -2 * span, larger, larger + crew)
    setup = ("if", "x", "<=", 0, 1, -span, base, larger)
    rig = ("+", setup, ("*", bar_price, "x"))

    limit = rng.randint(5, 8)
    regular = rng.randint(38, 60)
    reduced = regular - rng.randint(2, 4)
    rate = ("if", "y", "<=", 0, 1, -limit, regular, reduced)
    cost = ("+", rig, ("*", rate, "y"))
    return n, bar_watts, offset, capacity, cost


def direct(n, a, b, d, expr):
    """Read the quote once, then total each night's invoice."""
    rig, power = expr[1:]
    setup, bar_price = rig[1], rig[2][1]
    first_limit = -setup[5]
    base, larger = setup[6:]
    if type(larger) is tuple:
        second_limit = -larger[5]
        middle, high = larger[6:]
    else:
        second_limit = n
        middle = high = larger
    rate = power[1]
    pack_limit = -rate[5]
    regular, reduced = rate[6:]

    total = 0
    for bars in range(n):
        packs = (a * bars + b) // d
        if bars <= first_limit:
            setup_price = base
        elif bars <= second_limit:
            setup_price = middle
        else:
            setup_price = high
        pack_price = regular if packs <= pack_limit else reduced
        total += setup_price + bars * bar_price + packs * pack_price
    return total
