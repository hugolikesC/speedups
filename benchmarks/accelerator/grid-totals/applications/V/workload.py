"""Count production schedules and sample assignments for two coffee blends.

A roaster packs x cartons of blend A and y of blend B for one delivery.
The largest possible counts are width-1 and height-1. The order has a
minimum size in cartons and a minimum share of each blend by carton count.
Van space is in litres and packing time is in seconds. The smaller A cartons
take longer to pack because they hold more individual sachets.

Each plan identifies one numbered carton of each blend for tasting and a
third, distinct carton to hold sealed. A run of x and y cartons has x*y
choices for the tasting pair, then x+y-2 choices for the sealed sample.
The total counts complete plans across feasible production quantities.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    stock_a = max(0, width - 1)
    stock_b = max(0, height - 1)

    # Order size scales with the scarcer blend. At least three cartons
    # are required to assign the three samples.
    fraction = rng.randint(25, 50)
    minimum = max(3, (min(stock_a, stock_b) * fraction + 99) // 100)
    # At most a_per_b cartons of A per B, and conversely for B per A.
    # These impose minimum shares 1/(1+a_per_b) and 1/(1+b_per_a).
    a_per_b = rng.randint(2, 4)
    b_per_a = rng.randint(2, 4)

    litres_a, litres_b = rng.randint(4, 6), rng.randint(8, 12)
    seconds_a, seconds_b = rng.randint(45, 65), rng.randint(20, 35)
    full_space = stock_a * litres_a + stock_b * litres_b
    full_time = stock_a * seconds_a + stock_b * seconds_b
    van = full_space * rng.randint(55, 74) // 100
    shift = full_time * rng.randint(55, 74) // 100
    rules = ((-1, -1, -minimum),
             (1, -a_per_b, 0),
             (-b_per_a, 1, 0),
             (litres_a, litres_b, van),
             (seconds_a, seconds_b, shift))
    return width, height, rules, (0, 0, 0, 0, -2, 0, 0, 1, 1, 0)


def direct(width, height, rules, c):
    """Check the limits once per A quantity and count each allowed B quantity."""
    if width < 2 or height < 2:
        return 0
    order, share_b, share_a, space, packing = rules
    minimum = -order[2]
    a_per_b, b_per_a = -share_b[1], -share_a[0]
    litres_a, litres_b, van = space
    seconds_a, seconds_b, shift = packing
    pair_adjustment, extra_a, extra_b = c[4], c[7], c[8]
    max_a = a_per_b * (height - 1)
    quantities_b = range(height)
    total = 0
    for x in range(width):
        if x > max_a:
            break
        first = max(minimum - x, (x + a_per_b - 1) // a_per_b)
        last = min(b_per_a * x, (van - x * litres_a) // litres_b,
                   (shift - x * seconds_a) // seconds_b)
        if first > last:
            continue
        # Slicing a range clips to available B stock without making a list.
        offset = pair_adjustment + extra_a * x
        for y in quantities_b[first:last + 1]:
            total += x * y * (offset + extra_b * y)
    return total
