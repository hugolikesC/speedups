"""Offline range queries with pivot sweeps and a line boundary index."""

from bisect import bisect_right
from itertools import accumulate, chain, repeat
from operator import add


def _jobs(rows, requests, order, pivot, ends, out):
    # The right half begins at pivot. Its finish assumes the machine is free.
    right = {}
    duration = done = 0
    at = pivot
    for stop in ends:
        for release, cost in rows[at:stop]:
            if release > done:
                done = release
            duration += cost
            done += cost
        right[stop] = duration, done
        at = stop

    # Prepending a job adds a possible release plus the entire suffix duration.
    duration = done = 0
    at = pivot
    for i in order:
        start, stop = requests[i]
        if start == pivot:
            out[i] = right[stop]
            continue
        if start != at:
            for release, cost in reversed(rows[start:at]):
                duration += cost
                bound = release + duration
                if bound > done:
                    done = bound
            at = start
        work, end = right[stop]
        carried = done + work
        out[i] = duration + work, carried if carried > end else end


def _drops(samples, requests, order, pivot, ends, out):
    # Both halves include the pivot. Doubling that one sample cannot add a drop.
    right = {}
    low = high = floor = anchor = samples[pivot]
    loss = 0
    at = pivot + 1
    for stop in ends:
        for x in samples[at:stop]:
            if x > high:
                high = x
                floor = x - loss
            elif x < floor:
                loss = high - x
                floor = x
                if x < low:
                    low = x
        right[stop] = low, high, loss
        at = stop

    # The opposite direction uses low + loss as the threshold for a new peak.
    low = high = ceiling = anchor
    loss = 0
    at = pivot
    for i in order:
        start, stop = requests[i]
        if start == pivot:
            out[i] = right[stop]
            continue
        if start != at:
            for x in reversed(samples[start:at]):
                if x < low:
                    low = x
                    ceiling = x + loss
                elif x > ceiling:
                    loss = x - low
                    ceiling = x
                    if x > high:
                        high = x
            at = start
        bottom, top, fall = right[stop]
        crossing = high - bottom
        if fall < loss:
            fall = loss
        out[i] = (bottom if bottom < low else low, top if top > high else high,
                  crossing if crossing > fall else fall)


def _numeric(data, requests, sweep, empty):
    out = [empty] * len(requests)
    order = [k for k, (a, b) in enumerate(requests) if a < b]
    order.sort(key=requests.__getitem__, reverse=True)
    n = len(order)
    i = 0
    while i < n:
        pivot, stop = requests[order[i]]
        ends = {stop}
        j = i + 1
        while j < n:
            stop = requests[order[j]][1]
            if stop <= pivot:
                break
            ends.add(stop)
            j += 1
        sweep(data, requests, order[i:j], pivot, sorted(ends), out)
        i = j
    return tuple(out)


def _excerpts(text, requests):
    first, last = text.find, text.rfind
    out = []
    for a, b in requests:
        start = first("\n", a, b)
        if start < 0:
            n = b - a
            out.append((0, n, n, n))
        else:
            stop = last("\n", start, b)
            head, tail = start - a, b - stop - 1
            if start == stop:
                out.append((1, head, tail, head if head > tail else tail))
            else:
                inside = text[start+1:stop].split("\n")
                out.append((len(inside) + 1, head, tail, max(head, tail, max(map(len, inside)))))
    return tuple(out)


def _interior(levels, lo, hi):
    """Peel partial blocks. Lazily build one shared maximum per 16 lines."""
    answer = depth = 0
    while hi - lo > 64:
        row = levels[depth]
        a, b = (lo + 15) // 16, hi // 16
        if lo != 16 * a:
            answer = max(answer, max(row[lo:16*a]))
        if hi != 16 * b:
            answer = max(answer, max(row[16*b:hi]))
        depth += 1
        if depth == len(levels):
            levels.append([max(row[k:k+16]) for k in range(0, len(row), 16)])
        lo, hi = a, b
    return max(answer, max(levels[depth][lo:hi]))


def _text(text, requests):
    if sum(b - a for a, b in requests) <= max(3 * len(text), 48 * len(requests)):
        return _excerpts(text, requests)
    lengths = list(map(len, text.split("\n")))
    # Each end is the index just after LF. The final sentinel exceeds len(text).
    ends = list(accumulate(map(add, lengths, repeat(1))))
    ranks = {p: bisect_right(ends, p) for p in set(chain.from_iterable(requests))}
    widest = max(lengths)
    # If a complete line of maximum width lies inside, its length is a certificate.
    find = bytes(lengths).find if widest < 256 else None
    levels = [lengths]
    # Bound the total amount of speculative scanning before using the hierarchy.
    budget = 8 * len(lengths)
    out = []
    for a, b in requests:
        lo, hi = ranks[a], ranks[b]
        if lo == hi:
            n = b - a
            out.append((0, n, n, n))
            continue
        head, tail = ends[lo] - 1 - a, b - ends[hi-1]
        width = head if head > tail else tail
        if lo + 1 < hi and width < widest:
            hit = find(widest, lo + 1, hi) if find and budget > 0 else -1
            if hit >= 0:
                width = widest
                budget -= hit - lo
            elif budget > 0:
                budget -= hi - lo - 1
                width = max(width, max(lengths[lo+1:hi]))
            else:
                width = max(width, _interior(levels, lo + 1, hi))
        out.append((hi - lo, head, tail, width))
    return tuple(out)


def competitor(payload):
    kind, data, requests = payload
    if kind == "lines":
        return _text(data, requests)
    if kind == "pressure":
        return _numeric(data, requests, _drops, None)
    if kind == "queue":
        return _numeric(data, requests, _jobs, (0, 0))
    raise ValueError(kind)
