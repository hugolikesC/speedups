"""Exact ordered snapshots of a monotone process at selected positions."""

from itertools import chain
from random import Random


_WINDOW = 16


def label():
    return ("Grayscale strip previews after recursive smoothing",
            "Stock reports after deliveries and sales",
            "Visible list ranges while replaying selection changes",
            "Stock reports with nearly balanced flows and ample storage")


def _reports(rng, length):
    # Each report requests a different subset of the same recording.
    return tuple(tuple(1 + int(rng.random() * length)
                       for _ in range(1 + int(5 * rng.random()))) for _ in range(12))


def cases(seed):
    rng = Random(seed)
    pixels = bytes(int(rng.random() * 256) for _ in range(8192))
    crops = []
    for _ in range(24):
        left = 1 + int(rng.random() * (len(pixels) - 10))
        crops.append(tuple(range(left, left + 1 + int(rng.random() * 10))))

    hours = 365 * 24
    incoming = bytes(int(48 * rng.random()) if rng.random() < 0.36 else 0
                     for _ in range(hours))
    sales = bytes(int(22 * rng.random()) for _ in range(hours))
    stock_reports = _reports(rng, hours)

    focus = []
    row = 0
    for _ in range(8192):
        if rng.random() < 0.18:
            row = int(rng.random() * 256)
        else:
            row = max(0, min(255, row + (1 if rng.random() < 0.6 else -1)))
        focus.append(row)
    view_reports = _reports(rng, len(focus))

    deliveries = bytes(8 + int(rng.random() * 5) for _ in range(hours))
    orders = bytes(x + int(rng.random() * 3) - 1 for x in deliveries)
    return {
        "first": ("smooth", 0, 255, pixels, tuple(crops)),
        "second": ("stock", 18, 48, (incoming, sales), stock_reports),
        "third": ("viewport", 0, 14, bytes(focus), view_reports),
        "adverse": ("stock", 120, 240, (deliveries, orders), _reports(rng, hours)),
    }


def _output(kind, size, values, requests):
    lookup = values.__getitem__
    if kind == "smooth":
        return tuple(bytes(map(lookup, points)) for points in requests)
    if kind == "viewport":
        return tuple(tuple((top, top + size) for top in map(lookup, points))
                     for points in requests)
    return tuple(tuple(map(lookup, points)) for points in requests)


def direct(payload):
    """Materialize one contiguous prefix up to the last requested position."""
    kind, x, size, data, requests = payload
    end = max(chain.from_iterable(requests), default=0)
    values = [x]
    save = values.append
    if kind == "smooth":
        for pixel in data[:end]:
            x = (x + pixel) >> 1
            save(x)
    elif kind == "stock":
        supply, demand = data
        for add, take in zip(supply[:end], demand[:end]):
            x += add
            if x > size:
                x = size
            x -= take
            if x < 0:
                x = 0
            save(x)
    else:
        for row in data[:end]:
            if row < x:
                x = row
            elif row >= x + size:
                x = row - size + 1
            save(x)
    return _output(kind, size, values, requests)


def _smooth(data, size, a, b, x):
    for pixel in data[a:b]:
        x = (x + pixel) >> 1
    return x


def _stock(data, size, a, b, x):
    supply, demand = data
    for add, take in zip(supply[a:b], demand[a:b]):
        x += add
        if x > size:
            x = size
        x -= take
        if x < 0:
            x = 0
    return x


def _viewport(data, size, a, b, x):
    for row in data[a:b]:
        if row < x:
            x = row
        elif row >= x + size:
            x = row - size + 1
    return x


def _process(kind, size):
    if kind == "smooth":
        return _smooth, 255
    if kind == "stock":
        return _stock, size
    return _viewport, 256 - size


def strong(payload):
    """Sweep once across sorted unique positions, retaining just the answers."""
    kind, x, size, data, requests = payload
    advance, _ = _process(kind, size)
    values = {}
    pos = 0
    for end in sorted(set(chain.from_iterable(requests))):
        x = advance(data, size, pos, end, x)
        values[end] = x
        pos = end
    return _output(kind, size, values, requests)


def _snapshots(advance, upper, data, size, x, requests):
    values = {}
    pos = failures = 0
    for end in sorted(set(chain.from_iterable(requests))):
        # A hit saves at least the cost of one failed probe pair.
        if failures < 2 and end - pos >= 4 * _WINDOW:
            left = end - _WINDOW
            lo = advance(data, size, left, end, 0)
            hi = advance(data, size, left, end, upper)
            # Monotonicity sandwiches every possible state between these two.
            if lo == hi:
                values[end] = x = lo
                pos, failures = end, 0
                continue
            failures += 1
        x = advance(data, size, pos, end, x)
        values[end] = x
        pos = end
    return values


def optimized(payload):
    """Skip a gap only when an exact suffix proves prefix independence."""
    kind, x, size, data, requests = payload
    advance, upper = _process(kind, size)
    values = _snapshots(advance, upper, data, size, x, requests)
    return _output(kind, size, values, requests)
