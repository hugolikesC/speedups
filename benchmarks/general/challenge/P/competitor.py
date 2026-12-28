"""Online integer reports with one pending transition per row and direction."""

from bisect import bisect_left, bisect_right
from heapq import heapify, heappop, heapreplace
from math import gcd


# Each rule returns the answer and an inclusive interval, with None for infinity.
def _wrap(row, x):
    chars, margin, width = row
    last = chars - 1
    columns = (x - margin) // width
    q = last // columns if columns > 1 else last
    low = margin + (last // (q + 1) + 1) * width if q != last else None
    high = margin + (last // q + 1) * width - 1 if q else None
    return q + 1, low, high


def _ship(row, x):
    units, waste, stock, carton, pallet = row
    rate = units * (1000 + waste)
    on_hand = stock * 1000
    capacity = carton * pallet * 1000
    need = rate * x - on_hand
    count = 1 + (need - 1) // capacity if need > 0 else 0
    top = on_hand + count * capacity
    low = (top - capacity) // rate + 1 if count else None
    return count, low, top // rate


def _next(route, x):
    # A proper tuple prefix sorts before any departure at the same second.
    j = bisect_left(route, (x + 1,))
    low = route[j - 1][0] if j else None
    if j == len(route):
        return None, low, None
    record = route[j]
    return record, low, record[0] - 1


def _lane(rows, evaluate, origin):
    """Sweep towards larger coordinates. Retain certificates for past replies."""
    values, heap = [], []
    for i, row in enumerate(rows):
        value, _, high = evaluate(row, origin)
        values.append(value)
        if high is not None:
            heap.append((high, i))
    heapify(heap)
    starts, ends, pages = [origin], [], [tuple(values)]
    gaps = {}

    def read(x):
        if x < starts[-1]:
            j = bisect_right(starts, x) - 1
            if x <= ends[j]:
                return pages[j]
            # A jump left an uncovered gap. For each of these rules an
            # identical value at both ends certifies the whole intervening gap.
            page = gaps.get(x)
            if page is None:
                bounds = zip(rows, pages[j], pages[j+1])
                page = tuple([a if a == b else evaluate(row, x)[0] for row, a, b in bounds])
                gaps[x] = page
            return page
        if not heap or heap[0][0] >= x:
            return pages[-1]

        ends.append(heap[0][0])
        begin = ends[-1] + 1
        while heap and heap[0][0] < x:
            i = heap[0][1]
            value, low, high = evaluate(rows[i], x)
            values[i] = value
            if low is not None and low > begin:
                begin = low
            if high is None:
                heappop(heap)
            else:
                heapreplace(heap, (high, i))
        starts.append(begin)
        page = tuple(values)
        pages.append(page)
        return page

    return read


def _reports(rows, queries, evaluate):
    def reflected(row, t):
        result, a, b = evaluate(row, -t)
        return result, -b if b is not None else None, -a if a is not None else None

    it = iter(queries)
    try:
        first = next(it)
    except StopIteration:
        return ()
    right = _lane(rows, evaluate, first)
    left = None
    replies = [right(first)]
    for x in it:
        if x >= first:
            page = right(x)
        else:
            if left is None:
                left = _lane(rows, reflected, -first)
            page = left(-x)
        replies.append(page)
    return tuple(replies)


def _band(data, x):
    # On the intersection of the current clipping regimes, all sample indices
    # are simple floor quotients, including constants encoded with slope zero.
    core = []
    lower = upper = None
    for a, b, d, cap, lo, hi in data:
        if not cap:
            core.append((0, 0, 1))
            continue
        if x < lo:
            core.append((0, 0, 1))
            hi, lo = lo - 1, None
        elif x > hi:
            core.append((0, cap, 1))
            lo, hi = hi + 1, None
        else:
            core.append((a, b, d))
        if lo is not None and (lower is None or lo > lower):
            lower = lo
        if hi is not None and (upper is None or hi < upper):
            upper = hi
    return core, lower, upper


def _samples(rows, queries):
    data = []
    for start, trim, hz, speed, scale, size in rows:
        a, d = hz * speed, 1000 * scale
        g = gcd(a, d)
        a, d = a // g, d // g
        b = trim * d - start * a
        cap = size - 1
        lo = (d - 1 - b) // a + 1
        hi = (cap * d - 1 - b) // a
        data.append((a, b, d, cap, lo, hi))

    cache, replies = {}, []
    core = lower = upper = None
    refresh = 0
    for x in queries:
        page = cache.get(x)
        if page is None:
            valid = (core is not None and (lower is None or x >= lower)
                     and (upper is None or x <= upper))
            if not valid and len(cache) >= refresh:
                # Amortize each full rebuild over eight distinct positions.
                core, lower, upper = _band(data, x)
                refresh = len(cache) + 8
                valid = True
            if valid:
                page = tuple([(a*x + b) // d for a, b, d in core])
            else:
                page = tuple([0 if x < lo else cap if x > hi else (a*x + b) // d
                              for a, b, d, cap, lo, hi in data])
            cache[x] = page
        replies.append(page)
    return tuple(replies)


def competitor(payload):
    """Return complete result vectors in request order, with no cross-call state."""
    kind, rows, queries = payload
    if kind == "audio":
        return _samples(rows, queries)
    if kind == "wrap":
        rule = _wrap
    elif kind == "ship":
        rule = _ship
    elif kind == "next":
        rule = _next
    else:
        raise ValueError(kind)
    return _reports(rows, queries, rule)
