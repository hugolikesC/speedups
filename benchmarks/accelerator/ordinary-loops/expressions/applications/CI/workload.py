"""Sum freight quotes in cents for mixed shipments of boxes and crates.

Each shipment contains at least one of each. A carrier quotes only loads
between its minimum consignment weight and its vehicle limit, both in kg.
Count each feasible pair of quantities once, even if the quotes coincide.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    box_kg = rng.randint(3, 8)
    crate_kg = rng.randint(12, 24)
    lightest = box_kg + crate_kg
    extra = max(n - 1, 0) * box_kg + max(h - 1, 0) * crate_kg
    min_kg = lightest + extra * rng.randint(18, 30) // 100
    max_kg = lightest + extra * rng.randint(68, 82) // 100
    pickup = rng.randint(1200, 3500)
    box_fee = rng.randint(35, 90)
    crate_fee = rng.randint(120, 300)
    return n + 1, h + 1, box_kg, crate_kg, min_kg, max_kg, pickup, box_fee, crate_fee


def total(box_stop, crate_stop, box_kg, crate_kg, min_kg, max_kg, pickup, box_fee, crate_fee):
    return sum(
        pickup + boxes * box_fee + crates * crate_fee
        for boxes in range(1, box_stop)
        for crates in range(1, crate_stop)
        if boxes * box_kg + crates * crate_kg >= min_kg
        and boxes * box_kg + crates * crate_kg <= max_kg
    )


def check(box_stop, crate_stop, box_kg, crate_kg, min_kg, max_kg, pickup, box_fee, crate_fee):
    # For each crate count, the eligible box counts form an integer interval.
    cents = 0
    for crates in range(1, crate_stop):
        weight = crates * crate_kg
        first = max(1, (min_kg - weight + box_kg - 1) // box_kg)
        last = min(box_stop - 1, (max_kg - weight) // box_kg)
        if first <= last:
            choices = last - first + 1
            box_count = (first + last) * choices // 2
            cents += choices * (pickup + crates * crate_fee) + box_count * box_fee
    return cents
