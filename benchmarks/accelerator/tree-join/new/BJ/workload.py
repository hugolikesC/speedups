"""Spare-part sourcing alternatives after a stockroom audit."""

from math import isqrt
from random import Random


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected n between 1 and 8192")
    rng = Random(seed)
    parts = (n + 3) // 4
    common = (parts + 7) // 8
    materials = min(4, parts)
    styles = min(4, n // materials)
    treatments = materials * styles
    environments = min(3, n // treatments)
    vendors = min(n, 12, 2 + isqrt(parts))

    # Each kit has one standard fitting and distinct additional parts.
    # A material and the kit's service environment determine its finish rule.
    lines = []
    kit = 0
    while len(lines) < n:
        size = min(rng.randint(3, 9), parts, n - len(lines))
        fitting = rng.randrange(common)
        others = rng.sample(range(parts - 1), size - 1)
        selected = (fitting,) + tuple(p if p < fitting else p + 1 for p in others)
        environment = rng.randrange(environments)
        for part in selected:
            rule = (part % materials) * environments + environment
            lines.append((rng.choice((1, 1, 2)), part, kit, rule))
        kit += 1

    # Bin weights record newly usable, unchanged or withdrawn stock locations.
    bins = []
    for part in range(parts):
        count = rng.choice((1, 2, 3) if part < common else (1, 1, 2))
        for slot in range(min(n // parts, count)):
            change = rng.choice((-1, 0, 0, 0, 1))
            bins.append((change, 3 * part + slot, part, rng.randrange(8)))

    # A treatment is a material-specific style shared between compatible rules.
    finishes = tuple(
        (1, (rule // environments) * styles + style, style, rule)
        for rule in range(materials * environments)
        for style in rng.sample(range(styles), rng.randint(1, styles))
    )
    max_bids = min(4, vendors, n // treatments)
    bids = tuple(
        (1, rng.randint(1, 21), supplier, treatment)
        for treatment in range(treatments)
        for supplier in rng.sample(range(vendors), rng.randint(1, max_bids))
    )
    # Suppliers retain their bids even while their approval is suspended.
    suppliers = tuple(
        (rng.choice((1, 1, 1, 1, 0)), supplier, rng.randrange(4), rng.randint(1, 3))
        for supplier in range(vendors)
    )
    tables = (tuple(lines), tuple(bins), finishes, bids, suppliers)
    edges = ((0, 1, 2), (0, 3, 3), (2, 1, 3), (3, 2, 1))
    return tables, edges, 2
