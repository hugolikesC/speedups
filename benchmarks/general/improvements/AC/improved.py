"""Offline byte range queries with shared scans and compressed endpoints."""

from itertools import accumulate


def _width(data, font, group, queries, out):
    # Only internal transitions survive prefix subtraction.
    points = {a + 1 for a, _, _ in group}
    points.update(b for _, b, _ in group)
    edge = group[0][0] + 1
    prev = data[edge - 1]
    total = 0
    sums = {edge: 0}
    for end in sorted(points)[1:]:
        for x in data[edge:end]:
            total += font[prev][x]
            prev = x
        sums[end] = total
        edge = end
    first = font[0]
    last = -1
    for a, b, k in group:
        if a != last:
            adjust = first[data[a]] - sums[a + 1]
            last = a
        out[k] = queries[k][0], sums[b] + adjust


def _stock_cut(data, group, queries, out):
    pivot = edge = group[-1][0]
    total = low = 0
    needs = {}
    for b in sorted({b for _, b, _ in group}):
        for x in data[edge:b]:
            total += x - 128
            if total < low:
                low = total
        needs[b] = -low
        edge = b

    # A prefix of the left side equals its total minus a suffix.
    edge = pivot
    total = peak = 0
    for a, b, k in reversed(group):
        if a < edge:
            for x in reversed(data[a:edge]):
                total += x - 128
                if total > peak:
                    peak = total
            edge = a
        need = needs[b]
        out[k] = queries[k][0], (peak if peak > need else need) - total


def _rise_cut(data, group, queries, out):
    pivot = edge = group[-1][0]
    low, high, best = 256, -1, 0
    rights = {}
    for b in sorted({b for _, b, _ in group}):
        if best < 255:
            for x in data[edge:b]:
                if x < low:
                    low = x
                elif x - low > best:
                    best = x - low
                if x > high:
                    high = x
        rights[b] = high, best
        edge = b

    edge = pivot
    low, high, best = 256, -1, 0
    for a, b, k in reversed(group):
        if a < edge and best < 255:
            for x in reversed(data[a:edge]):
                if x > high:
                    high = x
                elif high - x > best:
                    best = high - x
                if x < low:
                    low = x
            edge = a
        maximum, right = rights[b]
        out[k] = queries[k][0], max(best, right, maximum - low)


def _balance(part):
    total = low = 0
    for x in part:
        total += x - 128
        if total < low:
            low = total
    return total, low


def _stock_join(left, right):
    return left[0] + right[0], min(left[1], left[0] + right[1])


def _rise(part):
    low, high, best = 256, -1, 0
    for x in part:
        if x < low:
            low = x
        elif x - low > best:
            best = x - low
        if x > high:
            high = x
    return low, high, best


def _rise_join(left, right):
    return (min(left[0], right[0]), max(left[1], right[1]),
            max(left[2], right[2], right[1] - left[0]))


def _tree(kind, data, group, queries, out):
    # Each leaf represents the gap between two successive query boundaries.
    if kind == "stock":
        scan, join, empty = _balance, _stock_join, (0, 0)
    else:
        scan, join, empty = _rise, _rise_join, (256, -1, 0)
    cuts = {a for a, _, _ in group}
    cuts.update(b for _, b, _ in group)
    cuts = sorted(cuts)
    size = 1 << (len(cuts) - 2).bit_length()
    index = {p: size + j for j, p in enumerate(cuts)}
    nodes = [empty] * (size * 2)
    for j, (a, b) in enumerate(zip(cuts, cuts[1:]), size):
        nodes[j] = scan(data[a:b])
    for j in range(size - 1, 0, -1):
        nodes[j] = join(nodes[2 * j], nodes[2 * j + 1])

    last_a = last_b = -1
    for a, b, k in group:
        if a != last_a or b != last_b:
            i, j = index[a], index[b]
            left = right = empty
            while i < j:
                if i & 1:
                    left = join(left, nodes[i])
                    i += 1
                if j & 1:
                    j -= 1
                    right = join(nodes[j], right)
                i //= 2
                j //= 2
            result = join(left, right)
            answer = -result[1] if kind == "stock" else result[2]
            last_a, last_b = a, b
        out[k] = queries[k][0], answer


def _single(kind, part, config):
    if kind == "stock":
        delta = memoryview(part.translate(config)).cast("b")
        return -min(accumulate(delta, initial=0))
    if kind == "width":
        total = prev = 0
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


def _signed_table():
    return bytes(range(128, 256)) + bytes(range(128))


def improved(payload):
    """Evaluate an immutable batch in original request order."""
    kind, data, config, queries = payload
    # Already ordered, disjoint requests need no permutation or index.
    end = 0
    for _, a, b in queries:
        if a < end:
            break
        end = b
    else:
        if kind == "stock":
            config = _signed_table()
        return tuple((token, _single(kind, data[a:b], config) if a < b else 0)
                     for token, a, b in queries)

    out = [None] * len(queries)
    ranges = []
    for k, (token, lo, hi) in enumerate(queries):
        if lo == hi:
            out[k] = token, 0
        else:
            ranges.append((lo, hi, k))
    ranges.sort()
    n = len(ranges)
    i = 0
    while i < n:
        lo, hi, k = ranges[i]
        j = i + 1
        if j == n or ranges[j][0] >= hi:
            if kind == "stock" and config is None:
                config = _signed_table()
            out[k] = queries[k][0], _single(kind, data[lo:hi], config)
            i = j
            continue

        # The furthest end controls connectivity. The nearest end says
        # whether every request in the component contains a common cut.
        limit = bound = hi
        while j < n and ranges[j][0] < limit:
            end = ranges[j][1]
            if end > limit:
                limit = end
            if end < bound:
                bound = end
            j += 1
        group = ranges[i:j]
        if kind == "width":
            _width(data, config, group, queries, out)
        elif group[-1][0] > bound:
            _tree(kind, data, group, queries, out)
        elif kind == "stock":
            _stock_cut(data, group, queries, out)
        else:
            _rise_cut(data, group, queries, out)
        i = j
    return tuple(out)
