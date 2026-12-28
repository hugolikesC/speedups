"""Threshold sets and reusable output classes for pairs of limits."""

from bisect import bisect_right
from itertools import accumulate


_STOP = 1 << 256
_MASK_BITS = 1 << 23  # Limit the quadratic bit payload of one threshold index.


def _cuts(values):
    """At rank r, mark the original positions of the r smallest entries."""
    order = sorted(range(len(values)), key=values.__getitem__)
    levels = tuple(map(values.__getitem__, order))
    masks = tuple(accumulate(map((1).__lshift__, order), initial=0))
    return levels, masks


def _pages(data, requests):
    advance, words = data
    n = len(words)
    if not n:
        return tuple(() for _ in requests)
    prefix = tuple(accumulate(words, initial=0))
    # Line layouts form disjoint width bands. Within a band only the
    # number of lines on a page matters, even after a change of preset.
    lower = []
    layouts = []
    lo = hi = 0
    bottom = top = 0
    answers = []
    for width, height in requests:
        if not lo <= width < hi:
            i = bisect_right(lower, width)
            if i and width < layouts[i-1][0]:
                lo = lower[i-1]
                hi, lines, pages = layouts[i-1]
            else:
                lo, hi = 0, _STOP
                ends = []
                a = 0
                while a < n:
                    origin = prefix[a]
                    b = bisect_right(prefix, origin + width, a + 2) - 1
                    if b > a + 1:
                        need = prefix[b] - origin
                        if need > lo:
                            lo = need
                    if b < n:
                        need = prefix[b+1] - origin
                        if need < hi:
                            hi = need
                    ends.append(b)
                    a = b
                lines, pages = tuple(ends), {}
                if len(lower) == 32:
                    lower.clear()
                    layouts.clear()
                    i = 0
                lower.insert(i, lo)
                layouts.insert(i, (hi, lines, pages))
            top = 0
        if not bottom <= height < top:
            size = min(height // advance or 1, len(lines))
            bottom = size * advance if size > 1 else 0
            top = _STOP if size == len(lines) else (size + 1) * advance
            reply = pages.get(size)
            if reply is None:
                if size == len(lines):
                    reply = (lines,)
                else:
                    reply = tuple(lines[j:j+size] for j in range(0, len(lines), size))
                pages[size] = reply
        answers.append(reply)
    return tuple(answers)


def _jobs(data, requests):
    n = len(data)
    if not n:
        return tuple(() for _ in requests)
    cpu, mem = zip(*data)
    px = tuple(accumulate(cpu, initial=0))
    py = tuple(accumulate(mem, initial=0))
    least_x, least_y = min(cpu), min(mem)
    ids = tuple(range(n))
    indexed = False
    credit = n
    fits = n * n <= _MASK_BITS
    x = y = stop_x = stop_y = 0
    answers = []
    for a, b in requests:
        if x <= a < stop_x and y <= b < stop_y:
            answers.append(reply)
            continue
        k = min(bisect_right(px, a), bisect_right(py, b)) - 1
        x, y = px[k], py[k]
        stop_x = stop_y = _STOP
        i = k
        extra = []
        while i < n:
            if x + least_x > a:
                stop_x = min(stop_x, x + least_x)
                break
            if y + least_y > b:
                stop_y = min(stop_y, y + least_y)
                break
            if not indexed and credit <= 0 and fits:
                xs, xm = _cuts(cpu)
                ys, ym = _cuts(mem)
                indexed = True
            if indexed:
                # A resource mask marks every individually affordable job.
                # Ignore all positions already considered, including skips.
                u = bisect_right(xs, a - x)
                v = bisect_right(ys, b - y)
                possible = xm[u] & ym[v] & (-1 << i)
                if u < n and x + xs[u] < stop_x:
                    stop_x = x + xs[u]
                if v < n and y + ys[v] < stop_y:
                    stop_y = y + ys[v]
                if not possible:
                    break
                i = (possible & -possible).bit_length() - 1
            else:
                # Walk short tails before paying for two sorted indexes.
                while i < n:
                    if x + cpu[i] > a:
                        if x + cpu[i] < stop_x:
                            stop_x = x + cpu[i]
                    elif y + mem[i] > b:
                        if y + mem[i] < stop_y:
                            stop_y = y + mem[i]
                    else:
                        break
                    i += 1
                if i == n:
                    break
            extra.append(i)
            x += cpu[i]
            y += mem[i]
            i += 1
        if not indexed:
            credit -= i - k
        reply = ids[:k]
        if extra:
            reply += tuple(extra)
        answers.append(reply)
    return tuple(answers)


def _starts(low, high, odd):
    # Bit zero is the first sample. When low and high are disjoint,
    # subtraction propagates a borrow from each high to the next event.
    if not (low & high):
        return high & (low - high)
    # Otherwise every sample is low, high or both. XOR the incoming
    # armed flag with position parity so a toggle becomes a no-op.
    fixed = low ^ high
    set_after = fixed & (high ^ odd)
    phase = fixed ^ (fixed - (2 * set_after + 1))
    return high & (phase ^ odd)


def _pulses(data, requests):
    n = len(data)
    if n * n > _MASK_BITS:
        # Use comparison ranks for large inputs to avoid a quadratic index.
        levels = sorted(set(data))
        previous = None
        answers = []
        for reset, trigger in requests:
            ranks = bisect_right(levels, reset), bisect_right(levels, trigger)
            if ranks == previous:
                answers.append(answers[-1])
                continue
            previous = ranks
            armed = True
            starts = []
            for i, level in enumerate(data):
                if armed:
                    if level > trigger:
                        starts.append(i)
                        armed = False
                elif level <= reset:
                    armed = True
            answers.append(tuple(starts))
        return tuple(answers)

    levels, masks = _cuts(data)
    all_bits = masks[-1]
    odd = ((1 << (n - n % 2)) - 1) // 3 * 2
    decoded = {0: ()}
    answers = []
    for reset, trigger in requests:
        low = masks[bisect_right(levels, reset)]
        high = all_bits ^ masks[bisect_right(levels, trigger)]
        bits = _starts(low, high, odd)
        reply = decoded.get(bits)
        if reply is None:
            indices = []
            rest = bits
            while rest:
                indices.append((rest & -rest).bit_length() - 1)
                rest &= rest - 1
            if len(decoded) >= 256:
                decoded.clear()
            reply = decoded[bits] = tuple(indices)
        answers.append(reply)
    return tuple(answers)


def improved(payload):
    op, data, requests = payload
    if op == "pages":
        return _pages(data, requests)
    if op == "jobs":
        return _jobs(data, requests)
    if op == "pulses":
        return _pulses(data, requests)
    raise ValueError(op)
