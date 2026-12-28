"""Online first hits from exact local match indexes."""

from bisect import bisect_left
from operator import sub


def _patch(hits, left, old_end, end, new):
    """Replace affected starts and translate the sorted, surviving suffix."""
    i = bisect_left(hits, left)
    j = bisect_left(hits, old_end, i)
    if end != old_end:
        shift = end - old_end
        new.extend([p + shift for p in hits[j:]])
        hits[i:] = new
    else:
        hits[i:j] = new


def _markers(word, initial, edits):
    text = bytearray(initial)
    find = text.find
    halo = len(word) - 1
    hits = []
    p = find(word)
    while p != -1:
        hits.append(p)
        p = find(word, p + 1)
    out = [hits[0] if hits else -1]
    for lo, hi, block in edits:
        text[lo:hi] = block
        left = lo - halo
        if left < 0:
            left = 0
        end = lo + len(block)
        stop = end + halo
        p = find(word, left, stop)
        if p >= 0 or end != hi or (hits and hits[0] < hi and hits[-1] >= left):
            new = []
            while p != -1:
                new.append(p)
                p = find(word, p + 1, stop)
            _patch(hits, left, hi, end, new)
        out.append(hits[0] if hits else -1)
    return tuple(out)


def _vacancies(code, initial, edits):
    # For point membership the hit positions suffice. Never copy the owners.
    hits = []
    index = initial.index
    pos = 0
    try:
        while True:
            pos = index(code, pos)
            hits.append(pos)
            pos += 1
    except ValueError:
        pass
    out = [hits[0] if hits else -1]
    for lo, hi, block in edits:
        end = lo + len(block)
        if end != hi or code in block or (hits and hits[0] < hi and hits[-1] >= lo):
            new = [lo + i for i, x in enumerate(block) if x == code]
            _patch(hits, lo, hi, end, new)
        out.append(hits[0] if hits else -1)
    return tuple(out)


def _jumps(limit, initial, edits):
    # A flag at p describes the pair (p,p+1). The final slot is always zero.
    data = list(initial)
    flags = bytearray(map(limit.__le__, map(abs, map(sub, data, data[1:]))))
    if data:
        flags.append(0)
    first = flags.find
    out = [first(1)]
    for lo, hi, block in edits:
        end = lo + len(block)
        if hi == end == lo + 1:
            x = data[lo] = block[0]
            if lo:
                flags[lo - 1] = abs(x - data[lo - 1]) >= limit
            if hi < len(data):
                flags[lo] = abs(x - data[hi]) >= limit
        else:
            data[lo:hi] = block
            if hi != end:
                flags[lo:hi] = bytes(len(block))
            if end == len(data):
                if end:
                    flags[end - 1] = 0
                end -= 1
            for i in range(lo - 1 if lo else 0, end):
                flags[i] = abs(data[i] - data[i + 1]) >= limit
        out.append(first(1))
    return tuple(out)


def competitor(payload):
    kind, key, initial, edits = payload
    if kind == "marker":
        return _markers(key, initial, edits)
    if kind == "vacancy":
        return _vacancies(key, initial, edits)
    if kind == "jump":
        return _jumps(key, initial, edits)
    raise ValueError(kind)
