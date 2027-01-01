"""Estimate packing labor across feasible fabric assortments for a showroom.

A shipment contains x outer fabric rolls and y lining rolls, each in a
different color. The stock limits are width-1 and height-1. The buyer
limits how many outer colors can share a lining and how many lining
options can accompany each outer color. A fixed allowance also caps the
number of outer colors beyond the first match per lining. As orders grow,
that allowance tightens the required mix.

The shipment must meet a minimum roll count and fit a rack. Each lining
uses one slot and each thicker outer roll uses two or three. The packing
team sets up a carton, wraps each roll and inserts one pairing card for
every outer and lining combination. The result sums the estimated seconds
over all eligible assortments. All times and limits are synthetic.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    stock = max(0, min(width, height) - 1)
    share = rng.randint(2, 4)
    options = rng.randint(2, 3)
    allowance = max(1, stock * rng.randint(16, 24) // 100)
    outer_size = rng.randint(2, 3)
    slots = max(outer_size + 1, (outer_size + 1) * stock * rng.randint(60, 78) // 100)
    minimum = max(2, stock * rng.randint(10, 20) // 100)

    # The mix alone needs y >= max(ceil(x/share), x-allowance).
    rules = ((1, -share, 0), (-options, 1, 0), (1, -1, allowance),
             (outer_size, 1, slots), (-1, -1, -minimum))
    setup = rng.randint(40, 90)
    wrap_outer = rng.randint(25, 45)
    wrap_lining = rng.randint(12, 24)
    card = rng.randint(2, 6)
    c = (setup, wrap_outer, wrap_lining, 0, card, 0, 0, 0, 0, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    """Charge the wrap and card times for each eligible order."""
    if width < 2 or height < 2:
        return 0
    share, options = -rules[0][1], -rules[1][0]
    allowance = rules[2][2]
    outer_size, _, slots = rules[3]
    minimum = -rules[4][2]
    setup, wrap_outer, wrap_lining, _, card = c[:5]
    seconds = 0
    for x in range(width):
        space = slots - outer_size*x
        if space < 1:
            break
        least = max((x+share-1)//share, x-allowance, minimum-x)
        most = min(options*x, space)
        if least > most or least >= height:
            continue
        fixed = setup + wrap_outer*x
        per_lining = wrap_lining + card*x
        for y in range(height):
            if y < least:
                continue
            if y > most:
                break
            seconds += fixed + per_lining*y
    return seconds
