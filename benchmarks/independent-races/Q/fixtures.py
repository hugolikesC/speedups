"""Reconcile two increasing receipt logs by counting shared sequence numbers."""

from bisect import bisect_left, bisect_right
from functools import partial
from hashlib import shake_256


def _count_in(log, start, stop, low, high):
    return bisect_right(log, high, start, stop) - bisect_left(log, low, start, stop)


def _common(a, b):
    """Count matches by removing them from the smaller set."""
    if len(a) > len(b):
        a, b = b, a
    remaining = set(a)
    remaining.difference_update(b)
    return len(a) - len(remaining)


def _direct(a, b):
    """Whole-log intersection with cheap shortcuts for complete ranges."""
    if not a or not b or a[-1] < b[0] or b[-1] < a[0]:
        return 0
    if a[-1] - a[0] == len(a) - 1:
        return _count_in(b, 0, len(b), a[0], a[-1])
    if b[-1] - b[0] == len(b) - 1:
        return _count_in(a, 0, len(a), b[0], b[-1])
    return _common(a, b)


def _ranges(a, b):
    """Pause after eight block pairs or one local set operation."""
    i = j = total = 0
    n, m = len(a), len(b)
    while True:
        for _ in range(8):
            if i == n or j == m:
                return total
            u, v = min(i + 256, n), min(j + 256, m)
            # Retire everything through the earlier of the two block ends.
            if a[u - 1] < b[v - 1]:
                v = bisect_right(b, a[u - 1], j, v)
            else:
                u = bisect_right(a, b[v - 1], i, u)
            used_set = False
            if i < u and j < v and a[i] <= b[v - 1] and b[j] <= a[u - 1]:
                if a[u - 1] - a[i] == u - i - 1:
                    total += _count_in(b, j, v, a[i], a[u - 1])
                elif b[v - 1] - b[j] == v - j - 1:
                    total += _count_in(a, i, u, b[j], b[v - 1])
                else:
                    total += _common(a[i:u], b[j:v])
                    used_set = True
            i, j = u, v
            if used_set:
                break
        yield None


def _leaps(a, b):
    """Skip obsolete receipt numbers by seeking the other current value."""
    i = j = total = 0
    n, m = len(a), len(b)
    while True:
        for _ in range(32):
            if i == n or j == m:
                return total
            left, right = a[i], b[j]
            if left < right:
                stop = i + 4096
                i = bisect_left(a, right, i + 1, n if stop > n else stop)
            elif left > right:
                stop = j + 4096
                j = bisect_left(b, left, j + 1, m if stop > m else stop)
            else:
                total += 1
                i += 1
                j += 1
        yield None


def _logs(seed, burst):
    """Generate two immutable columns in append order, without indexes."""
    n = 12288
    data = iter(shake_256(f"{seed}/{burst}".encode()).digest(4 * n))
    base = 10_000_000 + 256 * next(data) + next(data)
    a, b = [], []
    if burst is None:
        # Replicas independently miss short stretches between deliveries.
        for log in (a, b):
            pos = base
            while len(log) < n:
                size = min(n - len(log), 1200 + 7 * next(data))
                log.extend(range(pos, pos + size))
                pos += size + 1 + next(data) % 24
    else:
        # Two workers take turns. Other destinations receive skipped IDs.
        # Some handoffs appear in both logs as shared checkpoints.
        pos = base
        while len(a) < n or len(b) < n:
            for log in (a, b):
                size = min(n - len(log), burst // 2 + next(data) * burst // 256)
                for _ in range(size):
                    pos += 1 + next(data) % 6
                    log.append(pos)
            if len(a) < n and len(b) < n and next(data) < 128:
                pos += 1
                a.append(pos)
                b.append(pos)
    return tuple(a), tuple(b)


def cases(seed):
    """Supply identical logs to the ordinary implementation and both generators."""
    for name, burst in (("q-mirrors", None), ("q-handoffs", 256), ("q-bursts", 10)):
        logs = _logs(seed, burst)
        yield name, partial(_direct, *logs), {
            "ranges": partial(_ranges, *logs),
            "leaps": partial(_leaps, *logs),
        }
