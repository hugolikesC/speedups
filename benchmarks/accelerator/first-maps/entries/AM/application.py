"""Prepare sound effect clip labels for a project browser's search index."""

from itertools import repeat


def label():
    return "Normalize sound effect clip labels for search"


def unique(seed, n):
    effects = (
        b"Door-Latch", b"Paper-Rustle", b"Boots-Gravel", b"Key-Jingle",
        b"Cup-Clink", b"Wind-Trees", b"Drawer-Slide", b"Rain-Window",
    )
    mics = (b"BOOM", b"Close", b"ROOM")
    labels = []
    for index in range(n):
        reel, take = divmod(index, 64)
        effect = effects[(seed + reel + take // 8) % len(effects)]
        mic = mics[(seed + take) % len(mics)]
        labels.append(b"P%04d_%b_%b_R%03d-T%02d" %
                      (seed, effect, mic, reel + 1, take + 1))
    return tuple(labels)


def convert(item):
    return item.lower().replace(b"_", b" ").replace(b"-", b" ")


def fast(items):
    n = len(items)
    keys = items
    # Reused clips can occur many times in a timeline.
    if n >= 64:
        sample = len(set(items[:16]))
        if sample == 1 and items.count(items[0]) == n:
            return (convert(items[0]),) * n
        if sample <= 4:
            keys = dict.fromkeys(items)
    if len(keys) < 8:
        results = map(convert, keys)
    else:
        table = bytes.maketrans(b"ABCDEFGHIJKLMNOPQRSTUVWXYZ_-",
                                b"abcdefghijklmnopqrstuvwxyz  ")
        results = map(bytes.translate, keys, repeat(table))
    if len(keys) == n:
        return tuple(results)
    values = dict(zip(keys, results))
    return tuple(map(values.__getitem__, items))
