"""Sortable carton labels for a packing run along alternating aisles."""


def label():
    return "Packing box labels in shelf collection order"


def unique(seed, n):
    records = []
    first = seed * 10007
    for i in range(n):
        box = (first + i) % 10_000_000_000
        hall = b"NESW"[(seed + i // 97) % 4]
        aisle = 65 + (seed + 7 * i) % 20
        bay = 1 + (13 * seed + 37 * i) % 998
        tier = 65 + (seed + i // 2) % 6
        record = b"%c-%c-%03d-%c/%010d" % (hall, aisle, bay, tier, box)
        records.append(record.lower() if (seed + i // 5) % 2 else record)
    return tuple(records)


def convert(item):
    address, box = item.split(b"/")
    hall, aisle, bay, tier = address.upper().split(b"-")
    if (aisle[0] - ord("A")) % 2:
        bay = b"%03d" % (999 - int(bay))
    return b"".join((hall, aisle, bay, tier, b"/", box))


def fast(items):
    n = len(items)
    if n <= 3:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    keys = dict.fromkeys(items)
    if len(keys) <= 3:
        labels = tuple(map(convert, keys))
    else:
        lower = b"abcdefghijklmnopqrstuvwxyz"
        upper = lower.upper()
        digits = b"0123456789"
        forward = bytes.maketrans(lower, upper)
        reverse = bytes.maketrans(lower + digits, upper + digits[::-1])
        # A and a are both odd. Only a reversed bay needs a cut before the box.
        labels = tuple(
            item.translate(forward, b"-") if item[2] & 1
            else item[:9].translate(reverse, b"-") + item[9:]
            for item in keys
        )
    if len(keys) == n:
        return labels
    keys.update(zip(keys, labels))
    return tuple(map(keys.__getitem__, items))
