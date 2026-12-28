"""Dense local range indexes on independent batches of byte spans."""

from itertools import accumulate


def _stock(data, table, queries, order, start, stop, pivot, end, out):
    begin = queries[order[start]][1]
    # Translation followed by signed interpretation maps [0,255] to [-128,127].
    delta = memoryview(data[begin:end].translate(table)).cast("b")
    p = list(accumulate(delta, initial=0))
    mid = pivot - begin
    low = p[mid]
    left = [low]
    for v in reversed(p[:mid]):
        if v < low:
            low = v
        left.append(low)
    low = p[mid]
    right = [low]
    for v in p[mid + 1:]:
        if v < low:
            low = v
        right.append(low)
    for j in range(start, stop):
        i = order[j]
        token, lo, hi = queries[i]
        a, b = left[pivot - lo], right[hi - pivot]
        out[i] = token, p[lo - begin] - (a if a < b else b)


def _width(data, font, queries, order, start, stop, pivot, end, out):
    begin = queries[order[start]][1]
    prev = total = 0
    p = [0]
    for x in data[begin:end]:
        total += font[prev][x]
        p.append(total)
        prev = x
    # Drop the entire first transition, then insert the standalone advance.
    first = font[0]
    for j in range(start, stop):
        i = order[j]
        token, lo, hi = queries[i]
        out[i] = token, p[hi - begin] - p[lo + 1 - begin] + first[data[lo]]


def _rise(data, config, queries, order, start, stop, pivot, end, out):
    begin = queries[order[start]][1]
    base = data[pivot]
    low = high = base
    best = 0
    lows, backward = [base], [0]
    for x in reversed(data[begin:pivot]):
        if x > high:
            high = x
        elif high - x > best:
            best = high - x
        if x < low:
            low = x
        lows.append(low)
        backward.append(best)
    low = high = base
    best = 0
    highs, forward = [base], [0]
    for x in data[pivot + 1:end]:
        if x < low:
            low = x
        elif x - low > best:
            best = x - low
        if x > high:
            high = x
        highs.append(high)
        forward.append(best)
    for j in range(start, stop):
        i = order[j]
        token, lo, hi = queries[i]
        l, r = pivot - lo, hi - 1 - pivot
        out[i] = token, max(backward[l], forward[r], highs[r] - lows[l])


def _single(kind, part, config):
    if kind == "stock":
        delta = memoryview(part.translate(config)).cast("b")
        return -min(accumulate(delta, initial=0))
    if kind == "width":
        prev = total = 0
        for x in part:
            total += config[prev][x]
            prev = x
        return total
    best, low = 0, 256
    for x in part:
        if x < low:
            low = x
        elif x - low > best:
            best = x - low
    return best


def competitor(payload):
    """Return ordered (token, answer) pairs for half-open ranges."""
    kind, data, config, queries = payload
    if kind == "stock":
        config = bytes(range(128, 256)) + bytes(range(128))
        build = _stock
    elif kind == "width":
        build = _width
    elif kind == "rise":
        build = _rise
    else:
        raise ValueError(kind)

    out = [None] * len(queries)
    order = []
    for i, (token, lo, hi) in enumerate(queries):
        if lo == hi:
            out[i] = token, 0
        else:
            order.append(i)
    order.sort(key=lambda i: queries[i][1])
    n = len(order)
    start = 0
    while start < n:
        i = order[start]
        token, lo, hi = queries[i]
        end = bound = hi
        stop = start + 1
        while stop < n:
            _, a, b = queries[order[stop]]
            if a >= bound:
                break
            if b < bound:
                bound = b
            if b > end:
                end = b
            stop += 1
        if stop == start + 1:
            out[i] = token, _single(kind, data[lo:hi], config)
        else:
            pivot = queries[order[stop - 1]][1]
            build(data, config, queries, order, start, stop, pivot, end, out)
        start = stop
    return tuple(out)
