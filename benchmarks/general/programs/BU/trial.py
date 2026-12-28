"""Additive window queries over immutable, indexed sources."""

from itertools import accumulate
from operator import mul
from random import Random


def label():
    return ("Audio energy while scrubbing several recordings",
            "Net cents as a sales report includes more order lines",
            "Line breaks in scrolling text selections",
            "Audio energy at unrelated playback positions")


def _scroll(draw, count, length, width, rounds, step):
    # Each reader scrolls locally, then seeks to a different region.
    requests = []
    for base in (0, length - 2 * width):
        left = [width // 4 + base + int(draw() * (width // 4)) for _ in range(count)]
        for _ in range(rounds):
            for k in range(count):
                left[k] += int(draw() * step) - step // 4
                left[k] = min(length - width, max(0, left[k]))
                requests.append((k, left[k], left[k] + width))
    return tuple(requests)


def cases(seed):
    draw = Random(seed).random
    audio = tuple(tuple(int(4096 * draw()) - 2048 for _ in range(4096))
                  for _ in range(4))
    frames = _scroll(draw, 4, 4096, 256, 24, 8)

    # Each row holds units, price per unit in cents and a credit in cents.
    books = tuple(tuple((1 + int(8 * draw()), 50 + int(3000 * draw()),
                         int(400 * draw())) for _ in range(1536)) for _ in range(3))
    reports = []
    for base in (0, 1280):
        first = [base + int(80 * draw()) for _ in books]
        for day in range(20):
            for k, left in enumerate(first):
                reports.append((k, left, left + 64 + 2 * day + int(3 * draw())))

    text = tuple(bytes(10 if draw() < 0.03 else 97 + int(26 * draw())
                       for _ in range(49152)) for _ in range(2))
    selections = _scroll(draw, 2, 49152, 4096, 32, 48)

    jumps = []
    for _ in range(192):
        k = int(4 * draw())
        width = 128 + int(256 * draw())
        left = int((4097 - width) * draw())
        jumps.append((k, left, left + width))
    return {"first": ("energy", audio, frames),
            "second": ("sales", books, tuple(reports)),
            "third": ("breaks", text, selections),
            "adverse": ("energy", audio, tuple(jumps))}


def _energy(data, a, b):
    frame = data[a:b]
    return sum(map(mul, frame, frame))


def _sales(data, a, b):
    total = 0
    for units, cents, credit in data[a:b]:
        total += units * cents - credit
    return total


def _breaks(data, a, b):
    return data.count(b"\n", a, b)


def _scanner(kind):
    if kind == "energy":
        return _energy
    if kind == "sales":
        return _sales
    return _breaks


def direct(payload):
    kind, sources, queries = payload
    if kind == "breaks":
        return tuple(sources[k].count(b"\n", a, b) for k, a, b in queries)
    scan = _scanner(kind)
    return tuple(scan(sources[k], a, b) for k, a, b in queries)


def _page_counts(sources, queries):
    # Count full 512-byte pages with native loops. Scan partial edges in place.
    indexes = []
    for data in sources:
        counts = (data.count(b"\n", i - 512, i)
                  for i in range(512, len(data) + 1, 512))
        indexes.append(tuple(accumulate(counts, initial=0)))
    out = []
    for k, a, b in queries:
        first, last = (a + 511) >> 9, b >> 9
        data = sources[k]
        if first >= last:
            out.append(data.count(b"\n", a, b))
        else:
            table = indexes[k]
            out.append(table[last] - table[first] +
                       data.count(b"\n", a, first << 9) +
                       data.count(b"\n", last << 9, b))
    return tuple(out)


def strong(payload):
    kind, sources, queries = payload
    # Avoid building a full index for low total demand.
    if sum(b - a for _, a, b in queries) <= 2 * sum(map(len, sources)):
        return direct(payload)
    if kind == "breaks":
        return _page_counts(sources, queries)
    tables = []
    for data in sources:
        if kind == "energy":
            values = map(mul, data, data)
        else:
            values = (q * cents - credit for q, cents, credit in data)
        tables.append(tuple(accumulate(values, initial=0)))
    return tuple(tables[k][b] - tables[k][a] for k, a, b in queries)


def _rolling(sources, queries, scan):
    """Process a prefix with movable sums. Stop on repeated poor locality."""
    slots = [(-1, 0, 0, 0)] * 32
    pending = [-1] * 32
    budget = 8
    out = []
    for k, a, b in queries:
        data = sources[k]
        width = b - a
        if width < 32:
            out.append(scan(data, a, b))
            continue
        j = k & 31
        owner, left, right, value = slots[j]
        if owner != k:
            value = scan(data, a, b)
            if owner != -1 and pending[j] != k:
                pending[j] = k
                out.append(value)
                continue
            pending[j] = -1
        elif left == a and right == b:
            budget += 1
            out.append(value)
            continue
        elif abs(left - a) + abs(right - b) + 32 <= width:
            budget += 1
            if left < a:
                value -= scan(data, left, a)
            elif a < left:
                value += scan(data, a, left)
            if right < b:
                value += scan(data, right, b)
            elif b < right:
                value -= scan(data, b, right)
        else:
            budget -= 1
            if not budget:
                break
            value = scan(data, a, b)
        slots[j] = k, a, b, value
        out.append(value)
    return out


def optimized(payload):
    kind, sources, queries = payload
    out = _rolling(sources, queries, _scanner(kind))
    if len(out) < len(queries):
        out.extend(strong((kind, sources, queries[len(out):])))
    return tuple(out)
