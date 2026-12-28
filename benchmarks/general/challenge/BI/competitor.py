"""Online range summaries with two reusable arrays indexed by boundaries."""

from functools import reduce


def _stock_pair(left, right):
    s, a, b = left
    t, c, d = right
    a += t
    b += t
    if b <= c:
        return s + t, c, c
    if a >= d:
        return s + t, d, d
    return s + t, c if a < c else a, d if b > d else b


def _excursion_pair(left, right):
    a, head, tail, best = left
    b, prefix, suffix, peak = right
    across = tail + prefix
    if peak > best:
        best = peak
    prefix += a
    tail += b
    return (a + b, head if head > prefix else prefix,
            tail if tail > suffix else suffix, best if best > across else across)


def _cost_pair(left, right):
    a, b, c, d = left
    e, f, g, h = right
    u, v = a + e, b + g
    w, x = a + f, b + h
    y, z = c + e, d + g
    p, q = c + f, d + h
    return (u if u < v else v, w if w < x else x,
            y if y < z else z, p if p < q else q)


def _grow_left(kind, raw, bank, edge, stop):
    if kind == 0:
        total, low, high = bank[edge]
        for i in range(edge - 1, stop - 1, -1):
            total += raw[i]
            # Prepending shifts the input to the existing clipped response.
            if total > low:
                low = high if total > high else total
            elif total + 100 < high:
                high = low if total + 100 < low else total + 100
            bank[i] = total, low, high
    elif kind == 1:
        total, head, tail, best = bank[edge]
        for i in range(edge - 1, stop - 1, -1):
            x = raw[i]
            total += x
            head += x
            if head < 0:
                head = 0
            if total > tail:
                tail = total
            if head > best:
                best = head
            bank[i] = total, head, tail, best
    else:
        cost = bank[edge]
        for i in range(edge - 1, stop - 1, -1):
            cost = raw[i] if cost is None else _cost_pair(raw[i], cost)
            bank[i] = cost


def _grow_right(kind, raw, bank, edge, stop):
    if kind == 0:
        total, low, high = bank[edge]
        for i in range(edge, stop):
            x = raw[i]
            total += x
            low += x
            high += x
            if low < 0:
                low = 0
                if high < 0:
                    high = 0
            elif high > 100:
                high = 100
                if low > 100:
                    low = 100
            bank[i + 1] = total, low, high
    elif kind == 1:
        total, head, tail, best = bank[edge]
        for i in range(edge, stop):
            x = raw[i]
            total += x
            tail += x
            if tail < 0:
                tail = 0
            if total > head:
                head = total
            if tail > best:
                best = tail
            bank[i + 1] = total, head, tail, best
    else:
        cost = bank[edge]
        for i in range(edge, stop):
            cost = raw[i] if cost is None else _cost_pair(cost, raw[i])
            bank[i + 1] = cost


def competitor(payload):
    kind, items, events = payload
    raw = list(items)
    pair = (_stock_pair, _excursion_pair, _cost_pair)[kind]
    empty = ((0, 0, 100), (0, 0, 0, 0), None)[kind]
    bank = other = None
    a = mid = b = c = old = d = -1
    replies = []

    for change, lo, hi in events:
        if change:
            if raw[lo] == hi:
                continue
            raw[lo] = hi
            if bank is not None:
                # Only boundaries within [a, b] and [c, d] are readable.
                if a <= lo < mid:
                    a = lo + 1
                elif mid <= lo < b:
                    b = lo
                if c <= lo < old:
                    c = lo + 1
                elif old <= lo < d:
                    d = lo
            continue

        length = hi - lo
        if length == 0:
            replies.append(None)
            continue
        if length <= 8:
            if kind == 0:
                total = low = 0
                high = 100
                for x in raw[lo:hi]:
                    total += x
                    low += x
                    high += x
                    if low < 0:
                        low = 0
                        if high < 0:
                            high = 0
                    elif high > 100:
                        high = 100
                        if low > 100:
                            low = 100
                replies.append((total, low, high))
            elif kind == 1:
                total = head = tail = best = 0
                for x in raw[lo:hi]:
                    total += x
                    tail += x
                    if tail < 0:
                        tail = 0
                    if total > head:
                        head = total
                    if tail > best:
                        best = tail
                replies.append((total, head, tail, best))
            else:
                replies.append(reduce(pair, raw[lo:hi]))
            continue

        if not lo <= mid <= hi:
            # Keep the former center available for alternating regions.
            bank, other = other, bank
            a, mid, b, c, old, d = c, old, d, a, mid, b
            if not lo <= mid <= hi:
                if bank is None:
                    bank = [None] * (len(raw) + 1)
                a = mid = b = (lo + hi) // 2
                bank[mid] = empty

        if lo < a:
            _grow_left(kind, raw, bank, a, lo)
            a = lo
        if hi > b:
            _grow_right(kind, raw, bank, b, hi)
            b = hi
        if lo == mid:
            replies.append(bank[hi])
        elif hi == mid:
            replies.append(bank[lo])
        else:
            replies.append(pair(bank[lo], bank[hi]))

    return tuple(replies)
