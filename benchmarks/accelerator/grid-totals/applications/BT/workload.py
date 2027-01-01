"""Score color balance across designs for a paper toy bridge.

Two end panels already show fixed areas of blue and gold. The designer
hangs x extra blue paper flags and y extra gold ones along the sides.
Width and height count the choices for each color, starting at zero flags.
All areas are in square centimeters. Each flag uses its full visible area
in paper. A design must cover a minimum area with flags and stay within
the paper allowance. Neither color may exceed its allowed multiple of
the other color's total area, including the end panels.

The score for a design is the squared difference between the two visible
areas. Summing this over the acceptable designs gives the numerator of
the mean squared color imbalance for a uniformly chosen design.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    blue = rng.choice((12, 15, 16, 18, 20, 24))
    gold = rng.choice((12, 15, 16, 18, 20, 24))
    fixed_blue = rng.randint(15, 24)
    fixed_gold = rng.randint(15, 24)
    blue_limit = rng.randint(2, 4)
    gold_limit = rng.randint(2, 4)

    # Scale the coverage request and stock allowance with the flag supply.
    supply = blue * max(0, width-1) + gold * max(0, height-1)
    minimum = (rng.randint(18, 28)*supply + 99) // 100
    budget = rng.randint(65, 80)*supply // 100
    rules = (
        (blue, gold, budget),
        (-blue, -gold, -minimum),
        (blue, -blue_limit*gold, blue_limit*fixed_gold - fixed_blue),
        (-gold_limit*blue, gold, gold_limit*fixed_blue - fixed_gold),
    )

    # Expand (initial + blue*x - gold*y)^2.
    initial = fixed_blue - fixed_gold
    cost = (initial*initial, 2*initial*blue, -2*initial*gold,
            blue*blue, -2*blue*gold, gold*gold, 0, 0, 0, 0)
    return width, height, rules, cost


def direct(width, height, rules, c):
    """Check designs in order, using the allowed gold area for each blue count."""
    if not width or not height:
        return 0
    (blue, gold, budget), (_, _, neg_min), blue_rule, gold_rule = rules
    blue_limit = -blue_rule[1] // gold
    initial = c[1] // (2*blue)
    score = 0
    for x in range(width):
        used = blue*x
        # Round the minimum gold area up so equality remains admissible.
        color_min = -((blue_rule[2] - used) // blue_limit)
        low = max(-neg_min - used, color_min)
        high = min(budget - used, gold_rule[2] - gold_rule[0]*x)
        if high < low:
            continue
        balance = initial + used
        for y in range(height):
            area = gold*y
            if area > high:
                break
            if area >= low:
                difference = balance - area
                score += difference*difference
    return score
