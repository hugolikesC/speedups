"""Demand-driven monotone bounds for the first qualifying row, Python 3.10+."""

from bisect import bisect_left
from itertools import accumulate, chain
from math import isqrt
from operator import add


def _tree(rows, events, result, heights=None):
    """A bounded fallback for costly repairs. Store exact sums or maxima."""
    wrap = heights is not None
    combine = add if wrap else max
    n = len(rows)
    base = 1 << (n - 1).bit_length()
    tree = [0] * (base * 2)
    if wrap:
        tree[base:base+n] = heights
    else:
        tree[base:base+n] = (cap - used for _, cap, used in rows)
    for i in range(base - 1, 0, -1):
        tree[i] = combine(tree[2*i], tree[2*i+1])

    for event in events:
        if type(event) is tuple:
            i, record = event
            if wrap:
                record = record.expandtabs(4)
                value = (len(record) + 63) // 64 or 1
            else:
                value = record[1] - record[2]
            rows[i] = record
            k = base + i
            while tree[k] != value:
                tree[k] = value
                if k == 1:
                    break
                k //= 2
                value = combine(tree[2*k], tree[2*k+1])
            continue
        if event > tree[1]:
            result.append(None)
            continue
        need = event
        k = 1
        while k < base:
            k *= 2
            if tree[k] < need:
                if wrap:
                    need -= tree[k]
                k += 1
        i = k - base
        if i >= n:
            # Zero padding can qualify for a nonpositive request, but it
            # comes after every real host.
            result.append(None)
        elif wrap:
            result.append((i, need - 1, rows[i][64*(need-1):64*need]))
        else:
            result.append((i, rows[i][0], tree[k] - need))
    return tuple(result)


def _wrap(lines, events):
    # Keep expanded bytes only where a query has reached the line.
    pending = {}
    data, heights, ends = [], [], [0]
    result = []
    budget = len(lines)
    stream = iter(events)
    for request in stream:
        if type(request) is tuple:
            i, line = request
            if i >= len(data):
                pending[i] = line
            else:
                text = data[i] = line.expandtabs(4)
                height = (len(text) + 63) // 64 or 1
                if height != heights[i]:
                    heights[i] = height
                    budget -= max(0, len(ends) - i - 1)
                    if budget < 0:
                        for j in range(len(data), len(lines)):
                            text = pending.pop(j, lines[j]).expandtabs(4)
                            data.append(text)
                            heights.append((len(text) + 63) // 64 or 1)
                        return _tree(data, stream, result, heights)
                    del ends[i+1:]
            continue

        if request > ends[-1]:
            # Coalesce any height changes. No re-expansion on a rewind.
            start = len(ends) - 1
            if start < len(data):
                ends[start:] = accumulate(heights[start:], initial=ends[-1])
            total = ends[-1]
            if request > total:
                for i in range(len(data), len(lines)):
                    text = pending.pop(i, lines[i]).expandtabs(4)
                    height = (len(text) + 63) // 64 or 1
                    data.append(text)
                    heights.append(height)
                    total += height
                    ends.append(total)
                    if total >= request:
                        break
                else:
                    result.append(None)
                    continue
        i = bisect_left(ends, request, 1) - 1
        part = request - ends[i] - 1
        offset = part * 64
        result.append((i, part, data[i][offset:offset+64]))
    return tuple(result)


def _stock(initial, events):
    # Each page has its own zero origin. Earlier edits change only the carry.
    rows = list(initial)
    span = isqrt(len(rows)) or 1
    size = (len(rows) + span - 1) // span
    deltas = [None] * size
    pages = [None] * size
    result = []
    for request in events:
        if type(request) is tuple:
            i, row = request
            rows[i] = row
            b, j = divmod(i, span)
            values = deltas[b]
            if values is not None:
                value = row[1] - row[2]
                if value != values[j]:
                    values[j] = value
                    pages[b] = None
            continue

        need = request
        for b, page in enumerate(pages):
            if page is None:
                values = deltas[b]
                if values is None:
                    start = b * span
                    values = deltas[b] = [a - d for _, a, d in rows[start:start+span]]
                scores = list(accumulate(values))
                page = pages[b] = [max(scores), scores[-1], scores, False]
            if page[0] < need:
                need -= page[1]
                continue

            # Build a monotone search vector only for a page that gives a hit.
            if not page[3]:
                page[2] = list(accumulate(page[2], max))
                page[3] = True
            envelope = page[2]
            j = bisect_left(envelope, need)
            i = b * span + j
            result.append((i, rows[i][0], request - need + envelope[j]))
            break
        else:
            result.append(None)
    return tuple(result)


def _host(initial, events):
    # Monotone upper bounds on prefix maxima. The last bound applies through
    # covered - 1, so a new overall champion can hide a long suffix at once.
    rows = list(initial)
    upper, result = [], []
    covered = 0
    budget = len(rows)
    stream = iter(events)
    for request in stream:
        if type(request) is tuple:
            i, host = request
            rows[i] = host
            if i < covered:
                free = host[1] - host[2]
                if free > upper[-1]:
                    if i >= len(upper):
                        upper.extend([upper[-1]] * (i - len(upper)))
                        upper.append(free)
                    else:
                        budget -= len(upper) - i - 1
                        if budget < 0:
                            return _tree(rows, stream, result)
                        upper[i:] = [free]
                elif i < len(upper) and free > upper[i]:
                    stop = bisect_left(upper, free, i + 1)
                    budget -= stop - i - 1
                    if budget < 0:
                        return _tree(rows, stream, result)
                    upper[i:stop] = [free] * (stop - i)
            continue

        start = bisect_left(upper, request)
        if start < len(upper):
            name, capacity, used = rows[start]
            free = capacity - used
            if free >= request:
                result.append((start, name, free - request))
                continue
            # A decrease made the candidate stale. Everything earlier is
            # still certified too small. Restart at this position.
            budget -= covered - start
            if budget < 0:
                return _tree(rows, chain((request,), stream), result)
            del upper[start:]
            covered = start
        if covered == len(rows):
            result.append(None)
            continue
        best = upper[-1] if upper else None
        for j in range(covered, len(rows)):
            name, capacity, used = rows[j]
            free = capacity - used
            if best is None or free > best:
                if j > len(upper):
                    upper.extend([best] * (j - len(upper)))
                best = free
                upper.append(best)
                if free >= request:
                    covered = j + 1
                    result.append((j, name, free - request))
                    break
        else:
            covered = len(rows)
            result.append(None)
    return tuple(result)


def competitor(payload):
    kind, initial, events = payload
    if kind == "wrap":
        return _wrap(initial, events)
    if kind == "stock":
        return _stock(initial, events)
    if kind == "host":
        return _host(initial, events)
    raise ValueError(kind)
