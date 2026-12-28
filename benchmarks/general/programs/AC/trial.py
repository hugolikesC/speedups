"""Bounded reuse of partial results across independent range queries."""

from random import Random


def _stock(part, config):
    net = low = 0
    for x in part:
        net += x - 128
        if net < low:
            low = net
    return -low, net


def _join_stock(a, b, config):
    return max(a[0], b[0] - a[1]), a[1] + b[1]


def _width(part, font):
    width = prev = 0
    for glyph in part:
        width += font[prev][glyph]
        prev = glyph
    return width, part[0], prev


def _join_width(a, b, font):
    correction = font[a[2]][b[1]] - font[0][b[1]]
    return a[0] + b[0] + correction, a[1], b[2]


def _rise(part, config):
    low, high, best = 256, -1, 0
    for x in part:
        if x < low:
            low = x
        elif x - low > best:
            best = x - low
        if x > high:
            high = x
    return best, low, high


def _join_rise(a, b, config):
    return max(a[0], b[0], b[2] - a[1]), min(a[1], b[1]), max(a[2], b[2])


def _operators(kind):
    if kind == "stock":
        return _stock, _join_stock
    if kind == "width":
        return _width, _join_width
    if kind == "rise":
        return _rise, _join_rise
    raise ValueError(kind)


def direct(payload):
    kind, data, config, queries = payload
    output = []
    for token, lo, hi in queries:
        part = data[lo:hi]
        if kind == "stock":
            net = low = 0
            for x in part:
                net += x - 128
                if net < low:
                    low = net
            answer = -low
        elif kind == "width":
            answer = prev = 0
            for x in part:
                answer += config[prev][x]
                prev = x
        else:
            low, answer = 256, 0
            for x in part:
                if x < low:
                    low = x
                elif x - low > answer:
                    answer = x - low
        output.append((token, answer))
    return tuple(output)


def strong(payload):
    """Lazy aligned tiles. Reuse every complete tile, even across distant queries."""
    kind, data, config, queries = payload
    scan, join = _operators(kind)
    cache = {}
    output = []
    tile = 64
    for token, lo, hi in queries:
        if hi - lo < 2 * tile:
            output.append((token, scan(data[lo:hi], config)[0] if hi > lo else 0))
            continue
        i = (lo + tile - 1) & -tile
        acc = scan(data[lo:i], config) if i > lo else None
        while i + tile <= hi:
            piece = cache.get(i)
            if piece is None:
                piece = cache[i] = scan(data[i:i + tile], config)
            acc = piece if acc is None else join(acc, piece, config)
            i += tile
        if i < hi:
            acc = join(acc, scan(data[i:hi], config), config)
        output.append((token, acc[0]))
    return tuple(output)


def optimized(payload):
    """Cache only requested fragments on the two sides of a common point."""
    kind, data, config, queries = payload
    scan, join = _operators(kind)
    n = len(queries)
    out = [None] * n
    i = 0
    while i < n:
        _, pivot, bound = queries[i]
        end = i + 1
        limit = min(i + 64, n)
        while end < limit and pivot < bound:
            _, lo, hi = queries[end]
            if lo >= bound or hi <= pivot or lo == hi:
                break
            if lo > pivot:
                pivot = lo
            if hi < bound:
                bound = hi
            end += 1
        indices = range(i, end)
        if end - i < 3:
            for k in indices:
                token, lo, hi = queries[k]
                out[k] = token, scan(data[lo:hi], config)[0] if lo < hi else 0
        else:
            # Extend left by prepending gaps. Save each requested left answer
            # in its final output slot until the matching right side arrives.
            edge = pivot
            left = None
            for k in sorted(indices, key=lambda k: queries[k][1], reverse=True):
                lo = queries[k][1]
                if lo < edge:
                    gap = scan(data[lo:edge], config)
                    left = gap if left is None else join(gap, left, config)
                    edge = lo
                out[k] = left

            edge = pivot
            right = None
            for k in sorted(indices, key=lambda k: queries[k][2]):
                token, _, hi = queries[k]
                if hi > edge:
                    gap = scan(data[edge:hi], config)
                    right = gap if right is None else join(right, gap, config)
                    edge = hi
                result = right if out[k] is None else join(out[k], right, config)
                out[k] = token, result[0]
        i = end
    return tuple(out)


def label():
    return ("Opening stock for overlapping order periods",
            "Kerned widths of candidate text spans",
            "Largest temperature rise around sensor events",
            "Disjoint inventory periods without reuse")


def cases(seed):
    rand = Random(seed).random

    def pick(n):
        return int(rand() * n)

    size = 32768
    flows = bytes(96 + pick(65) for _ in range(size))
    center = 1024 + pick(size - 2048)
    orders = tuple((pick(100000), center - 40 - pick(360), center + 40 + pick(360))
                   for _ in range(56))

    # Glyph zero represents the start of a line. Other glyphs have a base
    # advance, occasionally adjusted by the preceding glyph.
    base = bytes([0] + [5 + pick(10) for _ in range(32)])
    font = (base,) + tuple(bytes(w - (w > 0 and pick(6) == 0) for w in base)
                           for _ in range(32))
    text = bytes(1 + pick(32) for _ in range(size))
    focus = 1024 + pick(size - 2048)
    starts = [focus - 20 - 40 * j - pick(40) for j in range(8)]
    stops = [focus + 20 + 40 * j + pick(40) for j in range(7)]
    candidates = tuple((pick(100000), a, b) for a in starts for b in stops)

    readings = bytearray()
    sample = 128
    for _ in range(size):
        sample += pick(7) - 3
        sample = max(0, min(255, sample))
        readings.append(sample)
    windows = []
    for offset in (0, size // 2):
        event = offset + 512 + pick(size // 2 - 1024)
        for _ in range(28):
            windows.append((pick(100000), event - 40 - pick(320), event + 40 + pick(320)))

    distinct = tuple((pick(100000), i, i + 24 + pick(88))
                     for i in range(0, size, 512))
    return {"first": ("stock", flows, None, orders),
            "second": ("width", text, font, candidates),
            "third": ("rise", bytes(readings), None, tuple(windows)),
            "adverse": ("stock", flows, None, distinct)}
