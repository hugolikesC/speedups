"""Count shared foreground pixels in two run-length encoded document masks."""

from bisect import bisect_right
from functools import partial
from hashlib import shake_256


def _area(a, b):
    """Compute the intersection from endpoints in one native sort."""
    if not a or not b:
        return 0
    events = list(a)
    events.extend(b)
    events.sort()
    # Odd positions are the right endpoints of each mask, and of their XOR.
    return sum(a[1::2]) + sum(b[1::2]) - sum(events[1::2])


def _merge(a, b):
    """Apply the same identity in bounded chunks, carrying both parities."""
    n, m = len(a), len(b)
    i = j = count = 0
    while i < n and j < m:
        x, y = i+512, j+512
        # Choose consecutive portions of the global merge. Neither portion
        # exceeds 512 endpoints, and at least one reaches its proposed end.
        if x < n and (y >= m or a[x] <= b[y]):
            y = bisect_right(b, a[x], j, min(y, m))
        elif y < m:
            x = bisect_right(a, b[y], i, min(x, n))
        else:
            x, y = n, m
        events = list(a[i:x])
        events.extend(b[j:y])
        events.sort()
        # Start at the first odd global index in each piece. A run may
        # straddle two pieces even though every endpoint is counted once.
        first = (i + j + 1) & 1
        count += sum(a[(i | 1):x:2]) + sum(b[(j | 1):y:2])
        count -= sum(events[first::2])
        i, j = x, y
        # Once one even-length input ends, remaining terms cancel in pairs.
        if i < n and j < m:
            yield None
    return count


def _leap(a, b):
    """Skip disjoint runs in windows of at most 128 runs per layer."""
    n, m = len(a), len(b)
    i = j = count = 0
    while i < n and j < m:
        for _ in range(64):
            u, v = a[i+1], b[j+1]
            if u <= b[j]:
                # Find the first endpoint strictly past the opposite start
                # and round down to the start of its run. For short gaps a
                # single step is cheaper than searching the full window.
                if i+7 < n and a[i+7] <= b[j]:
                    i = bisect_right(a, b[j], i+8, min(n, i+256)) & ~1
                else:
                    i += 2
            elif v <= a[i]:
                if j+7 < m and b[j+7] <= a[i]:
                    j = bisect_right(b, a[i], j+8, min(m, j+256)) & ~1
                else:
                    j += 2
            else:
                left = a[i] if a[i] > b[j] else b[j]
                if u < v:
                    count += u - left
                    i += 2
                else:
                    count += v - left
                    j += 2
            if i >= n or j >= m:
                return count
        yield None
    return count


def _masks(source, spans):
    # Rows are 2,048 pixels wide. Each paired cell contains one group of
    # strokes per layer. Each layer has 96 runs per row at every grouping.
    ink, marks = [], []
    noise = iter(shake_256(source).digest(160 * (1 + 4*96)))
    for y in range(160):
        span = spans[y % len(spans)]
        margin = 32 + next(noise) % 64
        for cell in range(96 // span):
            origin = 2048*y + margin + 20*span*cell
            for k in range(span):
                x = origin + 10*k + next(noise) % 3
                z = origin + 10*(span+k) - 4 + next(noise) % 3
                ink.extend((x, x + 4 + (next(noise) & 3)))
                marks.extend((z, z + 4 + (next(noise) & 3)))
    return tuple(ink), tuple(marks)


def _inputs(seed):
    source = (hex(seed) if isinstance(seed, int) else ascii(seed)).encode("ascii")
    for name, spans in (("l-strokes", (1,)), ("l-clusters", (8, 12, 12)), ("l-columns", (96,))):
        a, b = _masks(source, spans)
        yield name, a, b


def cases(seed):
    """Return three geometries of the same document overlap request."""
    for name, a, b in _inputs(seed):
        yield name, partial(_area, a, b), {
            "merge": partial(_merge, a, b),
            "leap": partial(_leap, a, b),
        }
