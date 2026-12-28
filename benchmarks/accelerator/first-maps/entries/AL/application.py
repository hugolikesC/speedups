"""Canonical image keys for a museum exhibit catalogue."""

from functools import cache


def label():
    return "Uppercase museum exhibit image keys"


def unique(seed, n):
    collections = ("Clocks", "Ceramics", "Prints", "Toys", "Textiles")
    views = ("Front", "Back", "Detail01", "Detail02")
    keys = []
    for i in range(n):
        number, angle = divmod(i, 4)
        collection = collections[(number + seed) % len(collections)]
        key = f"{collection}.{seed:04d}.{number + 1:04d}.{views[angle]}"
        # Different catalogue exports use different capitalization.
        style = (number // 5 + seed) % 3
        if style == 1:
            key = key.lower()
        elif style == 2:
            key = key.upper()
        keys.append(key)
    return tuple(keys)


def convert(item):
    return item.upper()


def fast(items):
    n = len(items)
    if n >= 128:
        first = items[0]
        if first == items[1] == items[-1] and items.count(first) == n:
            return (first.upper(),) * n
        if len(set(items[:32])) <= 8:
            return tuple(map(cache(str.upper), items))
    return tuple(map(str.upper, items))
