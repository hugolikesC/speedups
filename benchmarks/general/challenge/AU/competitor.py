"""Schedule-specific controls for four repeated finite-state computations."""

from bisect import bisect_left, bisect_right
from itertools import accumulate
from math import gcd


def _lines(width, items, jobs):
    # Operate on completed lines, independent of the round boundaries.
    prefix = tuple(accumulate(items, initial=0))
    span = prefix[-1]
    records = {}

    def trace(phase):
        # A phase identifies the next item on an empty line. A line
        # advances along a circular ruler of circumference span.
        seen = {}
        lengths, scores = [0], [0]
        tape = bytearray()
        while phase not in seen:
            seen[phase] = len(tape)
            endpoint = (prefix[phase] + width) % span
            phase = bisect_right(prefix, endpoint) - 1
            gap = endpoint - prefix[phase]
            full = width - gap
            lengths.append(lengths[-1] + full)
            scores.append(scores[-1] + gap * gap)
            tape.append(full)
        cut = seen[phase]
        return (lengths, scores, bytes(tape), cut, lengths[-1] - lengths[cut],
                scores[-1] - scores[cut])

    out = []
    for used, n, total in jobs:
        amount = used + n * span
        if amount <= width:
            out.append((amount, total, b""))
            continue
        endpoint = (width - used) % span
        phase = bisect_right(prefix, endpoint) - 1
        slack = endpoint - prefix[phase]
        first = width - slack
        total += slack * slack
        amount -= first
        label = bytes((first,))
        if amount > width:
            row = records.get(phase)
            if row is None:
                row = records[phase] = trace(phase)
            lengths, scores, tape, cut, distance, gain = row
            need = amount - width
            # Leave the final line open, including when exactly full.
            laps = (need - lengths[cut] - 1) // distance if need > lengths[-1] else 0
            j = bisect_left(lengths, need - laps * distance)
            amount -= lengths[j] + laps * distance
            total += scores[j] + laps * gain
            if laps:
                label += tape[:cut] + tape[cut:] * laps
                label += tape[cut:j]
            else:
                label += tape[:j]
        out.append((amount, total, label))
    return tuple(out)


def _pixels(scale, levels, jobs):
    step = sum(levels)
    period = scale // gcd(scale, step)
    size = len(levels)
    offsets = {}
    out = []
    for start, n, total in jobs:
        if not n:
            out.append((start, total, b""))
            continue
        row = offsets.get(start)
        if row is None:
            # A common modular orbit needs just one strip. Avoid expanding
            # huge periods or storing a large phase index for short jobs.
            cache = (period <= n and len(offsets) + period <= 4096
                     and period * size <= 65536)
            count = period if cache else n
            tape = bytearray()
            r = start
            for _ in range(count):
                for level in levels:
                    r += level
                    on = r >= scale
                    tape.append(on)
                    if on:
                        r -= scale
            if not cache:
                out.append((r, total + (start + n * step) // scale, bytes(tape)))
                continue
            strip = bytes(tape)
            r = start
            for i in range(period):
                offsets[r] = strip, i * size
                r = (r + step) % scale
            row = offsets[start]
        strip, begin = row
        end = begin + n * size
        copies = (end + len(strip) - 1) // len(strip)
        lit, residual = divmod(start + n * step, scale)
        out.append((residual, total + lit, (strip * copies)[begin:end]))
    return tuple(out)


def _staff(workers, schedule, jobs):
    # Two copies expose the cyclic successor as the lowest remaining bit.
    base = 1 << workers
    masks = tuple((m & (base - 1)) * (base + 1) for m in schedule)
    size = len(masks)
    edges = [None] * workers
    cycles = [None] * workers

    def extend(s):
        trail = []
        while edges[s] is None:
            trail.append(s)
            cursor, skips = s, 0
            labels = bytearray()
            for mask in masks:
                available = mask >> cursor
                distance = (available & -available).bit_length() - 1
                skips += distance
                cursor = (cursor + distance) % workers
                labels.append(cursor)
                cursor = 0 if cursor + 1 == workers else cursor + 1
            edges[s] = cursor, skips, bytes(labels)
            s = cursor
        if s in trail:
            ring = trail[trail.index(s):]
            gains = [0]
            parts = []
            for v in ring:
                _, cost, part = edges[v]
                gains.append(gains[-1] + cost)
                parts.append(part)
            tape = b"".join(parts)
            for i, v in enumerate(ring):
                cycles[v] = i, ring, gains, tape

    out = []
    for s, n, total in jobs:
        if n and edges[s] is None:
            extend(s)
        prefix = []
        while n and cycles[s] is None:
            s, gain, label = edges[s]
            total += gain
            prefix.append(label)
            n -= 1
        if n:
            i, ring, gains, tape = cycles[s]
            laps, j = divmod(i + n, len(ring))
            total += laps * gains[-1] + gains[j] - gains[i]
            s = ring[j]
            label = (tape * (laps + bool(j)))[i * size:(i + n) * size]
            if prefix:
                label = b"".join(prefix) + label
        else:
            label = b"".join(prefix)
        out.append((s, total, label))
    return tuple(out)


def _stock(capacity, changes, jobs):
    # Entering stocks in [lo, hi] make the entire round event-free.
    drift = bottom = top = 0
    for change in changes:
        drift += change
        bottom = min(bottom, drift)
        top = max(top, drift)
    lo, hi = -bottom, capacity - top
    out = []
    for stock, n, total in jobs:
        end = stock + n * drift
        if not n or (lo <= stock <= hi and lo <= end - drift <= hi):
            out.append((end, total, b""))
            continue
        events = bytearray()
        while n:
            if lo <= stock <= hi:
                if not drift:
                    break
                safe = ((hi - stock) // drift if drift > 0
                        else (stock - lo) // -drift) + 1
                skip = min(n, safe)
                stock += skip * drift
                n -= skip
                continue
            before, cost, offset = stock, total, len(events)
            for change in changes:
                stock += change
                if stock < 0:
                    events.extend((0, -stock))
                    total -= stock
                    stock = 0
                elif stock > capacity:
                    events.extend((1, stock - capacity))
                    stock = capacity
            n -= 1
            if stock == before:
                total += n * (total - cost)
                events.extend(events[offset:] * n)
                break
        out.append((stock, total, bytes(events)))
    return tuple(out)


def competitor(payload):
    kind, limit, schedule, jobs = payload
    if not jobs or not schedule:
        return tuple((s, total, b"") for s, _, total in jobs)
    if kind == "layout":
        return _lines(limit, schedule, jobs)
    if kind == "dither":
        return _pixels(limit, schedule, jobs)
    if kind == "dispatch":
        return _staff(limit, schedule, jobs)
    if kind == "inventory":
        return _stock(limit, schedule, jobs)
    raise ValueError("unknown schedule")
