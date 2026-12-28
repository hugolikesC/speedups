"""Offline edits using a shrinking sorted vector of still-relevant positions."""

from bisect import bisect_left


def _schedule(size, steps, fuse):
    live = list(range(size))
    jobs = []
    j = len(steps)
    while j and live:
        j -= 1
        op = steps[j]
        lo, hi, old, u, v = op
        a = bisect_left(live, lo)
        b = bisect_left(live, hi, a)
        if a == b:
            continue

        # A reset immediately followed by an adjustment on the same interval
        # needs one selection and one pass over those positions.
        after = None
        if fuse and old and j:
            prev = steps[j - 1]
            if not prev[2] and prev[0] == lo and prev[1] == hi:
                j -= 1
                after = op
                op = prev
                old = False

        targets = live[a:b]
        if not old:
            del live[a:b]
        jobs.append((targets, op, after))
    return reversed(jobs)


def _paint(initial, steps):
    out = list(initial)
    for indices, op, _ in _schedule(len(out), steps, False):
        _, _, weight, start, slope = op
        if weight:
            other = 256 - weight
            for i in indices:
                out[i] = (weight * out[i] + other * ((start + i * slope) >> 8) + 128) >> 8
        else:
            for i in indices:
                out[i] = (start + i * slope) >> 8
    return tuple(out)


def _format(initial, steps):
    out = list(initial)
    for indices, op, after in _schedule(len(out), steps, True):
        _, _, wrap, left, right = op
        if after:
            left = after[3] + left
            right += after[4]
        src = out if wrap else initial
        if right:
            for i in indices:
                out[i] = left + src[i] + right
        else:
            for i in indices:
                out[i] = left + src[i]
    return tuple(out)


def _quotes(initial, steps):
    out = list(initial)
    # The sum of reset lengths bounds how many distinct nights can be hidden.
    resets = sum(hi - lo for lo, hi, old, _, _ in steps if not old)
    if resets * 8 <= len(out):
        for lo, hi, old, rate, fee in steps:
            src = out if old else initial
            bias = 500 + 1000 * fee
            if hi - lo < 12:
                for i in range(lo, hi):
                    out[i] = (src[i] * rate + bias) // 1000
            else:
                out[lo:hi] = [(x * rate + bias) // 1000 for x in src[lo:hi]]
    else:
        for indices, op, after in _schedule(len(out), steps, True):
            _, _, old, rate, fee = op
            bias = 500 + 1000 * fee
            if after:
                second, extra = after[3], 500 + 1000 * after[4]
                for i in indices:
                    price = (initial[i] * rate + bias) // 1000
                    out[i] = (price * second + extra) // 1000
            else:
                src = out if old else initial
                for i in indices:
                    out[i] = (src[i] * rate + bias) // 1000
    return tuple(out)


def competitor(payload):
    kind, initial, steps = payload
    if kind == "paint":
        return _paint(initial, steps)
    if kind == "format":
        return _format(initial, steps)
    if kind == "quotes":
        return _quotes(initial, steps)
    raise ValueError(kind)
