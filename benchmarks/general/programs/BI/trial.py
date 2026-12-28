"""Reuse ordered subrange products while a stream of queries moves around."""

from functools import reduce
from random import Random


def label():
    return ("Stock responses over shipment windows",
            "Peak cumulative deviations in sensor traces",
            "Minimum routing costs along two production lines",
            "Short scattered stock queries between corrections")


def _stock(x):
    return x, min(100, max(0, x)), min(100, max(0, 100 + x))


def _ship(a, b):
    d, lo, hi = a
    e, low, high = b
    lo += e
    hi += e
    return (d + e, low if lo < low else high if lo > high else lo,
            low if hi < low else high if hi > high else hi)


def _sample(x):
    positive = x if x > 0 else 0
    return x, positive, positive, positive


def _signal(a, b):
    s, p, q, best = a
    t, u, v, other = b
    return s + t, max(p, s + u), max(v, q + t), max(best, other, q + u)


def _station(x):
    return x


def _route(a, b):
    x, y, z, w = a
    i, j, k, m = b
    return min(x+i, y+k), min(x+j, y+m), min(z+i, w+k), min(z+j, w+m)


_METHODS = ((_stock, _ship), (_sample, _signal), (_station, _route))


def direct(payload):
    """Specialized scans. A correction replaces one raw value."""
    job, items, events = payload
    data = list(items)
    out = []
    for edit, l, r in events:
        if edit:
            data[l] = r
        elif l == r:
            out.append(None)
        elif job == 0:
            total = lo = 0
            hi = 100
            for x in data[l:r]:
                total += x
                lo += x
                hi += x
                if lo < 0:
                    lo = 0
                elif lo > 100:
                    lo = 100
                if hi > 100:
                    hi = 100
                elif hi < 0:
                    hi = 0
            out.append((total, lo, hi))
        elif job == 1:
            total = peak = low = best = 0
            for x in data[l:r]:
                total += x
                if total > peak:
                    peak = total
                if total < low:
                    low = total
                if total - low > best:
                    best = total - low
            out.append((total, peak, total - low, best))
        else:
            out.append(reduce(_route, data[l:r]))
    return tuple(out)


def strong(payload):
    """Flat segment tree. Fold canonical pieces in their original order."""
    job, items, events = payload
    lift, op = _METHODS[job]
    n = len(items)
    tree = [None] * n + list(map(lift, items))
    for k in range(n - 1, 0, -1):
        tree[k] = op(tree[2*k], tree[2*k+1])
    out = []
    for edit, l, r in events:
        if edit:
            k = l + n
            value = lift(r)
            while tree[k] != value:
                tree[k] = value
                if k == 1:
                    break
                other = tree[k ^ 1]
                value = op(other, value) if k & 1 else op(value, other)
                k >>= 1
            continue
        i, j = l + n, r + n
        left = right = None
        while i < j:
            if i & 1:
                left = tree[i] if left is None else op(left, tree[i])
                i += 1
            if j & 1:
                j -= 1
                right = tree[j] if right is None else op(tree[j], right)
            i >>= 1
            j >>= 1
        out.append(right if left is None else left if right is None else op(left, right))
    return tuple(out)


def optimized(payload):
    """Grow ordered suffixes and prefixes around one movable split."""
    job, items, events = payload
    lift, op = _METHODS[job]
    data = list(map(lift, items))
    out = []
    p = 0
    left, right = [], []
    for edit, l, r in events:
        if edit:
            data[l] = lift(r)
            # Products surviving a point edit are the shorter prefixes of
            # the two lists. Neither list contains the other side's cells.
            if l < p:
                if p - l <= len(left):
                    del left[p-l-1:]
            elif l - p < len(right):
                del right[l-p:]
            continue

        size = r - l
        if size <= 4:
            out.append(reduce(op, data[l:r]) if size else None)
            continue
        if not l < p < r:
            # Take the coarsest binary boundary in the middle half.
            # Build both sides during this fold, without a second scan.
            margin = size >> 2
            end = r - margin - 1
            half = 1 << (((l + margin) ^ end).bit_length() - 1)
            p = end & -half
            left, right = [], []

        # Entry k-1 covers k items touching p on the indicated side.
        a, b = p - l, r - p
        if a > len(left):
            if not left:
                left.append(data[p-1])
            acc = left[-1]
            for i in range(p - len(left) - 1, l - 1, -1):
                acc = op(data[i], acc)
                left.append(acc)
        if b > len(right):
            if not right:
                right.append(data[p])
            acc = right[-1]
            for i in range(p + len(right), r):
                acc = op(acc, data[i])
                right.append(acc)
        out.append(op(left[a-1], right[b-1]))
    return tuple(out)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Compare arrival histories around a replenishment date.
    data = tuple(pick(19) - 9 for _ in range(224))
    events = []
    day = 88 + pick(48)
    for i in range(128):
        if i % 16 == 7:
            events.append((1, pick(len(data)), pick(25) - 12))
        events.append((0, day - 19 - pick(47), day + 20 + pick(41)))
    first = 0, data, tuple(events)

    # Review several distinct episodes. Adjust samples as readings are corrected.
    data = tuple(pick(25) - 12 for _ in range(256))
    events = []
    for episode in range(4):
        at = 31 + 64 * episode + pick(4)
        for i in range(36):
            if i % 12 == 11:
                events.append((1, at - 23 + pick(47), pick(15) - 7))
            events.append((0, at - 6 - pick(23), at + 5 + pick(23)))
    second = 1, data, tuple(events)

    # Slide a planning window forward along a pair of parallel lines.
    def station():
        return pick(9), 2 + pick(15), 2 + pick(15), pick(9)

    data = tuple(station() for _ in range(160))
    events = []
    offset = pick(24)
    for i in range(144):
        l = offset + i // 2 + pick(5)
        if i % 24 == 17:
            events.append((1, l + pick(41), station()))
        events.append((0, l, l + 24 + pick(20)))
    third = 2, data, tuple(events)

    data = tuple(pick(23) - 11 for _ in range(224))
    events = []
    for _ in range(144):
        l = pick(len(data) - 6)
        events.append((1, l, pick(23) - 11))
        events.append((0, l, l + 1 + pick(6)))
    adverse = 0, data, tuple(events)
    return {"first": first, "second": second, "third": third, "adverse": adverse}
