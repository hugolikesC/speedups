"""Six visible combinations of callback cost, ordering and edit shape."""
from random import Random


def channels(data):
    return data.count(0), data.count(9), data.count(128), data.count(255)


def add(left, right):
    a, b, c, d = left
    e, f, g, h = right
    return a+e, b+f, c+g, d+h


def edges(data):
    return len(data), data[:24], data[-24:]


def concatenate(left, right):
    n, prefix, last = left
    m, first, suffix = right
    return n + m, (prefix + first)[:24], (last + suffix)[-24:]


def position_sum(data):
    return len(data), sum(data), sum(i*v for i, v in enumerate(data))


def translate(left, right):
    n, total, weighted = left
    m, extra, moment = right
    return n + m, total + extra, weighted + moment + n * extra


def lowest(data):
    if not data:
        return 0, None, None
    value = min(data)
    return len(data), value, data.index(value)


def offset(left, right):
    n, v, i = left
    m, w, j = right
    if not m or n and v <= w:
        return n + m, v, i
    return n + m, w, n + j


def vary(rng, length, pattern):
    """Work in current byte coordinates. Every stream starts with all three edit types."""
    initial = rng.randbytes(length)
    edits = []
    cursor = length // 2
    for step in range(72):
        pos = rng.randrange(length-128)
        if pattern == "near":
            pos = min(length-128, max(0, cursor+rng.randrange(-8, 9)))
        elif pattern == "tail":
            pos = length-rng.randrange(1, 100)
        elif pattern == "edge":
            pos = 0 if step % 2 else length-8
        remove = 0 if step % 4 == 0 else min(length-pos, rng.randrange(1, 13))
        data = b"" if step % 4 == 1 else rng.randbytes(rng.randrange(1, 17))
        if step >= 3 and pattern == "replace" and step % 5:
            pos, remove = 0, length
            data = rng.randbytes(65536+rng.randrange(4096))
        elif step >= 3 and pattern == "paste" and step % 9 == 0:
            remove = min(length-pos, 8192)
            data = rng.randbytes(8192+rng.randrange(257))
        edits.append((pos, pos + remove, data))
        length += len(data)-remove
        cursor = pos + len(data)
    return initial, edits


def cases(seed):
    rng = Random(seed)
    jobs = (
        ("local-counters", 163840, "near", channels, add),
        ("pasted-counters", 131072, "paste", channels, add),
        ("replace-boundaries", 65536, "replace", edges, concatenate),
        ("tail-boundaries", 32768, "tail", edges, concatenate),
        ("first-minimum", 81920, "edge", lowest, offset),
        ("weighted-sum", 18432, "jump", position_sum, translate),
    )
    samples = {}
    for name, n, pattern, scan, merge in jobs:
        initial, edits = vary(rng, n, pattern)
        samples[name] = initial, scan, merge, edits
    return samples
