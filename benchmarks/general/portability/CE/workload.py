"""Convert label production orders from shop terminals into stock requirements."""

from random import Random


def compute(row):
    labels = row[2]
    if row[3]:
        labels *= row[4]
    across = row[6]
    if not row[5]:
        capacity = across * row[7]
        sheets = (labels + capacity - 1) // capacity
        return labels, sheets + row[8], 0, sheets * capacity - labels

    repeats = (labels + across - 1) // across
    distance = repeats * row[9]
    if row[10]:
        # One thousandth of an inch is exactly 127/5000 millimetres.
        mm = (distance * 127 + 4999) // 5000
    else:
        mm = (distance + 9) // 10
    return labels, 0, mm + row[11], repeats * across - labels


def special(rows, requests):
    """Calculate quantity and excess together with a single divmod per order."""
    result = []
    for r in rows:
        qty = r[2] * r[4] if r[3] else r[2]
        if r[5]:
            negative_runs, extra = divmod(-qty, r[6])
            distance = negative_runs * r[9]
            # Subtracting a negative floor rounds the total length up.
            stock = r[11] - (distance * 127 // 5000 if r[10] else distance // 10)
            result.append((qty, 0, stock, extra))
        else:
            negative_sheets, extra = divmod(-qty, r[6] * r[7])
            result.append((qty, r[8] - negative_sheets, 0, extra))
    return tuple(result)


def cases(seed):
    random = Random(seed).random

    def choose(items):
        return items[int(random() * len(items))]

    def between(lo, hi):
        return lo + int(random() * (hi - lo + 1))

    # Terminals are configured independently for order quantities and pitch.
    settings = ((0, 0), (1, 1), (0, 1), (1, 0))
    queues = tuple(between(80, 120) for _ in settings)

    def order(device, serial, custom):
        packs, imperial = settings[device]
        pack_size = choose((10, 25, 50, 100, 250)) if packs else 0
        if custom:
            count = between(1, 120 if packs else 6000)
        elif packs:
            count = choose((1, 2, 4, 5, 10, 20, 40))
        else:
            count = choose((50, 100, 250, 500, 1000, 2500, 5000))
        header = (device, serial, count, packs, pack_size)
        if between(1, 3) == 1:
            if custom:
                across, down = between(1, 5), between(2, 14)
            else:
                across, down = choose(((2, 4), (3, 7), (2, 5), (4, 11)))
            return header + (0, across, down, between(0, 3), 0, imperial, 0)

        if custom:
            across = between(1, 6)
            pitch = between(400, 4700) if imperial else between(100, 1200)
            leader = between(100, 1500)
        else:
            across = choose((1, 2, 3, 4))
            pitch = choose((500, 1000, 1250, 2000) if imperial else (127, 250, 381, 508))
            leader = choose((250, 500, 1000))
        return header + (1, across, 0, 0, pitch, imperial, leader)

    ordinary = tuple(order(device, serial, False)
                     for device, size in enumerate(queues)
                     for serial in range(1, size + 1))
    adverse = tuple(order(device, serial, True)
                    for serial in range(1, max(queues) + 1)
                    for device, size in enumerate(queues) if serial <= size)
    return {"ordinary": (ordinary, ()), "adverse": (adverse, ())}
