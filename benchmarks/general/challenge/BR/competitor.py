"""Offline interval queries by endpoint compression and monotone crossovers."""

from collections import deque
from itertools import accumulate, repeat
from operator import sub


def _lines(text, cuts, widths, shortest, count):
    # Delete cuts that can never be a start or an end. The surviving offsets
    # still partition the text. The prefix table counts each character once.
    skip = max(0, shortest - count)
    if skip:
        cuts = cuts[:count] + cuts[shortest:]
    bins = map(text.count, repeat("\n"), cuts, cuts[1:])
    prefix = tuple(accumulate(bins, initial=0))
    return tuple(tuple(map(sub, prefix[w-skip:], prefix)) for w in widths)


def _stock(data, cuts, widths, shortest, count):
    if count > shortest:
        # A single lookup for each cut, even if many windows reuse it.
        lookup = tuple(accumulate(data, initial=0)).__getitem__
        prefix = tuple(map(lookup, cuts))
        return tuple(tuple(map(sub, prefix[w:], prefix)) for w in widths)

    # Pay for one full native sum, then work in raw event coordinates only
    # on the two excludable tails. No central tuple slice or per-day sums.
    left = tuple(accumulate(data[:cuts[count-1]], sub, initial=sum(data)))
    right = tuple(accumulate(reversed(data[cuts[shortest]:]), initial=0))
    remain = tuple(map(left.__getitem__, cuts[:count]))
    lengths = map(sub, repeat(len(data)), cuts[shortest:])
    omit = tuple(map(right.__getitem__, lengths))
    return tuple(tuple(map(sub, remain, omit[w-shortest:])) for w in widths)


def _rolling(peaks, width):
    if width == 1:
        return peaks
    queue = deque()
    out = []
    for i, value in enumerate(peaks):
        if queue and queue[0] <= i - width:
            queue.popleft()
        while queue and peaks[queue[-1]] <= value:
            queue.pop()
        queue.append(i)
        if i + 1 >= width:
            out.append(peaks[queue[0]])
    return tuple(out)


def _peak(data, cuts, widths, shortest, count):
    if count > shortest:
        bins = tuple(max(data[i:j], default=0) for i, j in zip(cuts, cuts[1:]))
        return tuple(_rolling(bins, w) for w in widths)

    # For any width, the maximum supplied by the left can only decline
    # as the window advances. The right can only rise. Locate the switch.
    base = max(data[cuts[count-1]:cuts[shortest]], default=0)
    left = [base] * count
    right = [base] * count
    high = base
    for i in range(count - 2, -1, -1):
        for value in data[cuts[i]:cuts[i+1]]:
            if value > high:
                high = value
        left[i] = high
    high = base
    for i in range(1, count):
        j = shortest + i
        for value in data[cuts[j-1]:cuts[j]]:
            if value > high:
                high = value
        right[i] = high
    left, right = tuple(left), tuple(right)

    rows = []
    for w in widths:
        offset = w - shortest
        size = count - offset
        if left[size-1] >= right[-1]:
            rows.append(left[:size])
        elif right[offset] >= left[0]:
            rows.append(right[offset:])
        else:
            lo, hi = 1, size - 1
            while lo < hi:
                mid = (lo + hi) // 2
                if left[mid] >= right[offset + mid]:
                    lo = mid + 1
                else:
                    hi = mid
            rows.append(left[:lo] + right[offset+lo:])
    return tuple(rows)


def competitor(payload):
    kind, data, cuts, widths = payload
    shortest = min(widths)
    count = len(cuts) - shortest
    if cuts[count-1] == 0 and cuts[shortest] == len(data):
        if kind == "lines":
            value = data.count("\n")
        elif kind == "stock":
            value = sum(data)
        else:
            value = max(data, default=0)
        return tuple((value,) * (len(cuts) - w) for w in widths)

    # Repeated widths can share complete immutable rows.
    unique = tuple(dict.fromkeys(widths))
    if kind == "lines":
        rows = _lines(data, cuts, unique, shortest, count)
    elif kind == "stock":
        rows = _stock(data, cuts, unique, shortest, count)
    else:
        rows = _peak(data, cuts, unique, shortest, count)
    if len(unique) == len(widths):
        return rows
    return tuple(map(dict(zip(unique, rows)).__getitem__, widths))
