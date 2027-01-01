"""Count procedural tile texture variants across possible source pack sizes.

A synthetic art library has ordered lists of base tiles and detail masks.
A pack takes the first x bases and first y masks. On each base the artist
can use a single mask, or assign two different masks to the raised and
recessed areas at one of several blend strengths. Count a variant once
per pack that offers it. Only the sources need storage in the pack.

The editor sets minimum library coverage, a range of source counts, a
byte budget and a validation budget. A base needs one validation pass.
A mask needs three because it can appear alone or in either blending role.

On a square with maximum count N >= 127, every selection between 29%
and 53% of each library fits. Both counts must reach at least 16% of N.
Even after rounding, these inner and outer squares bound the feasible
fraction between 5% and 85% of the grid.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    # A one-item minimum keeps the coverage ratios defined even for
    # empty inventories. A grid with no possible pair contributes zero.
    bases = max(1, width-1)
    masks = max(1, height-1)
    base_min = (bases*rng.randint(16, 19) + 99)//100
    mask_min = (masks*rng.randint(16, 19) + 99)//100
    min_sources = ((bases+masks)*rng.randint(26, 29) + 99)//100
    slots = (bases+masks)*rng.randint(53, 55)//100

    # Using all of one library requires at least a third of the other,
    # rounded up. Partial selections scale that target proportionally.
    base_target = (bases+2)//3
    mask_target = (masks+2)//3

    # Estimate one MiB per mask and roughly three MiB per packed base.
    # The odd base size and power-of-two mask size are always coprime.
    mask_bytes = 1 << 20
    base_bytes = 3*mask_bytes + 2*rng.randint(-100000, 100000) + 1
    storage = (base_bytes*bases + mask_bytes*masks)*rng.randint(59, 63)//100
    passes = (bases+3*masks)*rng.randint(59, 63)//100
    rules = ((-1, 0, -base_min), (0, -1, -mask_min),
             (-1, -1, -min_sources), (1, 1, slots),
             (mask_target, -bases, 0), (-masks, base_target, 0),
             (base_bytes, mask_bytes, storage), (1, 3, passes))

    # x*y single-mask variants plus strengths*x*y*(y-1) ordered blends.
    strengths = rng.randint(2, 6)
    c = (0, 0, 0, 0, 1-strengths, 0, 0, 0, strengths, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    """For each base count, convert the pack limits into a mask interval."""
    if width < 2 or height < 2:
        return 0
    base_min, mask_min = -rules[0][2], -rules[1][2]
    min_sources, slots = -rules[2][2], rules[3][2]
    mask_target, bases = rules[4][0], -rules[4][1]
    masks, base_target = -rules[5][0], rules[5][1]
    base_bytes, mask_bytes, storage = rules[6]
    passes = rules[7][2]
    strengths = c[8]
    total = 0
    for x in range(width):
        if x < base_min:
            continue
        if x + mask_min > slots:
            break
        least = max(mask_min, min_sources-x, (mask_target*x+bases-1)//bases)
        most = min(slots-x, masks*x//base_target, (passes-x)//3,
                   (storage-base_bytes*x)//mask_bytes)
        if least > most or least >= height:
            continue
        for y in range(height):
            if y > most:
                break
            if y >= least:
                total += x*y*(1 + strengths*(y-1))
    return total
