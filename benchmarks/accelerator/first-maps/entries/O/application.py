"""Plan warehouse replenishment in whole supplier cases."""


def label():
    return "Warehouse reorder quantities in full cases"


def unique(seed, n):
    packs = (1, 4, 6, 8, 10, 12, 16, 20, 24, 36, 48, 96)
    rows = []
    for i in range(n):
        product = seed * 10000 + i
        pack = packs[(seed + i) % len(packs)]
        on_hand = (73 * seed + 997 * i) % 10000
        allocated = (37 * seed + 239 * i) % (on_hand + 1)
        incoming = ((seed + 17 * i) % 50) * pack
        target = (113 * seed + 751 * i) % 10000
        row = (f"P{product},{on_hand:04d},{allocated:04d},"
               f"{incoming:04d},{target:04d},{pack:02d}")
        rows.append(row.encode("ascii"))
    return tuple(rows)


def convert(item):
    """Return units to order after allocations and scheduled receipts."""
    _, on_hand, allocated, incoming, target, pack = item.split(b",")
    available = int(on_hand) - int(allocated) + int(incoming)
    shortage = int(target) - available
    if shortage <= 0:
        return 0
    size = int(pack)
    return ((shortage + size - 1) // size) * size


def fast(items):
    n = len(items)
    if n > 1 and items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    work = items
    if n >= 64:
        middle = n // 2
        sample = items[:16] + items[middle - 8:middle + 8] + items[-16:]
        if len(set(sample)) <= 44:
            work = dict.fromkeys(items)

    result = []
    for row in work:
        # Zero separators put the quantity columns five decimal places
        # apart. Modulo 100001, successive powers of 100000 alternate sign.
        packed = int(row[-22:].replace(b",", b"0")) % 100_001_000
        if packed >= 20_000_000:
            result.append(0)
        else:
            shortage, size = divmod(packed, 1000)
            result.append(shortage + (-shortage % size))

    if len(work) == n:
        return tuple(result)
    by_row = dict(zip(work, result))
    return tuple(map(by_row.__getitem__, items))
