"""Move an integer control through independent piecewise-constant outputs."""
from bisect import bisect_right
from collections import defaultdict
from operator import itemgetter
from random import Random


def label():
    return ("Line counts while resizing a fixed-pitch text preview",
            "Pallet requirements while changing a production order",
            "Next departures on a station clock with a movable time cursor",
            "Sample positions while moving a multitrack audio playhead")


def cases(seed):
    rng = Random(seed)

    def pick(size):
        return int(rng.random() * size)

    n = 80
    cards = tuple((36 + pick(180), 16 + pick(125), 6 + pick(8)) for _ in range(n))
    materials = tuple((1 + pick(9), pick(81), pick(2100), 18 + pick(48), 18 + pick(36))
                      for _ in range(n))
    station = []
    for _ in range(n):
        route = []
        t = 8 * 3600 - 330 + pick(240)
        for _ in range(8 + pick(7)):
            t += 90 + pick(320)
            route.append((t, 1 + pick(16)))
        station.append(tuple(route))

    tracks = []
    for _ in range(n):
        hz = (44100, 48000, 96000)[pick(3)]
        tracks.append((pick(14500), pick(hz), hz, 95 + pick(11), 100, hz * (25 + pick(60))))

    width, amount = 510 + pick(125), 336 + pick(180)
    time, head = 8 * 3600 + pick(60), 12500 + pick(980)
    widths, orders, times, heads = [], [], [], []
    for i in range(84):
        width += -1 if 12 <= i % 26 <= 15 else 1 + pick(2)
        amount += -1 if i % 10 == 7 else 1 + pick(3)
        time += 1 if i % 15 else 2 + pick(5)
        head += -1 if i % 17 in (11, 12) else 1 + pick(3)
        if i == 60:
            amount += 145
        widths.append(width)
        orders.append(amount)
        times.append(time)
        heads.append(head)

    return {"first": ("wrap", cards, tuple(widths)),
            "second": ("ship", materials, tuple(orders)),
            "third": ("next", tuple(station), tuple(times)),
            "adverse": ("audio", tuple(tracks), tuple(heads))}


