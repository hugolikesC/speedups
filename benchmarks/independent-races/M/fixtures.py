"""Peak simultaneous use from two chronological, in-memory timestamp logs."""
from bisect import bisect_left, bisect_right
from functools import partial
from random import Random


_SCAN_BLOCK = 256
_SEEK_BLOCK = 32


def _direct(starts, ends):
    """One comparison per admission. Keep only the releases needed so far."""
    released = 0
    for time in starts:
        if time >= ends[released]:
            released += 1
    return len(starts) - released


def _scan(starts, ends):
    released = 0
    n = len(starts)
    for offset in range(0, n, _SCAN_BLOCK):
        stop = offset + _SCAN_BLOCK
        for time in starts[offset:stop]:
            if time >= ends[released]:
                released += 1
        if stop < n:
            yield None
    return n - released


def _seek(starts, ends):
    """Skip releases that cannot improve the peak, using one search per probe."""
    n = len(starts)
    i = best = 0
    while True:
        for _ in range(_SEEK_BLOCK):
            p = i + best
            if p >= n:
                return best
            arrival = starts[p]
            release = ends[i]
            if arrival < release:
                # Count all entries strictly before this release.
                best = bisect_left(starts, release, p + 1) - i
                i += 1
            else:
                # ends[p] > starts[p]. Even a tie with arrival is too early.
                i = bisect_right(ends, arrival, i + 1, p)
        if i + best >= n:
            return best
        yield None


def _logs(seed, group):
    """Simulate the two feeds in the order in which each would be recorded."""
    draw = Random(str(seed)).random
    duration = 540 + 30 * int(draw() * 5)
    period = 30 * group
    spread = min(period // 4, 120)
    starts, ends = [], []
    for job in range(14_400):
        slot = job // group + int(draw() < 0.1)
        start = slot * period + int(draw() * spread)
        starts.append(start)
        ends.append(start + duration + int(draw() * 31))
    starts.sort()
    ends.sort()
    return tuple(starts), tuple(ends)


def cases(seed):
    """Hold the number of sessions and the nominal admission rate constant."""
    for name, group in (("m-staggered", 1), ("m-hourly", 120), ("m-teams", 4)):
        starts, ends = _logs(seed, group)
        yield name, partial(_direct, starts, ends), {
            "scan": partial(_scan, starts, ends),
            "seek": partial(_seek, starts, ends),
        }
