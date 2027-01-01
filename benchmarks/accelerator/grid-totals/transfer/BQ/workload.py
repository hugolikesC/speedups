"""Total coins for the recipes accepted by one sundae challenge.

The two pantry sliders set x scoops of berry ice cream and y of cocoa.
Each ticket gives a target recipe and a tolerance in scoops. Six gauges
measure berry aroma, tartness, cocoa richness, bitterness, colour balance
and sweetness. Each gauge permits its own largest change under a move of
the given radius from the target. A recipe must pass all six gauges.

A dish earns base and per-scoop coins. For a swirl, choose a berry scoop
and a cocoa scoop, then optionally a third distinct scoop. Each choice
earns a bonus that depends on the third flavour or its absence.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    berry = max(0, width-1)*rng.randint(45, 55)//100
    cocoa = max(0, height-1)*rng.randint(45, 55)//100
    radius = min(width, height)*rng.randint(31, 38)//100

    # The game stores fruit sweetness with 20 fractional bits. An odd
    # reading preserves full precision relative to one cocoa unit.
    unit = 1 << 20
    fruit = unit + rng.randrange(1-unit//16, unit//16, 2)

    # Keep the y coefficient positive on the upper side of each strip.
    # Thus the tartness gauge is written with its sign reversed.
    # The strips contain every grid point in the target disk.
    # Aroma and tartness imply 4*abs(dx) <= radius*sqrt(17),
    # and richness and bitterness give the same bound on 4*abs(dy).
    gauges = ((4, 1), (-4, 1), (1, 4), (-1, 4), (-1, 1), (fruit, unit))
    rules = []
    for u, v in gauges:
        target = u*berry + v*cocoa
        # The largest continuous gauge change is radius times the
        # normal length. Integer readings permit rounding it down.
        margin = isqrt(radius*radius*(u*u + v*v))
        rules.append((u, v, target+margin))
        rules.append((-u, -v, margin-target))

    dish = rng.randint(5, 15)
    red = rng.randint(2, 6)
    dark = rng.randint(2, 6)
    pair = rng.randint(10, 18)
    extra_red = rng.randint(1, 4)
    extra_dark = rng.randint(1, 4)
    # For each of x*y pairs there are x-1 and y-1 third-scoop choices.
    c = (dish, red, dark, 0, pair-extra_red-extra_dark, 0, 0,
         extra_red, extra_dark, 0)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    """Scan the cocoa counts using inclusive limits for each berry count."""
    if not width or not height:
        return 0
    aroma_hi, tart_hi, rich_hi, bite_hi, tint_hi, sweet_hi = (
        rule[2] for rule in rules[::2])
    aroma_lo, tart_lo, rich_lo, bite_lo, tint_lo, sweet_lo = (
        -rule[2] for rule in rules[1::2])
    fruit, unit, _ = rules[10]
    dish, red, dark, _, mix, _, _, extra_red, extra_dark, _ = c
    total = 0
    for x in range(width):
        four = 4*x
        sugar = fruit*x
        first = max(aroma_lo-four, tart_lo+four, (rich_lo-x+3)//4,
                    (bite_lo+x+3)//4, tint_lo+x, (sweet_lo-sugar+unit-1)//unit)
        last = min(aroma_hi-four, tart_hi+four, (rich_hi-x)//4,
                   (bite_hi+x)//4, tint_hi+x, (sweet_hi-sugar)//unit)
        if first > last or last < 0 or first >= height:
            continue
        fixed = dish + red*x
        per_cocoa = dark + x*(mix + extra_red*x)
        square = x*extra_dark
        for y in range(height):
            if y > last:
                break
            if y >= first:
                total += fixed + y*(per_cocoa + square*y)
    return total
