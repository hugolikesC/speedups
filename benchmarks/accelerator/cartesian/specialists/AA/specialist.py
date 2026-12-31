"""One-pass summaries for the fixed railway kit expression."""


def _column_totals(rows):
    a = b = c = d = 0
    for x, y, z, w in rows:
        a += x
        b += y
        c += z
        d += w
    return a, b, c, d


def solve(tables, expr):
    """Evaluate the fixed four-table formula documented in README.md."""
    starters, packs, lots, orders = tables
    if not (starters and packs and lots and orders):
        return 0

    kits = extras = 0
    for cartons, per_carton, attached, loose in orders:
        bundles = cartons * per_carton
        kits += bundles
        extras += bundles * attached + loose
    if not (kits or extras):
        return 0

    straight, curve, turnout, buffer = _column_totals(lots)
    total = 0
    if kits and (straight or curve or turnout or buffer):
        a, b, c, d = _column_totals(starters)
        mass = a * straight + b * curve + c * turnout + d * buffer
        total = kits * len(packs) * mass

    if extras and (straight or turnout or buffer):
        track = loops = sidings = 0
        for count, length, branches, depth in packs:
            track += count * length + branches * depth
            loops += count
            sidings += branches
        mass = track * straight + (2 * loops + sidings) * turnout + sidings * buffer
        total += extras * len(starters) * mass
    return total
