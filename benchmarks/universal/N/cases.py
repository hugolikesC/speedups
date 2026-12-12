"""Three deterministic offline catalogue batches with changing demand."""

from random import Random


def _locations(seed):
    draw = Random(seed).random
    rows = []
    for i in range(4096):
        # The wave moves from one popular bin per zone into reserve stock.
        slot = 24 + i if draw() * 4096 < i else int(draw() * 24)
        position, zone = divmod(slot, 24)
        aisle, bay = divmod(position, 12)
        rows.append(f"{chr(65 + zone)}{aisle + 1:02d}-{bay + 1:02d}")
    return rows


def _zone(location):
    return location[0]


def _orders(seed):
    draw = Random(seed).random
    menus = ((2, 4, 6, 12), (3, 6, 12, 18), (4, 6, 12, 24), (2, 5, 10, 20))

    def offer(sku):
        unit_price = 90 + int(draw() * 900)
        sizes = menus[int(draw() * len(menus))]
        prices = [(s, s * unit_price - int(draw() * s * unit_price / 8)) for s in sizes]
        units = 6 + 2 * int(draw() * 13) + (draw() < 0.12)
        return sku, units, prices

    regular = [offer(i) for i in range(30)]
    rows = []
    for i in range(640):
        # Special orders first, then a large wave of routine restocks.
        common = draw() < (0.05 if i < 256 else 0.88)
        sku, units, prices = regular[int(draw() * len(regular))] if common else offer(30 + i)
        rows.append([f"P{sku:04d}", f"B{1 + i % 83:02d}", units, [list(p) for p in prices]])
    return rows


def _quote_key(row):
    return row[2], tuple(map(tuple, row[3]))


def _quote(row):
    """Minimum cents and pack counts for an exact fill, or None."""
    _, _, units, packs = row
    cost = [None] * (units + 1)
    chosen = [0] * (units + 1)
    cost[0] = 0
    for qty in range(1, units + 1):
        for size, cents in packs:  # increasing sizes, unlimited supply
            if size > qty:
                break
            prev = cost[qty - size]
            if prev is not None:
                total = prev + cents
                if cost[qty] is None or total < cost[qty]:
                    cost[qty] = total
                    chosen[qty] = size
    if cost[units] is None:
        return None
    counts = {}
    left = units
    while left:
        size = chosen[left]
        counts[size] = counts.get(size, 0) + 1
        left -= size
    return cost[units], tuple(sorted(counts.items()))


def _pick_lists(seed):
    draw = Random(seed).random
    series = 100_000 + int(draw() * 100_000)
    rows = []
    for wave in range(4):
        # Keep the same number of repeated jobs, but change which jobs recur.
        for ticket in sorted(range(384), key=lambda _: draw()):
            recurring = ticket < 192
            sku = series + wave * 500 + (ticket % 12 if recurring else ticket)
            if recurring == bool(wave % 2):
                # One tabletop and four sets of leg, foot and two bolts.
                leg, foot, bolt = 2000 + sku % 7, 3000 + sku % 5, 4000 + sku % 3
                rows.append((sku,) + (leg, foot, bolt, bolt) * 4)
            else:
                rows.append((sku,))
    return rows


def _counts(picks):
    if len(picks) == 1:
        return ((picks[0], 1),)
    counts = {}
    for sku in picks:
        counts[sku] = counts.get(sku, 0) + 1
    return tuple(sorted(counts.items()))


def cases(seed):
    """Yield a name, pure operation, fresh list factory and optional key."""
    yield "n-pick-zones", _zone, lambda: _locations(seed), None
    yield "n-casepacks", _quote, lambda: _orders(seed), _quote_key
    yield "n-kit-counts", _counts, lambda: _pick_lists(seed), None
