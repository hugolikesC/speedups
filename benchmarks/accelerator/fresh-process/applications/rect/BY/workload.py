"""Order quantities and margins for a retailer's shift reports."""

from random import Random


_BANDS = ((1, 2), (2, 5), (5, 13), (13, 25), (25, 1000), (1, 1000))


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected n >= 1 and q >= 0")
    rng = Random(seed)
    rows = []
    boundaries = [0]
    while len(rows) < n:
        sale = rng.randrange(4) == 0
        shift_size = min(n - len(rows), rng.randrange(28, 131))
        for _ in range(shift_size):
            mix = rng.randrange(100)
            if mix < 4:
                units = 12 * rng.randrange(2, 51)
            elif mix < (55 if sale else 24):
                units = rng.randrange(5, 25)
            else:
                units = rng.randrange(1, 5)
            unit_margin = rng.randrange(20, 141 if sale else 261)
            handling = rng.randrange(70, 421)
            rows.append((units, units * unit_margin - handling))
        boundaries.append(len(rows))

    saved = []
    requests = []
    for _ in range(q):
        action = rng.randrange(100)
        if saved and action < 76:
            left, right, lo, hi = rng.choice(saved)
        elif not saved or action < 94:
            end = rng.randrange(1, len(boundaries))
            span = rng.choice((1, 7, 28, end))
            left, right = boundaries[max(0, end - span)], boundaries[end]
            lo, hi = rng.choice(_BANDS)
            report = (left, right, lo, hi)
            if len(saved) < 12:
                saved.append(report)
            else:
                saved[rng.randrange(len(saved))] = report
        else:
            # In a draft filter the quantity bounds are edited independently.
            left, right = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            lo, hi = rng.randrange(-2, 33), rng.randrange(-2, 65)
        requests.append((left, right, lo, hi))
    return tuple(rows), tuple(requests)
