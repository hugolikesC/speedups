"""Offline rolling queries with a common interval and two short edges."""

from functools import partial
from itertools import accumulate, islice, repeat
from math import isqrt
from operator import add, sub
from random import Random


def label():
    return ("Line breaks across overlapping groups of document fragments",
            "Net stock changes over rolling calendar periods",
            "Peak audio levels over overlapping groups of frames",
            "Short document selections with no common interior")


def cases(seed):
    rng = Random(seed)

    def draw(size):
        return int(rng.random() * size)

    def cuts(n, low, span):
        return tuple(accumulate((low + draw(span) for _ in range(n)), initial=0))

    def wide(n):
        return tuple(n - k - draw(17) for k in (52, 8, 30, 75))

    def document(edges, widths):
        lines = ("New draft\n", "Update the label\n", "Save a copy\n", "Next item\n")
        text = "".join(lines[draw(4)] for _ in range(edges[-1] // 10 + 1))
        return "lines", text[:edges[-1]], edges, widths

    first = document(cuts(4096, 6, 16), wide(4096))
    days = cuts(2048, 0, 7)
    changes = tuple(draw(201) - 100 for _ in range(days[-1]))
    second = ("stock", changes, days, wide(2048))
    frames = cuts(1280, 1, 5)
    size = frames[-1]
    # Louder opening and closing passages around a quiet middle.
    levels = tuple(7000 + draw(2500) + 95 * max(0, 200 - min(i, size - 1 - i))
                   for i in range(size))
    third = ("peak", levels, frames, wide(1280))
    adverse = document(cuts(512, 1, 12), (1, 2 + draw(3), 5 + draw(3)))
    return {"first": first, "second": second, "third": third, "adverse": adverse}


def direct(payload):
    kind, data, cuts, widths = payload
    if kind == "lines":
        return tuple(tuple(map(data.count, repeat("\n"), cuts, cuts[w:])) for w in widths)
    if kind == "stock":
        return tuple(tuple(sum(data[i:j]) for i, j in zip(cuts, cuts[w:])) for w in widths)
    return tuple(tuple(max(data[i:j], default=0) for i, j in zip(cuts, cuts[w:]))
                 for w in widths)


def _block_peaks(data, cuts, widths):
    # Index blocks once. A whole block containing the global peak answers
    # a query immediately. Otherwise check two fringes and the block maxima.
    b = max(1, isqrt(len(data)))
    blocks = tuple(max(data[t:t + b]) for t in range(0, len(data), b))
    peak = max(blocks, default=0)
    top = blocks.index(peak) if blocks else -1

    def query(i, j):
        first, last = (i + b - 1) // b, j // b
        if first <= top < last:
            return peak
        if first >= last:
            return max(data[i:j], default=0)
        return max(max(data[i:first * b], default=0), max(blocks[first:last]),
                   max(data[last * b:j], default=0))

    return tuple(tuple(map(query, cuts, cuts[w:])) for w in widths)


def strong(payload):
    kind, data, cuts, widths = payload
    if len(widths) == 1 and widths[0] in (1, len(cuts) - 1):
        return direct(payload)
    if kind == "lines":
        counts = map(data.count, repeat("\n"), cuts, islice(cuts, 1, None))
        prefix = tuple(accumulate(counts, initial=0))
        return tuple(tuple(map(sub, prefix[w:], prefix)) for w in widths)
    if kind == "stock":
        get = tuple(accumulate(data, initial=0)).__getitem__
        return tuple(tuple(map(sub, map(get, cuts[w:]), map(get, cuts))) for w in widths)
    return _block_peaks(data, cuts, widths)


def _shared(reduce_span, combine, cuts, widths, first, h):
    center = reduce_span(cuts[h - 1], cuts[first])
    starts, ends = cuts[h - 1::-1], cuts[first:]
    before = map(reduce_span, starts[1:], starts)
    after = map(reduce_span, ends, ends[1:])
    left = tuple(accumulate(before, combine, initial=center))[::-1]
    right = tuple(accumulate(after, combine, initial=0))
    return tuple(tuple(map(combine, left, right[w - first:])) for w in widths)


def optimized(payload):
    kind, data, cuts, widths = payload
    first = min(widths)
    h = len(cuts) - first
    if h > first:
        return strong(payload)
    if kind == "lines":
        reduce_span = partial(data.count, "\n")
    elif kind == "stock":
        def reduce_span(i, j):
            return sum(data[i:j])
    else:
        def reduce_span(i, j):
            return max(data[i:j], default=0)
    if cuts[0] == cuts[h - 1] and cuts[first] == cuts[-1]:
        value = reduce_span(cuts[0], cuts[-1])
        return tuple((value,) * (len(cuts) - w) for w in widths)
    return _shared(reduce_span, max if kind == "peak" else add, cuts, widths, first, h)
