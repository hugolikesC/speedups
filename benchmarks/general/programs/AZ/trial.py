"""Compute overlapping slices of a transformed sequence from one source batch."""

from bisect import bisect_left
from itertools import accumulate
from random import Random


def label():
    return (
        "Expand overlapping strips of indexed image pixels to RGB",
        "Export selected ranges of sales records as CSV, omitting voids",
        "Locate upward threshold crossings near signal landmarks",
        "Uppercase short disjoint text fields for a search index",
    )


def _rows(records, a, b):
    return [b"%d,%d,%d\n" % (number, qty, qty * cents) if not void else b""
            for number, qty, cents, void in records[a:b]]


def _unpack(payload):
    # The original variable-width codebook job has no operation tag.
    if len(payload) == 3:
        data, table, windows = payload
        return "expand", data, table, windows
    return payload


def _render(op, data, arg, a, b):
    if op == "rgb" or op == "expand":
        return b"".join(map(arg.__getitem__, data[a:b]))
    if op == "sales":
        return b"".join(_rows(data, a, b))
    if op == "rises":
        return tuple(i for i in range(max(1, a), b) if data[i - 1] < arg <= data[i])
    if op == "upper":
        return data[a:b].upper()
    raise ValueError("unknown transformation")


def _projector(op, data, arg, lo, hi):
    """Build one contiguous result and map source boundaries into it."""
    if op == "sales" or op == "expand":
        rows = (_rows(data, lo, hi) if op == "sales"
                else list(map(arg.__getitem__, data[lo:hi])))
        offsets = tuple(accumulate(map(len, rows), initial=0))
        packed = b"".join(rows)
        return lambda a, b: packed[offsets[a - lo]:offsets[b - lo]]
    packed = _render(op, data, arg, lo, hi)
    if op == "rises":
        return lambda a, b: packed[bisect_left(packed, a):bisect_left(packed, b)]
    stride = 3 if op == "rgb" else 1
    return lambda a, b: packed[(a - lo) * stride:(b - lo) * stride]


def direct(payload):
    op, data, arg, windows = _unpack(payload)
    return tuple(_render(op, data, arg, a, b) for a, b in windows)


def strong(payload):
    """Cache exact results or build one index over the entire requested extent."""
    op, data, arg, windows = _unpack(payload)
    if len(windows) < 2:
        return direct(payload)
    replies = dict.fromkeys(windows)
    lo, hi, volume = len(data), 0, 0
    for a, b in replies:
        if a < lo:
            lo = a
        if b > hi:
            hi = b
        volume += b - a
    if volume <= hi - lo:
        if len(replies) == len(windows):
            return direct(payload)
        for pair in replies:
            replies[pair] = _render(op, data, arg, pair[0], pair[1])
    else:
        get = _projector(op, data, arg, lo, hi)
        if len(replies) == len(windows):
            return tuple(get(a, b) for a, b in windows)
        for pair in replies:
            replies[pair] = get(*pair)
    return tuple(map(replies.__getitem__, windows))


def optimized(payload):
    """Project one packed result per connected group of distinct requests."""
    op, data, arg, windows = _unpack(payload)
    if len(windows) < 2:
        return direct(payload)
    replies = dict.fromkeys(windows)
    spans = sorted(replies)
    i = 0
    while i < len(spans):
        lo, hi = spans[i]
        j = i + 1
        while j < len(spans) and spans[j][0] < hi:
            if spans[j][1] > hi:
                hi = spans[j][1]
            j += 1
        if j == i + 1:
            replies[spans[i]] = _render(op, data, arg, lo, hi)
        else:
            get = _projector(op, data, arg, lo, hi)
            for p in range(i, j):
                pair = spans[p]
                replies[pair] = get(*pair)
            del get
        i = j
    return tuple(map(replies.__getitem__, windows))


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def shuffled(items):
        for i in range(len(items) - 1, 0, -1):
            j = pick(i + 1)
            items[i], items[j] = items[j], items[i]
        return tuple(items)

    def nearby(n, count, width):
        # Three locations of interest, with changing scroll positions and zoom.
        windows = []
        for part in range(3):
            start = part * (n // 3) + pick(n // 3 - 3 * width)
            for _ in range(count):
                a = start + pick(width)
                windows.append((a, a + width + pick(width)))
            windows.extend(windows[-3:])
        return shuffled(windows)

    palette = tuple(bytes((pick(256), pick(256), pick(256))) for _ in range(256))
    image = bytes(pick(256) for _ in range(24576))
    records = tuple((10000 + i, 1 + pick(20), 50 + pick(2500), pick(9) == 0)
                    for i in range(4096))
    signal = bytes(80 + pick(80) + pick(40) for _ in range(6144))
    text = bytes(97 + pick(26) for _ in range(8192))
    short = [(a, a + 4 + pick(25)) for a in range(0, len(text), 32)]
    return {
        "first": ("rgb", image, palette, nearby(len(image), 28, 288)),
        "second": ("sales", records, None, nearby(len(records), 20, 48)),
        "third": ("rises", signal, 128 + pick(24), nearby(len(signal), 20, 76)),
        "adverse": ("upper", text, None, shuffled(short)),
    }
