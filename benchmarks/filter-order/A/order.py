"""Choose a single short-circuit order for a batch of three pure predicates."""

from itertools import compress, islice
from time import perf_counter_ns as _clock


def _best(predicates, m, masks, times):
    """Maximize estimated saved time over all six orders."""
    a, b, c = predicates
    x, y, z = masks
    ta, tb, tc = times

    # Twice the failure counts with two uniform pseudo-observations.
    ra = 2 * (m + 1 - x.bit_count())
    rb = 2 * (m + 1 - y.bit_count())
    rc = 2 * (m + 1 - z.bit_count())

    # For each possible last test, choose the better order of the other two.
    ab = max(ra * tb, rb * ta) + (2 * (m - (x & y).bit_count()) + 3) * tc
    ac = max(ra * tc, rc * ta) + (2 * (m - (x & z).bit_count()) + 3) * tb
    bc = max(rb * tc, rc * tb) + (2 * (m - (y & z).bit_count()) + 3) * ta
    if ab >= ac and ab >= bc:
        return (a, b, c) if ra * tb >= rb * ta else (b, a, c)
    if ac >= bc:
        return (a, c, b) if ra * tc >= rc * ta else (c, a, b)
    return (b, c, a) if rb * tc >= rc * tb else (c, b, a)


def _probe(predicates, sample, defer_last):
    """Pack one pass bit per byte, retaining the answer for each sampled row."""
    a, b, c = predicates
    m = len(sample)
    start = _clock()
    x = int.from_bytes(map(bool, map(a, sample)), "little")
    mid = _clock()
    y = int.from_bytes(map(bool, map(b, sample)), "little")
    end = _clock()
    if defer_last:
        # The third test already looks costly. Pay for it only on survivors.
        if (mid - start) * (m + 1 - y.bit_count()) > (end - mid) * (m + 1 - x.bit_count()):
            a, b = b, a
        both = (x & y).to_bytes(m, "little")
        return (a, b, c), bytes(k and bool(c(r)) for k, r in zip(both, sample))

    z = int.from_bytes(map(bool, map(c, sample)), "little")
    stop = _clock()
    times = mid - start, end - mid, stop - end
    order = _best(predicates, m, (x, y, z), times)
    return order, (x & y & z).to_bytes(m, "little")


def run(predicates, rows):
    """Return matching original objects in order. Neither input is modified."""
    a, b, c = predicates
    n = len(rows)
    if n < 8:
        return [r for r in rows if a(r) and b(r) and c(r)]

    # Measure one row before committing to a longer pilot.
    rest = iter(rows)
    first = next(rest)
    t0 = _clock()
    x = a(first)
    t1 = _clock()
    y = b(first)
    t2 = _clock()
    if n < 224 and not (x and y) and t1 - t0 <= 180 and t2 - t1 <= 180:
        if x or (not y and t1 - t0 > t2 - t1):
            a, b = b, a
        return list(filter(c, filter(b, filter(a, rest))))
    z = c(first)
    t3 = _clock()
    result = [first] if x and y and z else []
    ta, tb, tc = t1 - t0, t2 - t1, t3 - t2
    defer_last = n < 224 or max(ta, tb, tc) > max(520, 5 * min(ta, tb, tc))
    if defer_last:
        # One rejection estimates a 3/4 failure rate, one pass estimates 1/4.
        ta *= 3 if x else 1
        tb *= 3 if y else 1
        tc *= 3 if z else 1
        if ta > tb:
            a, b, ta, tb = b, a, tb, ta
        if tb > tc:
            b, c, tb, tc = c, b, tc, tb
        if ta > tb:
            a, b, ta, tb = b, a, tb, ta
        if n < 512 or tc < 3 * tb or tb > 6 * ta:
            result.extend(filter(c, filter(b, filter(a, rest))))
            return result
        predicates = a, b, c

    if n < 1536:
        sample = list(islice(rest, max(4, n // 128)))
        (a, b, c), flags = _probe(predicates, sample, defer_last)
        result.extend(compress(sample, flags))
    else:
        # Two separated windows reduce prefix bias. Skip them in the main scan.
        h = min(16, n // 256)
        i = n // 4 - h // 2
        j = n - i - h
        left, right = rows[i:i + h], rows[j:j + h]
        (a, b, c), flags = _probe(predicates, left + right, defer_last)
        result.extend(filter(c, filter(b, filter(a, islice(rest, i - 1)))))
        result.extend(compress(left, flags[:h]))
        result.extend(filter(c, filter(b, filter(a, islice(rest, h, j - i)))))
        result.extend(compress(right, flags[h:]))
        rest = islice(rest, h, None)
    result.extend(filter(c, filter(b, filter(a, rest))))
    return result
