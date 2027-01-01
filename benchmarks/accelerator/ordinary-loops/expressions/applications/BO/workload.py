"""Count full boxes of apples shipped over a growing daily harvest.

A shop takes a fixed number of loose apples each morning. The orchard
packs the rest in boxes of equal size and sells any leftovers at its
stall that day. Box size is measured in apples per box.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_harvest = rng.randint(240, 1800)
    daily_growth = rng.randint(3, 65)
    loose_order = rng.randint(15, 120)
    box_size = rng.choice((24, 36, 48, 60, 72))
    return n, first_harvest, daily_growth, loose_order, box_size


def total(days, first_harvest, daily_growth, loose_order, box_size):
    return sum(
        (first_harvest + day * daily_growth - loose_order) // box_size
        for day in range(days)
    )


def check(days, first_harvest, daily_growth, loose_order, box_size):
    # Subtract all loose sales from the harvest before counting boxes.
    harvested = days * first_harvest + daily_growth * days * (days - 1) // 2
    available = first_harvest - loose_order
    stall_sales = 0
    for day in range(days):
        stall_sales += available % box_size
        available += daily_growth
    return (harvested - days * loose_order - stall_sales) // box_size
