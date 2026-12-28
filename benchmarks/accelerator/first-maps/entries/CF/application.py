"""Convert a park inventory export to printable equipment labels."""

from itertools import repeat


def label():
    return "Normalize park amenity tags for inventory labels"


def unique(seed, n):
    kinds = (b"Bike rack", b"Bench", b"Picnic table", b"Path light", b"Map board",
             b"Gate", b"Bin", b"Shelter", b"Bollard")
    district, first = divmod(seed, 1_000_000)
    records = []
    for i in range(n):
        park = (district + first + i // 32) % 2000
        serial = (first + i) % 1_000_000
        kind = kinds[(park + serial) % len(kinds)]
        records.append(b"Park %04d/%s %06d" % (park, kind, serial))
    return tuple(records)


def convert(item):
    return item.upper().replace(b"/", b"-").replace(b" ", b"-")


def fast(items):
    n = len(items)
    if n < 4:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    table = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz/ ",
                            b"ABCDEFGHIJKLMNOPQRSTUVWXYZ--")
    if n >= 128 and len(set(items[:32])) <= 24:
        keys = dict.fromkeys(items)
        if 2 * len(keys) <= n:
            labels = dict(zip(keys, map(bytes.translate, keys, repeat(table))))
            return tuple(map(labels.__getitem__, items))
    return tuple(map(bytes.translate, items, repeat(table)))
