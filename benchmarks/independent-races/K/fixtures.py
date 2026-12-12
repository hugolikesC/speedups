"""Sum the observed durations of trips in an ordered position log."""

from bisect import bisect_left
from functools import partial
from random import Random

SCAN_ROWS = 256
PAGE_ROWS = 4096
SEARCHES = 16
PROBE = 32


def _stream(rows):
    """Group in one pass, using only the endpoints and no intermediate table."""
    if not rows:
        return 0
    trip, start = rows[0]
    last = start
    total = 0
    for key, second in rows:
        if key != trip:
            total += last - start
            trip, start = key, second
        last = second
    return total + last - start


def _direct(rows):
    """Sample for long trips, then decide locally whether to scan or skip."""
    n = len(rows)
    # Try up to eight probes. Without a long run, avoid the cost of slicing.
    stride = max(PROBE, (n + 7) // 8)
    for p in range(0, n - PROBE + 1, stride):
        if rows[p][0] == rows[p + PROBE - 1][0]:
            break
    else:
        return _stream(rows)

    total = i = 0
    while i < n:
        trip, start = rows[i]
        if i and rows[i - 1][0] == trip:
            total += start - rows[i - 1][1]
        # Matching endpoints certify the entire probe belongs to one trip.
        if i + PROBE <= n and rows[i + PROBE - 1][0] == trip:
            i = bisect_left(rows, (trip + 1,), i + PROBE)
            total += rows[i - 1][1] - start
        else:
            total += _stream(rows[i:i + SCAN_ROWS])
            i += SCAN_ROWS
    return total


def _scan(rows):
    if not rows:
        return 0
    trip, start = rows[0]
    last = start
    total = 0
    for lo in range(0, len(rows), SCAN_ROWS):
        for key, second in rows[lo:lo + SCAN_ROWS]:
            if key != trip:
                total += last - start
                trip, start = key, second
            last = second
        yield None
    return total + last - start


def _seek(rows):
    """Locate each run's end by binary search inside a bounded page."""
    total = 0
    n = len(rows)
    for lo in range(0, n, PAGE_ROWS):
        stop = min(n, lo + PAGE_ROWS)
        # A continuing trip contributes the gap between adjacent pages too.
        if lo and rows[lo - 1][0] == rows[lo][0]:
            total += rows[lo][1] - rows[lo - 1][1]
        i = lo
        while i < stop:
            for _ in range(SEARCHES):
                trip, start = rows[i]
                # A one-element tuple sorts before any record for the next ID.
                i = bisect_left(rows, (trip + 1,), i + 1, stop)
                total += rows[i - 1][1] - start
                if i == stop:
                    break
            yield None
    return total


def _observations(seed, name, sections):
    """Build the supplied ordered rows, without a group index or cached spans."""
    draw = Random(f"{name}/{seed}").random
    rows = []
    trip = 10000
    for count, low, high in sections:
        remaining = count
        while remaining:
            trip += 1 + int(3 * draw())
            length = min(remaining, low + int((high - low + 1) * draw()))
            second = int(3600 * draw())
            for _ in range(length):
                second += 5 + int(56 * draw())
                rows.append((trip, second))
            remaining -= length
    return tuple(rows)


def _inputs(seed):
    profiles = (
        ("k-trips-a", ((18000, 2, 6),)),
        ("k-trips-b", ((18000, 120, 480),)),
        ("k-trips-c", ((3000, 2, 5), (15000, 120, 480))),
    )
    for name, sections in profiles:
        yield name, _observations(seed, name, sections)


def cases(seed):
    """All procedures receive just the same read-only tuple of distinct pairs."""
    for name, rows in _inputs(seed):
        yield name, partial(_direct, rows), {
            "scan": partial(_scan, rows),
            "seek": partial(_seek, rows),
        }
