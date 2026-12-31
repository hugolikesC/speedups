"""Festival catering proposals grouped by the stall's service zone."""

from random import Random


def generate(seed, n):
    """Return a tree of six tables for n submissions, holds and withdrawals."""
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")
    rng = Random(seed)
    vendor_count = max(1, n // 4)
    stall_count = max(1, n // 6)

    # Menus and crews are local alternatives within a vendor.
    menus, crews = [], []
    preferred = []
    for vendor in range(vendor_count):
        preferred.append(rng.randrange(stall_count) // 8)
        for menu in range(rng.randint(1, min(4, n))):
            menus.append((rng.choice((1, 1, 2)), menu, rng.randrange(12), vendor))
        for crew in range(rng.randint(1, min(2, n))):
            crews.append((1, vendor, crew, rng.randint(2, 6)))

    # Each zone of up to eight stalls shares two service slots per day.
    shifts, kits = [], []
    for stall in range(stall_count):
        zone = stall // 8
        for offset in rng.sample(range(6), rng.randint(1, min(6, n))):
            slot = 6 * zone + offset
            shifts.append((rng.choice((0, 1, 1, 1, 2)), slot, stall, 1 + offset // 2))
        for kit in range(rng.randint(1, min(3, n))):
            kits.append((1, kit, stall, rng.choice((10, 15, 20))))

    # Adjacent stalls can use the same gate appointments for a given slot.
    windows = []
    slots = dict.fromkeys(row[1] for row in shifts)
    limit = min(3, n // len(slots))
    for slot in slots:
        for minutes in rng.sample((90, 60, 30), rng.randint(1, limit)):
            windows.append((1, slot, rng.randrange(4), minutes))

    # A withdrawal reverses one earlier positive bid at its original weight.
    bids, live = [], []
    for _ in range(n):
        if live and rng.randrange(8) == 0:
            i = rng.randrange(len(live))
            live[i], live[-1] = live[-1], live[i]
            w, vendor, stall, zone = live.pop()
            bids.append((-w, vendor, stall, zone))
        else:
            vendor = rng.randrange(vendor_count)
            if rng.randrange(4):
                start = preferred[vendor] * 8
                stall = rng.randrange(start, min(stall_count, start + 8))
            else:
                stall = rng.randrange(stall_count)
            bid = (rng.choice((0, 1, 1, 1, 1, 2)), vendor, stall, stall // 8)
            bids.append(bid)
            if bid[0]:
                live.append(bid)

    tables = tuple(map(tuple, (bids, menus, crews, shifts, kits, windows)))
    edges = ((0, 1, 3), (0, 1, 1), (0, 2, 2), (0, 2, 2), (3, 1, 1))
    return tables, edges, 3
