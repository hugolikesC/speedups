"""Prefix-coordinate range solvers. All indexes belong to one invocation."""

from operator import and_


def _pairs(singletons):
    """Index max A, max B and max(A[i] + B[j]) for ordered i <= j."""
    n = len(singletons)
    by_bit = [singletons, singletons]
    width = 4
    while width < 2 * n:
        half = width // 2
        layer = singletons.copy()
        for first in range(0, n - half, width):
            cut = first + half
            # Extending to the left introduces only pairs with the new i.
            a, b, best = singletons[cut - 1]
            for i in range(cut - 2, first - 1, -1):
                x, y, _ = singletons[i]
                if y > b:
                    b = y
                if x > a:
                    a = x
                score = x + b
                if score > best:
                    best = score
                layer[i] = a, b, best
            # Extending to the right introduces only pairs with the new j.
            a, b, best = singletons[cut]
            for j in range(cut + 1, min(first + width, n)):
                x, y, _ = singletons[j]
                if x > a:
                    a = x
                if y > b:
                    b = y
                score = a + y
                if score > best:
                    best = score
                layer[j] = a, b, best
        by_bit.append(layer)
        width *= 2
    return by_bit


def _schedule(jobs, requests):
    elapsed = 0
    clock = [0]
    pairs = []
    for release, duration, due in jobs:
        a = release - elapsed
        elapsed += duration
        b = elapsed - due
        clock.append(elapsed)
        pairs.append((a, b, a + b))
    index = _pairs(pairs)
    out = []
    for lo, hi, t in requests:
        layer = index[(lo ^ hi).bit_length()]
        a, b, worst = layer[lo]
        x, y, right = layer[hi]
        offset = t - clock[lo]
        value = offset + b
        if value > worst:
            worst = value
        if a > offset:
            offset = a
        value = offset + y
        if value > worst:
            worst = value
        if right > worst:
            worst = right
        if x > offset:
            offset = x
        out.append((clock[hi + 1] + offset, worst))
    return tuple(out)


def _peak(samples, requests):
    pairs = []
    total = 0
    for v in samples:
        start = -total
        total += v
        pairs.append((start, total, v if v > 0 else 0))
    index = _pairs(pairs)
    out = []
    for lo, hi, _ in requests:
        layer = index[(lo ^ hi).bit_length()]
        a, _, left = layer[lo]
        _, b, right = layer[hi]
        best = left if left > right else right
        crossing = a + b
        out.append(crossing if crossing > best else best)
    return tuple(out)


def _stencils(ops, requests):
    # Rebase the variable row against a single sweep starting from zero.
    prefix = [0]
    mask = []
    value = 0
    for keep, toggle in ops:
        value = (value & keep) ^ toggle
        prefix.append(value)
        mask.append(keep)
    # Only AND remains. Idempotence permits overlapping power-of-two windows.
    tables = [None, (mask, mask)]
    span = 1
    while 2 * span <= len(ops):
        mask = list(map(and_, mask, mask[span:]))
        span *= 2
        tables.append((mask, [0] * (span - 1) + mask))
    out = []
    for lo, hi, row in requests:
        start, end = tables[(hi - lo + 1).bit_length()]
        out.append(prefix[hi + 1] ^ ((row ^ prefix[lo]) & start[lo] & end[hi]))
    return tuple(out)


def _short(kind, data, requests):
    out = []
    if kind == "stencil":
        for lo, hi, row in requests:
            a, b = data[lo]
            row = (row & a) ^ b
            if hi > lo:
                if hi > lo + 1:
                    a, b = data[lo + 1]
                    row = (row & a) ^ b
                    if hi > lo + 2:
                        a, b = data[lo + 2]
                        row = (row & a) ^ b
                        if hi > lo + 3:
                            for a, b in data[lo + 3:hi]:
                                row = (row & a) ^ b
                a, b = data[hi]
                row = (row & a) ^ b
            out.append(row)
    elif kind == "peak":
        for lo, hi, _ in requests:
            value = best = 0
            for v in data[lo:hi + 1]:
                value += v
                if value > best:
                    best = value
                elif value < 0:
                    value = 0
            out.append(best)
    else:
        for lo, hi, t in requests:
            r, p, d = data[lo]
            t = (t if t > r else r) + p
            late = t - d
            for r, p, d in data[lo + 1:hi + 1]:
                t = (t if t > r else r) + p
                value = t - d
                if value > late:
                    late = value
            out.append((t, late))
    return tuple(out)


def competitor(payload):
    kind, data, requests = payload
    if not requests:
        return ()
    n = len(data)
    # Compare estimated scan volume against index construction. The sample
    # affects the strategy only. Either path accepts arbitrary interval lengths.
    sample = requests[:12]
    volume = sum(hi - lo for lo, hi, _ in sample) * len(requests)
    if volume <= len(sample) * n * n.bit_length():
        return _short(kind, data, requests)
    if kind == "stencil":
        return _stencils(data, requests)
    if kind == "peak":
        return _peak(data, requests)
    return _schedule(data, requests)
