"""Six public development profiles for exact half-open range minimum queries."""

from random import Random


def _window(rng, n, lo, hi):
    width = rng.randint(lo, hi)
    left = rng.randrange(n - width + 1)
    return left, left + width


def _finish(rng, values, requests, tie=None):
    # One explicit tied pair, empty interval and duplicate, plus a whole empty batch.
    if tie is None:
        tie = rng.randrange(len(values) - 1)
        values[tie + 1] = values[tie]
    pair = (tie, tie + 2)
    requests[3] += (pair, (tie, tie), pair)
    requests[len(requests) // 2] = ()
    return tuple(values), requests


def _short(rng):
    n = 16_384
    values = [rng.randrange(-500_000, 500_001) for _ in range(n)]
    requests = [tuple(_window(rng, n, 24, 60) for _ in range(rng.randint(52, 76)))
                for _ in range(96)]
    return _finish(rng, values, requests)


def _weekly(rng):
    weeks = 1560
    values = []
    level = 100
    for _ in range(weeks):
        level += rng.randrange(-5, 7)
        values.extend([level] * 7)
    requests = []
    for _ in range(88):
        windows = []
        for _ in range(rng.randint(24, 32)):
            first, end = _window(rng, weeks, 8, 36)
            windows.append((7 * first, 7 * end))
        requests.append(tuple(windows))
    return _finish(rng, values, requests, tie=7 * rng.randrange(weeks))


def _broad(rng):
    n = 12_000
    values = [rng.randrange(-10**9, 10**9 + 1) for _ in range(n)]
    requests = [tuple(_window(rng, n, n // 3, n) for _ in range(rng.randint(3, 5)))
                for _ in range(72)]
    return _finish(rng, values, requests)


def _trend(rng):
    n = 14_336
    values = []
    level = 8000
    for _ in range(n):
        level -= rng.randrange(4)
        values.append(level)
    requests = []
    for _ in range(80):
        width = rng.randint(120, 400)
        step = rng.randint(1, 3)
        size = rng.randint(44, 64)
        base = rng.randrange(n - width - (size - 1) * step + 1)
        requests.append(tuple((base + j * step, base + j * step + width) for j in range(size)))
    return _finish(rng, values, requests)


def _bookmarks(rng):
    n = 4096
    values = [abs(i % 96 - 48) + rng.randrange(-12, 13) for i in range(n)]
    saved = [_window(rng, n, 200, 1100) for _ in range(20)]
    requests = []
    for _ in range(72):
        intervals = []
        for _ in range(rng.randint(16, 32)):
            if rng.randrange(6):
                left, right = rng.choice(saved)
            else:
                left, right = _window(rng, n, 200, 1400)
            intervals.append((left, right))
        requests.append(tuple(intervals))
    return _finish(rng, values, requests)


def _zoom(rng):
    n = 1024
    level = 0
    values = []
    for _ in range(n):
        level += rng.randrange(-30, 31)
        values.append(level)
    requests = []
    for _ in range(72):
        intervals = []
        for _ in range(2):
            centre = rng.randrange(n)
            width = rng.randint(768, n)
            while width:
                left = max(0, min(n - width, centre - width // 2))
                intervals.append((left, left + width))
                width //= 2
        requests.append(tuple(intervals))
    return _finish(rng, values, requests)


def cases(seed):
    """Return six (spec, requests) samples in a fixed order."""
    rng = Random(seed)
    return {
        "short-slices": _short(rng),
        "weekly-pages": _weekly(rng),
        "broad-ranges": _broad(rng),
        "sliding-trend": _trend(rng),
        "bookmarked-pages": _bookmarks(rng),
        "inspection-zoom": _zoom(rng),
    }
