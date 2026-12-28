"""Sort packed cartons into shelf order for a walk through alternating aisles."""

from operator import itemgetter


def label():
    return "Carton sort keys for alternating shelf aisles"


def unique(seed, n):
    tags = []
    for i in range(n):
        # Each shipment gets its own consecutive block of carton numbers.
        carton = seed * 8192 + i
        address = (seed * 101 + i * 2237) % (48 * 100 * 2 * 6)
        aisle, offset = divmod(address, 1200)
        bay, slot = divmod(offset, 12)
        side, level = divmod(slot, 6)
        tags.append(f"{aisle + 1:02d}-{bay:02d}{'LR'[side]}-{level + 1}:BX{carton:013d}")
    return tuple(tags)


def convert(item):
    aisle, stop, rest = item.split("-")
    if int(aisle) % 2 == 0:
        bay = 99 - int(stop[:2])
        side = "R" if stop[2] == "L" else "L"
        stop = f"{bay:02d}{side}"
    return aisle + stop + rest


def fast(items):
    n = len(items)
    if n < 8:
        return tuple(map(convert, items))

    # Repeated scans can share the whole key. Sample at most 48 labels.
    sample = items[::(n + 47) // 48]
    repeats = 4 * len(set(sample)) <= 3 * len(sample)
    rows = dict.fromkeys(items) if repeats else items
    flip = str.maketrans("0123456789LR", "9876543210RL")
    stops = {}
    keys = []
    for tag in rows:
        if tag[1] in "13579":
            keys.append(tag.replace("-", ""))
        else:
            stop = tag[3:6]
            reverse = stops.get(stop)
            if reverse is None:
                reverse = stop.translate(flip)
                stops[stop] = reverse
            keys.append(tag[:2] + reverse + tag[7:])
    if repeats:
        rows.update(zip(rows, keys))
        return itemgetter(*items)(rows)
    return tuple(keys)
