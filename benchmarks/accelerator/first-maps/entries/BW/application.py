"""Canonical room labels for a venue directory."""

from itertools import repeat


def label():
    return "Standardize room labels for a venue directory"


def unique(seed, n):
    site, start = divmod(seed - 1, 65536)
    prefix = "".join(chr(97 + site // place % 26) for place in (676, 26, 1))
    step = 2 * (seed % 32768) + 1
    labels = []
    for i in range(n):
        address = (start + i * step) % 65536
        building, unit = divmod(address, 2048)
        floor, door = divmod(unit, 64)
        # Two directory exports use different separators and building tags.
        if building % 2:
            text = f"{prefix}_B{building + 1:02d}_{floor + 1:02d}{door + 1:02d}"
        else:
            text = f"{prefix}/b{building + 1:02d}/{floor + 1:02d}{door + 1:02d}"
        labels.append(text.encode("ascii"))
    return tuple(labels)


def convert(item):
    return item.upper().replace(b"/", b"-").replace(b"_", b"-")


def fast(items):
    if not items:
        return ()
    first = items[0]
    if first == items[-1] and items.count(first) == len(items):
        return (convert(first),) * len(items)
    table = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz/_",
                            b"ABCDEFGHIJKLMNOPQRSTUVWXYZ--")
    return tuple(map(bytes.translate, items, repeat(table)))
