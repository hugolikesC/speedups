"""Exact order alternatives for the fixed nursery join tree."""


def _indexed_stock(lots, slots):
    # Both index spaces have an allocation budget of one cell per lot.
    # Python bounds checks catch large keys. Reject negative aliases explicitly.
    size = len(lots)
    booked = [0] * size
    capacity = [0] * size
    for weight, serial, _, _ in slots:
        if serial < 0:
            raise IndexError
        booked[serial] += 1
        capacity[serial] += weight

    counts = [0] * size
    scores = [0] * size
    for weight, _, key, serial in lots:
        if key < 0 or serial < 0:
            raise IndexError
        counts[key] += booked[serial]
        scores[key] += weight * capacity[serial]
    return counts, scores


def _indexed_orders(orders, seed, tray):
    seed_n, seed_w = seed
    tray_n, tray_w = tray
    counts = [0] * len(orders)
    scores = [0] * len(orders)
    last = 0
    for weight, variety, pool, bay in orders:
        if variety < 0 or pool < 0 or bay < 0:
            raise IndexError
        counts[bay] += seed_n[variety] * tray_n[pool]
        scores[bay] += weight * seed_w[variety] * tray_w[pool]
        if bay > last:
            last = bay
    return tuple((b, counts[b], scores[b]) for b in range(last + 1) if counts[b])


def _keyed_stock(lots, slots):
    booked = {}
    for weight, serial, _, _ in slots:
        n, total = booked.get(serial, (0, 0))
        booked[serial] = n + 1, total + weight
    stock = {}
    for weight, _, key, serial in lots:
        slot = booked.get(serial)
        if slot is not None:
            n, total = stock.get(key, (0, 0))
            stock[key] = n + slot[0], total + weight * slot[1]
    return stock


def _stock(lots, slots):
    try:
        return _indexed_stock(lots, slots)
    except IndexError:
        pass
    return _keyed_stock(lots, slots)


def _by_key(stock):
    if type(stock) is dict:
        return stock
    counts, scores = stock
    return {k: (n, scores[k]) for k, n in enumerate(counts) if n}


def _keyed_orders(orders, seed, tray):
    bays = {}
    for weight, variety, pool, bay in orders:
        s = seed.get(variety)
        if s is None:
            continue
        t = tray.get(pool)
        if t is None:
            continue
        n, total = bays.get(bay, (0, 0))
        bays[bay] = n + s[0] * t[0], total + weight * s[1] * t[1]
    return tuple((b, *bays[b]) for b in sorted(bays))


def solve(tables, edges, group):
    """Join D's seed and tray chains independently, grouping orders by bay."""
    if not all(tables):
        return ()
    orders, seeds, treatments, trays, washes = tables
    seed = _stock(seeds, treatments)
    tray = _stock(trays, washes)
    if type(seed) is tuple and type(tray) is tuple:
        try:
            return _indexed_orders(orders, seed, tray)
        except IndexError:
            pass
    # A sparse label can invalidate the order pass without changing either stock.
    return _keyed_orders(orders, _by_key(seed), _by_key(tray))
