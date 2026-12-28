"""Batch final-state queries for independently clipped updates."""

from random import Random


def label():
    return ("Preview selected pixels after masked exposure edits",
            "Recover queue depths after dispatch and overnight service",
            "Restore scroll offsets in panels with different wrap widths",
            "Preview pixels after alternating low-contrast edits")


def _run(payload, cut=0, fixed=None):
    kind, cap, requests, rows = payload
    if fixed is not None and cut == len(rows):
        return (fixed,) * len(requests)
    tail = rows[cut:] if cut else rows
    answers = []
    for key, x in requests:
        if fixed is not None:
            x = fixed
        if kind == "exposure":
            for bias, scale, mask in tail:
                y = x + bias + (scale * mask[key] + 127) // 255
                x = 0 if y < 0 else cap if y > cap else y
        elif kind == "queues":
            for service, arrivals in tail:
                y = x + arrivals.count(key) - service
                x = 0 if y < 0 else cap if y > cap else y
        else:
            for sign, line in tail:
                y = x + sign * ((len(line) + key - 1) // key)
                x = 0 if y < 0 else cap if y > cap else y
        answers.append(x)
    return tuple(answers)


def direct(payload):
    return _run(payload)


def _exposure(row):
    bias, scale, _ = row
    return bias, bias + scale


def _queues(row):
    service, arrivals = row
    return -service, len(arrivals) - service


def _bounds(kind, requests):
    if kind == "exposure":
        return _exposure
    if kind == "queues":
        return _queues
    widths = [width for width, _ in requests]
    narrow, wide = min(widths), max(widths)

    def wrapped(row):
        sign, line = row
        n = len(line)
        a, b = (n + wide - 1) // wide, (n + narrow - 1) // narrow
        return (a, b) if sign == 1 else (-b, -a)

    return wrapped


def strong(payload):
    """Forward interval propagation with the latest common checkpoint."""
    kind, cap, requests, rows = payload
    if not requests:
        return ()
    bounds = _bounds(kind, requests)
    starts = [x for _, x in requests]
    low, high = min(starts), max(starts)
    cut, fixed = 0, None
    for i, row in enumerate(rows):
        a, b = bounds(row)
        low += a
        high += b
        if low >= cap:
            low = high = cap
        elif high <= 0:
            low = high = 0
        else:
            if low < 0:
                low = 0
            if high > cap:
                high = cap
        if low == high:
            cut, fixed = i + 1, low
    return _run(payload, cut, fixed)


def _boundary(rows, cap, bounds):
    """Pull two endpoint requirements backward, restarting each independently."""
    up = down = 0
    end_up = end_down = len(rows)
    for i in range(len(rows) - 1, max(-1, len(rows) - 65), -1):
        a, b = bounds(rows[i])
        up += a
        down -= b
        if up >= cap:
            return end_up, cap
        if down >= cap:
            return end_down, 0
        if up < 0:
            up, end_up = 0, i
        if down < 0:
            down, end_down = 0, i
    return 0, None


def optimized(payload):
    kind, cap, requests, rows = payload
    if len(requests) <= 1:
        return _run(payload)
    cut, fixed = _boundary(rows, cap, _bounds(kind, requests))
    return _run(payload, cut, fixed)


def _pixels(draw, adverse):
    keys = tuple(((37 * i + 11) % 128, draw(256)) for i in range(12))
    rows = []

    def layer(bias, scale):
        mask = bytes(draw(256) for _ in range(128))
        rows.append((bias, scale, mask))

    for i in range(224 + draw(32)):
        if adverse:
            layer(-12 - i % 2, 24 + 2 * (i % 2))
        else:
            layer(draw(81) - 60, 10 + draw(60))
    if not adverse:
        # A fade to white followed by two spatially varying shadow layers.
        for _ in range(16):
            layer(16 + draw(9), 1 + draw(20))
        for _ in range(2):
            layer(-52 - draw(16), 42 + draw(10))
    return "exposure", 255, keys, tuple(rows)


def _dispatch(draw):
    requests = tuple(((i * 5 + 3) % 16, draw(25)) for i in range(12))

    def batch(service, arrivals):
        return service, bytes(draw(16) for _ in range(arrivals))

    rows = [batch(2 + draw(5), 35 + draw(64)) for _ in range(240 + draw(24))]
    rows.extend(batch(5 + draw(2), draw(3)) for _ in range(9))
    rows.extend(batch(2, 75 + draw(25)) for _ in range(3))
    return "queues", 24, requests, tuple(rows)


def _panels(draw):
    requests = tuple((18 + 5 * i, draw(33)) for i in range(12))

    def move(direction):
        return direction, "w" * (20 + draw(141))

    rows = [move(2 * draw(2) - 1) for _ in range(220 + draw(32))]
    rows.extend(move(1) for _ in range(34))
    rows.extend(move(-1) for _ in range(2))
    return "wrap", 32, requests, tuple(rows)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    return {"first": _pixels(draw, False),
            "second": _dispatch(draw),
            "third": _panels(draw),
            "adverse": _pixels(draw, True)}