def direct(payload):
    """Apply the original rules to every row on every request."""
    kind, rows, queries = payload
    if kind == "wrap":
        def at(x):
            return tuple([1 + (chars - 1) // max(1, (x - margin) // cell)
                          for chars, margin, cell in rows])
    elif kind == "ship":
        def at(x):
            result = []
            for units, waste, stock, carton, pallet in rows:
                gross = (units * x * (1000 + waste) + 999) // 1000
                boxes = (max(0, gross - stock) + carton - 1) // carton
                result.append((boxes + pallet - 1) // pallet)
            return tuple(result)
    elif kind == "next":
        departure = itemgetter(0)

        def at(x):
            result = []
            for service in rows:
                i = bisect_right(service, x, key=departure)
                result.append(service[i] if i < len(service) else None)
            return tuple(result)
    elif kind == "audio":
        def at(x):
            return tuple([min(size - 1, max(0, trim + (x - start) * hz * num // (1000 * den)))
                          for start, trim, hz, num, den, size in rows])
    else:
        raise ValueError(kind)

    return tuple(at(x) for x in queries)


def _line(row, x):
    """Inclusive lower bound and exclusive upper bound. None means unbounded."""
    count, margin, cell, first = row
    q = count if x < first else count // ((x - margin) // cell)
    cols = count // (q + 1) + 1
    lo = None if cols == 1 else margin + cols * cell
    hi = margin + (count // q + 1) * cell if q else None
    return 1 + q, lo, hi


def _clamped(row, x):
    a, b, d, first, ceiling, end = row
    if ceiling == 0:
        return 0, None, None
    if x < first:
        return 0, None, first
    if end is not None and x >= end:
        return ceiling, end, None
    value = (a * x + b) // d
    t = value * d - b + a - 1
    return value, t // a, (t + d) // a


def _departure(row, x):
    times, records = row
    i = bisect_right(times, x)
    return records[i], times[i - 1] if i else None, times[i] if i < len(times) else None


def _compile(kind, rows):
    """Prepare the same fused formulas for both memoizing implementations."""
    if kind == "wrap":
        data = tuple((n - 1, pad, cell, pad + 2 * cell) for n, pad, cell in rows)

        def at(x):
            return tuple([1 + (n if x < first else n // ((x - pad) // cell))
                          for n, pad, cell, first in data])
        return data, at, _line

    if kind == "ship":
        data = []
        for units, waste, stock, carton, pallet in rows:
            a = units * (1000 + waste)
            d = 1000 * carton * pallet
            data.append((a, d - 1 - 1000 * stock, d, 1000 * stock // a + 1, None, None))

        def at(x):
            return tuple([0 if x < first else (a * x + b) // d
                          for a, b, d, first, _, _ in data])
        return data, at, _clamped

    if kind == "next":
        departure = itemgetter(0)
        data = tuple((tuple(map(departure, s)), s + (None,)) for s in rows)

        def at(x):
            return tuple([records[bisect_right(times, x)] for times, records in data])
        return data, at, _departure

    if kind == "audio":
        data = []
        for start, trim, hz, num, den, size in rows:
            a, d = hz * num, 1000 * den
            b = trim * d - start * a
            first = (d - b + a - 1) // a
            end = ((size - 1) * d - b + a - 1) // a
            data.append((a, b, d, first, size - 1, end))

        def at(x):
            return tuple([0 if x < first else cap if x >= end else (a * x + b) // d
                          for a, b, d, first, cap, end in data])
        return data, at, _clamped
    raise ValueError(kind)


def _memo(at, queries):
    cache, answers = {}, []
    for x in queries:
        answer = cache.get(x)
        if answer is None:
            answer = cache[x] = at(x)
        answers.append(answer)
    return tuple(answers)


def strong(payload):
    kind, rows, queries = payload
    at = _compile(kind, rows)[1]
    return _memo(at, queries)


def _attach(events, i, span):
    value, lo, hi = span
    if lo is not None:
        events[lo][i] = hi
    if hi is not None:
        events[hi][i] = lo
    return value


def _crossed(events, a, b):
    """Detach all crossed endpoints before installing any new witnesses."""
    if b < a:
        a, b = b, a
    if b == a + 1:
        return events.pop(b, None)
    changed = {}
    for boundary in range(a + 1, b + 1):
        group = events.pop(boundary, None)
        if group:
            changed.update(group)
    return changed


def _sweep(data, at, interval, queries):
    """Exact memo plus a bidirectional directory for near misses."""
    n = len(data)
    reach = n // 8
    if not reach:
        return _memo(at, queries)
    cache, answers = {}, []
    last = events = values = None
    for x in queries:
        answer = cache.get(x)
        if answer is not None:
            answers.append(answer)
            continue  # The directory stays anchored at the last evaluated tick.
        if last is None or abs(x - last) > reach:
            events = values = None
            answer = at(x)
        elif events is None:
            events = defaultdict(dict)
            values = [_attach(events, i, interval(row, x)) for i, row in enumerate(data)]
            answer = tuple(values)
        else:
            changed = _crossed(events, last, x)
            if not changed:
                answer = cache[last]
            elif 4 * len(changed) > n:
                # Dense churn. Skip repairs and stay with fused memoization.
                events = values = None
                reach = 0
                answer = at(x)
            else:
                for i, other in changed.items():
                    if other is not None:
                        bucket = events[other]
                        del bucket[i]
                        if not bucket:
                            del events[other]
                    values[i] = _attach(events, i, interval(data[i], x))
                answer = tuple(values)
        last = x
        cache[x] = answer
        answers.append(answer)
    return tuple(answers)


def optimized(payload):
    kind, rows, queries = payload
    data, at, interval = _compile(kind, rows)
    return _sweep(data, at, interval, queries)
